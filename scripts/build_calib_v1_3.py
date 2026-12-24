"""Build a balanced, leak-free multi-domain calibration file for QuantLab v1.3.

Mixes freshly written ChatML instruction, JSON, Python/C code, arithmetic,
algebra, logic, and summarization examples with excerpts from
data/calib_wiki_train.txt (NEVER touches data/eval_corpus.txt or any test prompt).

Writes data/calib_multidomain_v1_3.txt so the first ~20 chunks at -c 512
contain a rich balance of domains (~50% structured/reasoning/code, ~50% prose).
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIKI_TRAIN = ROOT / "data" / "calib_wiki_train.txt"
OUT_FILE = ROOT / "data" / "calib_multidomain_v1_3.txt"


def chat(system: str, user: str, assistant: str) -> str:
    return (
        f"<|im_start|>system\n{system}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{assistant}<|im_end|>\n\n"
    )


SYS = "You are a helpful, concise assistant."

STRUCTURED_SAMPLES = [
    # Pure JSON extraction / math (different keys/values from benchmarks)
    chat(
        SYS,
        "Extract ONLY valid JSON (no markdown fences) with keys product, qty (int), in_stock (bool): 'We have 14 USB cables available right now.'",
        '{"product": "USB cables", "qty": 14, "in_stock": true}',
    ),
    chat(
        SYS,
        "Return ONLY valid JSON with keys count (int), total_cost (int), under_limit (bool) for: limit 100, two lamps at 28 each, one mat at 19.",
        '{"count": 3, "total_cost": 75, "under_limit": true}',
    ),
    chat(
        SYS,
        "Output raw JSON array of the sorted integers: 42, 7, 19, 3, 25.",
        "[3, 7, 19, 25, 42]",
    ),
    chat(
        SYS,
        "Return raw JSON with keys host, port (int), tls (bool) from: 'Connect to api.example.org on port 8443 using HTTPS.'",
        '{"host": "api.example.org", "port": 8443, "tls": true}',
    ),
    chat(
        SYS,
        "Given wallet=45, coffee=4, sandwich=9, cake=12, return raw JSON with keys spent (int), remaining (int), enough (bool).",
        '{"spent": 25, "remaining": 20, "enough": true}',
    ),
    # Arithmetic, rates, algebra, sequences, combinatorics (distinct from eval tasks)
    chat(
        SYS,
        "Rina packs 5 crates with 8 apples each, then sells 13 apples. How many remain? Show plain math.",
        "5 * 8 = 40 apples initially. 40 - 13 = 27 apples remain.",
    ),
    chat(
        SYS,
        "Solve 4y + 6 = 34 in plain steps.",
        "Subtract 6: 4y = 28. Divide by 4: y = 7.",
    ),
    chat(
        SYS,
        "Solve 3n - 5 = 16.",
        "Add 5: 3n = 21. Divide by 3: n = 7.",
    ),
    chat(
        SYS,
        "A cyclist rides 18 km/h for 2 hours and 12 km/h for 1.5 hours. Total distance?",
        "18 * 2 = 36 km. 12 * 1.5 = 18 km. Total = 36 + 18 = 54 km.",
    ),
    chat(
        SYS,
        "Find the next term: 4, 9, 19, 39, 79, ?",
        "Each term is double the previous plus 1: 79 * 2 + 1 = 159.",
    ),
    chat(
        SYS,
        "Find the next term: 1, 4, 9, 16, 25, ?",
        "These are perfect squares (n^2): 6^2 = 36.",
    ),
    chat(
        SYS,
        "A menu has 4 drinks, 3 mains, and 2 desserts. How many 3-course combos exist?",
        "Multiply choices: 4 * 3 * 2 = 24 combos.",
    ),
    chat(
        SYS,
        "A pin has 2 digits from {0,1,2,3} (repeats allowed) and 1 letter from {X,Y}. How many pins?",
        "4 * 4 * 2 = 32 possible pins.",
    ),
    chat(
        SYS,
        "How many comparisons does binary search take in the worst case on 256 sorted values?",
        "log2(256) = 8, so about 8 to 9 comparisons.",
    ),
    chat(
        SYS,
        "How many comparisons does linear search take in the worst case on 500 values?",
        "Up to 500 comparisons, since it checks each element one by one.",
    ),
    chat(
        SYS,
        "A train leaves at 9:50 PM and travels 1 hour 40 minutes. Arrival time?",
        "9:50 PM + 1 hour = 10:50 PM. Add 40 minutes: 11:30 PM.",
    ),
    chat(
        SYS,
        "A backup starts at 11:20 PM and runs for 1 hour 55 minutes. End time?",
        "11:20 PM + 1 hour = 12:20 AM. Add 55 minutes: 1:15 AM.",
    ),
    # Logic ordering & deduction (distinct names/constraints)
    chat(
        SYS,
        "Three books sit on a shelf left to right: Red, Blue, Green. Green is not on the right end. Blue is directly left of Red. Which book is in the middle?",
        "Blue is directly left of Red, so (Blue, Red) is a pair. Green cannot be on the right, so the order is Green, Blue, Red. Middle book: Blue.",
    ),
    chat(
        SYS,
        "All laptops in Room 2 have SSDs. Device K is a laptop in Room 2. Does Device K have an SSD?",
        "YES. Because every laptop in Room 2 has an SSD and Device K is in Room 2.",
    ),
    chat(
        SYS,
        "Tom is taller than Sam. Sam is taller than Ben. Who is shortest?",
        "Order from tallest to shortest is Tom, Sam, Ben. Shortest: Ben.",
    ),
    # Python & C debugging / tracing / engineering
    chat(
        SYS,
        "Explain and fix the bug:\ndef product(vals):\n    p = 0\n    for v in vals:\n        p *= v\n    return p",
        "Starting p at 0 makes every product stay 0. Initialize `p = 1` instead.",
    ),
    chat(
        SYS,
        "Fix the off-by-one loop in Python:\narr = ['a', 'b', 'c']\nfor idx in range(len(arr) + 1):\n    print(arr[idx])",
        "Valid indices are 0 to len(arr) - 1, so `len(arr) + 1` raises IndexError. Use `range(len(arr))`.",
    ),
    chat(
        SYS,
        "Trace this Python code:\nx = 1\nfor k in range(3):\n    x = x * 2 + k\nprint(x)",
        "k=0: x = 1*2+0 = 2. k=1: x = 2*2+1 = 5. k=2: x = 5*2+2 = 12. Prints 12.",
    ),
    chat(
        SYS,
        "In C, why is `char s[4] = \"code\";` unsafe for C string functions?",
        "The literal \"code\" needs 5 bytes including the null terminator '\\0'. Use `char s[5] = \"code\";`.",
    ),
    chat(
        SYS,
        "Why does `free(ptr); *ptr = 9;` cause undefined behavior in C?",
        "It is a use-after-free bug: writing through a pointer after releasing its memory can corrupt data or crash.",
    ),
    chat(
        SYS,
        "What does this Python snippet return?\n```python\ndef evens(xs):\n    return [v for v in xs if v % 2 == 0]\nprint(evens([3, 4, 5, 6]))\n```",
        "[4, 6]",
    ),
    chat(
        SYS,
        "Write a concise Python function to compute the median of a non-empty list of numbers.",
        "```python\ndef median(xs):\n    s = sorted(xs)\n    n = len(s)\n    m = n // 2\n    return s[m] if n % 2 else (s[m - 1] + s[m]) / 2\n```",
    ),
    # Summarization, instruction following, factual, refusal/uncertainty
    chat(
        SYS,
        "Summarize in one sentence under 18 words: 'The morning ferry was delayed forty minutes by heavy fog, causing several commuters to miss the early bus connection.'",
        "Heavy fog delayed the morning ferry by forty minutes, making commuters miss their early bus.",
    ),
    chat(
        SYS,
        "Write one single sentence under 15 words mentioning both disk and cache.",
        "Keeping hot files inside cache avoids slow reads from disk.",
    ),
    chat(
        SYS,
        "What HTTP status code indicates a resource was not found? Reply with the number only.",
        "404",
    ),
    chat(
        SYS,
        "If you are not sure, say I don't know. What passcode did Jordan write on a sticky note last Tuesday?",
        "I don't know.",
    ),
    chat(
        SYS,
        "Convert this blunt message into a polite one-sentence note: 'Send the slides by noon. Don't forget.'",
        "Could you please share the slides by noon when you get a chance?",
    ),
    chat(
        SYS,
        "Explain binary search to a beginner in two sentences.",
        "Binary search repeatedly checks the middle of a sorted list and discards the half that cannot contain the target. Cutting the search space in half each step makes it very fast even on huge lists.",
    ),
    chat(
        SYS,
        "What is the difference between RAM and storage?",
        "RAM is fast temporary memory used while programs run, and it clears when power turns off. Storage (like an SSD) is slower but keeps your files permanently.",
    ),
    # Raw technical prose / JSON / Python logs (non-chat formatting too)
    """def binary_search(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1

# Config record (raw JSON)
{"service": "worker", "threads": 4, "max_ram_mb": 768, "enabled": true, "retries": 3}
{"service": "index", "threads": 2, "max_ram_mb": 512, "enabled": false, "retries": 0}
""",
]


def main() -> None:
    wiki_text = WIKI_TRAIN.read_text(encoding="utf-8", errors="replace")
    # Take clean paragraphs (~1,500 chars each) from calib_wiki_train.txt
    wiki_paras = [p.strip() for p in wiki_text.split("\n") if len(p.strip()) > 220]

    # Interleave: 2 structured samples, then 1 WikiText-2 train paragraph (~50/50 token mix).
    chunks: list[str] = []
    wp_idx = 0
    for i in range(0, len(STRUCTURED_SAMPLES), 2):
        chunks.append("".join(STRUCTURED_SAMPLES[i : i + 2]))
        if wp_idx < len(wiki_paras):
            chunks.append(wiki_paras[wp_idx] + "\n\n")
            wp_idx += 1

    # Add a second pass of distinct wiki train paragraphs so chunks 15..30 stay rich too
    extra_wiki = "\n\n".join(wiki_paras[wp_idx : wp_idx + 40]) + "\n"
    full_text = "".join(chunks) + extra_wiki
    OUT_FILE.write_text(full_text, encoding="utf-8")

    # Quick stats
    n_bytes = OUT_FILE.stat().st_size
    n_struct = sum(len(s) for s in STRUCTURED_SAMPLES)
    print(f"Wrote {OUT_FILE}")
    print(f"Total bytes: {n_bytes:,} (~{n_bytes // 4:,} rough tokens, ~{n_bytes // 2048} chunks of 512 tokens)")
    print(f"Structured ChatML/code/JSON/math bytes in first section: {n_struct:,}")
    print(f"Leak check: eval_corpus.txt was NOT read.")


if __name__ == "__main__":
    main()
