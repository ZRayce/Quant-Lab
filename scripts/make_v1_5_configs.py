"""Generate QuantLab v1.5 tuned SwiGLU config from v1.3 winner + v1.4 X-ray insight.

v1.3-surg-swiglu-d2s-g2xs (527.36 MiB, 655.2 MiB RAM, 5/8 held-out, 3/8 PS) was our
strongest ultra-tiny model. v1.4 proved q6_K monsters starved calm layers at 527 MiB,
while blk.0.ffn_down has only 125.59 energy vs 50,089.82 in blk.1 and 78,267.82 in blk.26.

v1_5_swiglu_517m keeps the exact balanced calm floor (d=iq2_s, gu=iq2_xs) and attn
protection (iq4_xs / attn_v=q5_K), trims token_embd q3_K -> iq3_xxs (like v1.4's
#1 RAM winner), and drops calm blk.0 ffn_down/gu down to match the middle zone while
keeping true super-weight layers (blk.1, blk.2, blk.26, blk.27) guarded at iq3_s/iq3_xxs.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG_DIR = ROOT / "configs"


def main() -> None:
    CFG_DIR.mkdir(parents=True, exist_ok=True)
    lines = ["token_embd.weight=iq3_xxs"]
    guarded = {1, 26, 27}
    for i in range(28):
        lines += [
            f"blk.{i}.attn_q.weight=iq4_xs",
            f"blk.{i}.attn_k.weight=iq4_xs",
            f"blk.{i}.attn_v.weight=q5_K",
            f"blk.{i}.attn_output.weight=iq4_xs",
        ]
        if i in guarded:
            gu, dn = "iq3_xxs", "iq3_s"
        elif i == 2:
            # #2 outlier kurtosis (2,198) and energy (36,531), lighter guard than q6_K
            gu, dn = "iq2_xs", "iq3_xxs"
        else:
            # Balanced calm floor including low-energy blk.0 (125.59)
            gu, dn = "iq2_xs", "iq2_s"
        lines += [
            f"blk.{i}.ffn_gate.weight={gu}",
            f"blk.{i}.ffn_up.weight={gu}",
            f"blk.{i}.ffn_down.weight={dn}",
        ]
    out = CFG_DIR / "v1_5_swiglu_517m.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out.name} ({len(lines)} overrides)")


if __name__ == "__main__":
    main()
