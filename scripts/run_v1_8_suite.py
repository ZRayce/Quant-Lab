"""QuantLab v1.8 Suite:
1) Build 11 models using qwen-1.5b-imatrix-v1.3.gguf + --tensor-type-file:
   - Full-curve +0 B GPSQ swaps: 650m, 560m, 525m-no1b, 400m
   - GPSQ-Extreme (ffn_up = iq1_s): 435m, 400m (emb=iq3_xxs), 391m, 380m (gate=iq2_xs), 368m (8x), 335m floor
   - Exact-byte sub-400 MiB control: ctrl-391m-g1s (ffn_gate=iq1_s vs ffn_up=iq1_s)
2) Run paired 4-chunk (1,020 scored tokens) WikiText-2 KLD verification against cached
   data/f16_base_c4.kld for all 11 v1.8 builds PLUS their 4 v1.6 baseline twins.
3) Save results/data/v1_8_4chunk_verify.csv incrementally and print exact byte diffs & z-scores.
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
BUILD_LOGS = RESULTS / "v1_8_build_logs"
KLD_LOGS = RESULTS / "v1_8_kld_logs"
BASE = MODELS / "Qwen2.5-1.5B-Instruct-f16.gguf"
IM_V13 = MODELS / "qwen-1.5b-imatrix-v1.3.gguf"
EVAL_CORPUS = DATA / "eval_corpus.txt"
BASE_C4 = DATA / "f16_base_c4.kld"
OUT_CSV = RESULTS / "data/v1_8_4chunk_verify.csv"

# (variant, filename, cfg_name_or_None, twin_variant_or_None, group)
JOBS = [
    # Baseline twins (already built in v1.6; just need 4-chunk paired KLD)
    ("v1.6-auto-650m", "qwen-1.5b-v1.6-auto-650m.gguf", None, None, "baseline_v1_6"),
    ("v1.8-inv-auto-650m", "qwen-1.5b-v1.8-inv-auto-650m.gguf", "v1_8_inv_auto_650m.txt", "v1.6-auto-650m", "swap_curve"),

    ("v1.6-auto-560m", "qwen-1.5b-v1.6-auto-560m.gguf", None, None, "baseline_v1_6"),
    ("v1.8-inv-auto-560m", "qwen-1.5b-v1.8-inv-auto-560m.gguf", "v1_8_inv_auto_560m.txt", "v1.6-auto-560m", "swap_curve"),

    ("v1.6-auto-525m-no1b", "qwen-1.5b-v1.6-auto-525m-no1b.gguf", None, None, "baseline_v1_6"),
    ("v1.8-inv-auto-525m-no1b", "qwen-1.5b-v1.8-inv-auto-525m-no1b.gguf", "v1_8_inv_auto_525m_no1b.txt", "v1.6-auto-525m-no1b", "swap_curve"),

    ("v1.6-auto-400m", "qwen-1.5b-v1.6-auto-400m.gguf", None, None, "baseline_v1_6"),
    ("v1.8-inv-auto-400m", "qwen-1.5b-v1.8-inv-auto-400m.gguf", "v1_8_inv_auto_400m.txt", "v1.6-auto-400m", "swap_curve"),

    # GPSQ-Extreme & sub-400 MiB frontier
    ("v1.8-gpsqx-435m", "qwen-1.5b-v1.8-gpsqx-435m.gguf", "v1_8_gpsqx_435m.txt", None, "gpsqx"),
    ("v1.8-gpsqx-400m-emb3x", "qwen-1.5b-v1.8-gpsqx-400m-emb3x.gguf", "v1_8_gpsqx_400m_emb3x.txt", None, "gpsqx"),

    ("v1.8-ctrl-391m-g1s", "qwen-1.5b-v1.8-ctrl-391m-g1s.gguf", "v1_8_ctrl_391m_g1s.txt", None, "sub400_ctrl"),
    ("v1.8-gpsqx-391m", "qwen-1.5b-v1.8-gpsqx-391m.gguf", "v1_8_gpsqx_391m.txt", "v1.8-ctrl-391m-g1s", "sub400_gpsqx"),

    ("v1.8-gpsqx-380m-g2xs", "qwen-1.5b-v1.8-gpsqx-380m-g2xs.gguf", "v1_8_gpsqx_380m_g2xs.txt", None, "sub400_gpsqx"),
    ("v1.8-gpsqx-368m-8x", "qwen-1.5b-v1.8-gpsqx-368m-8x.gguf", "v1_8_gpsqx_368m_8x.txt", None, "sub400_gpsqx"),
    ("v1.8-floor-335m", "qwen-1.5b-v1.8-floor-335m.gguf", "v1_8_floor_335m.txt", None, "sub400_floor"),
]


def find_bin(name: str) -> str:
    winget = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet"
    return str(next(winget.rglob(name)))


def resolve_model(fn: str) -> Path | None:
    for d in (MODELS, ARCHIVE, ARCHIVE / "deprecated"):
        p = d / fn
        if p.exists():
            return p
    return None


def main() -> None:
    if not BASE_C4.exists():
        raise SystemExit(f"Missing cached 4-chunk F16 logits: {BASE_C4}")
    qbin = find_bin("llama-quantize.exe")
    pbin = find_bin("llama-perplexity.exe")
    BUILD_LOGS.mkdir(parents=True, exist_ok=True)
    KLD_LOGS.mkdir(parents=True, exist_ok=True)

    fields = [
        "variant", "filename", "group", "twin_variant", "size_bytes", "size_mib",
        "reported_bpw", "build_s", "status", "check_findings",
        "ppl_q", "ppl_q_std", "ppl_base", "ppl_ratio",
        "mean_kld", "kld_std", "max_kld", "same_top_p_pct", "worst_delta_p_pct", "kld_s",
    ]

    # Resume support: keep already-evaluated rows from OUT_CSV if present
    rows: list[dict] = []
    done: dict[str, dict] = {}
    if OUT_CSV.exists():
        with OUT_CSV.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rows.append(r)
                done[r["variant"]] = r

    for variant, fn, cfg_name, twin_var, group in JOBS:
        if variant in done and done[variant].get("status") == "ok":
            print(f"[SKIP] {variant} already ok in {OUT_CSV.name}", flush=True)
            continue

        mp = resolve_model(fn)
        bpw = ""
        build_s = 0.0
        if mp is None:
            if cfg_name is None:
                raise FileNotFoundError(f"Missing baseline twin: {fn}")
            out_p = MODELS / fn
            print(f"\n[BUILD] {variant} -> {fn} ...", flush=True)
            t0 = time.time()
            r = subprocess.run(
                [qbin, "--imatrix", str(IM_V13), "--tensor-type-file", str(CFG / cfg_name), str(BASE), str(out_p), "IQ2_S", "4"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            build_s = round(time.time() - t0, 1)
            comb = (r.stdout or "") + "\n" + (r.stderr or "")
            (BUILD_LOGS / f"{variant}.log").write_text(comb, encoding="utf-8")
            if r.returncode != 0 or not out_p.exists():
                print(f"  [FAIL BUILD] rc={r.returncode}: {comb.strip()[-400:]}", flush=True)
                continue
            mbpw = re.search(r"quant size\s*=\s*[\d.]+\s*MiB\s*\(\s*([\d.]+)\s*BPW\)", comb)
            bpw = mbpw.group(1) if mbpw else ""
            mp = out_p
            print(f"  [OK BUILD] {mp.stat().st_size / 1048576:.2f} MiB ({mp.stat().st_size:,} B) | {bpw} BPW | {build_s}s", flush=True)

        print(f"[KLD 4c] {variant} ({mp.stat().st_size / 1048576:.2f} MiB) ...", flush=True)
        t0 = time.time()
        rk = subprocess.run(
            [
                pbin, "-m", str(mp), "-f", str(EVAL_CORPUS),
                "-dev", "none", "-ngl", "0", "-t", "4", "-c", "512", "--chunks", "4",
                "--kl-divergence", "--kl-divergence-base", str(BASE_C4),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        kld_s = round(time.time() - t0, 1)
        kcomb = (rk.stdout or "") + "\n" + (rk.stderr or "")
        (KLD_LOGS / f"{variant}.log").write_text(kcomb, encoding="utf-8")
        ok, findings = vm.inspect_perplexity_output(kcomb, rk.returncode)
        m = ek.parse_metrics(kcomb)

        extra = ""
        if twin_var and twin_var in done:
            tw = done[twin_var]
            bdiff = mp.stat().st_size - int(tw["size_bytes"])
            tk, ts = float(tw["mean_kld"]), float(tw["kld_std"])
            nk, ns = float(m["mean_kld"]), float(m["kld_std"])
            tp, np_ = float(tw["ppl_q"]), float(m["ppl_q"])
            tt, nt = float(tw["same_top_p_pct"]), float(m["same_top_p_pct"])
            z = (nk - tk) / math.sqrt(ts * ts + ns * ns) if (ts > 0 or ns > 0) else 0.0
            extra = f" | vs {twin_var}: bdiff={bdiff:+d} KLD {(nk/tk-1)*100:+.2f}% (z={z:+.2f}) PPL {(np_/tp-1)*100:+.2f}% Top1 {nt-tt:+.2f}pp"

        print(
            f"  [{ok}] PPL={m['ppl_q']} | KLD={m['mean_kld']} +/- {m['kld_std']} | Top1={m['same_top_p_pct']}% ({kld_s}s){extra}",
            flush=True,
        )

        row = {
            "variant": variant, "filename": fn, "group": group, "twin_variant": twin_var or "",
            "size_bytes": mp.stat().st_size, "size_mib": round(mp.stat().st_size / 1048576, 2),
            "reported_bpw": bpw, "build_s": build_s,
            "status": "ok" if ok else "check_failed", "check_findings": "; ".join(findings),
            "ppl_q": m["ppl_q"], "ppl_q_std": m["ppl_q_std"], "ppl_base": m["ppl_base"],
            "ppl_ratio": m["ppl_ratio"], "mean_kld": m["mean_kld"], "kld_std": m["kld_std"],
            "max_kld": m["max_kld"], "same_top_p_pct": m["same_top_p_pct"],
            "worst_delta_p_pct": m["worst_delta_p_pct"], "kld_s": kld_s,
        }
        rows = [x for x in rows if x["variant"] != variant]
        rows.append(row)
        done[variant] = row
        with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

    print(f"\nDONE! Wrote {OUT_CSV} ({len(rows)} rows)", flush=True)


if __name__ == "__main__":
    main()
