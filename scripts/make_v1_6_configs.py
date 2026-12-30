"""Generate QuantLab v1.6 asymmetric SwiGLU configs informed by v1.5 Pareto solver.

v1.5 revealed two facts:
1) Token embeddings must stay >= iq3_xxs (dropping to q2_0 explodes KLD 10.9x).
2) ffn_gate tolerates ~0.5 BPW less than ffn_up (and ~0.6-0.9 BPW less than ffn_down).

This writes v1_6_asym_495m.txt: tests explicit asymmetric ffn_gate compression
(ffn_gate << ffn_up <= ffn_down) while pinning token_embd=iq3_s and protecting
attn_output/attn_v + blk.1,2,26,27 super-weights.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "configs"


def main() -> None:
    CFG.mkdir(parents=True, exist_ok=True)
    lines = ["token_embd.weight=iq3_s"]
    for i in range(28):
        if i in {1, 2, 26, 27}:
            # Guarded super-weight layers: keep gate low (v1.5 proved gate tolerates 1.56-2.06 bpw!)
            lines += [
                f"blk.{i}.attn_q.weight=iq3_xxs",
                f"blk.{i}.attn_k.weight=iq3_xxs",
                f"blk.{i}.attn_v.weight=iq3_s",
                f"blk.{i}.attn_output.weight=iq3_s",
                f"blk.{i}.ffn_gate.weight=iq1_s",
                f"blk.{i}.ffn_up.weight=iq3_xxs",
                f"blk.{i}.ffn_down.weight=iq3_xxs",
            ]
        elif i == 0:
            lines += [
                f"blk.{i}.attn_q.weight=iq3_xxs",
                f"blk.{i}.attn_k.weight=iq3_xxs",
                f"blk.{i}.attn_v.weight=iq3_xxs",
                f"blk.{i}.attn_output.weight=iq3_xxs",
                f"blk.{i}.ffn_gate.weight=iq2_xxs",
                f"blk.{i}.ffn_up.weight=iq2_s",
                f"blk.{i}.ffn_down.weight=iq2_s",
            ]
        else:
            lines += [
                f"blk.{i}.attn_q.weight=iq3_xxs",
                f"blk.{i}.attn_k.weight=iq3_xxs",
                f"blk.{i}.attn_v.weight=iq3_s",
                f"blk.{i}.attn_output.weight=iq3_s",
                f"blk.{i}.ffn_gate.weight=iq2_xxs",
                f"blk.{i}.ffn_up.weight=iq2_xs",
                f"blk.{i}.ffn_down.weight=iq2_s",
            ]
    out = CFG / "v1_6_asym_495m.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out.name} ({len(lines)} overrides)")


if __name__ == "__main__":
    main()
