"""Generate data-driven v1.4 X-ray super-weight tensor recipes for Qwen2.5-1.5B-Instruct.

Informed directly by results/reports/imatrix_v1_3_stats.txt (llama-imatrix --show-statistics):
- Monster outlier ffn_down tensors (super-weights):
    blk.1.ffn_down  (Kurt 5054.68, E[A^2] 50089.82, H Norm  8.11%)
    blk.24.ffn_down (Kurt 3561.21, E[A^2]  1933.26, H Norm 86.42%)
    blk.2.ffn_down  (Kurt 2198.35, E[A^2] 36531.26, H Norm 16.03%)
    blk.26.ffn_down (Kurt  903.31, E[A^2] 78267.82, H Norm 16.98%)
    blk.27.ffn_down (Kurt  605.71, E[A^2] 23418.31, H Norm 55.63%)
- Late transition zone: blk.21..25 (CosSim drops 0.83 -> 0.72, E[A^2] rises)
- Calm middle zone: blk.7..18 (Kurt low, E[A^2] 165-333, H Norm 94-98%, CosSim 0.89-0.96)
- blk.9 has the highest layer CosSim (0.9605), making it the primary 1-layer prune candidate.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG_DIR = ROOT / "configs"

SUPER_MONSTERS = {1, 2, 26, 27}
SECONDARY_SPIKE = {24, 25}
EARLY_HIGH = {3, 4, 5}
LATE_RAMP = {21, 22, 23}
CALM_ZONE = {6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20}


def write_recipe(name: str, lines: list[str]) -> None:
    CFG_DIR.mkdir(parents=True, exist_ok=True)
    p = CFG_DIR / f"{name}.txt"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {p.name} ({len(lines)} overrides)")


def build_xray(
    name: str,
    emb_t: str,
    attn_t: str,
    attn_out_late_t: str,
    attn_v_t: str,
    monster_down_t: str,
    monster_gu_t: str,
    sec_down_t: str,
    sec_gu_t: str,
    ramp_down_t: str,
    ramp_gu_t: str,
    calm_down_t: str,
    calm_gu_t: str,
    blk0_down_t: str,
    blk0_gu_t: str,
) -> None:
    lines = [f"token_embd.weight={emb_t}"]
    for i in range(28):
        ao = attn_out_late_t if i in {21, 22, 23, 24, 25, 26, 27} else attn_t
        lines += [
            f"blk.{i}.attn_q.weight={attn_t}",
            f"blk.{i}.attn_k.weight={attn_t}",
            f"blk.{i}.attn_v.weight={attn_v_t}",
            f"blk.{i}.attn_output.weight={ao}",
        ]
        if i == 0:
            gu, dn = blk0_gu_t, blk0_down_t
        elif i in SUPER_MONSTERS:
            gu, dn = monster_gu_t, monster_down_t
        elif i in SECONDARY_SPIKE:
            gu, dn = sec_gu_t, sec_down_t
        elif i in EARLY_HIGH or i in LATE_RAMP:
            gu, dn = ramp_gu_t, ramp_down_t
        else:
            gu, dn = calm_gu_t, calm_down_t
        lines += [
            f"blk.{i}.ffn_gate.weight={gu}",
            f"blk.{i}.ffn_up.weight={gu}",
            f"blk.{i}.ffn_down.weight={dn}",
        ]
    write_recipe(name, lines)


def main() -> None:
    # A) X-ray Balanced (~570-590 MiB): protects all 4 super-weights at q6_K + blk.24,25 at q5_K/iq3_s!
    #    Calm zone (blk.6..20) gets iq2_s/iq2_xs while early/late ramp gets iq3_xxs/iq2_s.
    build_xray(
        "v1_4_xray_balanced",
        emb_t="q3_K",
        attn_t="iq4_xs", attn_out_late_t="q5_K", attn_v_t="q5_K",
        monster_down_t="q6_K", monster_gu_t="iq3_s",
        sec_down_t="q5_K", sec_gu_t="iq3_xxs",
        ramp_down_t="iq3_xxs", ramp_gu_t="iq2_s",
        calm_down_t="iq2_s", calm_gu_t="iq2_xs",
        blk0_down_t="iq3_xxs", blk0_gu_t="iq2_s",
    )

    # B) X-ray 525-rival (~520-545 MiB): protects super-weights at q6_K + blk.24,25 at q4_K/iq2_s,
    #    squeezes calm zone hard (iq2_xs down / iq2_xxs gu) + iq3_xxs embedding.
    build_xray(
        "v1_4_xray_530m",
        emb_t="iq3_xxs",
        attn_t="iq4_xs", attn_out_late_t="q4_K", attn_v_t="q5_K",
        monster_down_t="q6_K", monster_gu_t="iq3_xxs",
        sec_down_t="q4_K", sec_gu_t="iq2_s",
        ramp_down_t="iq2_s", ramp_gu_t="iq2_xs",
        calm_down_t="iq2_xs", calm_gu_t="iq2_xxs",
        blk0_down_t="iq2_s", blk0_gu_t="iq2_xs",
    )

    # C) X-ray Sub-500 MiB push (~480-500 MiB!): protects 4 super-weights at q5_K + blk.24,25 at iq3_s,
    #    calm middle squeezed to iq2_xxs down / iq1_m gu, emb=iq3_xxs.
    build_xray(
        "v1_4_xray_sub500m",
        emb_t="iq3_xxs",
        attn_t="iq4_xs", attn_out_late_t="q4_K", attn_v_t="q4_K",
        monster_down_t="q5_K", monster_gu_t="iq3_xxs",
        sec_down_t="iq3_s", sec_gu_t="iq2_xs",
        ramp_down_t="iq2_s", ramp_gu_t="iq2_xxs",
        calm_down_t="iq2_xxs", calm_gu_t="iq1_m",
        blk0_down_t="iq2_xs", blk0_gu_t="iq2_xxs",
    )

    # D) X-ray Sub-460 MiB extreme (~445-470 MiB!): keeps ONLY the 4 super-weights at q5_K + blk.24 q4_K!
    #    Tests whether super-weight protection alone prevents total IQ1_M collapse!
    build_xray(
        "v1_4_xray_extreme460m",
        emb_t="iq2_s",
        attn_t="iq3_s", attn_out_late_t="q4_K", attn_v_t="iq4_xs",
        monster_down_t="q5_K", monster_gu_t="iq2_s",
        sec_down_t="q4_K", sec_gu_t="iq2_xxs",
        ramp_down_t="iq2_xs", ramp_gu_t="iq1_m",
        calm_down_t="iq2_xxs", calm_gu_t="iq1_s",
        blk0_down_t="iq2_xxs", blk0_gu_t="iq1_m",
    )


if __name__ == "__main__":
    main()
