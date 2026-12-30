"""QuantLab v1.8 Phase 2:
1) Surgical GPSQ (--gate-types iq1_s) exact-byte causal ablation:
   - v1.8-sel-525m (flips ONLY the 2 iq1_s gate pairs in v1.5-auto-525m)
   - v1.8-sel-485m (flips ONLY the 4 iq1_s gate pairs in v1.5-auto-485m)
   Tests whether rescuing ONLY iq1_s on ffn_gate (leaving non-1-bit pairs untouched)
   beats BOTH default and full-swap at exact zero extra bytes.
2) Run 8-task problem-solving test across 9 v1.8 models (including sub-400 MiB and 335 MiB floor).
3) Run 20-prompt deep eval + 8-check real-world usability battery on the 5 top v1.8 candidates
   (650m, sel-525m, sel-485m, inv-auto-400m, gpsqx-391m).
"""

from __future__ import annotations

import csv
import json
import math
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
BUILD_LOGS = RESULTS / "v1_8_build_logs"
KLD_LOGS = RESULTS / "v1_8_kld_logs"
BASE = MODELS / "Qwen2.5-1.5B-Instruct-f16.gguf"
IM_V13 = MODELS / "qwen-1.5b-imatrix-v1.3.gguf"
EVAL_CORPUS = DATA / "eval_corpus.txt"
BASE_C4 = DATA / "f16_base_c4.kld"

KLD_CSV = RESULTS / "data/v1_8_4chunk_verify.csv"
PS_JSON = RESULTS / "data/v1_8_problem_solving.json"
PS_MD = RESULTS / "reports/v1_8_problem_solving_report.md"


def find_bin(name: str) -> str:
    winget = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet"
    return str(next(winget.rglob(name)))


def main() -> None:
    qbin = find_bin("llama-quantize.exe")
    pbin = find_bin("llama-perplexity.exe")
    sbin = find_bin("llama-server.exe")
    BUILD_LOGS.mkdir(parents=True, exist_ok=True)
    KLD_LOGS.mkdir(parents=True, exist_ok=True)

    # 1) Generate surgical GPSQ configs (--gate-types iq1_s)
    surgs = [
        ("v1.8-sel-525m", "qwen-1.5b-v1.8-sel-525m.gguf", "results/v1_5_build_logs/v1.5-auto-525m.log", "v1_8_sel_525m.txt", "v1.5-auto-525m"),
        ("v1.8-sel-485m", "qwen-1.5b-v1.8-sel-485m.gguf", "results/v1_5_build_logs/v1.5-auto-485m.log", "v1_8_sel_485m.txt", "v1.5-auto-485m"),
    ]
    for var, fn, src_log, cfg_name, twin_var in surgs:
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "gpsq_swap.py"), "--input", str(ROOT / src_log), "--output", str(CFG / cfg_name), "--gate-types", "iq1_s"],
            check=True,
        )

    # Load existing 4-chunk CSV rows (from v1.8 + v1.7 for twin printout)
    fields = [
        "variant", "filename", "group", "twin_variant", "size_bytes", "size_mib",
        "reported_bpw", "build_s", "status", "check_findings",
        "ppl_q", "ppl_q_std", "ppl_base", "ppl_ratio",
        "mean_kld", "kld_std", "max_kld", "same_top_p_pct", "worst_delta_p_pct", "kld_s",
    ]
    rows = list(csv.DictReader(KLD_CSV.open("r", encoding="utf-8"))) if KLD_CSV.exists() else []
    done = {r["variant"]: r for r in rows}
    v17_rows = {r["variant"]: r for r in csv.DictReader((RESULTS / "data/v1_7_gpsq_4chunk_verify.csv").open("r", encoding="utf-8"))}

    for var, fn, src_log, cfg_name, twin_var in surgs:
        if var in done and done[var].get("status") == "ok":
            print(f"[SKIP] {var} already ok", flush=True)
            continue
        out_p = MODELS / fn
        bpw, build_s = "", 0.0
        if not out_p.exists():
            print(f"\n[BUILD] {var} -> {fn} ...", flush=True)
            t0 = time.time()
            r = subprocess.run(
                [qbin, "--imatrix", str(IM_V13), "--tensor-type-file", str(CFG / cfg_name), str(BASE), str(out_p), "IQ2_S", "4"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            build_s = round(time.time() - t0, 1)
            comb = (r.stdout or "") + "\n" + (r.stderr or "")
            (BUILD_LOGS / f"{var}.log").write_text(comb, encoding="utf-8")
            if r.returncode != 0 or not out_p.exists():
                raise RuntimeError(f"build failed {var}: {comb[-400:]}")
            mbpw = re.search(r"quant size\s*=\s*[\d.]+\s*MiB\s*\(\s*([\d.]+)\s*BPW\)", comb)
            bpw = mbpw.group(1) if mbpw else ""
            print(f"  [OK BUILD] {out_p.stat().st_size / 1048576:.2f} MiB ({out_p.stat().st_size:,} B) | {bpw} BPW | {build_s}s", flush=True)

        print(f"[KLD 4c] {var} ...", flush=True)
        t0 = time.time()
        rk = subprocess.run(
            [pbin, "-m", str(out_p), "-f", str(EVAL_CORPUS), "-dev", "none", "-ngl", "0", "-t", "4", "-c", "512", "--chunks", "4", "--kl-divergence", "--kl-divergence-base", str(BASE_C4)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        kld_s = round(time.time() - t0, 1)
        kcomb = (rk.stdout or "") + "\n" + (rk.stderr or "")
        (KLD_LOGS / f"{var}.log").write_text(kcomb, encoding="utf-8")
        ok, findings = vm.inspect_perplexity_output(kcomb, rk.returncode)
        m = ek.parse_metrics(kcomb)
        tw = v17_rows[twin_var]
        bdiff = out_p.stat().st_size - int(tw["size_bytes"])
        tk, ts = float(tw["mean_kld"]), float(tw["kld_std"])
        nk, ns = float(m["mean_kld"]), float(m["kld_std"])
        z = (nk - tk) / math.sqrt(ts * ts + ns * ns)
        print(f"  [{ok}] bdiff={bdiff:+d} | PPL={m['ppl_q']} | KLD={m['mean_kld']} +/- {m['kld_std']} ({(nk/tk-1)*100:+.2f}%, z={z:+.2f}) | Top1={m['same_top_p_pct']}% ({kld_s}s)", flush=True)

        row = {
            "variant": var, "filename": fn, "group": "surgical_iq1s", "twin_variant": twin_var,
            "size_bytes": out_p.stat().st_size, "size_mib": round(out_p.stat().st_size / 1048576, 2),
            "reported_bpw": bpw, "build_s": build_s, "status": "ok" if ok else "check_failed",
            "check_findings": "; ".join(findings), "ppl_q": m["ppl_q"], "ppl_q_std": m["ppl_q_std"],
            "ppl_base": m["ppl_base"], "ppl_ratio": m["ppl_ratio"], "mean_kld": m["mean_kld"],
            "kld_std": m["kld_std"], "max_kld": m["max_kld"], "same_top_p_pct": m["same_top_p_pct"],
            "worst_delta_p_pct": m["worst_delta_p_pct"], "kld_s": kld_s,
        }
        rows = [x for x in rows if x["variant"] != var]
        rows.append(row)
        with KLD_CSV.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

    # 2) 8-task problem-solving test across key v1.8 builds (how low & how well!)
    ps_targets = [
        ("v1.8-inv-auto-650m", "qwen-1.5b-v1.8-inv-auto-650m.gguf"),
        ("v1.8-sel-525m", "qwen-1.5b-v1.8-sel-525m.gguf"),
        ("v1.8-sel-485m", "qwen-1.5b-v1.8-sel-485m.gguf"),
        ("v1.8-inv-auto-400m", "qwen-1.5b-v1.8-inv-auto-400m.gguf"),
        ("v1.8-gpsqx-391m", "qwen-1.5b-v1.8-gpsqx-391m.gguf"),
        ("v1.8-ctrl-391m-g1s", "qwen-1.5b-v1.8-ctrl-391m-g1s.gguf"),
        ("v1.8-gpsqx-380m-g2xs", "qwen-1.5b-v1.8-gpsqx-380m-g2xs.gguf"),
        ("v1.8-gpsqx-368m-8x", "qwen-1.5b-v1.8-gpsqx-368m-8x.gguf"),
        ("v1.8-floor-335m", "qwen-1.5b-v1.8-floor-335m.gguf"),
    ]
    ps_models = []
    for var, fn in ps_targets:
        mp = MODELS / fn
        print(f"\n[PS] {var} ({mp.stat().st_size / 1048576:.2f} MiB) ...", flush=True)
        url = "http://127.0.0.1:18096"
        with (RESULTS / "v1_8_ps_server.log").open("w", encoding="utf-8") as lf:
            proc = subprocess.Popen(
                [sbin, "-m", str(mp), "-dev", "none", "-ngl", "0", "-t", "4", "-fa", "off", "-c", "512", "-b", "256", "-ub", "128", "-np", "1", "-lm", "mmap", "--no-warmup", "--host", "127.0.0.1", "--port", "18096"],
                stdout=lf, stderr=subprocess.STDOUT,
            )
            try:
                if not ep.wait_for_server(url, proc, 90):
                    print("  server failed", flush=True)
                    continue
                passed, items, speeds = 0, [], []
                for pid, prompt, checker in ep.PROBLEMS:
                    res = ep.query_server(url, prompt, 140)
                    okp, note = checker(res["output"])
                    if okp:
                        passed += 1
                    if res["gen_tok_s"] is not None:
                        speeds.append(res["gen_tok_s"])
                    print(f"  [{'PASS' if okp else 'FAIL'}] {pid:<24} ({res['elapsed_s']:5.2f}s) | {note}", flush=True)
                    items.append({"prompt_id": pid, "passed": okp, "check_note": note, **res})
                avg_tps = round(sum(speeds) / len(speeds), 2) if speeds else None
                st_note = ep.looks_coherent(items)
                print(f"  => {passed}/8 | {st_note} | {avg_tps} tok/s", flush=True)
                ps_models.append({
                    "variant": var, "filename": fn,
                    "size_mib": round(mp.stat().st_size / 1048576, 2),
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
        payload = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "threads": 4, "ctx_size": 512, "max_tokens": 140, "models": sorted(ps_models, key=lambda x: x["size_mib"], reverse=True)}
        PS_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        md = ["# QuantLab v1.8 Problem-Solving Report", "", "| Model | File Size (MiB) | Strict Pass (/8) | Avg Gen (tok/s) | Note |", "| --- | ---: | ---: | ---: | --- |"]
        for m in payload["models"]:
            md.append(f"| `{m['variant']}` | {m['size_mib']:.2f} | **{m['passed']}/{m['total']}** | {m['avg_gen_tok_s']} | {m['status_note']} |")
        PS_MD.write_text("\n".join(md) + "\n", encoding="utf-8")

    # 3) Deep 20-prompt eval + 8-check real-world usability battery on top 5 v1.8 candidates
    top5 = [
        "v1.8-inv-auto-650m=qwen-1.5b-v1.8-inv-auto-650m.gguf",
        "v1.8-sel-525m=qwen-1.5b-v1.8-sel-525m.gguf",
        "v1.8-sel-485m=qwen-1.5b-v1.8-sel-485m.gguf",
        "v1.8-inv-auto-400m=qwen-1.5b-v1.8-inv-auto-400m.gguf",
        "v1.8-gpsqx-391m=qwen-1.5b-v1.8-gpsqx-391m.gguf",
    ]
    print("\n=== Running 20-prompt Deep Eval on top 5 v1.8 models ===", flush=True)
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "eval_v1_5_deep.py"), "--models", *top5, "--out-prefix", "v1_8_deep"],
        check=True,
    )
    print("\n=== Running 8-check Usability Battery on top 5 v1.8 models ===", flush=True)
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "eval_v1_6_usability_battery.py"), "--models", *top5, "--out-prefix", "v1_8_battery"],
        check=True,
    )
    print("\nALL DONE!", flush=True)


if __name__ == "__main__":
    main()
