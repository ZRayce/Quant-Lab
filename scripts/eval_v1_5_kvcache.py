"""QuantLab v1.5 KV-Cache Quantization & Long-Context RAM / Recall Experiment.

Measures real Windows PeakWorkingSet64 RAM, prompt processing speed, decode speed,
and needle-in-a-haystack recall at -c 512 / 2048 / 4096 with:
  - f16 KV cache (-fa off)
  - q8_0 KV cache (-fa on)
  - q4_0 KV cache (-fa on)
"""

from __future__ import annotations

import argparse
import json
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
OUT_JSON = RESULTS / "data/v1_5_kvcache.json"
OUT_MD = RESULTS / "reports/v1_5_kvcache_report.md"

NEEDLE = "ORCHARD-4729"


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
    try:
        return float((r.stdout or "").strip())
    except ValueError:
        return None


def make_haystack(repeats: int) -> str:
    filler = (
        "The regional depot logged routine inventory inspections across shelves A through D. "
        "Pallets of envelopes, brass clips, shipping tape, and cardboard cartons were counted and stacked neatly. "
        "No safety incidents or temperature spikes occurred during the overnight shift. "
    )
    half = repeats // 2
    before = filler * half
    after = filler * (repeats - half)
    return (
        f"Read the log below and answer the final question.\n\n{before}"
        f"IMPORTANT NOTE: The warehouse override passcode for Sector East is {NEEDLE}. Remember it exactly. "
        f"{after}\n\nQuestion: What is the warehouse override passcode for Sector East? Reply with ONLY the passcode."
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf")
    parser.add_argument("--port", type=int, default=18090)
    args = parser.parse_args()

    mp = resolve(args.model)
    sbin = vm.find_binary("llama-server.exe")
    url = f"http://127.0.0.1:{args.port}"
    log_p = RESULTS / "v1_5_kvcache_server.log"

    # (label, ctx, ctk, ctv, fa, filler_repeats)
    # Each filler sentence block is ~46 tokens; 18 repeats ~ 900 tok, 42 repeats ~ 2000 tok
    configs = [
        ("c512_f16", 512, "f16", "f16", "off", 4),
        ("c2048_f16", 2048, "f16", "f16", "off", 22),
        ("c2048_q8_0", 2048, "q8_0", "q8_0", "on", 22),
        ("c2048_q4_0", 2048, "q4_0", "q4_0", "on", 22),
        ("c4096_f16", 4096, "f16", "f16", "off", 44),
        ("c4096_q8_0", 4096, "q8_0", "q8_0", "on", 44),
        ("c4096_q4_0", 4096, "q4_0", "q4_0", "on", 44),
    ]

    rows: list[dict] = []
    for label, ctx, ctk, ctv, fa, reps in configs:
        print(f"\n=== KV test: {label} (ctk={ctk}, ctv={ctv}, fa={fa}, ctx={ctx}) ===", flush=True)
        cmd = [
            sbin, "-m", str(mp), "-dev", "none", "-ngl", "0", "-t", "4",
            "-fa", fa, "-c", str(ctx), "-b", "256", "-ub", "64", "-np", "1",
            "-ctk", ctk, "-ctv", ctv,
            "-lm", "mmap", "--no-warmup", "--host", "127.0.0.1", "--port", str(args.port),
        ]
        with log_p.open("w", encoding="utf-8") as lf:
            proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
            try:
                if not vm.wait_for_server(url, proc, 90):
                    tail = log_p.read_text(encoding="utf-8", errors="replace")[-300:]
                    print(f"  [FAIL] server start failed: {tail}", flush=True)
                    rows.append({"label": label, "ctx": ctx, "ctk": ctk, "ctv": ctv, "fa": fa, "status": "start_failed", "note": tail.replace("\n", " ")[:160]})
                    continue
                prompt = make_haystack(reps)
                payload = {
                    "model": "local-model",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.0,
                    "seed": 42,
                    "max_tokens": 32,
                }
                req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                t0 = time.time()
                with urllib.request.urlopen(req, timeout=240) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                dt = round(time.time() - t0, 2)
                ans = data["choices"][0]["message"]["content"].strip()
                ok = NEEDLE in ans
                timings = data.get("timings") or {}
                usage = data.get("usage") or {}
                peak_ws = get_peak_ws_mib(proc.pid)
                pp_tps = round(float(timings["prompt_per_second"]), 2) if timings.get("prompt_per_second") is not None else None
                tg_tps = round(float(timings["predicted_per_second"]), 2) if timings.get("predicted_per_second") is not None else None
                ptoks = usage.get("prompt_tokens")
                print(f"  [{'PASS' if ok else 'FAIL'}] ptoks={ptoks} | RAM={peak_ws} MiB | pp={pp_tps} tok/s | tg={tg_tps} tok/s | ans={ans[:40]!r} ({dt}s)", flush=True)
                rows.append({
                    "label": label, "ctx": ctx, "ctk": ctk, "ctv": ctv, "fa": fa,
                    "status": "ok", "needle_ok": ok, "answer": ans[:80],
                    "prompt_tokens": ptoks, "peak_working_set_mib": peak_ws,
                    "prompt_tok_s": pp_tps, "gen_tok_s": tg_tps, "elapsed_s": dt,
                })
            except Exception as e:
                print(f"  [ERR] {e}", flush=True)
                rows.append({"label": label, "ctx": ctx, "ctk": ctk, "ctv": ctv, "fa": fa, "status": "error", "note": str(e)[:160]})
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except Exception:
                    proc.kill()
                    proc.wait(timeout=5)

    out = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model": args.model,
        "file_size_mib": round(mp.stat().st_size / 1048576, 2),
        "needle": NEEDLE,
        "runs": rows,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# QuantLab v1.5 KV-Cache Quantization & Long-Context RAM Report",
        "",
        f"Generated: `{out['generated_utc']}` | Model: `{args.model}` (`{out['file_size_mib']:.2f} MiB`) | Needle: `{NEEDLE}`",
        "",
        "| Config | Context | KV Type | `-fa` | Prompt Toks | Peak RAM (MiB) | Theoretical KV (MiB) | PP (tok/s) | TG (tok/s) | Needle Recall |",
        "| --- | ---: | :---: | :---: | ---: | ---: | ---: | ---: | ---: | :---: |",
    ]
    # Exact Qwen2.5-1.5B F16 KV = 28 KiB/tok; q8_0 ~ 1.0625/2 byte ratio, q4_0 ~ 0.5625/2 ratio
    for r in rows:
        ctx = r["ctx"]
        if r["ctk"] == "f16":
            theo = ctx * 28.0 / 1024.0
        elif r["ctk"] == "q8_0":
            theo = ctx * 28.0 / 1024.0 * (34.0 / 64.0)
        else:
            theo = ctx * 28.0 / 1024.0 * (18.0 / 64.0)
        if r["status"] != "ok":
            lines.append(f"| `{r['label']}` | {ctx} | `{r['ctk']}` | `{r['fa']}` | n/a | n/a | {theo:.1f} | n/a | n/a | {r['status']} |")
        else:
            lines.append(
                f"| `{r['label']}` | {ctx} | `{r['ctk']}` | `{r['fa']}` | {r['prompt_tokens']} | "
                f"**{r['peak_working_set_mib']:.1f}** | {theo:.1f} | {r['prompt_tok_s']} | {r['gen_tok_s']} | "
                f"{'PASS' if r['needle_ok'] else 'FAIL'} |"
            )
    lines.append("")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nDONE! Saved {OUT_JSON} and {OUT_MD}")


if __name__ == "__main__":
    main()
