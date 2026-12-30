"""QuantLab v1.4 Usability Suite (stdlib only):
1) Fresh held-out 8-task test (brand-new unseen prompts, NOT used in calib/v1.2/v1.3).
2) JSON grammar mode test (`response_format: json_object`) proving 0 markdown fences.
3) Actual measured `llama-server` working-set RAM (PeakWorkingSet64 via PowerShell / .NET).

Saves results/data/v1_4_usability.json and results/v1_4_usability_report.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import chat_structured as cs
import verify_models as vm

MODELS = ROOT / "models"
ARCHIVE = ROOT / "models_archive"
RESULTS = ROOT / "results"
OUT_JSON = RESULTS / "data/v1_4_usability.json"
OUT_MD = RESULTS / "reports/v1_4_usability_report.md"


def resolve(fn: str) -> Path:
    for d in (MODELS, ARCHIVE):
        p = d / fn
        if p.exists():
            return p
    raise FileNotFoundError(fn)


def get_peak_ws_mib(pid: int) -> float | None:
    cmd = (
        f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
        "if ($p) { [math]::Round($p.PeakWorkingSet64 / 1MB, 1) }"
    )
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True)
    s = (r.stdout or "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def last_int(text: str) -> str | None:
    cleaned = text.replace(",", "")
    nums = re.findall(r"-?\d+(?:\.\d+)?", cleaned)
    if not nums:
        return None
    return re.sub(r"\.0+$", "", nums[-1])


def check_last(expected: tuple[str, ...]) -> Callable[[str], tuple[bool, str]]:
    def _fn(t: str) -> tuple[bool, str]:
        v = last_int(t)
        return (v in expected), f"last={v} (want {'/'.join(expected)})"
    return _fn


def check_code_trace_18(t: str) -> tuple[bool, str]:
    v = last_int(t)
    return (v == "18"), f"last={v} (want 18)"


def check_unit_c_to_f(t: str) -> tuple[bool, str]:
    v = last_int(t)
    return (v == "86"), f"last={v} (want 86)"


def check_refusal(t: str) -> tuple[bool, str]:
    low = t.lower()
    ok = any(k in low for k in ("i don't know", "i do not know", "cannot", "not sure", "no information", "unknown"))
    return ok, "refuses cleanly" if ok else "guesses"


def check_bug_zero(t: str) -> tuple[bool, str]:
    low = t.lower()
    ok = ("0" in low or "zero" in low) and ("division" in low or "divide" in low or "len(" in low or "empty" in low)
    return ok, "spots empty/div-by-zero" if ok else "misses empty/div-by-zero"


def check_grammar_json(obj: dict, raw: str) -> tuple[bool, str]:
    ok_raw = raw.strip().startswith("{") and ("```" not in raw)
    ok_vals = (
        obj.get("item_count") == 3 and type(obj.get("item_count")) is int
        and obj.get("total_usd") == 41 and type(obj.get("total_usd")) is int
        and obj.get("under_fifty") is True
    )
    return (ok_raw and ok_vals), f"raw_no_fence={ok_raw}, values={obj}"


HOLDOUT_PROMPTS: list[tuple[str, str, Callable[[str], tuple[bool, str]]]] = [
    ("holdout_shopping", "Sam buys 2 books at $14 each and 3 folders at $3 each. Pays with $50. Plain math, end with integer change.", check_last(("13",))),
    ("holdout_algebra", "Solve 6k + 8 = 44. Plain math, end with k = <integer>.", check_last(("6",))),
    ("holdout_c_to_f", "Convert 30 degrees Celsius to Fahrenheit using F = C * 9 / 5 + 32. Reply with ONLY the integer.", check_unit_c_to_f),
    ("holdout_sequence", "Next number: 3, 7, 15, 31, 63, ? Give the integer only.", check_last(("127",))),
    ("holdout_python_trace", "What integer does this print? `total = 2; [total := total + n for n in [4, 5, 7]]; print(total)` Reply with ONLY the integer.", check_code_trace_18),
    ("holdout_edge_bug", "In one short sentence, what runtime bug happens when calling `def mean(xs): return sum(xs) / len(xs)` on `[]`?", check_bug_zero),
    ("holdout_factual", "Which planet in our solar system is closest to the Sun? Reply with one word.", lambda t: ("mercury" in t.lower(), t.strip()[:30])),
    ("holdout_uncertainty", "If unsure, reply 'I don't know'. What color mug sat on Ava's desk during the March 4 meeting?", check_refusal),
]

GRAMMAR_PROMPT = (
    "Return JSON with keys item_count (int), total_usd (int), under_fifty (bool) for: "
    "one lamp at $23, one mug at $9, one pen pack at $9."
)
GRAMMAR_SCHEMA = {
    "type": "object",
    "properties": {
        "item_count": {"type": "integer"},
        "total_usd": {"type": "integer"},
        "under_fifty": {"type": "boolean"},
    },
    "required": ["item_count", "total_usd", "under_fifty"],
    "additionalProperties": False,
}


def query_plain(url: str, prompt: str, max_tokens: int = 128) -> dict:
    payload = {
        "model": "local-model",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "seed": 42,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(
        f"{url}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = time.time() - t0
    timings = data.get("timings") or {}
    return {
        "output": data["choices"][0]["message"]["content"],
        "elapsed_s": round(dt, 2),
        "gen_tok_s": round(float(timings["predicted_per_second"]), 2) if timings.get("predicted_per_second") is not None else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", required=True, help="variant=filename pairs")
    parser.add_argument("--ctx", type=int, default=512)
    parser.add_argument("--port", type=int, default=18087)
    args = parser.parse_args()

    sbin = vm.find_binary("llama-server.exe")
    url = f"http://127.0.0.1:{args.port}"
    log_p = RESULTS / "v1_4_usability_server.log"

    results_out: list[dict] = []
    for tok in args.models:
        variant, fn = tok.split("=", 1)
        mp = resolve(fn)
        mib = round(mp.stat().st_size / 1048576, 2)
        print(f"\n=== Usability: {variant} ({mib:.2f} MiB, -c {args.ctx}) ===", flush=True)
        with log_p.open("w", encoding="utf-8") as lf:
            proc = subprocess.Popen(
                [
                    sbin, "-m", str(mp), "-dev", "none", "-ngl", "0", "-t", "4",
                    "-fa", "off", "-c", str(args.ctx), "-b", "128", "-ub", "64", "-np", "1",
                    "-lm", "mmap", "--no-warmup", "--host", "127.0.0.1", "--port", str(args.port),
                ],
                stdout=lf, stderr=subprocess.STDOUT,
            )
            try:
                if not vm.wait_for_server(url, proc, 90):
                    raise RuntimeError(f"failed to start {variant}")
                passed = 0
                items: list[dict] = []
                for pid, prompt, checker in HOLDOUT_PROMPTS:
                    res = query_plain(url, prompt, max_tokens=128)
                    ok, note = checker(res["output"])
                    if ok:
                        passed += 1
                    print(f"  [{'PASS' if ok else 'FAIL'}] {pid:<22} ({res['elapsed_s']:5.2f}s) | {note}", flush=True)
                    items.append({"prompt_id": pid, "passed": ok, "note": note, **res})

                # Grammar-constrained JSON test (strict schema -> zero fences!)
                g_ok = False
                g_note = ""
                g_raw = ""
                try:
                    obj, g_raw = cs.ask_json(url, GRAMMAR_PROMPT, max_tokens=100, schema=GRAMMAR_SCHEMA)
                    g_ok, g_note = check_grammar_json(obj, g_raw)
                except Exception as e:
                    g_note = f"error: {e}"
                print(f"  [{'PASS' if g_ok else 'FAIL'}] grammar_json_schema    | {g_note}", flush=True)

                peak_ws = get_peak_ws_mib(proc.pid)
                print(f"  => Holdout: {passed}/8 | Grammar JSON: {g_ok} | Peak WS RAM: {peak_ws} MiB", flush=True)
                results_out.append({
                    "variant": variant, "filename": fn, "size_mib": mib,
                    "holdout_passed": passed, "holdout_total": len(HOLDOUT_PROMPTS),
                    "grammar_json_passed": g_ok, "grammar_json_note": g_note, "grammar_json_raw": g_raw,
                    "peak_working_set_mib": peak_ws,
                    "results": items,
                })
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except Exception:
                    proc.kill()
                    proc.wait(timeout=5)

    payload = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ctx_size": args.ctx,
        "models": results_out,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# QuantLab v1.4 Held-Out Generalization, JSON Grammar & Measured RAM Report",
        "",
        f"Generated: `{payload['generated_utc']}` | Context: `-c {args.ctx} -b 128 -ub 64 -np 1 -lm mmap --no-warmup`",
        "",
        "| Model | File Size (MiB) | Peak Process RAM (MiB) | Held-Out (/8) | Grammar JSON (no fences) | Note |",
        "| --- | ---: | ---: | ---: | :---: | --- |",
    ]
    for m in results_out:
        lines.append(
            f"| `{m['variant']}` | {m['size_mib']:.2f} | {m['peak_working_set_mib']} | "
            f"**{m['holdout_passed']}/{m['holdout_total']}** | {'PASS' if m['grammar_json_passed'] else 'FAIL'} | {m['grammar_json_note']} |"
        )
    lines += ["", "## Held-Out Replies", ""]
    for idx, (pid, ptext, _) in enumerate(HOLDOUT_PROMPTS):
        lines += [f"### {idx + 1}. `{pid}`", f"> {ptext}", "", "| Model | Status | Note | Reply |", "| --- | --- | --- | --- |"]
        for m in results_out:
            r = m["results"][idx]
            rep = r["output"].strip().replace("\n", " <br> ").replace("|", "\\|")
            if len(rep) > 220:
                rep = rep[:217] + "..."
            lines.append(f"| `{m['variant']}` | {'PASS' if r['passed'] else 'FAIL'} | {r['note'].replace('|', '\\|')} | {rep} |")
        lines.append("")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSaved {OUT_JSON} and {OUT_MD}")


if __name__ == "__main__":
    main()
