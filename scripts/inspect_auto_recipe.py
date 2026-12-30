"""Parse llama-quantize --target-size build logs and summarize chosen tensor types."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGS = ROOT / "results" / "v1_5_build_logs"
OUT_MD = ROOT / "results" / "reports/v1_5_auto_recipes.md"

LINE_RE = re.compile(
    r"target_bpw_type:\s+(\S+)\s+[^\t]*\t\s*(\S+),\s+([\d.]+)\s+bpw,\s*error:\s*([\d.]+)"
)
INTEREST = [
    "token_embd.weight",
    "blk.0.ffn_down.weight",
    "blk.0.ffn_gate.weight",
    "blk.0.ffn_up.weight",
    "blk.1.ffn_down.weight",
    "blk.1.ffn_gate.weight",
    "blk.1.ffn_up.weight",
    "blk.2.ffn_down.weight",
    "blk.2.ffn_gate.weight",
    "blk.2.ffn_up.weight",
    "blk.9.ffn_down.weight",
    "blk.9.ffn_gate.weight",
    "blk.9.ffn_up.weight",
    "blk.13.ffn_down.weight",
    "blk.13.ffn_gate.weight",
    "blk.13.ffn_up.weight",
    "blk.24.ffn_down.weight",
    "blk.26.ffn_down.weight",
    "blk.27.ffn_down.weight",
    "blk.27.attn_v.weight",
    "blk.27.attn_output.weight",
]


def avg_bpw(entries: list[tuple[str, str, float, float]], pred) -> str:
    vals = [b for n, _, b, _ in entries if pred(n)]
    return f"{sum(vals) / len(vals):.2f}" if vals else "n/a"


def main() -> None:
    lines = [
        "# QuantLab v1.5: Tensor Allocations Chosen by `llama-quantize --target-size`",
        "",
        "Parsed from `results/v1_5_build_logs/v1.5-auto-*.log` (`--target-scoring estimated`, shared `data/v1_5_target_state.bin`, `qwen-1.5b-imatrix-v1.3.gguf`).",
        "",
        "## Average BPW by Tensor Role (Shows Why Optimizer Beat Hand-Guessed Rules)",
        "",
        "| Model | File Size (MiB) | `token_embd` | `ffn_down` | `ffn_up` | `ffn_gate` | `attn_q/k` | `attn_v` | `attn_output` |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    per_model_sections: list[str] = []
    for p in sorted(LOGS.glob("v1.5-auto-*.log"), reverse=True):
        txt = p.read_text(encoding="utf-8", errors="replace")
        entries: list[tuple[str, str, float, float]] = []
        counts: Counter[str] = Counter()
        picks: dict[str, tuple[str, float, float]] = {}
        for m in LINE_RE.finditer(txt):
            tname, qtype, bpw, err = m.group(1), m.group(2), float(m.group(3)), float(m.group(4))
            entries.append((tname, qtype, bpw, err))
            counts[qtype] += 1
            picks[tname] = (qtype, bpw, err)

        mbpw = re.search(r"quant size\s*=\s*([\d.]+)\s*MiB\s*\(\s*([\d.]+)\s*BPW\)", txt)
        sz_str = f"{mbpw.group(1)} MiB ({mbpw.group(2)} BPW)" if mbpw else "unknown"
        f_sz = re.search(r"file size\s+([\d.]+)\s+MiB", txt)
        fsz = f_sz.group(1) if f_sz else "n/a"

        lines.append(
            f"| `{p.stem}` | {fsz} | "
            f"{avg_bpw(entries, lambda n: n == 'token_embd.weight')} | "
            f"{avg_bpw(entries, lambda n: n.endswith('.ffn_down.weight'))} | "
            f"{avg_bpw(entries, lambda n: n.endswith('.ffn_up.weight'))} | "
            f"{avg_bpw(entries, lambda n: n.endswith('.ffn_gate.weight'))} | "
            f"{avg_bpw(entries, lambda n: n.endswith('.attn_q.weight') or n.endswith('.attn_k.weight'))} | "
            f"{avg_bpw(entries, lambda n: n.endswith('.attn_v.weight'))} | "
            f"{avg_bpw(entries, lambda n: n.endswith('.attn_output.weight'))} |"
        )

        per_model_sections.append(f"## `{p.stem}` (quant payload {sz_str})")
        per_model_sections.append("")
        per_model_sections.append("Type counts across 197 tensors: " + ", ".join(f"`{k}`: {v}" for k, v in counts.most_common()))
        per_model_sections.append("")
        per_model_sections.append("| Tensor | Chosen Type | BPW | Est. Error |")
        per_model_sections.append("| --- | :---: | ---: | ---: |")
        for k in INTEREST:
            if k in picks:
                qt, bp, er = picks[k]
                per_model_sections.append(f"| `{k}` | `{qt}` | {bp:.4f} | {er:.2f} |")
        per_model_sections.append("")

    lines.append("")
    lines.extend(per_model_sections)
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_MD}")


if __name__ == "__main__":
    main()
