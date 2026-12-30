"""Generate leak-free On-Policy Self-Calibration corpus using Qwen2.5-1.5B-Instruct-f16.

Hypothesis (Phase 2 of QuantLab v1.7):
External calibration text (WikiText / hand-typed snippets) activates regions of the model
that differ from what the F16 instruct model actually writes itself during inference.
Sampling F16's own greedy responses across diverse, completely disjoint prompts (math,
Python, C, JSON, tool calls, summaries, reasoning, prose) and mixing them with
data/calib_wiki_train.txt creates an on-policy importance matrix tailored to real usage.

NEVER reads data/eval_corpus.txt or any prompt from v1.1-v1.6 evaluation suites.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import verify_models as vm

BASE = ROOT / "models" / "qwen-1.5b-Q8_0.gguf"  # Near-lossless proxy (KLD 0.0022, 98.43% top-1 vs F16); F16 thrashed 8 GB RAM (>240s/prompt)
if not BASE.exists():
    BASE = ROOT / "models_archive" / "qwen-1.5b-Q8_0.gguf"
WIKI_TRAIN = ROOT / "data" / "calib_wiki_train.txt"
OUT_TXT = ROOT / "data" / "calib_onpolicy_v1_7.txt"

# 28 fresh, leak-free calibration prompts spanning every practical capability domain
PROMPTS = [
    ("You are a concise assistant.", "Explain how a hash map achieves O(1) average lookup time in 3 sentences."),
    ("You are a concise assistant.", "Write a Python function `fibonacci(n)` that returns the first n Fibonacci numbers."),
    ("You are a concise assistant.", "Return raw JSON with keys service, host, port (int), tls (bool) for: redis on cache.internal port 6379 without TLS."),
    ("You are a concise assistant.", "A farmer has 6 rows of 14 tomato plants and loses 9 plants to frost. How many remain? Show steps."),
    ("You are a concise assistant.", "Solve 9t - 12 = 51 step by step."),
    ("You are a concise assistant.", "In C, why should you check the return value of malloc before dereferencing it?"),
    ("You are a concise assistant.", "List 4 practical ways to reduce memory usage in a Python data pipeline as bullet points."),
    ("You are a concise assistant.", "What is the difference between a process and a thread? Keep it simple."),
    ("You are a concise assistant.", "Write a short SQL query that finds the top 5 customers by total order amount from `orders(customer_id, amount)`."),
    ("You are a concise assistant.", "Return raw JSON array of objects with keys name and score for: Ana got 92, Ben got 85, Carlos got 88."),
    ("You are a concise assistant.", "A store sells tea boxes at $5 each and kettles at $22 each. Compute total cost for 4 boxes and 1 kettle."),
    ("You are a concise assistant.", "Explain what HTTPS certificates verify and why browsers warn when they expire."),
    ("You are a concise assistant.", "Write a Python function `word_counts(text)` returning a lowercase frequency dict."),
    ("You are a concise assistant.", "If all pines are evergreens and tree M is a pine, is tree M an evergreen? Explain briefly."),
    ("You are a concise assistant.", "Next number in 4, 8, 16, 32, 64, ? Explain the rule."),
    ("You are a concise assistant.", "Summarize why version control branches help teams collaborate without overwriting work."),
    ("You are a concise assistant.", "Explain why dividing integers by floating-point zero behaves differently in IEEE 754 floats vs Python."),
    ("You are a concise assistant.", "If you do not know the answer, say I don't know. What brand of notebook sits on Dr. Tan's shelf?"),
    ("You are a concise assistant.", "Convert this sentence to polite professional wording: 'Your report is late, send it ASAP.'"),
    ("You are a concise assistant.", "Explain how virtual memory paging lets an 8 GB laptop open more apps than fit in physical RAM."),
    ("You are a concise assistant.", "Write a tiny bash command to find all `.log` files larger than 10 MB under `/var/log`."),
    ("You are a concise assistant.", "What happens when a TCP packet is dropped on the network? Keep it under 90 words."),
    ("You are a concise assistant.", "Given budget 80, chair 35, lamp 19, mat 14, return raw JSON with keys total (int), left (int), ok (bool)."),
    ("You are a concise assistant.", "Explain what a unit test catches that manual spot-checking often misses."),
]


def query(url: str, sys_msg: str, user_msg: str) -> str:
    payload = {
        "model": "local-model",
        "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": user_msg}],
        "temperature": 0.0,
        "seed": 42,
        "max_tokens": 140,
    }
    req = urllib.request.Request(
        f"{url}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=240) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def main() -> None:
    sbin = vm.find_binary("llama-server.exe")
    url = "http://127.0.0.1:18094"
    log_p = ROOT / "results" / "v1_7_onpolicy_server.log"

    blocks: list[str] = []
    with log_p.open("w", encoding="utf-8") as lf:
        proc = subprocess.Popen(
            [
                sbin, "-m", str(BASE), "-dev", "none", "-ngl", "0", "-t", "4",
                "-fa", "off", "-c", "512", "-b", "128", "-ub", "64", "-np", "1",
                "-lm", "mmap", "--no-warmup", "--host", "127.0.0.1", "--port", "18094",
            ],
            stdout=lf, stderr=subprocess.STDOUT,
        )
        try:
            if not vm.wait_for_server(url, proc, 120):
                raise RuntimeError("Q8_0 proxy server failed to start")
            for idx, (sm, um) in enumerate(PROMPTS, 1):
                t0 = time.time()
                ans = query(url, sm, um)
                dt = time.time() - t0
                print(f"[{idx:02d}/{len(PROMPTS)}] {dt:5.1f}s | {len(ans):4d} chars | {um[:48]}...", flush=True)
                blocks.append(
                    f"<|im_start|>system\n{sm}<|im_end|>\n"
                    f"<|im_start|>user\n{um}<|im_end|>\n"
                    f"<|im_start|>assistant\n{ans}<|im_end|>\n\n"
                )
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()
                proc.wait(timeout=5)

    # Interleave F16 on-policy trajectories with distinct WikiText-2 train paragraphs (~65% on-policy / 35% prose)
    wiki_text = WIKI_TRAIN.read_text(encoding="utf-8", errors="replace")
    paras = [p.strip() for p in wiki_text.split("\n") if len(p.strip()) > 260]
    out_parts: list[str] = []
    pi = 0
    for i in range(0, len(blocks), 2):
        out_parts.append("".join(blocks[i : i + 2]))
        if pi < len(paras):
            out_parts.append(paras[pi] + "\n\n")
            pi += 1
    out_parts.append("\n\n".join(paras[pi : pi + 25]) + "\n")
    full = "".join(out_parts)
    OUT_TXT.write_text(full, encoding="utf-8")
    print(f"\nWrote {OUT_TXT} ({OUT_TXT.stat().st_size:,} bytes, ~{OUT_TXT.stat().st_size // 2048} chunks of 512 tok)")


if __name__ == "__main__":
    main()
