import csv
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

MODELS_DIR = Path("models")
RESULTS_CSV = Path("results/data/quality_scores.csv")
DETAILS_JSON = Path("results/data/quality_details.json")
SERVER_LOG = Path("results/server_last.log")
HOST = "127.0.0.1"
PORT = 18080
BASE_URL = f"http://{HOST}:{PORT}"
THREADS = "4"

VARIANTS = [
    ("F16", MODELS_DIR / "Qwen2.5-1.5B-Instruct-f16.gguf"),
    ("Q8_0", MODELS_DIR / "qwen-1.5b-Q8_0.gguf"),
    ("Q5_K_M", MODELS_DIR / "qwen-1.5b-Q5_K_M.gguf"),
    ("Q4_K_M", MODELS_DIR / "qwen-1.5b-Q4_K_M.gguf"),
    ("Q3_K_M", MODELS_DIR / "qwen-1.5b-Q3_K_M.gguf"),
]


def find_llama_server() -> str:
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    winget_dir = Path(local_app_data) / "Microsoft" / "WinGet"
    if winget_dir.exists():
        matches = list(winget_dir.rglob("llama-server.exe"))
        if matches:
            return str(matches[0])
    return "llama-server"


def check_json_profile(text: str) -> bool:
    try:
        obj = json.loads(text.strip())
    except json.JSONDecodeError:
        return False
    return (
        isinstance(obj, dict)
        and obj.get("name") == "Marco"
        and obj.get("age") == 22
        and obj.get("city") == "Tokyo"
    )


def check_json_langs(text: str) -> bool:
    try:
        arr = json.loads(text.strip())
    except json.JSONDecodeError:
        return False
    return arr == ["Python", "C", "Rust"]


def check_c_pointer(text: str) -> bool:
    low = text.lower()
    keywords = ("uninitialized", "wild pointer", "garbage", "random address", "undefined behavior", "not point to valid")
    return any(k in low for k in keywords)


def check_last_int(expected: str):
    def _checker(text: str) -> bool:
        nums = re.findall(r"-?\d+", text)
        return bool(nums) and nums[-1] == expected
    return _checker


def check_python_index(text: str) -> bool:
    low = text.lower()
    return ("indexerror" in low or "out of range" in low) and "range(len(nums))" in low.replace(" ", "").lower().replace("range(len(nums))", "range(len(nums))")


def check_exact_word(expected: str):
    def _checker(text: str) -> bool:
        return text.strip().upper().rstrip(".!") == expected
    return _checker


def check_quant_sentence(text: str) -> bool:
    cleaned = text.strip()
    words = cleaned.split()
    low = cleaned.lower()
    return ("bits" in low) and ("weights" in low) and (1 <= len(words) <= 20)


def check_contains_code(code: str):
    def _checker(text: str) -> bool:
        return bool(re.search(rf"\b{re.escape(code)}\b", text))
    return _checker


TESTS = [
    (
        "json_object",
        "Extract the fields as ONLY a valid JSON object (no markdown fences, no extra text) with keys name, age (integer), city: 'Marco is 22 years old and lives in Tokyo.'",
        check_json_profile,
    ),
    (
        "json_array",
        "Return ONLY a valid JSON array (no markdown fences, no extra text) of these programming languages in order: Python, C, Rust.",
        check_json_langs,
    ),
    (
        "c_pointer_bug",
        "In one sentence, explain why `int *p; *p = 5;` causes a crash or bug in C.",
        check_c_pointer,
    ),
    (
        "c_null_terminator",
        "What is the minimum char array size needed to store the string \"hello\" in C? Reply with only the integer.",
        check_last_int("6"),
    ),
    (
        "python_off_by_one",
        "In one sentence, name the error raised by `nums = [10, 20, 30]; [nums[i] for i in range(len(nums) + 1)]` and give the corrected `range(...)` call.",
        lambda t: ("indexerror" in t.lower() or "out of range" in t.lower()) and "range(len(nums))" in t.lower().replace(" ", ""),
    ),
    (
        "order_of_ops",
        "Calculate `(15 + 9) / 3 * 2 - 4`. Reply with only the final integer.",
        check_last_int("12"),
    ),
    (
        "logic_compliance",
        "Rule: Every production server must have a backup. Fact: Node B is a production server and has no backup. Is Node B compliant? Reply with only YES or NO.",
        check_exact_word("NO"),
    ),
    (
        "constrained_sentence",
        "Write one sentence defining model quantization using at most 20 words. Include both exact words: bits and weights.",
        check_quant_sentence,
    ),
    (
        "http_created",
        "Which HTTP status code means a request succeeded and created a new resource? Reply with only the 3-digit code.",
        check_contains_code("201"),
    ),
    (
        "log_extraction",
        "From this log line, reply with ONLY the error code value: `2026-12-21T03:14:09Z [ERROR] code=E_TIMEOUT user=dev01 ms=450`",
        lambda t: t.strip().strip("`") == "E_TIMEOUT",
    ),
]


def wait_for_server(proc: subprocess.Popen, timeout_s: int = 90) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(f"{BASE_URL}/health", timeout=2) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def query_server(prompt: str) -> str:
    payload = {
        "model": "local-model",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "seed": 42,
        "max_tokens": 96,
    }
    req = urllib.request.Request(
        f"{BASE_URL}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def evaluate_model(server_bin: str, fmt: str, model_path: Path) -> tuple[int, list[dict]]:
    cmd = [
        server_bin,
        "-m", str(model_path),
        "-dev", "none",
        "-ngl", "0",
        "-t", THREADS,
        "-c", "2048",
        "--host", HOST,
        "--port", str(PORT),
    ]
    SERVER_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SERVER_LOG.open("w", encoding="utf-8") as log_file:
        proc = subprocess.Popen(cmd, stdout=log_file, stderr=subprocess.STDOUT)
        try:
            if not wait_for_server(proc):
                raise RuntimeError(f"llama-server failed to start for {fmt}. Check {SERVER_LOG}")

            passed = 0
            details: list[dict] = []
            for name, prompt, checker in TESTS:
                t0 = time.time()
                output = query_server(prompt)
                elapsed = round(time.time() - t0, 2)
                ok = bool(checker(output))
                if ok:
                    passed += 1
                status = "PASS" if ok else "FAIL"
                preview = output.replace("\n", " ")[:90]
                print(f"  [{status}] {name:<22} ({elapsed:5.2f}s) -> {preview}")
                details.append({
                    "format": fmt,
                    "test": name,
                    "passed": ok,
                    "elapsed_s": elapsed,
                    "output": output,
                })
            return passed, details
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def main() -> None:
    server_bin = find_llama_server()
    print(f"Using llama-server: {server_bin}\n")

    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    all_details: list[dict] = []
    summary: list[tuple[str, float, str]] = []

    with RESULTS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["model", "quant_format", "file_size_mb", "passed", "total", "pass_rate"])

        for fmt, path in VARIANTS:
            if not path.exists():
                print(f"[SKIP] {fmt} not found at {path}")
                continue

            size_mb = round(path.stat().st_size / (1024 * 1024), 1)
            print(f"Evaluating {fmt} ({size_mb} MB)...", flush=True)
            try:
                passed, details = evaluate_model(server_bin, fmt, path)
                rate = f"{passed}/{len(TESTS)}"
                print(f"  => Score: {rate}\n")
                writer.writerow(["Qwen2.5-1.5B-Instruct", fmt, size_mb, passed, len(TESTS), rate])
                summary.append((fmt, size_mb, rate))
                all_details.extend(details)
            except Exception as e:
                print(f"  [ERROR] {fmt}: {e}\n")
                summary.append((fmt, size_mb, "ERR"))

    DETAILS_JSON.write_text(json.dumps(all_details, indent=2), encoding="utf-8")
    print(f"Saved summary to {RESULTS_CSV}")
    print(f"Saved full outputs to {DETAILS_JSON}\n")
    print("| Format | Size (MB) | Pass Rate |")
    print("| --- | ---: | ---: |")
    for fmt, size_mb, rate in summary:
        print(f"| {fmt} | {size_mb} | {rate} |")


if __name__ == "__main__":
    main()