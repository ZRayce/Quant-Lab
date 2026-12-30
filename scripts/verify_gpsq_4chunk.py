"""Independent 4-chunk (1,020-token) WikiText-2 verification of GPSQ (ffn_gate > ffn_up).

Saves results/data/v1_7_gpsq_4chunk_verify.csv (uses a temporary F16 4-chunk logit cache
data/f16_base_c4.kld which is gitignored and deleted only if requested; wait: keep clean
and gitignored in data/).
"""

from __future__ import annotations

import csv
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eval_kld_v1_2 as ek
import verify_models as vm

MODELS = ROOT / "models"
ARCHIVE = ROOT / "models_archive"
DATA = ROOT / "data"
RESULTS = ROOT / "results"
BASE = MODELS / "Qwen2.5-1.5B-Instruct-f16.gguf"
EVAL_CORPUS = DATA / "eval_corpus.txt"
BASE_C4 = DATA / "f16_base_c4.kld"
OUT_CSV = RESULTS / "data/v1_7_gpsq_4chunk_verify.csv"

PAIRS = [
    ("v1.7-switch-g1s-up2s-d2s", "qwen-1.5b-v1.7-switch-g1s-up2s-d2s.gguf"),
    ("v1.7-ctrl-u1s-g2s-d2s", "qwen-1.5b-v1.7-ctrl-u1s-g2s-d2s.gguf"),
    ("v1.7-ctrl-d1s-g2s-u2s", "qwen-1.5b-v1.7-ctrl-d1s-g2s-u2s.gguf"),
    ("v1.5-auto-485m", "qwen-1.5b-v1.5-auto-485m.gguf"),
    ("v1.7-inv-auto-485m", "qwen-1.5b-v1.7-inv-auto-485m.gguf"),
    ("v1.6-asym-495m", "qwen-1.5b-v1.6-asym-495m.gguf"),
    ("v1.7-inv-asym-495m", "qwen-1.5b-v1.7-inv-asym-495m.gguf"),
    ("v1.5-auto-525m", "qwen-1.5b-v1.5-auto-525m.gguf"),
    ("v1.7-inv-auto-525m", "qwen-1.5b-v1.7-inv-auto-525m.gguf"),
    ("v1.5-auto-435m", "qwen-1.5b-v1.5-auto-435m.gguf"),
    ("v1.7-inv-auto-435m", "qwen-1.5b-v1.7-inv-auto-435m.gguf"),
]


def resolve(fn: str) -> Path:
    for d in (MODELS, ARCHIVE, ARCHIVE / "deprecated"):
        p = d / fn
        if p.exists():
            return p
    raise FileNotFoundError(fn)


def main() -> None:
    winget = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet"
    pbin = str(next(winget.rglob("llama-perplexity.exe")))

    if not BASE_C4.exists():
        print("[BASE] Computing F16 4-chunk logits (1,020 scored tokens) ...", flush=True)
        t0 = time.time()
        r = subprocess.run(
            [pbin, "-m", str(BASE), "-f", str(EVAL_CORPUS), "-dev", "none", "-ngl", "0", "-t", "4", "-c", "512", "--chunks", "4", "--save-all-logits", str(BASE_C4)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        comb = (r.stdout or "") + "\n" + (r.stderr or "")
        ok, findings = vm.inspect_perplexity_output(comb, r.returncode)
        if not ok or not BASE_C4.exists():
            raise RuntimeError(f"base c4 failed: {findings} / {comb[-300:]}")
        print(f"  [OK] {BASE_C4.stat().st_size / 1048576:.1f} MiB ({time.time() - t0:.1f}s)", flush=True)

    fields = ["variant", "size_bytes", "size_mib", "ppl_q", "ppl_base", "mean_kld", "kld_std", "max_kld", "same_top_p_pct", "worst_delta_p_pct", "kld_s"]
    rows = []
    for var, fn in PAIRS:
        mp = resolve(fn)
        t0 = time.time()
        r = subprocess.run(
            [pbin, "-m", str(mp), "-f", str(EVAL_CORPUS), "-dev", "none", "-ngl", "0", "-t", "4", "-c", "512", "--chunks", "4", "--kl-divergence", "--kl-divergence-base", str(BASE_C4)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        dt = round(time.time() - t0, 1)
        comb = (r.stdout or "") + "\n" + (r.stderr or "")
        ok, _ = vm.inspect_perplexity_output(comb, r.returncode)
        m = ek.parse_metrics(comb)
        print(f"  [{ok}] {var:<26} | PPL={m['ppl_q']} | KLD={m['mean_kld']} +/- {m['kld_std']} | top={m['same_top_p_pct']}% ({dt}s)", flush=True)
        rows.append({
            "variant": var, "size_bytes": mp.stat().st_size, "size_mib": round(mp.stat().st_size / 1048576, 2),
            "ppl_q": m["ppl_q"], "ppl_base": m["ppl_base"], "mean_kld": m["mean_kld"], "kld_std": m["kld_std"],
            "max_kld": m["max_kld"], "same_top_p_pct": m["same_top_p_pct"], "worst_delta_p_pct": m["worst_delta_p_pct"], "kld_s": dt,
        })
        with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    print(f"\nSaved {OUT_CSV}")


if __name__ == "__main__":
    main()
