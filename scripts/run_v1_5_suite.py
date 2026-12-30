"""QuantLab v1.5 build, strict KLD, and 8-task problem-solving suite.

Tests 4 unexplored levers on Qwen2.5-1.5B-Instruct (all leak-free with v1.3 imatrix):
1) Pushing IQ3_M tied embeddings lower (iq2_s, q2_0) while keeping all 28 layers at IQ3_M.
2) Tuning the winning v1.3-surg-swiglu-d2s-g2xs recipe with emb=iq3_xxs + blk.0 trim + blk.2 guard.
3) Ternary & group-64 Q2_0 formats with trimmed embeddings (Q2_0, TQ2_0, PTQ1_0).
4) llama.cpp built-in Pareto optimizer (--target-size --target-scoring estimated --state-file)
   at 600m, 525m, 485m, and 435m using our multi-domain v1.3 imatrix!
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
KLD_LOGS = RESULTS / "v1_5_kld_logs"
BASE = MODELS / "Qwen2.5-1.5B-Instruct-f16.gguf"
IM_V13 = MODELS / "qwen-1.5b-imatrix-v1.3.gguf"
STATE_FILE = DATA / "v1_5_target_state.bin"
EVAL_CORPUS = DATA / "eval_corpus.txt"
BASE_KLD = RESULTS / "f16_base.kld"

KLD_CSV = RESULTS / "data/v1_5_kld_summary.csv"
PS_JSON = RESULTS / "data/v1_5_problem_solving.json"
PS_MD = RESULTS / "reports/v1_5_problem_solving_report.md"


def find_bin(name: str) -> str:
    winget = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet"
    matches = list(winget.rglob(name))
    return str(matches[0]) if matches else name


JOBS: list[tuple[str, str, list[str]]] = [
    # 1) Pure IQ3_M layers + even tighter tied embeddings
    ("v1.5-IQ3_M-embiq2s", "qwen-1.5b-v1.5-IQ3_M-embiq2s.gguf", ["--imatrix", str(IM_V13), "--token-embedding-type", "iq2_s", str(BASE), "{OUT}", "IQ3_M", "4"]),
    ("v1.5-IQ3_M-embq2_0", "qwen-1.5b-v1.5-IQ3_M-embq2_0.gguf", ["--imatrix", str(IM_V13), "--token-embedding-type", "q2_0", str(BASE), "{OUT}", "IQ3_M", "4"]),
    # 2) Tuned SwiGLU winner (d2s/g2xs calm floor + emb=iq3_xxs + blk.0 trim + blk.2 iq3_xxs)
    ("v1.5-swiglu-517m", "qwen-1.5b-v1.5-swiglu-517m.gguf", ["--imatrix", str(IM_V13), "--tensor-type-file", str(CFG / "v1_5_swiglu_517m.txt"), str(BASE), "{OUT}", "IQ2_S", "4"]),
    # 3) Untested Q2_0 and ternary formats (trimmed embedding = iq3_xxs)
    ("v1.5-Q2_0-embiq3xxs", "qwen-1.5b-v1.5-Q2_0-embiq3xxs.gguf", ["--imatrix", str(IM_V13), "--token-embedding-type", "iq3_xxs", str(BASE), "{OUT}", "Q2_0", "4"]),
    ("v1.5-TQ2_0-embiq3xxs", "qwen-1.5b-v1.5-TQ2_0-embiq3xxs.gguf", ["--imatrix", str(IM_V13), "--token-embedding-type", "iq3_xxs", str(BASE), "{OUT}", "TQ2_0", "4"]),
    ("v1.5-PTQ1_0-embiq3xxs", "qwen-1.5b-v1.5-PTQ1_0-embiq3xxs.gguf", ["--imatrix", str(IM_V13), "--token-embedding-type", "iq3_xxs", str(BASE), "{OUT}", "PTQ1_0", "4"]),
    # 4) Built-in Pareto optimizer (--target-size --target-scoring estimated, shared --state-file)
    ("v1.5-auto-600m", "qwen-1.5b-v1.5-auto-600m.gguf", ["--imatrix", str(IM_V13), "--target-size", "600m", "--target-scoring", "estimated", "--state-file", str(STATE_FILE), str(BASE), "{OUT}", "Q4_K", "4"]),
    ("v1.5-auto-525m", "qwen-1.5b-v1.5-auto-525m.gguf", ["--imatrix", str(IM_V13), "--target-size", "525m", "--target-scoring", "estimated", "--state-file", str(STATE_FILE), str(BASE), "{OUT}", "Q4_K", "4"]),
    ("v1.5-auto-485m", "qwen-1.5b-v1.5-auto-485m.gguf", ["--imatrix", str(IM_V13), "--target-size", "485m", "--target-scoring", "estimated", "--state-file", str(STATE_FILE), str(BASE), "{OUT}", "Q4_K", "4"]),
    ("v1.5-auto-435m", "qwen-1.5b-v1.5-auto-435m.gguf", ["--imatrix", str(IM_V13), "--target-size", "435m", "--target-scoring", "estimated", "--state-file", str(STATE_FILE), str(BASE), "{OUT}", "Q4_K", "4"]),
]


def write_ps_md(payload: dict) -> None:
    lines = [
        "# QuantLab v1.5 Problem-Solving Report",
        "",
        f"Generated: `{payload['generated_utc']}`",
        f"Settings: `temperature=0.0`, `seed=42`, `max_tokens={payload['max_tokens']}`, `ctx={payload['ctx_size']}`, CPU-only (`-dev none -ngl 0 -t 4 -fa off -np 1 -lm mmap --no-warmup`).",
        "",
        "## Summary Leaderboard (Sorted by File Size Descending)",
        "",
        "| Model | File Size (MiB) | Strict Pass (/8) | Valid Incl. Fenced JSON (/8) | Avg Gen (tok/s) | Output Quality |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for m in payload["models"]:
        fb = 1 if any(r["prompt_id"] == "constraint_json_plan" and "after stripping markdown fences" in r["check_note"] for r in m["results"]) else 0
        sp = f"{m['avg_gen_tok_s']:.2f}" if m.get("avg_gen_tok_s") is not None else "n/a"
        lines.append(f"| `{m['variant']}` | {m['size_mib']:.2f} | **{m['passed']}/{m['total']}** | {m['passed'] + fb}/{m['total']} | {sp} | {m['status_note']} |")
    lines += [
        "",
        "## Per-Problem Matrix",
        "",
        "| Problem | " + " | ".join(f"`{m['variant']}`" for m in payload["models"]) + " |",
        "| --- | " + " | ".join(":---:" for _ in payload["models"]) + " |",
    ]
    for idx, (pid, _, _) in enumerate(ep.PROBLEMS):
        cells = []
        for m in payload["models"]:
            r = m["results"][idx]
            cells.append("PASS" if r["passed"] else ("FENCE*" if "after stripping markdown fences" in r["check_note"] else "fail"))
        lines.append(f"| `{pid}` | " + " | ".join(cells) + " |")
    lines += ["", "## Full Replies by Problem", ""]
    for idx, (pid, ptext, _) in enumerate(ep.PROBLEMS):
        lines += [f"### {idx + 1}. `{pid}`", f"> {ptext.replace(chr(10), ' ')}", "", "| Model | Result | Note | Reply |", "| --- | --- | --- | --- |"]
        for m in payload["models"]:
            r = m["results"][idx]
            rep = r["output"].strip().replace("\n", " <br> ").replace("|", "\\|")
            if len(rep) > 240:
                rep = rep[:237] + "..."
            lines.append(f"| `{m['variant']}` | {'PASS' if r['passed'] else 'FAIL'} | {r['check_note'].replace('|', '\\|')} | {rep} |")
        lines.append("")
    PS_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    qbin = find_bin("llama-quantize.exe")
    pbin = find_bin("llama-perplexity.exe")
    sbin = find_bin("llama-server.exe")
    KLD_LOGS.mkdir(parents=True, exist_ok=True)
    build_logs = RESULTS / "v1_5_build_logs"
    build_logs.mkdir(parents=True, exist_ok=True)

    kld_fields = [
        "variant", "filename", "size_bytes", "size_mib", "reported_bpw", "build_s", "status",
        "check_findings", "ppl_q", "ppl_q_std", "ppl_base", "ppl_base_std", "ppl_ratio",
        "mean_kld", "kld_std", "max_kld", "rms_delta_p_pct", "rms_delta_p_std_pct",
        "worst_delta_p_pct", "same_top_p_pct", "same_top_p_std_pct", "log_ppl_corr_pct", "kld_s",
    ]
    kld_rows: list[dict] = []
    ps_models: list[dict] = []

    for variant, fn, tpl in JOBS:
        out_p = MODELS / fn
        bpw = ""
        build_s = 0.0
        if not out_p.exists():
            print(f"\n[BUILD] {variant} -> {fn} ...", flush=True)
            t0 = time.time()
            args = [qbin] + [a.replace("{OUT}", str(out_p)) for a in tpl]
            r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
            build_s = round(time.time() - t0, 1)
            comb = (r.stdout or "") + "\n" + (r.stderr or "")
            (build_logs / f"{variant}.log").write_text(comb, encoding="utf-8")
            if r.returncode != 0 or not out_p.exists():
                print(f"  [FAIL] rc={r.returncode} ({build_s}s): {comb.strip()[-400:]}", flush=True)
                continue
            mbpw = re.search(r"quant size\s*=\s*[\d.]+\s*MiB\s*\(\s*([\d.]+)\s*BPW\)", comb)
            bpw = mbpw.group(1) if mbpw else ""
            print(f"  [OK] {out_p.stat().st_size / 1048576:.2f} MiB ({out_p.stat().st_size:,} B) | {bpw} BPW | {build_s}s", flush=True)
        else:
            print(f"\n[SKIP BUILD] {variant} exists ({out_p.stat().st_size / 1048576:.2f} MiB)", flush=True)

        print(f"[KLD] {variant} ...", flush=True)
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
        print(
            f"  [{ok}] PPL={metrics['ppl_q']} | KLD={metrics['mean_kld']} +/- {metrics['kld_std']} "
            f"| top={metrics['same_top_p_pct']}% | worst_dp={metrics['worst_delta_p_pct']}% ({kld_s}s)",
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
            w = csv.DictWriter(f, fieldnames=kld_fields)
            w.writeheader()
            w.writerows(kld_rows)

        print(f"[PS] {variant} (max_tokens=140) ...", flush=True)
        base_url = "http://127.0.0.1:18088"
        with (RESULTS / "v1_5_ps_server.log").open("w", encoding="utf-8") as log_f:
            proc = subprocess.Popen(
                [
                    sbin, "-m", str(out_p), "-dev", "none", "-ngl", "0", "-t", "4",
                    "-fa", "off", "-c", "512", "-b", "256", "-ub", "128", "-np", "1",
                    "-lm", "mmap", "--no-warmup", "--host", "127.0.0.1", "--port", "18088",
                ],
                stdout=log_f, stderr=subprocess.STDOUT,
            )
            try:
                if not ep.wait_for_server(base_url, proc, 90):
                    print("  server failed to start", flush=True)
                    continue
                passed = 0
                items: list[dict] = []
                speeds: list[float] = []
                for pid, prompt, checker in ep.PROBLEMS:
                    res = ep.query_server(base_url, prompt, 140)
                    okp, note = checker(res["output"])
                    if okp:
                        passed += 1
                    if res["gen_tok_s"] is not None:
                        speeds.append(res["gen_tok_s"])
                    print(f"  [{'PASS' if okp else 'FAIL'}] {pid:<24} ({res['elapsed_s']:5.2f}s) | {note}", flush=True)
                    items.append({
                        "prompt_id": pid, "passed": okp, "check_note": note,
                        "elapsed_s": res["elapsed_s"], "tokens": res["tokens"],
                        "gen_tok_s": res["gen_tok_s"], "output": res["output"],
                    })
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

        ps_sorted = sorted(ps_models, key=lambda x: x["size_mib"], reverse=True)
        payload = {
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "threads": 4, "ctx_size": 512, "max_tokens": 140,
            "models": ps_sorted,
        }
        PS_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        write_ps_md(payload)

    print(f"\nDONE! Saved {KLD_CSV}, {PS_JSON}, {PS_MD}")


if __name__ == "__main__":
    main()
