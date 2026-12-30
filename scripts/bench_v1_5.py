"""Paired CPU llama-bench session for QuantLab v1.5 finalists and anchors."""

from __future__ import annotations

import csv
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
ARCHIVE = ROOT / "models_archive"
OUT_CSV = ROOT / "results" / "data/v1_5_benchmarks_cpu.csv"

TARGETS = [
    ("v1.4-IQ3_M-embiq3xxs", "qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf"),
    ("v1.5-IQ3_M-embiq2s", "qwen-1.5b-v1.5-IQ3_M-embiq2s.gguf"),
    ("v1.5-auto-600m", "qwen-1.5b-v1.5-auto-600m.gguf"),
    ("v1.3-surg-swiglu-d2s-g2xs", "qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf"),
    ("v1.5-auto-525m", "qwen-1.5b-v1.5-auto-525m.gguf"),
    ("v1.5-swiglu-517m", "qwen-1.5b-v1.5-swiglu-517m.gguf"),
    ("v1.5-auto-485m", "qwen-1.5b-v1.5-auto-485m.gguf"),
    ("v1.5-auto-435m", "qwen-1.5b-v1.5-auto-435m.gguf"),
]


def main() -> None:
    winget = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet"
    bench_bin = str(next(winget.rglob("llama-bench.exe")))
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"Binary: {bench_bin}\nSession UTC: {ts}\n", flush=True)

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "model", "backend", "quant_format", "file_size_mib",
            "prompt_tok_s", "prompt_std", "gen_tok_s", "gen_std",
            "internal_label", "session_utc", "notes",
        ])
        for variant, fn in TARGETS:
            mp = MODELS / fn if (MODELS / fn).exists() else ARCHIVE / fn
            mib = round(mp.stat().st_size / 1048576, 2)
            print(f"Benchmarking {variant} ({mib:.2f} MiB) ...", flush=True)
            res = subprocess.run(
                [bench_bin, "-m", str(mp), "-dev", "none", "-ngl", "0", "-t", "4", "-p", "128", "-n", "128", "-r", "3", "-fa", "off", "-o", "json"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
            )
            rows = json.loads(res.stdout)
            pp = pp_s = tg = tg_s = 0.0
            mtype = ""
            for r in rows:
                if not mtype and r.get("model_type"):
                    mtype = str(r["model_type"])
                if r.get("n_prompt", 0) > 0:
                    pp = float(r.get("avg_ts") or 0.0)
                    pp_s = float(r.get("stddev_ts") or 0.0)
                elif r.get("n_gen", 0) > 0:
                    tg = float(r.get("avg_ts") or 0.0)
                    tg_s = float(r.get("stddev_ts") or 0.0)
            print(f"  -> pp128: {pp:.2f} +/- {pp_s:.2f} | tg128: {tg:.2f} +/- {tg_s:.2f} ({mtype})", flush=True)
            w.writerow([
                "Qwen2.5-1.5B-Instruct", "cpu", variant, mib,
                round(pp, 2), round(pp_s, 2), round(tg, 2), round(tg_s, 2),
                mtype, ts, "-dev none -ngl 0 -t 4 -p 128 -n 128 -r 3 -fa off",
            ])
            f.flush()
    print(f"\nSaved {OUT_CSV}")


if __name__ == "__main__":
    main()
