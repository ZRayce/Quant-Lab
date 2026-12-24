"""Generate concrete per-tensor surgical recipes for QuantLab v1.3.

Note: llama-quantize --tensor-type-file requires concrete ggml tensor types
(e.g., iq3_s, iq3_xxs, iq2_s, iq2_xs, iq2_xxs, iq4_xs, q3_K, q4_K, q5_K),
NOT preset aliases like iq2_m or iq3_xs.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG_DIR = ROOT / "configs"


def write_recipe(name: str, lines: list[str]) -> None:
    CFG_DIR.mkdir(parents=True, exist_ok=True)
    p = CFG_DIR / f"{name}.txt"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {p.name} ({len(lines)} overrides)")


def make_attn_edge_recipe(
    name: str,
    emb_type: str,
    attn_type: str,
    attn_v_type: str,
    edge_gu: str,
    edge_d: str,
    mid_gu: str,
    mid_d: str,
) -> None:
    edge_layers = {0, 1, 26, 27}
    lines = [f"token_embd.weight={emb_type}"]
    for i in range(28):
        lines += [
            f"blk.{i}.attn_q.weight={attn_type}",
            f"blk.{i}.attn_k.weight={attn_type}",
            f"blk.{i}.attn_v.weight={attn_v_type}",
            f"blk.{i}.attn_output.weight={attn_type}",
        ]
        if i in edge_layers:
            lines += [
                f"blk.{i}.ffn_gate.weight={edge_gu}",
                f"blk.{i}.ffn_up.weight={edge_gu}",
                f"blk.{i}.ffn_down.weight={edge_d}",
            ]
        else:
            lines += [
                f"blk.{i}.ffn_gate.weight={mid_gu}",
                f"blk.{i}.ffn_up.weight={mid_gu}",
                f"blk.{i}.ffn_down.weight={mid_d}",
            ]
    write_recipe(name, lines)


def build_all() -> None:
    make_attn_edge_recipe("v1_3_surg_iq3xxs_attnQ4_embQ4", "q4_K", "q4_K", "q5_K", "iq3_s", "iq3_s", "iq3_xxs", "iq3_xxs")
    make_attn_edge_recipe("v1_3_surg_swiglu_d3xxs_g2s_embQ4", "q4_K", "q4_K", "q5_K", "iq3_s", "iq3_s", "iq2_s", "iq3_xxs")
    make_attn_edge_recipe("v1_3_surg_iq2s_attnQ4_embQ4", "q4_K", "q4_K", "q5_K", "iq3_s", "iq3_s", "iq2_s", "iq2_s")
    make_attn_edge_recipe("v1_3_surg_swiglu_d2s_g2xs_embQ3", "q3_K", "iq4_xs", "q5_K", "iq3_xxs", "iq3_s", "iq2_xs", "iq2_s")
    make_attn_edge_recipe("v1_3_surg_swiglu_d2s_g2xxs_embQ3", "q3_K", "q4_K", "q4_K", "iq3_xxs", "iq3_s", "iq2_xxs", "iq2_s")


if __name__ == "__main__":
    build_all()
