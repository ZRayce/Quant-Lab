"""QuantLab v2.0 Suite: Controlled On-Policy Self-Calibration + Surgical sGPSQ A/B Test.

1) Builds leak-free on-policy corpus via scripts/build_onpolicy_calib_v1_7.py (F16 greedy
   responses on 24 disjoint prompts interleaved with WikiText-2 train paragraphs).
2) Builds models/qwen-1.5b-imatrix-onpolicy-v2.0.gguf (20 chunks, --parse-special
   --process-output, matching v1.3 imatrix flags for apples-to-apples comparison).
3) Re-quantizes 3 surgical sGPSQ models with EXACT same configs & byte counts as their
   v1.3-imatrix twins (bytes_diff = +0):
   - v2.0-onpolicy-sel-485m (configs/v1_8_sel_485m.txt vs v1.8-sel-485m)
   - v2.0-onpolicy-sel-435m (configs/v1_9_sel_435m.txt vs v1.9-sel-435m)
   - v2.0-onpolicy-sel-400m (configs/v1_9_sel_400m.txt vs v1.8-inv-auto-400m)
4) Scores all 3 on the strictly held-out 6-chunk (1,530 unseen tokens) benchmark
   (data/f16_holdout_c6.kld), comparing directly against v1.3-imatrix twins.
5) Runs 20-prompt deep eval + 8-check usability battery (-c 4096 q8_0 KV) on all 3.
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
CFG = ROOT / "configs"
DATA = ROOT / "data"
RESULTS = ROOT / "results"
BUILD_LOGS = RESULTS / "v2_0_build_logs"
KLD_LOGS = RESULTS / "v2_0_kld_logs"

BASE = MODELS / "Qwen2.5-1.5B-Instruct-f16.gguf"
ONPOLICY_TXT = DATA / "calib_onpolicy_v1_7.txt"
ONPOLICY_IM = MODELS / "qwen-1.5b-imatrix-onpolicy-v2.0.gguf"
HOLDOUT_TXT = DATA / "eval_holdout_wikitext_v1_9.txt"
HOLDOUT_KLD = DATA / "f16_holdout_c6.kld"
V19_CSV = RESULTS / "data/v1_9_holdout_6chunk.csv"
OUT_CSV = RESULTS / "data/v2_0_onpolicy_holdout_6chunk.csv"

JOBS = [
    ("v2.0-onpolicy-sel-485m", "qwen-1.5b-v2.0-onpolicy-sel-485m.gguf", "v1_8_sel_485m.txt", "v1.8-sel-485m"),
    ("v2.0-onpolicy-sel-435m", "qwen-1.5b-v2.0-onpolicy-sel-435m.gguf", "v1_9_sel_435m.txt", "v1.9-sel-435m"),
    ("v2.0-onpolicy-sel-400m", "qwen-1.5b-v2.0-onpolicy-sel-400m.gguf", "v1_9_sel_400m.txt", "v1.8-inv-auto-400m"),
]


def find_bin(name: str) -> str:
    winget = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet"
    return str(next(winget.rglob(name)))


def main() -> None:
    if not HOLDOUT_KLD.exists() or not HOLDOUT_TXT.exists():
        raise SystemExit("Missing held-out 6-chunk files from v1.9.")
    imbin = find_bin("llama-imatrix.exe")
    qbin = find_bin("llama-quantize.exe")
    pbin = find_bin("llama-perplexity.exe")
    BUILD_LOGS.mkdir(parents=True, exist_ok=True)
    KLD_LOGS.mkdir(parents=True, exist_ok=True)

    # 1) Generate leak-free on-policy F16 calibration corpus
    if not ONPOLICY_TXT.exists():
        print("[STEP 1] Generating leak-free F16 on-policy corpus ...", flush=True)
        t0 = time.time()
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_onpolicy_calib_v1_7.py")], check=True)
        print(f"  [OK CORPUS] {ONPOLICY_TXT.stat().st_size:,} bytes ({time.time() - t0:.1f}s)", flush=True)
    else:
        print(f"[SKIP STEP 1] {ONPOLICY_TXT.name} already exists ({ONPOLICY_TXT.stat().st_size:,} bytes)", flush=True)

    # 2) Compute on-policy importance matrix (20 chunks, exact v1.3 flags)
    if not ONPOLICY_IM.exists():
        print(f"\n[STEP 2] Computing {ONPOLICY_IM.name} (20 chunks, --parse-special --process-output) ...", flush=True)
        t0 = time.time()
        r = subprocess.run(
            [
                imbin, "-m", str(BASE), "-f", str(ONPOLICY_TXT),
                "-o", str(ONPOLICY_IM), "-dev", "none", "-ngl", "0", "-t", "4",
                "-c", "512", "--chunks", "20", "--parse-special", "--process-output",
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        comb = (r.stdout or "") + "\n" + (r.stderr or "")
        (BUILD_LOGS / "imatrix_onpolicy_v2_0.log").write_text(comb, encoding="utf-8")
        if r.returncode != 0 or not ONPOLICY_IM.exists():
            raise RuntimeError(f"imatrix failed rc={r.returncode}: {comb[-500:]}")
        print(f"  [OK IMATRIX] {ONPOLICY_IM.stat().st_size:,} bytes ({time.time() - t0:.1f}s)", flush=True)
    else:
        print(f"[SKIP STEP 2] {ONPOLICY_IM.name} already exists ({ONPOLICY_IM.stat().st_size:,} bytes)", flush=True)

    # 3) Build & held-out 6-chunk KLD evaluate the 3 exact-byte A/B twins
    v19 = {r["variant"]: r for r in csv.DictReader(V19_CSV.open("r", encoding="utf-8"))}
    fields = [
        "variant", "filename", "twin_variant", "size_bytes", "size_mib",
        "reported_bpw", "build_s", "status", "check_findings",
        "ppl_q", "ppl_q_std", "ppl_base", "ppl_ratio",
        "mean_kld", "kld_std", "max_kld", "same_top_p_pct", "worst_delta_p_pct", "kld_s",
    ]
    rows = list(csv.DictReader(OUT_CSV.open("r", encoding="utf-8"))) if OUT_CSV.exists() else []
    done = {r["variant"]: r for r in rows}

    for var, fn, cfg_name, twin in JOBS:
        out_p = MODELS / fn
        bpw, build_s = "", 0.0
        if not out_p.exists():
            print(f"\n[BUILD] {var} -> {fn} (using {ONPOLICY_IM.name}) ...", flush=True)
            t0 = time.time()
            r = subprocess.run(
                [qbin, "--imatrix", str(ONPOLICY_IM), "--tensor-type-file", str(CFG / cfg_name), str(BASE), str(out_p), "IQ2_S", "4"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            build_s = round(time.time() - t0, 1)
            comb = (r.stdout or "") + "\n" + (r.stderr or "")
            (BUILD_LOGS / f"{var}.log").write_text(comb, encoding="utf-8")
            if r.returncode != 0 or not out_p.exists():
                raise RuntimeError(f"build failed {var}: {comb[-500:]}")
            mbpw = re.search(r"quant size\s*=\s*[\d.]+\s*MiB\s*\(\s*([\d.]+)\s*BPW\)", comb)
            bpw = mbpw.group(1) if mbpw else ""
            print(f"  [OK BUILD] {out_p.stat().st_size / 1048576:.2f} MiB ({out_p.stat().st_size:,} B) | {bpw} BPW | {build_s}s", flush=True)

        if var in done and done[var].get("status") == "ok":
            print(f"[SKIP KLD] {var} already ok", flush=True)
            continue

        print(f"[HOLDOUT 6c] {var} (twin {twin}) ...", flush=True)
        t0 = time.time()
        rk = subprocess.run(
            [
                pbin, "-m", str(out_p), "-f", str(HOLDOUT_TXT),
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

        tw = v19[twin]
        bdiff = out_p.stat().st_size - int(tw["size_bytes"])
        tk, ts = float(tw["mean_kld"]), float(tw["kld_std"])
        nk, ns = float(m["mean_kld"]), float(m["kld_std"])
        tp, np_ = float(tw["ppl_q"]), float(m["ppl_q"])
        tt, nt = float(tw["same_top_p_pct"]), float(m["same_top_p_pct"])
        z = (nk - tk) / math.sqrt(ts * ts + ns * ns)
        print(
            f"  [{ok}] bdiff={bdiff:+d} | PPL {np_:.2f} vs {tp:.2f} ({(np_/tp-1)*100:+.2f}%) | "
            f"KLD {nk:.4f} vs {tk:.4f} ({(nk/tk-1)*100:+.2f}%, z={z:+.2f}) | Top1 {nt:.2f}% ({nt-tt:+.2f}pp) ({dt}s)",
            flush=True,
        )
        row = {
            "variant": var, "filename": fn, "twin_variant": twin,
            "size_bytes": out_p.stat().st_size, "size_mib": round(out_p.stat().st_size / 1048576, 2),
            "reported_bpw": bpw, "build_s": build_s, "status": "ok" if ok else "check_failed",
            "check_findings": "; ".join(findings), "ppl_q": m["ppl_q"], "ppl_q_std": m["ppl_q_std"],
            "ppl_base": m["ppl_base"], "ppl_ratio": m["ppl_ratio"], "mean_kld": m["mean_kld"],
            "kld_std": m["kld_std"], "max_kld": m["max_kld"], "same_top_p_pct": m["same_top_p_pct"],
            "worst_delta_p_pct": m["worst_delta_p_pct"], "kld_s": dt,
        }
        rows = [x for x in rows if x["variant"] != var]
        rows.append(row)
        done[var] = row
        with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

    # 4) Deep 20-prompt eval + 8-check usability battery (-c 4096 q8_0 KV)
    specs = [f"{var}={fn}" for var, fn, _, _ in JOBS]
    print("\n=== Running 20-prompt Deep Eval on 3 v2.0 on-policy models ===", flush=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "eval_v1_5_deep.py"), "--models", *specs, "--out-prefix", "v2_0_deep"], check=True)
    print("\n=== Running 8-check Usability Battery on 3 v2.0 on-policy models ===", flush=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "eval_v1_6_usability_battery.py"), "--models", *specs, "--out-prefix", "v2_0_battery"], check=True)
    print("\nALL DONE! QuantLab v2.0 experiments complete.", flush=True)


if __name__ == "__main__":
    main()
