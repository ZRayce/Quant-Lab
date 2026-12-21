import csv
import json
import os
import subprocess
import sys
from pathlib import Path

MODELS_DIR = Path("models")
THREADS = "4"  # Physical cores on i5-1135G7

VARIANTS = [
    ("F16", MODELS_DIR / "Qwen2.5-1.5B-Instruct-f16.gguf"),
    ("Q8_0", MODELS_DIR / "qwen-1.5b-Q8_0.gguf"),
    ("Q5_K_M", MODELS_DIR / "qwen-1.5b-Q5_K_M.gguf"),
    ("Q4_K_M", MODELS_DIR / "qwen-1.5b-Q4_K_M.gguf"),
    ("Q3_K_M", MODELS_DIR / "qwen-1.5b-Q3_K_M.gguf"),
]


def find_llama_bench() -> str:
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    winget_dir = Path(local_app_data) / "Microsoft" / "WinGet"
    if winget_dir.exists():
        matches = list(winget_dir.rglob("llama-bench.exe"))
        if matches:
            return str(matches[0])
    return "llama-bench"


def run_bench(
    bench_bin: str, model_path: Path, mode: str
) -> tuple[float, float, float, float]:
    cmd = [
        bench_bin,
        "-m", str(model_path),
        "-t", THREADS,
        "-p", "128",
        "-n", "128",
        "-r", "3",
        "-fa", "off",
        "-o", "json",
    ]
    if mode == "cpu":
        cmd.extend(["-dev", "none", "-ngl", "0"])
    else:
        cmd.extend(["-ngl", "99"])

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
    for row in rows:
        if row.get("n_prompt", 0) > 0:
            pp_tps = float(row.get("avg_ts") or 0.0)
            pp_std = float(row.get("stddev_ts") or 0.0)
        elif row.get("n_gen", 0) > 0:
            tg_tps = float(row.get("avg_ts") or 0.0)
            tg_std = float(row.get("stddev_ts") or 0.0)
    return pp_tps, pp_std, tg_tps, tg_std


def main() -> None:
    mode = sys.argv[1].lower() if len(sys.argv) > 1 else "cpu"
    if mode not in ("cpu", "vulkan"):
        raise SystemExit("Usage: python scripts/benchmark.py [cpu|vulkan]")

    bench_bin = find_llama_bench()
    out_csv = Path(f"results/benchmarks_{mode}.csv")
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    print(f"Mode: {mode.upper()} | Binary: {bench_bin}\n")
    summary: list[tuple[str, float, str, str]] = []

    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "model",
            "backend",
            "quant_format",
            "file_size_mb",
            "prompt_tok_s",
            "prompt_std",
            "gen_tok_s",
            "gen_std",
            "notes",
        ])

        for fmt, path in VARIANTS:
            if not path.exists():
                print(f"[SKIP] {fmt} not found at {path}")
                continue

            size_mb = round(path.stat().st_size / (1024 * 1024), 1)
            print(f"Benchmarking {fmt} ({size_mb} MB)...", flush=True)
            try:
                pp_tps, pp_std, tg_tps, tg_std = run_bench(bench_bin, path, mode)
                print(
                    f"  -> Prompt: {pp_tps:.2f} +/- {pp_std:.2f} tok/s | "
                    f"Gen: {tg_tps:.2f} +/- {tg_std:.2f} tok/s"
                )
                writer.writerow([
                    "Qwen2.5-1.5B-Instruct",
                    mode,
                    fmt,
                    size_mb,
                    round(pp_tps, 2),
                    round(pp_std, 2),
                    round(tg_tps, 2),
                    round(tg_std, 2),
                    f"-t {THREADS} -fa off -r 3",
                ])
                summary.append((
                    fmt,
                    size_mb,
                    f"{pp_tps:.2f} +/- {pp_std:.2f}",
                    f"{tg_tps:.2f} +/- {tg_std:.2f}",
                ))
            except subprocess.CalledProcessError as e:
                tail = (e.stderr or "").strip()[-600:]
                print(f"  [ERROR] {fmt} failed (exit {e.returncode}):\n{tail}\n")
                summary.append((fmt, size_mb, "ERR", "ERR"))
            except json.JSONDecodeError as e:
                print(f"  [ERROR] {fmt} returned invalid JSON: {e}\n")
                summary.append((fmt, size_mb, "ERR", "ERR"))

    print(f"\nSaved to {out_csv}\n")
    print("| Format | Size (MB) | Prompt (tok/s) | Gen (tok/s) |")
    print("| --- | ---: | ---: | ---: |")
    for fmt, size_mb, pp, tg in summary:
        print(f"| {fmt} | {size_mb} | {pp} | {tg} |")


if __name__ == "__main__":
    main()