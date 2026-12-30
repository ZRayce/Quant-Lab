"""QuantLab v1.9: Held-Out Out-of-Sample Proof + Surgical 435/400m + Global no-1-bit 485m Ablation.

1) Builds 3 new models:
   - v1.9-no1b-485m : llama-quantize --target-size 485m --target-exclude iq1_s,iq1_m,q1_0
                      (tests whether moving iq1_s onto ffn_up beats banning iq1_s entirely!)
   - v1.9-sel-435m  : surgical --gate-types iq1_s (10 pairs) on v1.5-auto-435m (+0 B)
   - v1.9-sel-400m  : surgical --gate-types iq1_s (13 pairs) on v1.6-auto-400m (+0 B)
2) Computes paired F16 6-chunk (1,530 scored tokens) logits on a STRICTLY DISJOINT held-out
   WikiText-2 slice (data/eval_holdout_wikitext_v1_9.txt, starting at byte >250,000, zero
   overlap with chunks 0..3 used in v1.0-v1.8).
3) Evaluates 15 models across 559.99, 524.99, 484.99, 435.00, and 400.00 MiB on the held-out
   6-chunk benchmark, writing results/data/v1_9_holdout_6chunk.csv incrementally.
4) Runs 20-prompt deep eval + 8-check usability battery (-c 4096 q8_0 KV) on the 3 new models.
"""

from __future__ import annotations

import csv
import math
import os
import re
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
CFG = ROOT / "configs"
DATA = ROOT / "data"
RESULTS = ROOT / "results"
BUILD_LOGS = RESULTS / "v1_9_build_logs"
KLD_LOGS = RESULTS / "v1_9_kld_logs"

BASE = MODELS / "Qwen2.5-1.5B-Instruct-f16.gguf"
IM_V13 = MODELS / "qwen-1.5b-imatrix-v1.3.gguf"
STATE_FILE = DATA / "v1_5_target_state.bin"
HOLDOUT_TXT = DATA / "eval_holdout_wikitext_v1_9.txt"
HOLDOUT_KLD = DATA / "f16_holdout_c6.kld"
OUT_CSV = RESULTS / "data/v1_9_holdout_6chunk.csv"

BUILD_JOBS = [
    (
        "v1.9-no1b-485m",
        "qwen-1.5b-v1.9-no1b-485m.gguf",
        [
            "--imatrix", str(IM_V13), "--target-size", "485m",
            "--target-scoring", "estimated", "--target-exclude", "iq1_s,iq1_m,q1_0",
            "--state-file", str(STATE_FILE), str(BASE), "{OUT}", "Q4_K", "4",
        ],
    ),
    (
        "v1.9-sel-435m",
        "qwen-1.5b-v1.9-sel-435m.gguf",
        [
            "--imatrix", str(IM_V13), "--tensor-type-file", str(CFG / "v1_9_sel_435m.txt"),
            str(BASE), "{OUT}", "IQ2_S", "4",
        ],
    ),
    (
        "v1.9-sel-400m",
        "qwen-1.5b-v1.9-sel-400m.gguf",
        [
            "--imatrix", str(IM_V13), "--tensor-type-file", str(CFG / "v1_9_sel_400m.txt"),
            str(BASE), "{OUT}", "IQ2_S", "4",
        ],
    ),
]

# (variant, filename, group, twin_variant)
EVAL_MODELS = [
    # 560 MiB reversal check (0 iq1_s gates -> does +11.71% replicate?)
    ("v1.6-auto-560m", "qwen-1.5b-v1.6-auto-560m.gguf", "rev_560m", None),
    ("v1.8-inv-auto-560m", "qwen-1.5b-v1.8-inv-auto-560m.gguf", "rev_560m", "v1.6-auto-560m"),

    # 525 MiB 4-way showdown
    ("v1.5-auto-525m", "qwen-1.5b-v1.5-auto-525m.gguf", "cmp_525m", None),
    ("v1.7-inv-auto-525m", "qwen-1.5b-v1.7-inv-auto-525m.gguf", "cmp_525m", "v1.5-auto-525m"),
    ("v1.8-sel-525m", "qwen-1.5b-v1.8-sel-525m.gguf", "cmp_525m", "v1.5-auto-525m"),
    ("v1.6-auto-525m-no1b", "qwen-1.5b-v1.6-auto-525m-no1b.gguf", "cmp_525m", "v1.5-auto-525m"),

    # 485 MiB 4-way showdown (THE flagship test!)
    ("v1.5-auto-485m", "qwen-1.5b-v1.5-auto-485m.gguf", "cmp_485m", None),
    ("v1.7-inv-auto-485m", "qwen-1.5b-v1.7-inv-auto-485m.gguf", "cmp_485m", "v1.5-auto-485m"),
    ("v1.8-sel-485m", "qwen-1.5b-v1.8-sel-485m.gguf", "cmp_485m", "v1.5-auto-485m"),
    ("v1.9-no1b-485m", "qwen-1.5b-v1.9-no1b-485m.gguf", "cmp_485m", "v1.5-auto-485m"),

    # 435 MiB 3-way showdown
    ("v1.5-auto-435m", "qwen-1.5b-v1.5-auto-435m.gguf", "cmp_435m", None),
    ("v1.7-inv-auto-435m", "qwen-1.5b-v1.7-inv-auto-435m.gguf", "cmp_435m", "v1.5-auto-435m"),
    ("v1.9-sel-435m", "qwen-1.5b-v1.9-sel-435m.gguf", "cmp_435m", "v1.5-auto-435m"),

    # 400 MiB 3-way showdown
    ("v1.6-auto-400m", "qwen-1.5b-v1.6-auto-400m.gguf", "cmp_400m", None),
    ("v1.8-inv-auto-400m", "qwen-1.5b-v1.8-inv-auto-400m.gguf", "cmp_400m", "v1.6-auto-400m"),
    ("v1.9-sel-400m", "qwen-1.5b-v1.9-sel-400m.gguf", "cmp_400m", "v1.6-auto-400m"),
]


def find_bin(name: str) -> str:
    winget = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet"
    return str(next(winget.rglob(name)))


def resolve_model(fn: str) -> Path:
    for d in (MODELS, ARCHIVE, ARCHIVE / "deprecated"):
        p = d / fn
        if p.exists():
            return p
    raise FileNotFoundError(fn)


def main() -> None:
    qbin = find_bin("llama-quantize.exe")
    pbin = find_bin("llama-perplexity.exe")
    BUILD_LOGS.mkdir(parents=True, exist_ok=True)
    KLD_LOGS.mkdir(parents=True, exist_ok=True)

    # 1) Build 3 new v1.9 models
    for var, fn, arg_tmpl in BUILD_JOBS:
        out_p = MODELS / fn
        if out_p.exists():
            print(f"[SKIP BUILD] {var} already exists ({out_p.stat().st_size / 1048576:.2f} MiB)", flush=True)
            continue
        print(f"\n[BUILD] {var} -> {fn} ...", flush=True)
        t0 = time.time()
        cmd = [qbin] + [a.replace("{OUT}", str(out_p)) for a in arg_tmpl]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        dt = round(time.time() - t0, 1)
        comb = (r.stdout or "") + "\n" + (r.stderr or "")
        (BUILD_LOGS / f"{var}.log").write_text(comb, encoding="utf-8")
        if r.returncode != 0 or not out_p.exists():
            print(f"  [FAIL BUILD] {var} rc={r.returncode}: {comb.strip()[-500:]}", flush=True)
            raise RuntimeError(f"Build failed for {var}")
        mbpw = re.search(r"quant size\s*=\s*[\d.]+\s*MiB\s*\(\s*([\d.]+)\s*BPW\)", comb)
        print(f"  [OK BUILD] {out_p.stat().st_size / 1048576:.2f} MiB ({out_p.stat().st_size:,} B) | {mbpw.group(1) if mbpw else '?'} BPW | {dt}s", flush=True)

    # 2) Compute held-out F16 6-chunk (1,530 scored tokens) logits
    if not HOLDOUT_KLD.exists():
        print(f"\n[BASE HOLDOUT] Computing F16 6-chunk logits (1,530 scored tokens) -> {HOLDOUT_KLD.name} ...", flush=True)
        t0 = time.time()
        r = subprocess.run(
            [
                pbin, "-m", str(BASE), "-f", str(HOLDOUT_TXT),
                "-dev", "none", "-ngl", "0", "-t", "4", "-c", "512", "--chunks", "6",
                "--save-all-logits", str(HOLDOUT_KLD),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        comb = (r.stdout or "") + "\n" + (r.stderr or "")
        (KLD_LOGS / "f16_holdout_c6.log").write_text(comb, encoding="utf-8")
        ok, findings = vm.inspect_perplexity_output(comb, r.returncode)
        if not ok or not HOLDOUT_KLD.exists():
            raise RuntimeError(f"Holdout base failed: {findings} | {comb[-400:]}")
        print(f"  [OK BASE] {HOLDOUT_KLD.stat().st_size / 1048576:.1f} MiB ({time.time() - t0:.1f}s)", flush=True)

    # 3) Run held-out 6-chunk KLD on all 16 models
    fields = [
        "variant", "filename", "group", "twin_variant", "size_bytes", "size_mib",
        "status", "check_findings", "ppl_q", "ppl_q_std", "ppl_base", "ppl_ratio",
        "mean_kld", "kld_std", "max_kld", "same_top_p_pct", "worst_delta_p_pct", "kld_s",
    ]
    rows = list(csv.DictReader(OUT_CSV.open("r", encoding="utf-8"))) if OUT_CSV.exists() else []
    done = {r["variant"]: r for r in rows}

    for var, fn, grp, twin in EVAL_MODELS:
        if var in done and done[var].get("status") == "ok":
            print(f"[SKIP KLD] {var} already ok", flush=True)
            continue
        mp = resolve_model(fn)
        print(f"[HOLDOUT 6c] {var} ({mp.stat().st_size / 1048576:.2f} MiB) ...", flush=True)
        t0 = time.time()
        rk = subprocess.run(
            [
                pbin, "-m", str(mp), "-f", str(HOLDOUT_TXT),
                "-dev", "none", "-ngl", "0", "-t", "4", "-c", "512", "--chunks", "6",
                "--kl-divergence", "--kl-divergence-base", str(HOLDOUT_KLD),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        dt = round(time.time() - t0, 1)
        kcomb = (rk.stdout or "") + "\n" + (rk.stderr or "")
        (KLD_LOGS / f"{var}.log").write_text(kcomb, encoding="utf-8")
        ok, findings = vm.inspect_perplexity_output(kcomb, rk.returncode)
        m = ek.parse_metrics(kcomb)

        extra = ""
        if twin and twin in done:
            tw = done[twin]
            bdiff = mp.stat().st_size - int(tw["size_bytes"])
            tk, ts = float(tw["mean_kld"]), float(tw["kld_std"])
            nk, ns = float(m["mean_kld"]), float(m["kld_std"])
            tp, np_ = float(tw["ppl_q"]), float(m["ppl_q"])
            tt, nt = float(tw["same_top_p_pct"]), float(m["same_top_p_pct"])
            z = (nk - tk) / math.sqrt(ts * ts + ns * ns) if (ts > 0 or ns > 0) else 0.0
            extra = f" | vs {twin}: bdiff={bdiff:+d} KLD {(nk/tk-1)*100:+.2f}% (z={z:+.2f}) PPL {(np_/tp-1)*100:+.2f}% Top1 {nt-tt:+.2f}pp"

        print(f"  [{ok}] PPL={m['ppl_q']} | KLD={m['mean_kld']} +/- {m['kld_std']} | Top1={m['same_top_p_pct']}% ({dt}s){extra}", flush=True)
        row = {
            "variant": var, "filename": fn, "group": grp, "twin_variant": twin or "",
            "size_bytes": mp.stat().st_size, "size_mib": round(mp.stat().st_size / 1048576, 2),
            "status": "ok" if ok else "check_failed", "check_findings": "; ".join(findings),
            "ppl_q": m["ppl_q"], "ppl_q_std": m["ppl_q_std"], "ppl_base": m["ppl_base"],
            "ppl_ratio": m["ppl_ratio"], "mean_kld": m["mean_kld"], "kld_std": m["kld_std"],
            "max_kld": m["max_kld"], "same_top_p_pct": m["same_top_p_pct"],
            "worst_delta_p_pct": m["worst_delta_p_pct"], "kld_s": dt,
        }
        rows = [x for x in rows if x["variant"] != var]
        rows.append(row)
        done[var] = row
        with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

    # 4) Deep 20-prompt eval + 8-check usability battery on the 3 new v1.9 models
    new3 = [
        "v1.9-no1b-485m=qwen-1.5b-v1.9-no1b-485m.gguf",
        "v1.9-sel-435m=qwen-1.5b-v1.9-sel-435m.gguf",
        "v1.9-sel-400m=qwen-1.5b-v1.9-sel-400m.gguf",
    ]
    print("\n=== Running 20-prompt Deep Eval on 3 new v1.9 models ===", flush=True)
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "eval_v1_5_deep.py"), "--models", *new3, "--out-prefix", "v1_9_deep"],
        check=True,
    )
    print("\n=== Running 8-check Usability Battery on 3 new v1.9 models ===", flush=True)
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "eval_v1_6_usability_battery.py"), "--models", *new3, "--out-prefix", "v1_9_battery"],
        check=True,
    )
    print("\nALL DONE! QuantLab v1.9 complete.", flush=True)


if __name__ == "__main__":
    main()
