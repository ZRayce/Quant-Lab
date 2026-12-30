"""Generate QuantLab v1.8 configs:
1) Full-curve zero-byte GPSQ swaps on v1.6-auto-650m, 560m, 525m-no1b, and 400m.
2) GPSQ-Extreme (ffn_up = iq1_s across all 28 layers, reinvesting freed bits into
   ffn_gate / token_embd / attn_v / attn_output) at 435 MiB, ~400 MiB, and sub-400 MiB
   (391 MiB, 380 MiB, 368 MiB, 335 MiB).
3) Exact-byte sub-400 MiB control (391 MiB ffn_gate=iq1_s vs ffn_up=iq1_s).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "configs"
RESULTS = ROOT / "results"

LOG_RE = re.compile(r"target_bpw_type:\s+(\S+)\s+[^\t]*\t\s*(\S+),\s+([\d.]+)\s+bpw")
BPW = {
    "q1_0": 1.125, "iq1_s": 1.5625, "tq1_0": 1.69, "iq1_m": 1.75, "iq2_xxs": 2.0625,
    "iq2_xs": 2.3125, "iq2_s": 2.5625, "q2_K": 2.625, "iq3_xxs": 3.0625, "iq3_xs": 3.3,
    "q3_K": 3.4375, "iq3_s": 3.4375, "iq4_xs": 4.25, "q4_K": 4.58,
}


def nel(name: str) -> int:
    if name == "token_embd.weight":
        return 151936 * 1536
    if ".attn_q." in name or ".attn_output." in name:
        return 1536 * 1536
    if ".attn_k." in name or ".attn_v." in name:
        return 1536 * 256
    if ".ffn_gate." in name or ".ffn_up." in name or ".ffn_down." in name:
        return 1536 * 8960
    return 0


def est_mib(assigns: dict[str, str]) -> float:
    return sum(nel(k) * BPW.get(v, 3.0) for k, v in assigns.items()) / 8 / (1024 * 1024) + 5.7


def write_cfg(name: str, assigns: dict[str, str]) -> None:
    p = CFG / name
    p.write_text("\n".join(f"{k}={v}" for k, v in assigns.items()) + "\n", encoding="utf-8")
    print(f"Wrote {p.name:<34} ({len(assigns)} tensors, est {est_mib(assigns):6.2f} MiB)")


def load_log(path: Path) -> dict[str, str]:
    txt = path.read_text(encoding="utf-8", errors="replace")
    return {m.group(1): m.group(2) for m in LOG_RE.finditer(txt)}


def make_uniform(
    emb: str, attn_qk: str, attn_v: str, attn_o: str,
    ffn_gate: str, ffn_up: str, ffn_down: str,
) -> dict[str, str]:
    d: dict[str, str] = {"token_embd.weight": emb}
    for i in range(28):
        d[f"blk.{i}.attn_q.weight"] = attn_qk
        d[f"blk.{i}.attn_k.weight"] = attn_qk
        d[f"blk.{i}.attn_v.weight"] = attn_v
        d[f"blk.{i}.attn_output.weight"] = attn_o
        d[f"blk.{i}.ffn_gate.weight"] = ffn_gate
        d[f"blk.{i}.ffn_up.weight"] = ffn_up
        d[f"blk.{i}.ffn_down.weight"] = ffn_down
    return d


def main() -> None:
    CFG.mkdir(parents=True, exist_ok=True)

    # 1) Full-curve zero-byte swaps using the reusable gpsq_swap.py CLI
    swaps = [
        ("v1_6_build_logs/v1.6-auto-650m.log", "v1_8_inv_auto_650m.txt"),
        ("v1_6_build_logs/v1.6-auto-560m.log", "v1_8_inv_auto_560m.txt"),
        ("v1_6_build_logs/v1.6-auto-525m-no1b.log", "v1_8_inv_auto_525m_no1b.txt"),
        ("v1_6_build_logs/v1.6-auto-400m.log", "v1_8_inv_auto_400m.txt"),
    ]
    for src_rel, dst_name in swaps:
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "gpsq_swap.py"), "--input", str(RESULTS / src_rel), "--output", str(CFG / dst_name)],
            check=True,
        )

    # 2) GPSQ-Extreme at ~435 MiB (matched to v1.5-auto-435m / v1.7-inv-auto-435m = 435.00 MiB)
    #    Drop ALL 28 ffn_up -> iq1_s, keep token_embd=iq3_s, attn_v/o=iq3_xxs, attn_q/k=iq2_xs, ffn_down=iq2_xs/iq2_xxs,
    #    and spend ALL freed bits lifting ALL 28 ffn_gate to iq2_s (2.5625 BPW) / iq2_xs (2.3125 BPW)!
    g435 = load_log(RESULTS / "v1_5_build_logs" / "v1.5-auto-435m.log")
    for i in range(28):
        g435[f"blk.{i}.ffn_up.weight"] = "iq1_s"
        g435[f"blk.{i}.ffn_gate.weight"] = "iq2_s"  # 28*(2.5625 - ~1.88) ~= +31.6 MiB vs up freed ~-25.8 MiB -> trim a few down/gate
    # Match exact ~434.46 MiB est budget (auto-435m est 434.46 MiB)
    # Check delta vs auto-435m and step least-critical blk ffn_gate from iq2_s->iq2_xs (each -11.48/28 = -0.41 MiB)
    # and blk ffn_down iq2_xs->iq2_xxs if needed, keeping high-value edge layers (0,1,2,26,27) at iq2_s.
    base_435_est = est_mib(load_log(RESULTS / "v1_5_build_logs" / "v1.5-auto-435m.log"))
    drop_order = [i for i in range(4, 24)] + [3, 24, 25, 2, 26, 1, 27, 0]
    for i in drop_order:
        if est_mib(g435) <= base_435_est + 0.05:
            break
        g435[f"blk.{i}.ffn_gate.weight"] = "iq2_xs"
    for i in drop_order:
        if est_mib(g435) <= base_435_est + 0.05:
            break
        if g435[f"blk.{i}.ffn_down.weight"] == "iq2_xs":
            g435[f"blk.{i}.ffn_down.weight"] = "iq2_xxs"
    # If we undershot, bump edge gates back up
    for i in reversed(drop_order):
        if est_mib(g435) + 0.41 <= base_435_est + 0.10 and g435[f"blk.{i}.ffn_gate.weight"] == "iq2_xs":
            g435[f"blk.{i}.ffn_gate.weight"] = "iq2_s"
    write_cfg("v1_8_gpsqx_435m.txt", g435)

    # 3) GPSQ-Extreme matched to ~400 MiB (keeping token_embd=iq3_xxs ABOVE the tied-embedding cliff,
    #    attn_v=iq3_xxs, attn_output=iq3_xxs, attn_q/k=iq2_xxs, ffn_gate=iq2_xxs, ffn_down=iq2_xxs, ffn_up=iq1_s!)
    g400 = make_uniform("iq3_xxs", "iq2_xxs", "iq3_xxs", "iq3_xxs", "iq2_xxs", "iq1_s", "iq2_xxs")
    write_cfg("v1_8_gpsqx_400m_emb3x.txt", g400)

    # 4) Sub-400 MiB matched exact-byte pair (~391 MiB, 86.7% shrink, emb=iq3_xxs above cliff!)
    g391 = make_uniform("iq3_xxs", "iq2_xxs", "iq3_xxs", "iq2_xxs", "iq2_xxs", "iq1_s", "iq2_xxs")
    c391 = make_uniform("iq3_xxs", "iq2_xxs", "iq3_xxs", "iq2_xxs", "iq1_s", "iq2_xxs", "iq2_xxs")
    write_cfg("v1_8_gpsqx_391m.txt", g391)
    write_cfg("v1_8_ctrl_391m_g1s.txt", c391)

    # 5) Sub-400 MiB deeper push: 380 MiB (gate=iq2_xs, up=iq1_s, down=iq1_s) & 368 MiB (gate=iq2_xxs, up=iq1_s, down=iq1_s)
    #    Plus 335 MiB absolute pure-body iq1_s floor (emb=iq3_xxs!)
    g380 = make_uniform("iq3_xxs", "iq2_xxs", "iq3_xxs", "iq2_xxs", "iq2_xs", "iq1_s", "iq1_s")
    g368 = make_uniform("iq3_xxs", "iq2_xxs", "iq3_xxs", "iq2_xxs", "iq2_xxs", "iq1_s", "iq1_s")
    g335 = make_uniform("iq3_xxs", "iq1_s", "iq1_s", "iq1_s", "iq1_s", "iq1_s", "iq1_s")
    write_cfg("v1_8_gpsqx_380m_g2xs.txt", g380)
    write_cfg("v1_8_gpsqx_368m_8x.txt", g368)
    write_cfg("v1_8_floor_335m.txt", g335)


if __name__ == "__main__":
    main()
