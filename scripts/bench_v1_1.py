"""Run paired same-session CPU benchmarks (QuantLab v1.1) without overwriting v1.0 CSV.

Writes results/data/benchmarks_cpu_v1_1.csv using exact baseline flags:
-dev none -ngl 0 -t 4 -p 128 -n 128 -r 3 -fa off -o json
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "metadata" / "MANIFEST.json"
OUT_CSV = ROOT / "results" / "data/benchmarks_cpu_v1_1.csv"

DEFAULT_VARIANTS = [
    "Q8_0",
    "Q5_K_M",
    "Q5_K_M-imatrix",
    "Q4_K_M",
    "Q4_K_M-imatrix",
    "Q3_K_M",
    "Q3_K_M-imatrix",
    "IQ3_M-imatrix",
]


def find_llama_bench() -> str:
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    winget_dir = Path(local_app_data) / "Microsoft" / "WinGet"
    if winget_dir.exists():
        matches = list(winget_dir.rglob("llama-bench.exe"))
        if matches:
            return str(matches[0])
    return "llama-bench"


def run_one(bench_bin: str, model_path: Path, threads: int, reps: int) -> tuple[float, float, float, float, str]:
    cmd = [
        bench_bin,
        "-m", str(model_path),
        "-dev", "none",
        "-ngl", "0",
        "-t", str(threads),
        "-p", "128",
        "-n", "128",
        "-r", str(reps),
        "-fa", "off",
        "-o", "json",
    ]
    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    rows = json.loads(res.stdout)
    pp_tps = pp_std = tg_tps = tg_std = 0.0
    model_type = ""
    for row in rows:
        if not model_type and row.get("model_type"):
            model_type = str(row.get("model_type"))
        if row.get("n_prompt", 0) > 0:
            pp_tps = float(row.get("avg_ts") or 0.0)
            pp_std = float(row.get("stddev_ts") or 0.0)
        elif row.get("n_gen", 0) > 0:
            tg_tps = float(row.get("avg_ts") or 0.0)
            tg_std = float(row.get("stddev_ts") or 0.0)
    return pp_tps, pp_std, tg_tps, tg_std, model_type


def main() -> None:
    parser = argparse.ArgumentParser(description="Run paired CPU llama-bench session for QuantLab v1.1.")
    parser.add_argument("--models", nargs="*", help="Variant names from MANIFEST.json.")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--reps", type=int, default=3)
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_variant = {item["variant"]: item for item in manifest.get("files", []) if item.get("runnable")}
    targets = args.models if args.models else [v for v in DEFAULT_VARIANTS if v in by_variant]

    bench_bin = find_llama_bench()
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    print(f"Binary: {bench_bin}")
    print(f"Session UTC: {ts} | Targets: {', '.join(targets)}\n", flush=True)

    rows_out: list[list] = []
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "model",
            "backend",
            "quant_format",
            "imatrix",
            "file_size_mb",
            "prompt_tok_s",
            "prompt_std",
            "gen_tok_s",
            "gen_std",
            "internal_label",
            "session_utc",
            "notes",
        ])
        for variant in targets:
            item = by_variant.get(variant)
            if not item:
                print(f"[SKIP] {variant} not found in manifest.")
                continue
            rel = item.get("archive_path") or item.get("models_path")
            model_path = ROOT / rel
            print(f"Benchmarking {variant} ({item['size_mib']:.2f} MiB) ...", flush=True)
            pp, pp_s, tg, tg_s, mtype = run_one(bench_bin, model_path, args.threads, args.reps)
            print(f"  -> pp128: {pp:.2f} +/- {pp_s:.2f} | tg128: {tg:.2f} +/- {tg_s:.2f} tok/s ({mtype})", flush=True)
            row = [
                "Qwen2.5-1.5B-Instruct",
                "cpu",
                variant,
                str(item["imatrix"]).lower(),
                round(item["size_mib"], 1),
                round(pp, 2),
                round(pp_s, 2),
                round(tg, 2),
                round(tg_s, 2),
                mtype,
                ts,
                f"-dev none -ngl 0 -t {args.threads} -p 128 -n 128 -r {args.reps} -fa off",
            ]
            w.writerow(row)
            f.flush()
            rows_out.append(row)

    print(f"\nSaved {OUT_CSV} ({len(rows_out)} rows)")


if __name__ == "__main__":
    main()
