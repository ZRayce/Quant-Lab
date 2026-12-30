"""Run strict llama-perplexity KLD/PPL checks for QuantLab v1.2 ultra-low-bit models.

Uses verify_models.inspect_perplexity_output() so silent exit-code-0 failures are caught.
Writes results/data/kld_summary_v1_2.csv and raw logs under results/kld_v1_2_logs/.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import verify_models as vm

MODELS_DIR = ROOT / "models"
ARCHIVE_DIR = ROOT / "models_archive"
RESULTS_DIR = ROOT / "results"
LOG_DIR = RESULTS_DIR / "kld_v1_2_logs"
EVAL_CORPUS = ROOT / "data" / "eval_corpus.txt"
BASE_KLD = RESULTS_DIR / "f16_base.kld"
OUT_CSV = RESULTS_DIR / "data/kld_summary_v1_2.csv"

DEFAULT_MODELS = [
    ("IQ3_XXS-imatrix", "qwen-1.5b-IQ3_XXS-imatrix.gguf"),
    ("Q2_K-imatrix", "qwen-1.5b-Q2_K-imatrix.gguf"),
    ("IQ2_M-imatrix", "qwen-1.5b-IQ2_M-imatrix.gguf"),
    ("IQ2_XS-imatrix", "qwen-1.5b-IQ2_XS-imatrix.gguf"),
    ("IQ2_XS-embq4-imatrix", "qwen-1.5b-IQ2_XS-embq4-imatrix.gguf"),
    ("target500m-imatrix", "qwen-1.5b-target500m-imatrix.gguf"),
    ("IQ2_XXS-imatrix", "qwen-1.5b-IQ2_XXS-imatrix.gguf"),
    ("IQ1_M-imatrix", "qwen-1.5b-IQ1_M-imatrix.gguf"),
    ("IQ1_S-imatrix", "qwen-1.5b-IQ1_S-imatrix.gguf"),
    ("Q1_0-imatrix", "qwen-1.5b-Q1_0-imatrix.gguf"),
]


def find_perplexity() -> str:
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    winget_dir = Path(local_app_data) / "Microsoft" / "WinGet"
    if winget_dir.exists():
        matches = list(winget_dir.rglob("llama-perplexity.exe"))
        if matches:
            return str(matches[0])
    return "llama-perplexity"


def parse_metrics(text: str) -> dict[str, str]:
    # Normalize unicode +/- and delta p symbols from llama.cpp output
    norm = text.replace("\u00b1", "+/-").replace("\u0394", "delta_")
    def g1(pat: str) -> str:
        m = re.search(pat, norm)
        return m.group(1) if m else ""
    def g2(pat: str) -> tuple[str, str]:
        m = re.search(pat, norm)
        return (m.group(1), m.group(2)) if m else ("", "")

    ppl_q, ppl_q_std = g2(r"Mean PPL\(Q\)\s*:\s*([\d.]+|nan|inf)\s*\+/-\s*([\d.]+|nan|inf)")
    ppl_b, ppl_b_std = g2(r"Mean PPL\(base\)\s*:\s*([\d.]+)\s*\+/-\s*([\d.]+)")
    ppl_ratio = g1(r"Mean PPL\(Q\)/PPL\(base\)\s*:\s*([\d.]+|nan|inf)")
    kld_m, kld_s = g2(r"Mean\s+KLD:\s*([-\d.]+|nan|inf)\s*\+/-\s*([\d.]+|nan|inf)")
    kld_max = g1(r"Maximum KLD:\s*([-\d.]+|nan|inf)")
    dp_rms, dp_rms_s = g2(r"RMS\s+(?:delta_p|\S*p)\s*:\s*([\d.]+)\s*\+/-\s*([\d.]+)\s*%")
    dp_min = g1(r"Minimum\s+(?:delta_p|\S*p)\s*:\s*([-\d.]+)%")
    same_top, same_top_s = g2(r"Same top p:\s*([\d.]+)\s*\+/-\s*([\d.]+)\s*%")
    corr = g1(r"Cor\(ln\(PPL\(Q\)\), ln\(PPL\(base\)\)\):\s*([-\d.]+)%")
    return {
        "ppl_q": ppl_q, "ppl_q_std": ppl_q_std,
        "ppl_base": ppl_b, "ppl_base_std": ppl_b_std,
        "ppl_ratio": ppl_ratio,
        "mean_kld": kld_m, "kld_std": kld_s,
        "max_kld": kld_max,
        "rms_delta_p_pct": dp_rms, "rms_delta_p_std_pct": dp_rms_s,
        "worst_delta_p_pct": dp_min,
        "same_top_p_pct": same_top, "same_top_p_std_pct": same_top_s,
        "log_ppl_corr_pct": corr,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure KLD/PPL for QuantLab v1.2 ultra-low-bit builds.")
    parser.add_argument("--models", nargs="*", help="Variant=filename pairs or default variant names.")
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()

    if not EVAL_CORPUS.exists() or not BASE_KLD.exists():
        raise SystemExit(f"Missing {EVAL_CORPUS} or {BASE_KLD}")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    pbin = find_perplexity()
    default_map = dict(DEFAULT_MODELS)
    if args.models:
        targets = []
        for tok in args.models:
            if "=" in tok:
                v, fn = tok.split("=", 1)
                targets.append((v, fn))
            elif tok in default_map:
                targets.append((tok, default_map[tok]))
            else:
                targets.append((Path(tok).stem, tok))
    else:
        targets = [(v, fn) for v, fn in DEFAULT_MODELS if (MODELS_DIR / fn).exists() or (ARCHIVE_DIR / fn).exists()]

    print(f"Binary: {pbin}")
    print(f"Targets ({len(targets)}): {', '.join(v for v, _ in targets)}\n", flush=True)

    rows: list[dict] = []
    fieldnames = [
        "variant", "filename", "size_bytes", "size_mib", "status", "check_findings",
        "ppl_q", "ppl_q_std", "ppl_base", "ppl_base_std", "ppl_ratio",
        "mean_kld", "kld_std", "max_kld",
        "rms_delta_p_pct", "rms_delta_p_std_pct", "worst_delta_p_pct",
        "same_top_p_pct", "same_top_p_std_pct", "log_ppl_corr_pct", "elapsed_s",
    ]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for variant, filename in targets:
            mp = MODELS_DIR / filename if (MODELS_DIR / filename).exists() else ARCHIVE_DIR / filename
            if not mp.exists():
                print(f"[SKIP] Missing {filename}")
                continue
            sz = mp.stat().st_size
            mib = round(sz / 1048576, 2)
            cmd = [
                pbin, "-m", str(mp), "-f", str(EVAL_CORPUS),
                "-dev", "none", "-ngl", "0", "-t", str(args.threads),
                "-c", "512", "--chunks", "2",
                "--kl-divergence", "--kl-divergence-base", str(BASE_KLD),
            ]
            print(f"[KLD] {variant} ({mib:.2f} MiB) ...", flush=True)
            t0 = time.time()
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            dt = round(time.time() - t0, 1)
            combined = (res.stdout or "") + "\n" + (res.stderr or "")
            (LOG_DIR / f"{variant}.log").write_text(combined, encoding="utf-8")

            ok, findings = vm.inspect_perplexity_output(combined, res.returncode)
            metrics = parse_metrics(combined)
            status = "ok" if ok else "check_failed"
            row = {
                "variant": variant, "filename": filename, "size_bytes": sz, "size_mib": mib,
                "status": status, "check_findings": "; ".join(findings),
                "elapsed_s": dt, **metrics,
            }
            w.writerow(row)
            f.flush()
            rows.append(row)
            print(
                f"  [{status.upper()}] PPL={metrics['ppl_q']} | KLD={metrics['mean_kld']} +/- {metrics['kld_std']} "
                f"| top={metrics['same_top_p_pct']}% | worst_dp={metrics['worst_delta_p_pct']}% ({dt}s)",
                flush=True,
            )
            if findings:
                print(f"    findings: {findings}", flush=True)

    print(f"\nSaved {OUT_CSV} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
