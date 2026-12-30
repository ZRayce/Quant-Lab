"""Tiny stdlib helper: force fence-free valid JSON from local llama-server.

Uses llama.cpp's OpenAI-compatible `response_format: {"type": "json_object"}`
(or an optional JSON schema) so even tiny 500-683 MiB models return raw parseable JSON
with zero markdown code fences.
"""

from __future__ import annotations

import argparse
import json
import urllib.request


def ask_json(url: str, prompt: str, max_tokens: int = 160, schema: dict | None = None) -> tuple[dict, str]:
    resp_fmt: dict = {"type": "json_object"}
    if schema is not None:
        resp_fmt = {"type": "json_schema", "json_schema": {"name": "output", "schema": schema, "strict": True}}

    payload = {
        "model": "local-model",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "seed": 42,
        "max_tokens": max_tokens,
        "response_format": resp_fmt,
    }
    req = urllib.request.Request(
        f"{url.rstrip('/')}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    raw = data["choices"][0]["message"]["content"]
    return json.loads(raw), raw


def main() -> None:
    parser = argparse.ArgumentParser(description="Query local llama-server with grammar-constrained JSON output.")
    parser.add_argument("--url", default="http://127.0.0.1:8080")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--max-tokens", type=int, default=160)
    args = parser.parse_args()

    obj, raw = ask_json(args.url, args.prompt, max_tokens=args.max_tokens)
    print(json.dumps(obj, indent=2))
    assert raw.strip().startswith("{"), f"Unexpected prefix: {raw[:20]!r}"


if __name__ == "__main__":
    main()
