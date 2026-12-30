"""Run the v1.1 8-prompt smoke test on top v1.3 surgical models without overwriting v1.1 outputs."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import verify_models as vm

TARGETS = [
    ("v1.3-IQ3_M-embq4", "qwen-1.5b-v1.3-IQ3_M-embq4.gguf"),
    ("v1.3-IQ3_M-embq3", "qwen-1.5b-v1.3-IQ3_M-embq3.gguf"),
    ("v1.3-surg-iq3xxs-attnQ4", "qwen-1.5b-v1.3-surg-iq3xxs-attnQ4.gguf"),
    ("v1.3-surg-swiglu-d2s-g2xs", "qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf"),
]


def main() -> None:
    sbin = vm.find_binary("llama-server.exe")
    evaluated: list[dict] = []
    url = "http://127.0.0.1:18085"
    server_log = ROOT / "results" / "v1_3_smoke_server.log"

    for variant, fn in TARGETS:
        mp = ROOT / "models" / fn
        sz = round(mp.stat().st_size / 1048576, 2)
        print(f"Testing {variant} ({sz:.2f} MiB) ...", flush=True)
        with server_log.open("w", encoding="utf-8") as lf:
            proc = subprocess.Popen(
                [
                    sbin, "-m", str(mp), "-dev", "none", "-ngl", "0", "-t", "4",
                    "-fa", "off", "-c", "512", "-b", "256", "-ub", "128", "-np", "1",
                    "-lm", "mmap", "--no-warmup", "--host", "127.0.0.1", "--port", "18085",
                ],
                stdout=lf, stderr=subprocess.STDOUT,
            )
            try:
                if not vm.wait_for_server(url, proc, 90):
                    raise RuntimeError(f"failed to start {variant}")
                entry = vm.run_prompts_on_url(url, variant, max_tokens=128)
                entry["filename"] = fn
                entry["size_mib"] = sz
                evaluated.append(entry)
                print(f"  => Passed {entry['passed']}/{entry['total']} | Avg gen: {entry['avg_gen_tok_s']} tok/s\n", flush=True)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except Exception:
                    proc.kill()
                    proc.wait(timeout=5)

    payload = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "threads": 4, "ctx_size": 512, "max_tokens": 128,
        "models": evaluated,
    }
    out_json = ROOT / "results" / "data/v1_3_smoke_test.json"
    out_md = ROOT / "results" / "reports/v1_3_smoke_test_report.md"
    out_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# QuantLab v1.3 Practical Smoke Test Report",
        "",
        f"Generated: `{payload['generated_utc']}`",
        "Settings: `temperature=0.0`, `seed=42`, `max_tokens=128`, `ctx=512`, CPU-only (`-dev none -ngl 0 -t 4 -fa off -np 1 -lm mmap --no-warmup`).",
        "",
        "## Summary Table",
        "",
        "| Model | File Size (MiB) | Passed (8 prompts) | Avg Gen (tok/s) |",
        "| --- | ---: | ---: | ---: |",
    ]
    for m in evaluated:
        lines.append(f"| `{m['variant']}` | {m['size_mib']:.2f} | {m['passed']}/{m['total']} | {m['avg_gen_tok_s']:.2f} |")
    lines += ["", "## Side-by-Side Outputs by Prompt", ""]
    for idx, (pid, ptext, _) in enumerate(vm.PROMPTS):
        lines += [f"### {idx + 1}. `{pid}`", f"> {ptext}", "", "| Model | Status | Note | Reply |", "| --- | --- | --- | --- |"]
        for m in evaluated:
            r = m["results"][idx]
            rep = r["output"].strip().replace("\n", " <br> ").replace("|", "\\|")
            note = r["check_note"].replace("|", "\\|")
            lines.append(f"| `{m['variant']}` | {'PASS' if r['passed'] else 'FAIL'} | {note} | {rep} |")
        lines.append("")
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved {out_json} and {out_md}")


if __name__ == "__main__":
    main()
