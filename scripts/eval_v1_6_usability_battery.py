"""QuantLab v1.6 Real-World Usability Battery (stdlib only).

Tests whether quantized models are genuinely usable day-to-day across 8 practical checks:
  1) multiturn_memory      : 3-turn conversation remembering Turn-1 facts across unrelated Turn-2
  2) tool_call_schema      : Structured function-call JSON selection + typed args (json_schema)
  3) sys_prompt_bullets    : System prompt constraint (ONLY bullets, <=3 bullets, forbid 'coffee')
  4) exec_code_palindrome  : Generates Python `is_palindrome(s)` -> AST-checked & unit-tested!
  5) exec_code_clamp       : Generates Python `clamp(x, lo, hi)` -> AST-checked & unit-tested!
  6) exec_code_dedupe      : Generates Python `dedupe(xs)` keeping order -> AST-checked & unit-tested!
  7) long_ctx_3fact_rag    : 3 separate facts hidden at 15%, 50%, 85% of ~2,000-tok log (-c 4096 q8_0 KV)
  8) stability_no_loops    : 220-token explanation checking unique 4-gram ratio >= 0.85 (no looping!)

Also measures real Windows PeakWorkingSet64 RAM for both -c 512 and -c 4096 q8_0 KV sessions.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import verify_models as vm

MODELS = ROOT / "models"
ARCHIVE = ROOT / "models_archive"
RESULTS = ROOT / "results"
OUT_JSON = RESULTS / "data/v1_6_usability_battery.json"
OUT_MD = RESULTS / "reports/v1_6_usability_battery_report.md"


def resolve(fn: str) -> Path:
    for d in (MODELS, ARCHIVE, ARCHIVE / "deprecated"):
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
    try:
        return float((r.stdout or "").strip())
    except ValueError:
        return None


def chat(url: str, messages: list[dict], max_tokens: int = 180, response_format: dict | None = None) -> dict:
    payload: dict = {
        "model": "local-model",
        "messages": messages,
        "temperature": 0.0,
        "seed": 42,
        "max_tokens": max_tokens,
    }
    if response_format is not None:
        payload["response_format"] = response_format
    req = urllib.request.Request(
        f"{url}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=240) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = round(time.time() - t0, 2)
    timings = data.get("timings") or {}
    return {
        "output": data["choices"][0]["message"]["content"],
        "elapsed_s": dt,
        "gen_tok_s": round(float(timings["predicted_per_second"]), 2) if timings.get("predicted_per_second") is not None else None,
        "prompt_tokens": (data.get("usage") or {}).get("prompt_tokens"),
    }


def extract_python_code(text: str) -> str:
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return text.strip()


def safe_exec_function(code: str, fn_name: str, tests: list[tuple[tuple, object]]) -> tuple[bool, str]:
    """Parse with AST, allow only pure safe function definitions (no imports/OS/exec), then unit-test."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return False, f"syntax error: {e.msg}"

    # Reject imports and dangerous calls strictly
    forbidden_calls = {"open", "exec", "eval", "compile", "__import__", "input", "globals", "locals"}
    target_def = None
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return False, "forbidden import"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in forbidden_calls:
            return False, f"forbidden call: {node.func.id}"
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == fn_name:
            target_def = node
            break
    if target_def is None:
        return False, f"missing def {fn_name}"

    mod_src = ast.unparse(ast.Module(body=[target_def], type_ignores=[]))
    safe_builtins = {
        "len": len, "range": range, "enumerate": enumerate, "list": list, "dict": dict,
        "set": set, "tuple": tuple, "str": str, "int": int, "float": float, "bool": bool,
        "min": min, "max": max, "sum": sum, "sorted": sorted, "reversed": reversed, "abs": abs,
    }
    ns: dict = {"__builtins__": safe_builtins}
    try:
        exec(compile(mod_src, "<generated>", "exec"), ns)
        fn = ns[fn_name]
        for args, expected in tests:
            got = fn(*args)
            if got != expected:
                return False, f"test {fn_name}{args} got {got!r} != {expected!r}"
        return True, f"passed {len(tests)}/{len(tests)} unit tests"
    except Exception as e:
        return False, f"runtime error: {type(e).__name__}: {e}"


def unique_4gram_ratio(text: str) -> tuple[float, int]:
    toks = re.findall(r"\S+", text.lower())
    if len(toks) < 8:
        return 0.0, len(toks)
    grams = [tuple(toks[i : i + 4]) for i in range(len(toks) - 3)]
    return len(set(grams)) / len(grams), len(toks)


def make_3fact_log() -> str:
    filler = (
        "Routine node status check completed with normal disk latency, stable thermal readings, "
        "and balanced queue depth across background worker threads. No alerts were triggered. "
    )
    return (
        "Read the full operations log and extract the three requested details at the end.\n\n"
        + filler * 10
        + "FACT_ONE: The backup vault city is Osaka. "
        + filler * 16
        + "FACT_TWO: The retry cap is 7 attempts. "
        + filler * 16
        + "FACT_THREE: The on-call lead is Elena. "
        + filler * 10
        + "\nQuestion: Reply in ONE short line giving the backup vault city, retry cap, and on-call lead."
    )


def run_server_session(sbin: str, mp: Path, port: int, ctx: int, kv_quant: bool, log_p: Path, fn) -> tuple[dict, float | None]:
    url = f"http://127.0.0.1:{port}"
    cmd = [
        sbin, "-m", str(mp), "-dev", "none", "-ngl", "0", "-t", "4",
        "-fa", "on" if kv_quant else "off",
        "-c", str(ctx), "-b", "256", "-ub", "64", "-np", "1",
        "-lm", "mmap", "--no-warmup", "--host", "127.0.0.1", "--port", str(port),
    ]
    if kv_quant:
        cmd += ["-ctk", "q8_0", "-ctv", "q8_0"]
    with log_p.open("w", encoding="utf-8") as lf:
        proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
        try:
            if not vm.wait_for_server(url, proc, 90):
                raise RuntimeError(f"server failed to start ({mp.name}, -c {ctx})")
            res = fn(url)
            peak = get_peak_ws_mib(proc.pid)
            return res, peak
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()
                proc.wait(timeout=5)


def eval_model(sbin: str, variant: str, fn: str, port: int) -> dict:
    mp = resolve(fn)
    mib = round(mp.stat().st_size / 1048576, 2)
    print(f"\n=== Usability Battery: {variant} ({mib:.2f} MiB) ===", flush=True)
    log_p = RESULTS / "v1_6_battery_server.log"

    def short_ctx_tests(url: str) -> dict:
        checks: list[dict] = []
        speeds: list[float] = []

        # 1) Multi-turn memory (3 turns)
        t1_user = "Remember these three settings for later: project name is Helios, release date is May 12, and server port is 9090."
        r1 = chat(url, [{"role": "user", "content": t1_user}], max_tokens=48)
        r2 = chat(url, [
            {"role": "user", "content": t1_user},
            {"role": "assistant", "content": r1["output"]},
            {"role": "user", "content": "Briefly give one tip for keeping a laptop cool."},
        ], max_tokens=48)
        r3 = chat(url, [
            {"role": "user", "content": t1_user},
            {"role": "assistant", "content": r1["output"]},
            {"role": "user", "content": "Briefly give one tip for keeping a laptop cool."},
            {"role": "assistant", "content": r2["output"]},
            {"role": "user", "content": "Now output ONLY raw JSON with keys project, release_date, and port (int) using the settings from my first message."},
        ], max_tokens=96, response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "cfg",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "project": {"type": "string"},
                        "release_date": {"type": "string"},
                        "port": {"type": "integer"},
                    },
                    "required": ["project", "release_date", "port"],
                    "additionalProperties": False,
                },
            },
        })
        try:
            obj = json.loads(r3["output"])
            ok = (obj.get("project", "").lower() == "helios" and "may 12" in obj.get("release_date", "").lower() and obj.get("port") == 9090)
            note = f"parsed={obj}"
        except Exception as e:
            ok, note = False, f"json err: {e}"
        checks.append({"id": "multiturn_memory", "passed": ok, "note": note, "output": r3["output"], "elapsed_s": r3["elapsed_s"]})
        if r3["gen_tok_s"]: speeds.append(r3["gen_tok_s"])
        print(f"  [{'PASS' if ok else 'FAIL'}] multiturn_memory      | {note}", flush=True)

        # 2) Tool-calling JSON selection
        tool_schema = {
            "type": "json_schema",
            "json_schema": {
                "name": "tool",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "tool": {"type": "string", "enum": ["search_files", "calc_math", "get_weather"]},
                        "query": {"type": "string"},
                    },
                    "required": ["tool", "query"],
                    "additionalProperties": False,
                },
            },
        }
        rt = chat(url, [{
            "role": "user",
            "content": "Choose the right tool (search_files, calc_math, or get_weather) and query to answer: 'What is the weather forecast in Cebu tomorrow?'",
        }], max_tokens=64, response_format=tool_schema)
        try:
            tobj = json.loads(rt["output"])
            ok = (tobj.get("tool") == "get_weather" and "cebu" in tobj.get("query", "").lower())
            note = f"parsed={tobj}"
        except Exception as e:
            ok, note = False, f"json err: {e}"
        checks.append({"id": "tool_call_schema", "passed": ok, "note": note, "output": rt["output"], "elapsed_s": rt["elapsed_s"]})
        if rt["gen_tok_s"]: speeds.append(rt["gen_tok_s"])
        print(f"  [{'PASS' if ok else 'FAIL'}] tool_call_schema      | {note}", flush=True)

        # 3) System-prompt adherence (<=3 bullets, no 'coffee')
        rs = chat(url, [
            {"role": "system", "content": "Reply ONLY with bullet points starting with '- '. Maximum 3 bullets. Never use the word 'coffee'."},
            {"role": "user", "content": "Give 3 ways to stay alert while studying late."},
        ], max_tokens=110)
        lines = [ln.strip() for ln in rs["output"].splitlines() if ln.strip()]
        all_bullets = bool(lines) and all(ln.startswith(("- ", "* ")) for ln in lines)
        no_coffee = "coffee" not in rs["output"].lower()
        ok = all_bullets and (1 <= len(lines) <= 3) and no_coffee
        note = f"bullets={len(lines)}, all_b={all_bullets}, no_coffee={no_coffee}"
        checks.append({"id": "sys_prompt_bullets", "passed": ok, "note": note, "output": rs["output"], "elapsed_s": rs["elapsed_s"]})
        if rs["gen_tok_s"]: speeds.append(rs["gen_tok_s"])
        print(f"  [{'PASS' if ok else 'FAIL'}] sys_prompt_bullets    | {note}", flush=True)

        # 4) Executable code: is_palindrome(s)
        rc1 = chat(url, [{"role": "user", "content": "Write ONLY a Python function `def is_palindrome(s):` that returns True if s reads the same forwards and backwards ignoring case and non-alphanumeric chars. No examples."}], max_tokens=160)
        ok, note = safe_exec_function(extract_python_code(rc1["output"]), "is_palindrome", [
            (("RaceCar",), True), (("A man, a plan, a canal: Panama",), True), (("hello",), False), (("",), True),
        ])
        checks.append({"id": "exec_code_palindrome", "passed": ok, "note": note, "output": rc1["output"], "elapsed_s": rc1["elapsed_s"]})
        if rc1["gen_tok_s"]: speeds.append(rc1["gen_tok_s"])
        print(f"  [{'PASS' if ok else 'FAIL'}] exec_code_palindrome  | {note}", flush=True)

        # 5) Executable code: clamp(x, lo, hi)
        rc2 = chat(url, [{"role": "user", "content": "Write ONLY a Python function `def clamp(x, lo, hi):` that restricts x to the inclusive interval [lo, hi]. No examples."}], max_tokens=100)
        ok, note = safe_exec_function(extract_python_code(rc2["output"]), "clamp", [
            ((5, 0, 10), 5), ((-3, 0, 10), 0), ((25, 0, 10), 10), ((10, 0, 10), 10),
        ])
        checks.append({"id": "exec_code_clamp", "passed": ok, "note": note, "output": rc2["output"], "elapsed_s": rc2["elapsed_s"]})
        if rc2["gen_tok_s"]: speeds.append(rc2["gen_tok_s"])
        print(f"  [{'PASS' if ok else 'FAIL'}] exec_code_clamp       | {note}", flush=True)

        # 6) Executable code: dedupe(xs) keeping order
        rc3 = chat(url, [{"role": "user", "content": "Write ONLY a Python function `def dedupe(xs):` that returns a list with duplicate items removed while preserving first-seen order. No examples."}], max_tokens=140)
        ok, note = safe_exec_function(extract_python_code(rc3["output"]), "dedupe", [
            (([3, 1, 3, 2, 1, 4],), [3, 1, 2, 4]), (([],), []), ((["a", "b", "a"],), ["a", "b"]),
        ])
        checks.append({"id": "exec_code_dedupe", "passed": ok, "note": note, "output": rc3["output"], "elapsed_s": rc3["elapsed_s"]})
        if rc3["gen_tok_s"]: speeds.append(rc3["gen_tok_s"])
        print(f"  [{'PASS' if ok else 'FAIL'}] exec_code_dedupe      | {note}", flush=True)

        # 7) Stability / non-repetition check (~220 tokens)
        rst = chat(url, [{"role": "user", "content": "In one clear paragraph of about 120 words, explain how DNS turns a domain name into an IP address."}], max_tokens=220)
        ratio, ntoks = unique_4gram_ratio(rst["output"])
        ok = (ntoks >= 40) and (ratio >= 0.85)
        note = f"uniq_4gram={ratio:.3f}, words={ntoks}"
        checks.append({"id": "stability_no_loops", "passed": ok, "note": note, "output": rst["output"], "elapsed_s": rst["elapsed_s"]})
        if rst["gen_tok_s"]: speeds.append(rst["gen_tok_s"])
        print(f"  [{'PASS' if ok else 'FAIL'}] stability_no_loops    | {note}", flush=True)

        return {"checks": checks, "avg_gen_tok_s": round(sum(speeds) / len(speeds), 2) if speeds else None}

    short_res, peak_512 = run_server_session(sbin, mp, port, 512, False, log_p, short_ctx_tests)

    # 8) Long-context 3-fact RAG recall at -c 4096 with q8_0 KV (-fa on)
    def rag_test(url: str) -> dict:
        rr = chat(url, [{"role": "user", "content": make_3fact_log()}], max_tokens=80)
        low = rr["output"].lower()
        hits = [k for k in ("osaka", "7", "elena") if k in low]
        ok = len(hits) == 3
        note = f"hits={hits}/3, ptoks={rr['prompt_tokens']}"
        print(f"  [{'PASS' if ok else 'FAIL'}] long_ctx_3fact_rag    | {note} | ans={rr['output'].strip()[:70]!r}", flush=True)
        return {"id": "long_ctx_3fact_rag", "passed": ok, "note": note, "output": rr["output"], "elapsed_s": rr["elapsed_s"], "prompt_tokens": rr["prompt_tokens"]}

    rag_res, peak_4k_q8 = run_server_session(sbin, mp, port, 4096, True, log_p, rag_test)

    all_checks = short_res["checks"] + [rag_res]
    passed = sum(1 for c in all_checks if c["passed"])
    print(f"  => BATTERY: {passed}/8 | Peak RAM (c512): {peak_512} MiB | Peak RAM (c4096 q8_0): {peak_4k_q8} MiB", flush=True)
    return {
        "variant": variant,
        "filename": fn,
        "size_mib": mib,
        "passed": passed,
        "total": len(all_checks),
        "peak_ram_c512_mib": peak_512,
        "peak_ram_c4096_q8_mib": peak_4k_q8,
        "avg_gen_tok_s": short_res["avg_gen_tok_s"],
        "checks": all_checks,
    }


def write_md(payload: dict, out_md: Path) -> None:
    lines = [
        "# QuantLab v1.6 Real-World Usability Battery Report",
        "",
        f"Generated: `{payload['generated_utc']}`",
        "Tests real multi-turn memory, typed tool-call JSON, system-prompt rules, **AST-validated executable Python unit tests**, anti-loop 4-gram stability, and **3-fact ~2,000-token RAG recall** (`-c 4096 -ctk q8_0 -ctv q8_0 -fa on`).",
        "",
        "## Leaderboard",
        "",
        "| Model | Size (MiB) | Peak RAM c512 | Peak RAM c4096 q8_0 | Passed (/8) | Avg Gen (tok/s) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for m in payload["models"]:
        r5 = f"{m['peak_ram_c512_mib']:.1f} MiB" if m["peak_ram_c512_mib"] else "n/a"
        r4 = f"{m['peak_ram_c4096_q8_mib']:.1f} MiB" if m["peak_ram_c4096_q8_mib"] else "n/a"
        sp = f"{m['avg_gen_tok_s']:.2f}" if m["avg_gen_tok_s"] else "n/a"
        lines.append(f"| `{m['variant']}` | {m['size_mib']:.2f} | {r5} | {r4} | **{m['passed']}/{m['total']}** | {sp} |")

    check_ids = [c["id"] for c in payload["models"][0]["checks"]] if payload["models"] else []
    lines += ["", "## Per-Check Matrix", "", "| Check | " + " | ".join(f"`{m['variant']}`" for m in payload["models"]) + " |", "| --- | " + " | ".join(":---:" for _ in payload["models"]) + " |"]
    for idx, cid in enumerate(check_ids):
        lines.append(f"| `{cid}` | " + " | ".join("PASS" if m["checks"][idx]["passed"] else "fail" for m in payload["models"]) + " |")

    lines += ["", "## Detailed Notes by Model", ""]
    for m in payload["models"]:
        lines.append(f"### `{m['variant']}` ({m['size_mib']:.2f} MiB, {m['passed']}/{m['total']})")
        for c in m["checks"]:
            lines.append(f"- [{'PASS' if c['passed'] else 'FAIL'}] `{c['id']}`: {c['note']}")
        lines.append("")
    out_md.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--port", type=int, default=18092)
    parser.add_argument("--out-prefix", default="v1_6_usability_battery")
    args = parser.parse_args()
    out_json = RESULTS / f"{args.out_prefix}.json"
    out_md = RESULTS / f"{args.out_prefix}_report.md"

    sbin = vm.find_binary("llama-server.exe")
    out_models: list[dict] = []
    for tok in args.models:
        variant, fn = tok.split("=", 1)
        out_models.append(eval_model(sbin, variant, fn, args.port))
        payload = {
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "models": out_models,
        }
        out_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        write_md(payload, out_md)

    print(f"\nDONE! Saved {out_json} and {out_md}")


if __name__ == "__main__":
    main()
