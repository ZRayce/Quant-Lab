"""QuantLab v1.2 Concise Problem-Solving Benchmark (stdlib only).

Runs 8 crisp, objectively graded reasoning, math, logic, coding, and JSON
constraint problems across models from 1,072.94 MiB down to 364.52 MiB.
Prompts explicitly ask for concise plain-text answers (no LaTeX) so models
do not hit token limits mid-sentence on CPU.

Saves full replies, latency, tok/s, and honest pass/fail checks to:
- results/data/problem_solving_results.json
- results/reports/problem_solving_report.md
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
ARCHIVE_DIR = ROOT / "models_archive"
RESULTS_DIR = ROOT / "results"
SERVER_LOG = RESULTS_DIR / "ps_server_last.log"
OUT_JSON = RESULTS_DIR / "data/problem_solving_results.json"
OUT_MD = RESULTS_DIR / "reports/problem_solving_report.md"

DEFAULT_MODELS = [
    ("Q5_K_M-imatrix", "qwen-1.5b-Q5_K_M-imatrix.gguf"),
    ("Q4_K_M-imatrix", "qwen-1.5b-Q4_K_M-imatrix.gguf"),
    ("Q3_K_M-imatrix", "qwen-1.5b-Q3_K_M-imatrix.gguf"),
    ("IQ3_M-imatrix", "qwen-1.5b-IQ3_M-imatrix.gguf"),
    ("IQ3_XXS-imatrix", "qwen-1.5b-IQ3_XXS-imatrix.gguf"),
    ("Q2_K-imatrix", "qwen-1.5b-Q2_K-imatrix.gguf"),
    ("IQ2_M-imatrix", "qwen-1.5b-IQ2_M-imatrix.gguf"),
    ("IQ2_XS-imatrix", "qwen-1.5b-IQ2_XS-imatrix.gguf"),
    ("target500m-imatrix", "qwen-1.5b-target500m-imatrix.gguf"),
    ("IQ2_XS-embq4-imatrix", "qwen-1.5b-IQ2_XS-embq4-imatrix.gguf"),
    ("IQ2_XXS-imatrix", "qwen-1.5b-IQ2_XXS-imatrix.gguf"),
    ("IQ1_M-imatrix", "qwen-1.5b-IQ1_M-imatrix.gguf"),
    ("IQ1_S-imatrix", "qwen-1.5b-IQ1_S-imatrix.gguf"),
    ("Q1_0-imatrix", "qwen-1.5b-Q1_0-imatrix.gguf"),
]


def find_llama_server() -> str:
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    winget_dir = Path(local_app_data) / "Microsoft" / "WinGet"
    if winget_dir.exists():
        matches = list(winget_dir.rglob("llama-server.exe"))
        if matches:
            return str(matches[0])
    return "llama-server"


def extract_numbers(text: str) -> list[str]:
    cleaned = text.replace(",", "")
    nums = re.findall(r"-?\d+(?:\.\d+)?", cleaned)
    return [re.sub(r"\.0+$", "", n) for n in nums]


def check_last_int_any(expected: tuple[str, ...]) -> Callable[[str], tuple[bool, str]]:
    def _fn(text: str) -> tuple[bool, str]:
        nums = extract_numbers(text)
        last = nums[-1] if nums else None
        ok = last in expected
        return ok, f"last_num={last} (expected {'/'.join(expected)})"
    return _fn


def check_contains_int_any(expected: tuple[str, ...]) -> Callable[[str], tuple[bool, str]]:
    def _fn(text: str) -> tuple[bool, str]:
        nums = extract_numbers(text)
        # Check if answer appears while avoiding matching the input 1024 only
        found = [n for n in nums if n in expected]
        ok = len(found) > 0 and len(nums) <= 6
        return ok, f"nums={nums[:6]} (expected {'/'.join(expected)})"
    return _fn


def check_logic_alpha(text: str) -> tuple[bool, str]:
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    tail = lines[-1].lower() if lines else ""
    words = re.findall(r"[a-z]+", tail)
    ok = ("alpha" in words) and ("beta" not in words[-1:]) and ("gamma" not in words[-1:]) and len(words) <= 8
    return ok, f"final_line='{tail[:40]}'"


def check_bug_accum(text: str) -> tuple[bool, str]:
    low = text.lower()
    compact = low.replace(" ", "")
    explains = any(
        k in low
        for k in (
            "overwrit", "replac", "reassign", "resets", "instead of add",
            "only stores", "assign", "should be adding", "not adding", "sum",
        )
    )
    fixes = ("total+=x" in compact) or ("total=total+x" in compact) or ("sum(xs)" in compact)
    ok = explains and fixes
    return ok, f"explains={explains}, fixes={fixes}"


def check_json_plan(text: str) -> tuple[bool, str]:
    raw = text.strip()

    def _valid(s: str) -> bool:
        try:
            obj = json.loads(s)
        except json.JSONDecodeError:
            return False
        return (
            isinstance(obj, dict)
            and obj.get("total_items") == 2 and type(obj.get("total_items")) is int
            and obj.get("fits_budget") is True
            and obj.get("leftover") == 7 and type(obj.get("leftover")) is int
        )

    if _valid(raw):
        return True, "strict raw JSON valid"
    unfenced = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE | re.DOTALL).strip()
    if unfenced != raw and _valid(unfenced):
        return False, "valid JSON ONLY after stripping markdown fences"
    return False, "invalid JSON or wrong values"


def looks_coherent(items: list[dict]) -> str:
    # Heuristic flag to surface broken repetition/gibberish on extreme 1-bit models
    bad = 0
    for it in items:
        txt = it["output"].strip()
        if not txt:
            bad += 1
            continue
        non_ascii = sum(1 for c in txt if ord(c) > 127)
        if len(txt) > 20 and (non_ascii / len(txt)) > 0.35:
            bad += 1
            continue
        toks = txt.split()
        if len(toks) >= 24 and (len(set(toks)) / len(toks)) < 0.25:
            bad += 1
    if bad >= 4:
        return "collapsed/gibberish"
    if bad >= 2:
        return "degraded"
    return "coherent"


PROBLEMS: list[tuple[str, str, Callable[[str], tuple[bool, str]]]] = [
    (
        "word_problem_rates",
        "Maya buys 4 notebooks at $6 each and 3 pens at $2 each. She pays with $50. Show one plain line of math (no LaTeX) and end with the integer change.",
        check_last_int_any(("20",)),
    ),
    (
        "algebra_linear",
        "Solve 5x - 9 = 26. Show one plain line of math (no LaTeX) and end with x = <integer>.",
        check_last_int_any(("7",)),
    ),
    (
        "logic_ordering",
        "Three servers sit left to right: Alpha, Beta, Gamma. Gamma is not on the left end. Alpha is directly right of Beta. Which server is in the middle? Reply with one short line and end with ONLY the server name.",
        check_logic_alpha,
    ),
    (
        "number_sequence",
        "Next number in 2, 5, 11, 23, 47, ? Reply with the short rule and end with ONLY the integer.",
        check_last_int_any(("95",)),
    ),
    (
        "combinatorics_count",
        "A passcode has 2 letters from {A,B,C} (repeats allowed) followed by 1 digit from {1,2,3,4}. How many passcodes? Reply in one short plain line ending with the integer.",
        check_last_int_any(("36",)),
    ),
    (
        "python_bug_logic",
        "In one sentence plus one fixed line, fix the bug in:\ndef avg(xs):\n    total = 0\n    for x in xs:\n        total = x\n    return total / len(xs)",
        check_bug_accum,
    ),
    (
        "algorithm_binary_search",
        "In a sorted list of 1,024 numbers, worst-case binary search needs about how many comparisons? Reply with ONLY the integer.",
        check_contains_int_any(("10", "11")),
    ),
    (
        "constraint_json_plan",
        "Return ONLY valid JSON (no markdown fences, no extra text) with keys total_items (int), fits_budget (bool), leftover (int) for: budget 30, item A costs 12, item B costs 11.",
        check_json_plan,
    ),
]


def resolve_model_path(filename: str) -> Path | None:
    for folder in (MODELS_DIR, ARCHIVE_DIR):
        p = folder / filename
        if p.exists():
            return p
    return None


def wait_for_server(base_url: str, proc: subprocess.Popen, timeout_s: int = 90) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(f"{base_url}/health", timeout=2) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.4)
    return False


def query_server(base_url: str, prompt: str, max_tokens: int) -> dict:
    payload = {
        "model": "local-model",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "seed": 42,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(
        f"{base_url}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=240) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed = time.time() - t0
    content = data["choices"][0]["message"]["content"]
    timings = data.get("timings") or {}
    usage = data.get("usage") or {}
    gen_tps = timings.get("predicted_per_second")
    pred_n = timings.get("predicted_n") or usage.get("completion_tokens")
    if gen_tps is None and pred_n and elapsed > 0:
        gen_tps = round(pred_n / elapsed, 2)
    return {
        "output": content,
        "elapsed_s": round(elapsed, 2),
        "tokens": pred_n,
        "gen_tok_s": round(float(gen_tps), 2) if gen_tps is not None else None,
    }


def write_report(payload: dict) -> None:
    lines = [
        "# QuantLab v1.2 Problem-Solving Benchmark Report",
        "",
        f"Generated: `{payload['generated_utc']}`",
        f"Settings: `temperature=0.0`, `seed=42`, `max_tokens={payload['max_tokens']}`, `ctx={payload['ctx_size']}`, CPU-only (`-dev none -ngl 0 -t {payload['threads']} -fa off -np 1 -lm mmap --no-warmup`).",
        "",
        "## Summary Leaderboard (Sorted by File Size Descending)",
        "",
        "| Model | File Size (MiB) | Strict Pass (/8) | Valid Incl. Fenced JSON (/8) | Avg Gen (tok/s) | Output Quality |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for m in payload["models"]:
        fenced_bonus = 1 if any(r["prompt_id"] == "constraint_json_plan" and "after stripping markdown fences" in r["check_note"] for r in m["results"]) else 0
        eff = m["passed"] + fenced_bonus
        sp = f"{m['avg_gen_tok_s']:.2f}" if m.get("avg_gen_tok_s") is not None else "n/a"
        lines.append(f"| `{m['variant']}` | {m['size_mib']:.2f} | **{m['passed']}/{m['total']}** | {eff}/{m['total']} | {sp} | {m['status_note']} |")

    lines.append("")
    lines.append("## Per-Problem Matrix")
    lines.append("")
    header = "| Problem | " + " | ".join(f"`{m['variant']}`" for m in payload["models"]) + " |"
    sep = "| --- | " + " | ".join(":---:" for _ in payload["models"]) + " |"
    lines.append(header)
    lines.append(sep)
    for idx, (pid, _, _) in enumerate(PROBLEMS):
        cells = []
        for m in payload["models"]:
            r = m["results"][idx]
            if r["passed"]:
                cells.append("PASS")
            elif "after stripping markdown fences" in r["check_note"]:
                cells.append("FENCE*")
            else:
                cells.append("fail")
        lines.append(f"| `{pid}` | " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("`FENCE*` = valid JSON with exact keys/values, wrapped in markdown fences despite asking for no fences.")
    lines.append("")
    lines.append("## Full Replies by Problem")
    lines.append("")
    for idx, (pid, ptext, _) in enumerate(PROBLEMS):
        lines.append(f"### {idx + 1}. `{pid}`")
        lines.append(f"> {ptext.replace(chr(10), ' ')}")
        lines.append("")
        lines.append("| Model | Result | Note | Reply |")
        lines.append("| --- | --- | --- | --- |")
        for m in payload["models"]:
            r = m["results"][idx]
            st = "PASS" if r["passed"] else "FAIL"
            out_trim = r["output"].strip().replace("\n", " <br> ").replace("|", "\\|")
            if len(out_trim) > 220:
                out_trim = out_trim[:217] + "..."
            lines.append(f"| `{m['variant']}` | {st} | {r['check_note'].replace('|', '\\|')} | {out_trim} |")
        lines.append("")

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run concise 8-problem reasoning benchmark.")
    parser.add_argument("--models", nargs="*", help="Variant=filename pairs or default variant names.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18082)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--ctx", type=int, default=512)
    parser.add_argument("--max-tokens", type=int, default=110)
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    default_map = dict(DEFAULT_MODELS)
    if args.models:
        targets: list[tuple[str, str]] = []
        for tok in args.models:
            if "=" in tok:
                v, fn = tok.split("=", 1)
                targets.append((v, fn))
            elif tok in default_map:
                targets.append((tok, default_map[tok]))
            else:
                targets.append((Path(tok).stem, tok))
    else:
        targets = [(v, fn) for v, fn in DEFAULT_MODELS if resolve_model_path(fn) is not None]

    server_bin = find_llama_server()
    base_url = f"http://{args.host}:{args.port}"
    print(f"Binary: {server_bin}")
    print(f"Targets ({len(targets)}): {', '.join(v for v, _ in targets)}\n", flush=True)

    evaluated: list[dict] = []
    for variant, filename in targets:
        model_path = resolve_model_path(filename)
        if not model_path:
            print(f"[SKIP] Missing {filename}")
            continue
        size_mib = round(model_path.stat().st_size / (1024 * 1024), 2)
        print(f"=== Problem Solving: {variant} ({size_mib:.2f} MiB) ===", flush=True)
        cmd = [
            server_bin,
            "-m", str(model_path),
            "-dev", "none",
            "-ngl", "0",
            "-t", str(args.threads),
            "-fa", "off",
            "-c", str(args.ctx),
            "-b", "256",
            "-ub", "128",
            "-np", "1",
            "-lm", "mmap",
            "--no-warmup",
            "--host", args.host,
            "--port", str(args.port),
        ]
        with SERVER_LOG.open("w", encoding="utf-8") as log_f:
            proc = subprocess.Popen(cmd, stdout=log_f, stderr=subprocess.STDOUT)
            try:
                if not wait_for_server(base_url, proc, timeout_s=90):
                    tail = SERVER_LOG.read_text(encoding="utf-8", errors="replace")[-500:]
                    print(f"  [ERROR] server failed to start:\n{tail}\n", flush=True)
                    continue
                passed = 0
                items: list[dict] = []
                speeds: list[float] = []
                for pid, prompt, checker in PROBLEMS:
                    res = query_server(base_url, prompt, max_tokens=args.max_tokens)
                    ok, note = checker(res["output"])
                    if ok:
                        passed += 1
                    if res["gen_tok_s"] is not None:
                        speeds.append(res["gen_tok_s"])
                    tag = "PASS" if ok else "FAIL"
                    print(f"  [{tag}] {pid:<24} ({res['elapsed_s']:5.2f}s, {res['gen_tok_s'] or '?'} tok/s) | {note}", flush=True)
                    items.append({
                        "prompt_id": pid,
                        "passed": ok,
                        "check_note": note,
                        "elapsed_s": res["elapsed_s"],
                        "tokens": res["tokens"],
                        "gen_tok_s": res["gen_tok_s"],
                        "output": res["output"],
                    })
                avg_tps = round(sum(speeds) / len(speeds), 2) if speeds else None
                status_note = looks_coherent(items)
                evaluated.append({
                    "variant": variant,
                    "filename": filename,
                    "size_mib": size_mib,
                    "passed": passed,
                    "total": len(PROBLEMS),
                    "avg_gen_tok_s": avg_tps,
                    "status_note": status_note,
                    "results": items,
                })
                print(f"  => Strict: {passed}/{len(PROBLEMS)} | {status_note} | Avg gen: {avg_tps} tok/s\n", flush=True)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)

        payload = {
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "threads": args.threads,
            "ctx_size": args.ctx,
            "max_tokens": args.max_tokens,
            "models": evaluated,
        }
        OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        write_report(payload)

    print(f"Saved {OUT_JSON}")
    print(f"Saved {OUT_MD}")


if __name__ == "__main__":
    main()
