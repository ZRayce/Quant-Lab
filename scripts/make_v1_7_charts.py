"""Generate QuantLab v1.7 Gate-Priority SwiGLU Quantization (GPSQ) breakthrough charts."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

BG = "#FAF8F4"
PANEL = "#FFFFFF"
INK = "#1C1917"
MUTED = "#6B655D"
GRID = "#E6E0D5"
TERRACOTTA = "#C46243"
TEAL = "#0F766E"
SLATE = "#64748B"


def setup() -> None:
    plt.rcParams.update({
        "figure.facecolor": BG,
        "axes.facecolor": PANEL,
        "axes.edgecolor": "#CFC8BC",
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "text.color": INK,
        "font.family": "Segoe UI",
        "font.size": 9.1,
        "savefig.facecolor": BG,
    })


def load_csv(fn: str, key: str = "variant") -> dict[str, dict]:
    with (RESULTS / fn).open("r", encoding="utf-8", newline="") as f:
        return {r[key]: r for r in csv.DictReader(f)}


def chart_gpsq_proof() -> None:
    c4 = load_csv("data/v1_7_gpsq_4chunk_verify.csv")

    fig, axes = plt.subplots(1, 2, figsize=(15.0, 5.5))
    fig.suptitle(
        "QuantLab v1.7 Breakthrough: Gate-Priority SwiGLU Quantization (GPSQ) at Zero Extra Bytes",
        fontsize=13.7, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "Independent 4-chunk WikiText-2 verification (1,020 scored tokens)  |  Exact bytes_diff = +0 on every pair  |  Qwen2.5-1.5B-Instruct",
        ha="center", fontsize=8.8, color=MUTED,
    )

    # Panel 1: Exact-byte 3-way causal permutation (475.36 MiB, 498,445,920 bytes)
    ax = axes[0]
    tri = [
        ("iq1_s on\nffn_gate", "v1.7-switch-g1s-up2s-d2s", TERRACOTTA),
        ("iq1_s on\nffn_down", "v1.7-ctrl-d1s-g2s-u2s", SLATE),
        ("iq1_s on\nffn_up (GPSQ)", "v1.7-ctrl-u1s-g2s-d2s", TEAL),
    ]
    x = np.arange(len(tri))
    vals = [float(c4[k]["mean_kld"]) for _, k, _ in tri]
    errs = [float(c4[k]["kld_std"]) for _, k, _ in tri]
    tops = [float(c4[k]["same_top_p_pct"]) for _, k, _ in tri]
    cols = [c for _, _, c in tri]
    bars = ax.bar(x, vals, yerr=errs, capsize=5, width=0.58, color=cols, edgecolor=INK, linewidth=0.7, error_kw=dict(ecolor=INK, lw=1.1))
    ax.set_xticks(x)
    ax.set_xticklabels([t[0] for t in tri], fontsize=9.0, fontweight="bold")
    ax.set_ylim(0, 1.32)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Mean KLD vs F16 (+/- 1 SE, lower is better)")
    ax.set_title("Exact-Byte 3-Way Causal Swap (498,445,920 B)", fontsize=10.5, fontweight="bold")
    for b, v, e, tp in zip(bars, vals, errs, tops):
        ax.text(b.get_x() + b.get_width() / 2, v + e + 0.022, f"{v:.4f}\nTop-1: {tp:.1f}%", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=INK)
    # Clean overhead bracket connecting bar 0 (ffn_gate) -> bar 2 (ffn_up GPSQ)
    by = 1.14
    ax.plot([0, 0, 2], [1.105, by, by], color=TEAL, lw=1.25, solid_capstyle="round")
    ax.annotate(
        "",
        xy=(2, vals[2] + errs[2] + 0.135),
        xytext=(2, by + 0.002),
        arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.25, shrinkA=0, shrinkB=0),
    )
    ax.text(
        1.0, by + 0.025,
        "-15.34% KLD (-3.33σ)  |  +4.90 pp Top-1 vs gate",
        ha="center", va="bottom",
        fontsize=8.0, fontweight="bold", color=TEAL,
        bbox=dict(boxstyle="round,pad=0.22", facecolor=PANEL, edgecolor="none"),
    )

    # Panel 2: 5/5 clean sweep across matched zero-byte pairs
    ax = axes[1]
    pairs = [
        ("435.0 MiB\nauto-435m", "v1.5-auto-435m", "v1.7-inv-auto-435m"),
        ("475.4 MiB\n3-way g->u", "v1.7-switch-g1s-up2s-d2s", "v1.7-ctrl-u1s-g2s-d2s"),
        ("485.0 MiB\nauto-485m", "v1.5-auto-485m", "v1.7-inv-auto-485m"),
        ("485.5 MiB\nasym-495m", "v1.6-asym-495m", "v1.7-inv-asym-495m"),
        ("525.0 MiB\nauto-525m", "v1.5-auto-525m", "v1.7-inv-auto-525m"),
    ]
    xp = np.arange(len(pairs))
    w = 0.36
    v_old = [float(c4[o]["mean_kld"]) for _, o, _ in pairs]
    v_new = [float(c4[n]["mean_kld"]) for _, _, n in pairs]
    b1 = ax.bar(xp - w / 2, v_old, w, color=SLATE, label="up > gate (llama-quantize default)", edgecolor=INK, linewidth=0.5)
    b2 = ax.bar(xp + w / 2, v_new, w, color=TEAL, label="gate > up (GPSQ, +0 bytes)", edgecolor=INK, linewidth=0.5)
    ax.set_xticks(xp)
    ax.set_xticklabels([p[0] for p in pairs], fontsize=8.1, fontweight="bold")
    ax.set_ylim(0, 1.42)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Mean KLD vs F16 (lower is better)")
    ax.set_title("5/5 Exact-Byte Pairs Win on KLD & Top-1 (1,020 tok)", fontsize=10.5, fontweight="bold")
    for b, vo, vn in zip(b2, v_old, v_new):
        pct = (vn / vo - 1.0) * 100.0
        ax.text(b.get_x() + b.get_width() / 2, vn + 0.025, f"{pct:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=TEAL)
    for b, vo in zip(b1, v_old):
        ax.text(b.get_x() + b.get_width() / 2, vo + 0.025, f"{vo:.2f}", ha="center", va="bottom", fontsize=7.2, color=INK)
    ax.legend(loc="upper right", fontsize=8.0, frameon=True)

    fig.text(
        0.5, 0.018,
        "Why: ffn_gate and ffn_up share identical imatrix input stats, so linear error scoring puts ffn_gate ~0.5 BPW below ffn_up, ignoring the nonlinear SiLU() elbow. "
        "Note: Top-1 agreement also improved on all 5/5 pairs (+0.69 pp to +4.90 pp).",
        ha="center", fontsize=7.9, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_7_gpsq_proof.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


def chart_2c_vs_4c_and_limits() -> None:
    c4 = load_csv("data/v1_7_gpsq_4chunk_verify.csv")
    v17 = load_csv("data/v1_7_kld_summary.csv")
    gpsq = load_csv("data/v1_7_gpsq_kld_summary.csv")
    v15 = load_csv("data/v1_5_kld_summary.csv")
    v16 = load_csv("data/v1_6_kld_summary.csv")

    fig, axes = plt.subplots(1, 2, figsize=(14.6, 5.2))
    fig.suptitle(
        "QuantLab v1.7 Honesty Check: 2-Chunk vs 4-Chunk Deltas & 1-Bit/Ternary Limits",
        fontsize=13.5, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "Left: comparing small 510-tok vs larger 1,020-tok KLD delta  |  Right: PPL of IQ1_S vs Q1_0 vs TQ1_0 isolated strictly to ffn_gate",
        ha="center", fontsize=8.8, color=MUTED,
    )

    # Panel 1: 2-chunk vs 4-chunk KLD % change
    ax = axes[0]
    defs = [
        ("475.4 MiB\n3-way g->u", float(v17["v1.7-switch-g1s-up2s-d2s"]["mean_kld"]), float(v17["v1.7-ctrl-u1s-g2s-d2s"]["mean_kld"]), float(c4["v1.7-switch-g1s-up2s-d2s"]["mean_kld"]), float(c4["v1.7-ctrl-u1s-g2s-d2s"]["mean_kld"])),
        ("525.0 MiB\nauto-525m", float(v15["v1.5-auto-525m"]["mean_kld"]), float(gpsq["v1.7-inv-auto-525m"]["mean_kld"]), float(c4["v1.5-auto-525m"]["mean_kld"]), float(c4["v1.7-inv-auto-525m"]["mean_kld"])),
        ("485.5 MiB\nasym-495m", float(v16["v1.6-asym-495m"]["mean_kld"]), float(gpsq["v1.7-inv-asym-495m"]["mean_kld"]), float(c4["v1.6-asym-495m"]["mean_kld"]), float(c4["v1.7-inv-asym-495m"]["mean_kld"])),
        ("485.0 MiB\nauto-485m", float(v15["v1.5-auto-485m"]["mean_kld"]), float(gpsq["v1.7-inv-auto-485m"]["mean_kld"]), float(c4["v1.5-auto-485m"]["mean_kld"]), float(c4["v1.7-inv-auto-485m"]["mean_kld"])),
        ("435.0 MiB\nauto-435m", float(v15["v1.5-auto-435m"]["mean_kld"]), float(gpsq["v1.7-inv-auto-435m"]["mean_kld"]), float(c4["v1.5-auto-435m"]["mean_kld"]), float(c4["v1.7-inv-auto-435m"]["mean_kld"])),
    ]
    x = np.arange(len(defs))
    w = 0.36
    d2 = [(n2 / o2 - 1.0) * 100.0 for _, o2, n2, _, _ in defs]
    d4 = [(n4 / o4 - 1.0) * 100.0 for _, _, _, o4, n4 in defs]
    ax.bar(x - w / 2, d2, w, color=SLATE, label="2 chunks (510 tokens)", edgecolor=INK, linewidth=0.5)
    ax.bar(x + w / 2, d4, w, color=TEAL, label="4 chunks (1,020 tokens)", edgecolor=INK, linewidth=0.5)
    ax.axhline(0, color=INK, linewidth=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([d[0] for d in defs], fontsize=8.0, fontweight="bold")
    ax.set_ylim(-19.5, 6.2)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Mean KLD Change (%, negative = GPSQ wins)")
    ax.set_title("GPSQ Effect Stabilizes to 5/5 Wins at 1,020 Tokens", fontsize=10.5, fontweight="bold")
    for i, (a, b) in enumerate(zip(d2, d4)):
        ax.text(i - w / 2, a - 0.5 if a < 0 else a + 0.4, f"{a:+.1f}%", ha="center", va="top" if a < 0 else "bottom", fontsize=6.7, color=INK)
        ax.text(i + w / 2, b - 0.5, f"{b:+.1f}%", ha="center", va="top", fontsize=6.9, fontweight="bold", color=TEAL)
    ax.legend(loc="lower right", fontsize=8.0, frameon=True)

    # Panel 2: Gate-only 1-bit & ternary collapse check (log PPL)
    ax = axes[1]
    g_bars = [
        ("IQ1_S on\nffn_gate\n(497.5 MiB)", float(v17["v1.7-switch-g1s-up2s-d3x"]["ppl_q"]), TEAL),
        ("Q1_0 on\nffn_gate\n(477.4 MiB)", float(v17["v1.7-switch-q1-up2s-d3x"]["ppl_q"]), TERRACOTTA),
        ("Q1_0 on\nffn_gate\n(445.4 MiB)", float(v17["v1.7-switch-q1-up2xs-d2s"]["ppl_q"]), TERRACOTTA),
        ("TQ1_0 on\nffn_gate\n(503.3 MiB)", float(v17["v1.7-switch-tq1-up2s-d3x"]["ppl_q"]), "#991B1B"),
    ]
    xg = np.arange(len(g_bars))
    bs = ax.bar(xg, [g[1] for g in g_bars], width=0.58, color=[g[2] for g in g_bars], edgecolor=INK, linewidth=0.6)
    ax.set_yscale("log")
    ax.set_ylim(5, 3_000_000)
    ax.set_xticks(xg)
    ax.set_xticklabels([g[0] for g in g_bars], fontsize=8.1, fontweight="bold")
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("WikiText-2 PPL (log scale, lower is better)")
    ax.set_title("Even Isolated to ffn_gate, Q1_0 & TQ1_0 Still Collapse", fontsize=10.5, fontweight="bold")
    for b, (_, val, _) in zip(bs, g_bars):
        lbl = f"{val:,.0f}" if val >= 100 else f"{val:.1f}"
        ax.text(b.get_x() + b.get_width() / 2, val * 1.35, lbl, ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=INK)

    fig.text(
        0.5, 0.018,
        "Left: auto-525m flipped from +2.2% (510 tok) to -4.7% (1,020 tok) in favor of GPSQ.  "
        "Right: negative result in llama.cpp b13494 showing Q1_0 (PPL 2,261-2,976) and TQ1_0 (PPL 670,026) fail even when restricted strictly to ffn_gate.",
        ha="center", fontsize=7.9, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_7_gpsq_robustness.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


def main() -> None:
    setup()
    chart_gpsq_proof()
    chart_2c_vs_4c_and_limits()


if __name__ == "__main__":
    main()
