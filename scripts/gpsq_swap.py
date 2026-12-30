"""Reusable CLI: apply Gate-Priority SwiGLU Quantization (GPSQ) at zero extra bytes.

Reads either a `llama-quantize --target-size` build log OR an existing `--tensor-type-file`
config, swaps `blk.N.ffn_gate.weight` <-> `blk.N.ffn_up.weight` wherever `ffn_gate` was
assigned strictly fewer bits than `ffn_up` (or unconditionally with --swap-all), and writes
a drop-in `--tensor-type-file` config with identical byte size.

Discovered in QuantLab v1.7 (Qwen2.5-1.5B-Instruct, llama.cpp b13494):
  - Exact-byte 3-way permutation at 475.36 MiB (1,020 tokens):
    ffn_up=iq1_s beat ffn_gate=iq1_s by -15.34% KLD (-3.33 sigma) and
    beat ffn_down=iq1_s by -14.59% KLD (-3.14 sigma).
  - Swapping ffn_gate <-> ffn_up improved 5/5 models on 1,020-token KLD and Top-1 match.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

LOG_RE = re.compile(r"target_bpw_type:\s+(\S+)\s+[^\t]*\t\s*(\S+),\s+([\d.]+)\s+bpw")
BPW_ORDER = {
    "q1_0": 1.125, "iq1_s": 1.5625, "tq1_0": 1.69, "iq1_m": 1.75, "ptq1_0": 1.75,
    "iq2_xxs": 2.0625, "tq2_0": 2.0625, "q2_0": 2.25, "iq2_xs": 2.3125, "iq2_s": 2.5625,
    "q2_K": 2.625, "iq3_xxs": 3.0625, "iq3_xs": 3.3, "q3_K": 3.4375, "iq3_s": 3.4375,
    "iq4_xs": 4.25, "q4_0": 4.5, "iq4_nl": 4.5, "q4_K": 4.58, "q5_K": 5.33, "q6_K": 6.14, "q8_0": 8.5,
}


def load_assignments(path: Path) -> tuple[dict[str, str], dict[str, float]]:
    txt = path.read_text(encoding="utf-8", errors="replace")
    assigns: dict[str, str] = {}
    bpws: dict[str, float] = {}
    if "target_bpw_type:" in txt:
        for m in LOG_RE.finditer(txt):
            assigns[m.group(1)] = m.group(2)
            bpws[m.group(1)] = float(m.group(3))
    else:
        for ln in txt.splitlines():
            ln = ln.strip()
            if "=" in ln and not ln.startswith("#"):
                k, v = ln.split("=", 1)
                k, v = k.strip(), v.strip()
                assigns[k] = v
                bpws[k] = BPW_ORDER.get(v.lower(), 0.0)
    return assigns, bpws


def main() -> None:
    parser = argparse.ArgumentParser(description="Swap ffn_gate <-> ffn_up for zero-byte Gate-Priority SwiGLU Quantization.")
    parser.add_argument("--input", required=True, help="llama-quantize --target-size log OR existing tensor-type-file")
    parser.add_argument("--output", required=True, help="Output tensor-type-file path")
    parser.add_argument("--swap-all", action="store_true", help="Swap every gate/up pair even if gate already >= up")
    parser.add_argument(
        "--gate-types",
        default="",
        help="Surgical GPSQ mode: comma-separated ffn_gate types to rescue (e.g. 'iq1_s'). "
             "When set, leaves all other gate/up pairs untouched so llama-quantize keeps its "
             "default allocation above the 1-bit SiLU cliff.",
    )
    args = parser.parse_args()

    allowed_gate = {t.strip().lower() for t in args.gate_types.split(",") if t.strip()}

    assigns, bpws = load_assignments(Path(args.input))
    if not assigns:
        raise SystemExit(f"No tensor assignments found in {args.input}")

    out_d = dict(assigns)
    flipped = 0
    for k in list(assigns.keys()):
        if ".ffn_gate." in k:
            peer = k.replace(".ffn_gate.", ".ffn_up.")
            if peer in assigns and assigns[k] != assigns[peer]:
                if allowed_gate and assigns[k].lower() not in allowed_gate:
                    continue
                if args.swap_all or bpws.get(k, 0.0) < bpws.get(peer, 0.0):
                    out_d[k], out_d[peer] = assigns[peer], assigns[k]
                    flipped += 1

    out_p = Path(args.output)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text("\n".join(f"{k}={v}" for k, v in out_d.items()) + "\n", encoding="utf-8")
    mode = f"surgical={sorted(allowed_gate)}" if allowed_gate else ("swap-all" if args.swap_all else "all gate<up")
    print(f"Wrote {out_p} ({len(out_d)} tensors, {flipped} gate/up pairs flipped, mode={mode})")


if __name__ == "__main__":
    main()
