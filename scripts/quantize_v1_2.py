"""QuantLab v1.2 ultra-low-bit imatrix quantization ladder (stdlib only).

Builds distinct new .gguf files inside models/ without overwriting any existing file.
Logs exact byte sizes, bpw, and build times to results/quantize_v1_2_log.csv.
"""

from __future__ import annotations

import csv
import os
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
RESULTS_DIR = ROOT / "results"
BASE = MODELS_DIR / "Qwen2.5-1.5B-Instruct-f16.gguf"
IMATRIX = MODELS_DIR / "qwen-1.5b-imatrix.gguf"
OUT_CSV = RESULTS_DIR / "data/quantize_v1_2_log.csv"


def find_quantize() -> str:
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    winget_dir = Path(local_app_data) / "Microsoft" / "WinGet"
    if winget_dir.exists():
        matches = list(winget_dir.rglob("llama-quantize.exe"))
        if matches:
            return str(matches[0])
    return "llama-quantize"


JOBS: list[tuple[str, str, list[str]]] = [
    ("IQ3_XXS-imatrix", "qwen-1.5b-IQ3_XXS-imatrix.gguf", ["--imatrix", str(IMATRIX), str(BASE), "{OUT}", "IQ3_XXS", "4"]),
    ("Q2_K-imatrix", "qwen-1.5b-Q2_K-imatrix.gguf", ["--imatrix", str(IMATRIX), str(BASE), "{OUT}", "Q2_K", "4"]),
    ("IQ2_M-imatrix", "qwen-1.5b-IQ2_M-imatrix.gguf", ["--imatrix", str(IMATRIX), str(BASE), "{OUT}", "IQ2_M", "4"]),
    ("IQ2_XS-imatrix", "qwen-1.5b-IQ2_XS-imatrix.gguf", ["--imatrix", str(IMATRIX), str(BASE), "{OUT}", "IQ2_XS", "4"]),
    ("IQ2_XS-embq4-imatrix", "qwen-1.5b-IQ2_XS-embq4-imatrix.gguf", ["--imatrix", str(IMATRIX), "--token-embedding-type", "q4_K", str(BASE), "{OUT}", "IQ2_XS", "4"]),
    ("IQ2_XXS-imatrix", "qwen-1.5b-IQ2_XXS-imatrix.gguf", ["--imatrix", str(IMATRIX), str(BASE), "{OUT}", "IQ2_XXS", "4"]),
    ("IQ1_M-imatrix", "qwen-1.5b-IQ1_M-imatrix.gguf", ["--imatrix", str(IMATRIX), str(BASE), "{OUT}", "IQ1_M", "4"]),
    ("IQ1_S-imatrix", "qwen-1.5b-IQ1_S-imatrix.gguf", ["--imatrix", str(IMATRIX), str(BASE), "{OUT}", "IQ1_S", "4"]),
    ("Q1_0-imatrix", "qwen-1.5b-Q1_0-imatrix.gguf", ["--imatrix", str(IMATRIX), str(BASE), "{OUT}", "Q1_0", "4"]),
    ("target500m-imatrix", "qwen-1.5b-target500m-imatrix.gguf", ["--imatrix", str(IMATRIX), "--target-size", "500m", str(BASE), "{OUT}", "IQ2_XS", "4"]),
]


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    qbin = find_quantize()
    print(f"Binary: {qbin}\n", flush=True)

    rows: list[list] = []
    for variant, filename, args_tpl in JOBS:
        out_path = MODELS_DIR / filename
        if out_path.exists() and out_path.stat().st_size > 100_000_000:
            sz = out_path.stat().st_size
            print(f"[SKIP] {variant} already exists ({sz / 1048576:.2f} MiB)", flush=True)
            rows.append([variant, filename, sz, round(sz / 1048576, 2), "", 0.0, "exists"])
            continue

        cmd = [qbin] + [a.replace("{OUT}", str(out_path)) for a in args_tpl]
        print(f"[BUILD] {variant} -> {filename} ...", flush=True)
        t0 = time.time()
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        dt = round(time.time() - t0, 1)
        combined = (res.stdout or "") + "\n" + (res.stderr or "")

        if res.returncode != 0 or not out_path.exists():
            tail = "\n".join(combined.strip().splitlines()[-8:])
            print(f"  [FAIL] rc={res.returncode} ({dt}s)\n{tail}\n", flush=True)
            rows.append([variant, filename, 0, 0.0, "", dt, f"fail_rc_{res.returncode}"])
            continue

        sz = out_path.stat().st_size
        mib = round(sz / 1048576, 2)
        m_bpw = re.search(r"quant size\s*=\s*[\d.]+\s*MiB\s*\(\s*([\d.]+)\s*BPW\)", combined)
        bpw = m_bpw.group(1) if m_bpw else ""
        print(f"  [OK] {mib:.2f} MiB ({sz:,} B) | {bpw} BPW | {dt}s", flush=True)
        rows.append([variant, filename, sz, mib, bpw, dt, "ok"])

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["variant", "filename", "size_bytes", "size_mib", "reported_bpw", "build_s", "status"])
        w.writerows(rows)
    print(f"\nSaved {OUT_CSV}")


if __name__ == "__main__":
    main()
