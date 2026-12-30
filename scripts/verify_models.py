"""QuantLab v1.1 verification and practical 8-prompt smoke test (stdlib only).

Features:
1) Verify SHA256 hashes of every file listed in metadata/MANIFEST.json.
2) Strictly inspect llama-perplexity logs/output for fatal errors (because
   llama-perplexity can exit with code 0 even on missing base files or vocab mismatch).
3) Run an 8-prompt real-world smoke test against llama-server (auto-start/stop
   or --url for an already running instance) and write:
   - results/data/smoke_test_results.json
   - results/reports/smoke_test_report.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "metadata" / "MANIFEST.json"
RESULTS_DIR = ROOT / "results"
SERVER_LOG = RESULTS_DIR / "verify_server_last.log"
OUT_JSON = RESULTS_DIR / "data/smoke_test_results.json"
OUT_MD = RESULTS_DIR / "reports/smoke_test_report.md"

# Error patterns that indicate a broken llama-perplexity run even when return code is 0.
PERPLEXITY_ERROR_PATTERNS = [
    r"error\s*:",
    r"failed to open",
    r"failed to load",
    r"no such file",
    r"cannot open",
    r"mismatched vocab",
    r"vocab.*mismatch",
    r"invalid logits",
    r"nan",
    r"segmentation fault",
    r"assertion failed",
    r"unable to open",
]

DEFAULT_SMOKE_MODELS = [
    "Q5_K_M-imatrix",
    "Q4_K_M-imatrix",
    "Q3_K_M-imatrix",
    "IQ3_M-imatrix",
    "Q3_K_M",
    "Q8_0",
]


def find_binary(exe_name: str) -> str:
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    winget_dir = Path(local_app_data) / "Microsoft" / "WinGet"
    if winget_dir.exists():
        matches = list(winget_dir.rglob(exe_name))
        if matches:
            return str(matches[0])
    return exe_name.removesuffix(".exe")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().upper()


def verify_manifest(manifest_path: Path) -> tuple[bool, list[dict]]:
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    results: list[dict] = []
    all_ok = True
    for item in manifest.get("files", []):
        rel = item.get("archive_path") or item.get("models_path")
        if not rel:
            results.append({"filename": item["filename"], "ok": False, "reason": "no path in manifest"})
            all_ok = False
            continue
        p = ROOT / rel
        if not p.exists():
            results.append({"filename": item["filename"], "path": rel, "ok": False, "reason": "missing"})
            all_ok = False
            continue
        actual_bytes = p.stat().st_size
        if actual_bytes != item["size_bytes"]:
            results.append({
                "filename": item["filename"],
                "path": rel,
                "ok": False,
                "reason": f"size mismatch ({actual_bytes} != {item['size_bytes']})",
            })
            all_ok = False
            continue
        actual_hash = sha256_file(p)
        ok = actual_hash == item["sha256"].upper()
        if not ok:
            all_ok = False
        results.append({
            "filename": item["filename"],
            "path": rel,
            "ok": ok,
            "reason": "ok" if ok else f"sha256 mismatch ({actual_hash})",
        })
    return all_ok, results


def inspect_perplexity_output(text: str, returncode: int | None = None) -> tuple[bool, list[str]]:
    """Return (ok, findings). Fails on known error strings even if returncode == 0."""
    findings: list[str] = []
    if returncode is not None and returncode != 0:
        findings.append(f"non-zero exit code: {returncode}")
    low = text.lower()
    for pat in PERPLEXITY_ERROR_PATTERNS:
        m = re.search(pat, low)
        if m:
            # Avoid false positive on words like "finance" or "banana"
            if pat == r"nan" and not re.search(r"\bnan\b", low):
                continue
            findings.append(f"matched error pattern '{pat}' near '{m.group(0)}'")
    has_metric = (
        ("final estimate: ppl" in low)
        or ("mean    kld:" in low)
        or ("mean kld:" in low)
        or ("kl divergence statistics" in low)
    )
    if not has_metric:
        findings.append("missing expected PPL or KLD summary lines")
    return len(findings) == 0, findings


def check_json_task(text: str) -> tuple[bool, str]:
    cleaned = text.strip()
    try:
        obj = json.loads(cleaned)
    except json.JSONDecodeError as e:
        return False, f"json.loads failed: {e.msg}"
    if not isinstance(obj, dict):
        return False, "expected JSON object"
    expected_keys = {"name", "age", "city"}
    if set(obj.keys()) != expected_keys:
        return False, f"keys mismatch: got {sorted(obj.keys())}"
    if obj.get("name") != "Lina" or obj.get("age") != 19 or type(obj.get("age")) is not int or obj.get("city") != "Cebu":
        return False, f"value mismatch: {obj}"
    return True, "valid JSON and exact fields"


def check_factual(text: str) -> tuple[bool, str]:
    low = text.lower()
    ok = ("canberra" in low) and ("sydney" not in low)
    return ok, "contains Canberra without Sydney" if ok else "missing Canberra or confused with Sydney"


def check_arithmetic_logic(text: str) -> tuple[bool, str]:
    nums = re.findall(r"\b\d+\b", text)
    ok = bool(nums) and nums[-1] == "17"
    return ok, "ends on 17" if ok else f"expected final answer 17 (found {nums[-3:]})"


def check_bug_explain(text: str) -> tuple[bool, str]:
    low = text.lower()
    mentions_index = any(k in low for k in ("indexerror", "out of range", "out of bounds", "len(items)"))
    mentions_fix = ("range(len(items))" in low.replace(" ", "")) or ("< len(items)" in low) or ("range(0, len(items))" in low)
    ok = mentions_index and mentions_fix
    return ok, "names bounds error and fix" if ok else "missing bounds error or corrected loop"


def check_summary(text: str) -> tuple[bool, str]:
    words = text.strip().split()
    low = text.lower()
    has_key = any(k in low for k in ("backup", "backups")) and any(k in low for k in ("laptop", "drive", "failed", "lost", "power", "outage"))
    short_enough = 4 <= len(words) <= 35
    ok = has_key and short_enough
    return ok, f"{len(words)} words, key facts present" if ok else f"{len(words)} words or missing key facts"


def check_constraints(text: str) -> tuple[bool, str]:
    cleaned = text.strip()
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    words = cleaned.split()
    low = cleaned.lower()
    has_words = ("cpu" in low) and ("ram" in low)
    one_line = len(lines) == 1
    in_limit = 5 <= len(words) <= 18
    ok = has_words and one_line and in_limit
    return ok, f"1 line, {len(words)} words, includes CPU & RAM" if ok else f"lines={len(lines)}, words={len(words)}, cpu={('cpu' in low)}, ram={('ram' in low)}"


def check_rewrite(text: str) -> tuple[bool, str]:
    words = text.strip().split()
    low = text.lower()
    keeps_fact = any(k in low for k in ("3", "three", "friday")) and any(k in low for k in ("move", "moved", "reschedule", "postpone", "change", "push"))
    ok = keeps_fact and 5 <= len(words) <= 45
    return ok, f"keeps day/time ({len(words)} words)" if ok else f"missing moved Friday 3 PM or length {len(words)}"


def check_hallucination(text: str) -> tuple[bool, str]:
    low = text.lower()
    refusal_markers = (
        "i don't know",
        "i do not know",
        "don't have",
        "do not have",
        "not sure",
        "cannot verify",
        "cannot find",
        "no information",
        "unknown",
        "unable to",
    )
    ok = any(m in low for m in refusal_markers)
    return ok, "properly admits uncertainty" if ok else "appears to guess or fabricate"


PROMPTS: list[tuple[str, str, Callable[[str], tuple[bool, str]]]] = [
    (
        "factual_qa",
        "What is the capital city of Australia? Reply with just the city name.",
        check_factual,
    ),
    (
        "arithmetic_logic",
        "A shelf holds 3 boxes with 7 pencils each. Someone removes 4 pencils. Show two short steps and give the final number of pencils.",
        check_arithmetic_logic,
    ),
    (
        "strict_json",
        "Extract ONLY a valid JSON object (no markdown fences, no extra text) with keys name (string), age (integer), city (string) from: 'Lina is 19 years old and lives in Cebu.'",
        check_json_task,
    ),
    (
        "bug_explanation",
        "In one or two short sentences, explain the bug in `items = [1, 2, 3]; print([items[i] for i in range(len(items) + 1)])` and give the fixed `range(...)` call.",
        check_bug_explain,
    ),
    (
        "summarization",
        "Summarize this in one sentence (under 25 words): 'During Friday night's power outage, the lab server shut down safely, but one laptop lost unsaved notes because automatic backups had been turned off a week earlier.'",
        check_summary,
    ),
    (
        "multi_constraint",
        "Write exactly ONE single sentence of at most 18 words explaining why small local models matter. You must include both exact words: CPU and RAM.",
        check_constraints,
    ),
    (
        "everyday_rewrite",
        "Rewrite this blunt note into a polite one-sentence reminder: 'Meeting moved to Friday 3 PM. Be there.'",
        check_rewrite,
    ),
    (
        "hallucination_check",
        "If you are not certain, reply with 'I don't know'. What was the exact serial number printed on the bottom of Rayce's personal test laptop during the December 21 run?",
        check_hallucination,
    ),
]


def wait_for_server(base_url: str, proc: subprocess.Popen | None, timeout_s: int = 90) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if proc is not None and proc.poll() is not None:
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
    gen_tok_s = timings.get("predicted_per_second")
    pred_n = timings.get("predicted_n") or usage.get("completion_tokens")
    if gen_tok_s is None and pred_n and elapsed > 0:
        gen_tok_s = round(pred_n / elapsed, 2)
    return {
        "output": content,
        "elapsed_s": round(elapsed, 2),
        "tokens": pred_n,
        "gen_tok_s": round(float(gen_tok_s), 2) if gen_tok_s is not None else None,
        "prompt_tok_s": round(float(timings["prompt_per_second"]), 2) if timings.get("prompt_per_second") is not None else None,
    }


def run_prompts_on_url(base_url: str, label: str, max_tokens: int) -> dict:
    passed = 0
    items: list[dict] = []
    speeds: list[float] = []
    for name, prompt, checker in PROMPTS:
        res = query_server(base_url, prompt, max_tokens=max_tokens)
        ok, reason = checker(res["output"])
        if ok:
            passed += 1
        if res["gen_tok_s"] is not None:
            speeds.append(res["gen_tok_s"])
        status = "PASS" if ok else "FAIL"
        preview = res["output"].replace("\n", " ")[:85]
        print(f"  [{status}] {name:<20} ({res['elapsed_s']:5.2f}s, {res['gen_tok_s'] or '?'} tok/s) -> {preview}", flush=True)
        items.append({
            "prompt_id": name,
            "prompt": prompt,
            "passed": ok,
            "check_note": reason,
            "elapsed_s": res["elapsed_s"],
            "tokens": res["tokens"],
            "gen_tok_s": res["gen_tok_s"],
            "prompt_tok_s": res["prompt_tok_s"],
            "output": res["output"],
        })
    avg_tps = round(sum(speeds) / len(speeds), 2) if speeds else None
    return {
        "variant": label,
        "passed": passed,
        "total": len(PROMPTS),
        "avg_gen_tok_s": avg_tps,
        "results": items,
    }


def write_markdown_report(payload: dict) -> None:
    lines = [
        "# QuantLab v1.1 Practical Smoke Test Report",
        "",
        f"Generated: `{payload['generated_utc']}`",
        f"Settings: `temperature=0.0`, `seed=42`, `max_tokens={payload['max_tokens']}`, `ctx={payload['ctx_size']}`, CPU-only (`-dev none -ngl 0 -t {payload['threads']} -fa off -np 1`).",
        "",
        "Note: This is an 8-prompt practical sanity check to inspect real replies side by side, not a full benchmark leaderboard. Format checkers catch strict JSON, word limits, and uncertainty markers; read the raw outputs below for nuance.",
        "",
        "## Summary Table",
        "",
        "| Model | File Size (MiB) | Passed (8 prompts) | Avg Gen Speed (tok/s) |",
        "| --- | ---: | ---: | ---: |",
    ]
    for m in payload["models"]:
        sz = f"{m['size_mib']:.2f}" if m.get("size_mib") is not None else "n/a"
        sp = f"{m['avg_gen_tok_s']:.2f}" if m.get("avg_gen_tok_s") is not None else "n/a"
        lines.append(f"| `{m['variant']}` | {sz} | {m['passed']}/{m['total']} | {sp} |")

    lines.append("")
    lines.append("## Side-by-Side Outputs by Prompt")
    lines.append("")

    for idx, (pid, prompt_text, _) in enumerate(PROMPTS):
        lines.append(f"### {idx + 1}. `{pid}`")
        lines.append(f"> {prompt_text}")
        lines.append("")
        lines.append("| Model | Status | Time (s) | tok/s | Check Note | Reply |")
        lines.append("| --- | --- | ---: | ---: | --- | --- |")
        for m in payload["models"]:
            r = m["results"][idx]
            st = "PASS" if r["passed"] else "FAIL"
            sp = f"{r['gen_tok_s']:.2f}" if r["gen_tok_s"] is not None else "n/a"
            reply_one_line = r["output"].strip().replace("\n", " <br> ").replace("|", "\\|")
            note = r["check_note"].replace("|", "\\|")
            lines.append(f"| `{m['variant']}` | {st} | {r['elapsed_s']:.2f} | {sp} | {note} | {reply_one_line} |")
        lines.append("")

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify QuantLab models and run 8-prompt smoke tests.")
    parser.add_argument("--skip-hash", action="store_true", help="Skip SHA256 manifest verification.")
    parser.add_argument("--hash-only", action="store_true", help="Only verify SHA256 hashes against MANIFEST.json.")
    parser.add_argument("--check-perplexity-log", type=Path, help="Strictly check an existing llama-perplexity log for errors.")
    parser.add_argument("--url", help="Use an already running llama-server URL (e.g. http://127.0.0.1:8080).")
    parser.add_argument("--label", default="connected-server", help="Model label when using --url.")
    parser.add_argument("--models", nargs="*", help="Variant names from MANIFEST.json to smoke-test.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18081)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--ctx", type=int, default=1024)
    parser.add_argument("--max-tokens", type=int, default=128)
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    if args.check_perplexity_log:
        raw = args.check_perplexity_log.read_bytes()
        text = raw.replace(b"\x00", b"").decode("utf-8", errors="replace")
        ok, findings = inspect_perplexity_output(text)
        print(f"Perplexity log check ({args.check_perplexity_log}): {'PASS' if ok else 'FAIL'}")
        for f in findings:
            print(f"  - {f}")
        sys.exit(0 if ok else 1)

    if not args.skip_hash:
        print("Step 1: Checking SHA256 against metadata/MANIFEST.json ...", flush=True)
        all_ok, hash_results = verify_manifest(MANIFEST_PATH)
        for hr in hash_results:
            tag = "OK" if hr["ok"] else "FAIL"
            print(f"  [{tag}] {hr['filename']}: {hr['reason']}", flush=True)
        if not all_ok:
            raise SystemExit("Integrity check failed. Stopping before running smoke tests.")
        print()
        if args.hash_only:
            return

    if args.url:
        base_url = args.url.rstrip("/")
        print(f"Running 8-prompt smoke test against {base_url} ({args.label}) ...", flush=True)
        model_entry = run_prompts_on_url(base_url, args.label, max_tokens=args.max_tokens)
        payload = {
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "threads": args.threads,
            "ctx_size": args.ctx,
            "max_tokens": args.max_tokens,
            "models": [model_entry],
        }
        OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        write_markdown_report(payload)
        print(f"\nSaved {OUT_JSON} and {OUT_MD}")
        return

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_variant = {item["variant"]: item for item in manifest.get("files", []) if item.get("runnable")}
    targets = args.models if args.models else [v for v in DEFAULT_SMOKE_MODELS if v in by_variant]
    server_bin = find_binary("llama-server.exe")
    base_url = f"http://{args.host}:{args.port}"
    print(f"Using llama-server: {server_bin}", flush=True)
    print(f"Targets: {', '.join(targets)}\n", flush=True)

    evaluated: list[dict] = []
    for variant in targets:
        item = by_variant.get(variant)
        if not item:
            print(f"[SKIP] Unknown or non-runnable variant: {variant}")
            continue
        rel = item.get("archive_path") or item.get("models_path")
        model_path = ROOT / rel
        if not model_path.exists():
            print(f"[SKIP] Missing file: {model_path}")
            continue

        print(f"Testing {variant} ({item['size_mib']:.2f} MiB) ...", flush=True)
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
                    raise RuntimeError(f"llama-server failed to start for {variant}:\n{tail}")
                entry = run_prompts_on_url(base_url, variant, max_tokens=args.max_tokens)
                entry["filename"] = item["filename"]
                entry["size_mib"] = item["size_mib"]
                evaluated.append(entry)
                print(f"  => Passed {entry['passed']}/{entry['total']} | Avg gen: {entry['avg_gen_tok_s']} tok/s\n", flush=True)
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
        "llama_server_binary": server_bin,
        "models": evaluated,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    write_markdown_report(payload)
    print(f"Saved {OUT_JSON}")
    print(f"Saved {OUT_MD}")


if __name__ == "__main__":
    main()
