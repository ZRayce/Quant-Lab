"""Run paired CPU llama-bench session for QuantLab v1.2 key anchors & sub-700 MiB builds."""

from __future__ import annotations

import csv
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
ARCHIVE_DIR = ROOT / "models_archive"
OUT_CSV = ROOT / "results" / "data/benchmarks_cpu_v1_2.csv"

TARGETS = [
    ("Q4_K_M-imatrix", "qwen-1.5b-Q4_K_M-imatrix.gguf"),
    ("IQ3_M-imatrix", "qwen-1.5b-IQ3_M-imatrix.gguf"),
    ("IQ3_XS-imatrix", "qwen-1.5b-IQ3_XS-imatrix.gguf"),
    ("IQ3_M-embq4-imatrix", "qwen-1.5b-IQ3_M-embq4-imatrix.gguf"),
    ("IQ3_XXS-imatrix", "qwen-1.5b-IQ3_XXS-imatrix.gguf"),
    ("IQ2_M-imatrix", "qwen-1.5b-IQ2_M-imatrix.gguf"),
    ("target500m-imatrix", "qwen-1.5b-target500m-imatrix.gguf"),
    ("IQ2_XS-embq4-imatrix", "qwen-1.5b-IQ2_XS-embq4-imatrix.gguf"),
]


def find_llama_bench() -> str:
    winget = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet"
    matches = list(winget.rglob("llama-bench.exe"))
    return str(matches[0]) if matches else "llama-bench"


def main() -> None:
    bench_bin = find_llama_bench()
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
            mp = MODELS_DIR / fn if (MODELS_DIR / fn).exists() else ARCHIVE_DIR / fn
            if not mp.exists():
                print(f"[SKIP] {fn}")
                continue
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
