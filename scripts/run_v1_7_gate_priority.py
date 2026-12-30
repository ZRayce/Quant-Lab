"""QuantLab v1.7 Phase 2: Gate-Priority SwiGLU (GPSQ) Exact-Zero-Byte Swap Proof.

Tests the exact falsifiable hypothesis discovered in Phase 1 (where swapping iq1_s from
ffn_gate -> ffn_up at IDENTICAL 498,445,920 bytes dropped KLD by -15.3% and PPL by -9.6%):

`llama-quantize --target-scoring estimated` systematically puts `ffn_gate` ~0.5 BPW BELOW
`ffn_up` because it scores local linear weight error without modeling the nonlinear SiLU()
elbow on `ffn_gate`.

This script swaps ONLY `ffn_gate <-> ffn_up` (0 extra bytes!) on 5 completely distinct models:
  1) v1.7-inv-u1s-g3x-d3x  vs v1.7-switch-g1s-up3x-d3x  (517.19 MiB, 28 pairs flipped)
  2) v1.7-inv-auto-525m    vs v1.5-auto-525m            (524.99 MiB, 26 pairs flipped)
  3) v1.7-inv-asym-495m    vs v1.6-asym-495m            (485.49 MiB, 28 pairs flipped)
  4) v1.7-inv-auto-485m    vs v1.5-auto-485m            (484.99 MiB, 28 pairs flipped)
  5) v1.7-inv-auto-435m    vs v1.5-auto-435m            (435.00 MiB, 11 pairs flipped)
"""

from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eval_kld_v1_2 as ek
import eval_problem_solving as ep
import verify_models as vm

MODELS = ROOT / "models"
CFG = ROOT / "configs"
DATA = ROOT / "data"
RESULTS = ROOT / "results"
KLD_LOGS = RESULTS / "v1_7_kld_logs"
BUILD_LOGS = RESULTS / "v1_7_build_logs"
BASE = MODELS / "Qwen2.5-1.5B-Instruct-f16.gguf"
IM_V13 = MODELS / "qwen-1.5b-imatrix-v1.3.gguf"
EVAL_CORPUS = DATA / "eval_corpus.txt"
BASE_KLD = RESULTS / "f16_base.kld"

KLD_CSV = RESULTS / "data/v1_7_gpsq_kld_summary.csv"
PS_JSON = RESULTS / "data/v1_7_gpsq_problem_solving.json"
PS_MD = RESULTS / "reports/v1_7_gpsq_problem_solving_report.md"

# (variant, filename, config_txt, twin_csv, twin_variant)
JOBS = [
    ("v1.7-inv-u1s-g3x-d3x", "qwen-1.5b-v1.7-inv-u1s-g3x-d3x.gguf", "v1_7_inv_u1s_g3x_d3x.txt", "data/v1_7_kld_summary.csv", "v1.7-switch-g1s-up3x-d3x"),
    ("v1.7-inv-auto-525m", "qwen-1.5b-v1.7-inv-auto-525m.gguf", "v1_7_inv_auto_525m.txt", "data/v1_5_kld_summary.csv", "v1.5-auto-525m"),
    ("v1.7-inv-asym-495m", "qwen-1.5b-v1.7-inv-asym-495m.gguf", "v1_7_inv_asym_495m.txt", "data/v1_6_kld_summary.csv", "v1.6-asym-495m"),
    ("v1.7-inv-auto-485m", "qwen-1.5b-v1.7-inv-auto-485m.gguf", "v1_7_inv_auto_485m.txt", "data/v1_5_kld_summary.csv", "v1.5-auto-485m"),
    ("v1.7-inv-auto-435m", "qwen-1.5b-v1.7-inv-auto-435m.gguf", "v1_7_inv_auto_435m.txt", "data/v1_5_kld_summary.csv", "v1.5-auto-435m"),
]


def find_bin(name: str) -> str:
    winget = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet"
    return str(next(winget.rglob(name)))


def load_twin(csv_name: str, variant: str) -> dict:
    with (RESULTS / csv_name).open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["variant"] == variant:
                return r
    return {}


def main() -> None:
    qbin = find_bin("llama-quantize.exe")
    pbin = find_bin("llama-perplexity.exe")
    sbin = find_bin("llama-server.exe")
    KLD_LOGS.mkdir(parents=True, exist_ok=True)
    BUILD_LOGS.mkdir(parents=True, exist_ok=True)

    fields = [
        "variant", "filename", "size_bytes", "size_mib", "reported_bpw", "build_s", "status",
        "check_findings", "ppl_q", "ppl_q_std", "ppl_base", "ppl_base_std", "ppl_ratio",
        "mean_kld", "kld_std", "max_kld", "rms_delta_p_pct", "rms_delta_p_std_pct",
        "worst_delta_p_pct", "same_top_p_pct", "same_top_p_std_pct", "log_ppl_corr_pct", "kld_s",
    ]
    kld_rows: list[dict] = []
    ps_models: list[dict] = []

    for variant, fn, cfg_name, twin_csv, twin_var in JOBS:
        out_p = MODELS / fn
        bpw = ""
        build_s = 0.0
        if not out_p.exists():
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
                print(f"  [FAIL] rc={r.returncode}: {comb.strip()[-400:]}", flush=True)
                continue
            mbpw = re.search(r"quant size\s*=\s*[\d.]+\s*MiB\s*\(\s*([\d.]+)\s*BPW\)", comb)
            bpw = mbpw.group(1) if mbpw else ""
            print(f"  [OK] {out_p.stat().st_size / 1048576:.2f} MiB ({out_p.stat().st_size:,} B) | {bpw} BPW | {build_s}s", flush=True)

        twin = load_twin(twin_csv, twin_var)
        print(f"[KLD] {variant} (twin {twin_var}: {int(twin['size_bytes']):,} B) ...", flush=True)
        t0 = time.time()
        rk = subprocess.run(
            [
                pbin, "-m", str(out_p), "-f", str(EVAL_CORPUS),
                "-dev", "none", "-ngl", "0", "-t", "4", "-c", "512", "--chunks", "2",
                "--kl-divergence", "--kl-divergence-base", str(BASE_KLD),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        kld_s = round(time.time() - t0, 1)
        kcomb = (rk.stdout or "") + "\n" + (rk.stderr or "")
        (KLD_LOGS / f"{variant}.log").write_text(kcomb, encoding="utf-8")
        ok, findings = vm.inspect_perplexity_output(kcomb, rk.returncode)
        metrics = ek.parse_metrics(kcomb)
        tk, tp = float(twin["mean_kld"]), float(twin["ppl_q"])
        nk, np_ = float(metrics["mean_kld"]), float(metrics["ppl_q"])
        byte_diff = out_p.stat().st_size - int(twin["size_bytes"])
        print(
            f"  [{ok}] bytes_diff={byte_diff:+d} | PPL {np_:.4f} vs {tp:.4f} ({(np_/tp-1)*100:+.2f}%) | "
            f"KLD {nk:.4f} vs {tk:.4f} ({(nk/tk-1)*100:+.2f}%) | top {metrics['same_top_p_pct']}% vs {twin['same_top_p_pct']}%",
            flush=True,
        )
        kld_rows.append({
            "variant": variant, "filename": fn,
            "size_bytes": out_p.stat().st_size, "size_mib": round(out_p.stat().st_size / 1048576, 2),
            "reported_bpw": bpw, "build_s": build_s,
            "status": "ok" if ok else "check_failed", "check_findings": "; ".join(findings),
            "kld_s": kld_s, **metrics,
        })
        with KLD_CSV.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(kld_rows)

        print(f"[PS] {variant} (max_tokens=140) ...", flush=True)
        base_url = "http://127.0.0.1:18095"
        with (RESULTS / "v1_7_gpsq_server.log").open("w", encoding="utf-8") as lf:
            proc = subprocess.Popen(
                [
                    sbin, "-m", str(out_p), "-dev", "none", "-ngl", "0", "-t", "4",
                    "-fa", "off", "-c", "512", "-b", "256", "-ub", "128", "-np", "1",
                    "-lm", "mmap", "--no-warmup", "--host", "127.0.0.1", "--port", "18095",
                ],
                stdout=lf, stderr=subprocess.STDOUT,
            )
            try:
                if not ep.wait_for_server(base_url, proc, 90):
                    print("  server failed to start", flush=True)
                    continue
                passed = 0
                items = []
                speeds = []
                for pid, prompt, checker in ep.PROBLEMS:
                    res = ep.query_server(base_url, prompt, 140)
                    okp, note = checker(res["output"])
                    if okp:
                        passed += 1
                    if res["gen_tok_s"] is not None:
                        speeds.append(res["gen_tok_s"])
                    print(f"  [{'PASS' if okp else 'FAIL'}] {pid:<24} ({res['elapsed_s']:5.2f}s) | {note}", flush=True)
                    items.append({"prompt_id": pid, "passed": okp, "check_note": note, **res})
                avg_tps = round(sum(speeds) / len(speeds), 2) if speeds else None
                st_note = ep.looks_coherent(items)
                print(f"  => Strict: {passed}/8 | {st_note} | Avg gen: {avg_tps} tok/s", flush=True)
                ps_models.append({
                    "variant": variant, "filename": fn,
                    "size_mib": round(out_p.stat().st_size / 1048576, 2),
                    "passed": passed, "total": 8, "avg_gen_tok_s": avg_tps,
                    "status_note": st_note, "results": items,
                })
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except Exception:
                    proc.kill()
                    proc.wait(timeout=5)

        payload = {
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "threads": 4, "ctx_size": 512, "max_tokens": 140,
            "models": sorted(ps_models, key=lambda x: x["size_mib"], reverse=True),
        }
        PS_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        md = [
            "# QuantLab v1.7 Gate-Priority SwiGLU (GPSQ) Problem-Solving Report",
            "",
            "| Model | File Size (MiB) | Strict Pass (/8) | Avg Gen (tok/s) | Quality |",
            "| --- | ---: | ---: | ---: | --- |",
        ]
        for m in payload["models"]:
            md.append(f"| `{m['variant']}` | {m['size_mib']:.2f} | **{m['passed']}/{m['total']}** | {m['avg_gen_tok_s']} | {m['status_note']} |")
        PS_MD.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"\nDONE! Saved {KLD_CSV}, {PS_JSON}, {PS_MD}")


if __name__ == "__main__":
    main()
