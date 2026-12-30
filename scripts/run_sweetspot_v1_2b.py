"""QuantLab v1.2b: Test the 638-741 MiB gap with IQ3_M-embq4 and IQ3_XS."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eval_kld_v1_2 as ek
import eval_problem_solving as ep
import verify_models as vm

MODELS = ROOT / "models"
BASE = MODELS / "Qwen2.5-1.5B-Instruct-f16.gguf"
IM = MODELS / "qwen-1.5b-imatrix.gguf"
WINGET = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet"


def main() -> None:
    qbin = str(next(WINGET.rglob("llama-quantize.exe")))
    pbin = str(next(WINGET.rglob("llama-perplexity.exe")))
    sbin = str(next(WINGET.rglob("llama-server.exe")))

    jobs = [
        ("IQ3_M-embq4-imatrix", "qwen-1.5b-IQ3_M-embq4-imatrix.gguf", ["--imatrix", str(IM), "--token-embedding-type", "q4_K", str(BASE), "{OUT}", "IQ3_M", "4"]),
        ("IQ3_XS-imatrix", "qwen-1.5b-IQ3_XS-imatrix.gguf", ["--imatrix", str(IM), str(BASE), "{OUT}", "IQ3_XS", "4"]),
    ]

    ps_results: list[dict] = []
    kld_rows: list[dict] = []
    qlog_rows: list[list] = []

    for variant, fn, tpl in jobs:
        out_p = MODELS / fn
        if not out_p.exists():
            print(f"[BUILD] {variant} ...", flush=True)
            t0 = time.time()
            r = subprocess.run([qbin] + [a.replace("{OUT}", str(out_p)) for a in tpl], capture_output=True, text=True, encoding="utf-8", errors="replace")
            dt = round(time.time() - t0, 1)
            if r.returncode != 0 or not out_p.exists():
                print(f"  FAIL rc={r.returncode} ({dt}s)", flush=True)
                continue
            sz = out_p.stat().st_size
            print(f"  OK {sz / 1048576:.2f} MiB ({sz:,} B) in {dt}s", flush=True)
            qlog_rows.append([variant, fn, sz, round(sz / 1048576, 2), "", dt, "ok"])
        else:
            sz = out_p.stat().st_size
            print(f"[SKIP BUILD] {variant} exists ({sz / 1048576:.2f} MiB)", flush=True)

        print(f"[KLD] {variant} ...", flush=True)
        t0 = time.time()
        r = subprocess.run(
            [
                pbin, "-m", str(out_p), "-f", str(ROOT / "data" / "eval_corpus.txt"),
                "-dev", "none", "-ngl", "0", "-t", "4", "-c", "512", "--chunks", "2",
                "--kl-divergence", "--kl-divergence-base", str(ROOT / "results" / "f16_base.kld"),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        dt = round(time.time() - t0, 1)
        comb = (r.stdout or "") + "\n" + (r.stderr or "")
        (ROOT / "results" / "kld_v1_2_logs" / f"{variant}.log").write_text(comb, encoding="utf-8")
        ok, findings = vm.inspect_perplexity_output(comb, r.returncode)
        m = ek.parse_metrics(comb)
        print(
            f"  KLD [{ok}] PPL={m['ppl_q']} | KLD={m['mean_kld']} +/- {m['kld_std']} "
            f"| top={m['same_top_p_pct']}% | worst_dp={m['worst_delta_p_pct']}% ({dt}s)",
            flush=True,
        )
        kld_rows.append({
            "variant": variant, "filename": fn,
            "size_bytes": out_p.stat().st_size, "size_mib": round(out_p.stat().st_size / 1048576, 2),
            "status": "ok" if ok else "check_failed", "check_findings": "; ".join(findings),
            "elapsed_s": dt, **m,
        })

        print(f"[PS] {variant} ...", flush=True)
        base_url = "http://127.0.0.1:18083"
        with (ROOT / "results" / "ps_server_last.log").open("w", encoding="utf-8") as log_f:
            proc = subprocess.Popen(
                [
                    sbin, "-m", str(out_p), "-dev", "none", "-ngl", "0", "-t", "4",
                    "-fa", "off", "-c", "512", "-b", "256", "-ub", "128", "-np", "1",
                    "-lm", "mmap", "--no-warmup", "--host", "127.0.0.1", "--port", "18083",
                ],
                stdout=log_f, stderr=subprocess.STDOUT,
            )
            try:
                if not ep.wait_for_server(base_url, proc, 90):
                    print("  server start failed", flush=True)
                    continue
                passed = 0
                items: list[dict] = []
                speeds: list[float] = []
                for pid, prompt, checker in ep.PROBLEMS:
                    res = ep.query_server(base_url, prompt, 110)
                    okp, note = checker(res["output"])
                    if okp:
                        passed += 1
                    if res["gen_tok_s"] is not None:
                        speeds.append(res["gen_tok_s"])
                    tag = "PASS" if okp else "FAIL"
                    print(f"  [{tag}] {pid:<24} ({res['elapsed_s']:5.2f}s) | {note}", flush=True)
                    items.append({
                        "prompt_id": pid, "passed": okp, "check_note": note,
                        "elapsed_s": res["elapsed_s"], "tokens": res["tokens"],
                        "gen_tok_s": res["gen_tok_s"], "output": res["output"],
                    })
                avg_tps = round(sum(speeds) / len(speeds), 2) if speeds else None
                st_note = ep.looks_coherent(items)
                print(f"  => Strict: {passed}/8 | {st_note} | Avg gen: {avg_tps} tok/s", flush=True)
                ps_results.append({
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

    # Merge into quantize_v1_2_log.csv
    if qlog_rows:
        ql_csv = ROOT / "results" / "data/quantize_v1_2_log.csv"
        with ql_csv.open("r", encoding="utf-8", newline="") as f:
            existing_ql = list(csv.reader(f))
        seen = {row[0] for row in existing_ql[1:]}
        with ql_csv.open("a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            for row in qlog_rows:
                if row[0] not in seen:
                    w.writerow(row)

    # Merge into kld_summary_v1_2.csv
    kld_csv = ROOT / "results" / "data/kld_summary_v1_2.csv"
    with kld_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        existing = [row for row in reader if row["variant"] not in {x["variant"] for x in kld_rows}]
    with kld_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(existing + kld_rows)

    # Merge into problem_solving_results.json and report
    ps_json = ROOT / "results" / "data/problem_solving_results.json"
    ps_data = json.loads(ps_json.read_text(encoding="utf-8"))
    new_vars = {x["variant"] for x in ps_results}
    merged = [x for x in ps_data["models"] if x["variant"] not in new_vars] + ps_results
    merged.sort(key=lambda x: x["size_mib"], reverse=True)
    ps_data["models"] = merged
    ps_json.write_text(json.dumps(ps_data, indent=2) + "\n", encoding="utf-8")
    ep.write_report(ps_data)
    print("DONE merging sub-700 MiB sweet-spot results!")


if __name__ == "__main__":
    main()
