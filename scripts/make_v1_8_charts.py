"""Generate QuantLab v1.8 Surgical GPSQ (sGPSQ) & Sub-400 MiB Frontier charts."""

from __future__ import annotations

import csv
import math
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
CRIMSON = "#991B1B"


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
        "font.size": 9.0,
        "savefig.facecolor": BG,
    })


def load_4c() -> dict[str, dict]:
    d: dict[str, dict] = {}
    for fn in ("data/v1_7_gpsq_4chunk_verify.csv", "data/v1_8_4chunk_verify.csv"):
        with (RESULTS / fn).open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                d[r["variant"]] = r
    return d


def chart_phase_transition() -> None:
    allc = load_4c()

    fig, axes = plt.subplots(1, 2, figsize=(15.4, 5.7))
    fig.suptitle(
        "QuantLab v1.8 Breakthrough: Surgical Gate-Priority SwiGLU Quantization (sGPSQ)",
        fontsize=13.7, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "All numbers on independent 4-chunk WikiText-2 (1,020 scored tokens)  |  Exact bytes_diff = +0 on every pair  |  Qwen2.5-1.5B-Instruct",
        ha="center", fontsize=8.8, color=MUTED,
    )

    # Panel 1: iq1_s on ffn_gate count vs KLD % change (10 exact-byte full-swap pairs)
    ax = axes[0]
    pts = [
        (28, "v1.7-switch-g1s-up2s-d2s", "v1.7-ctrl-u1s-g2s-d2s", "475 MiB\n(-15.3%)", (0, -24), "center"),
        (28, "v1.8-ctrl-391m-g1s", "v1.8-gpsqx-391m", "392 MiB\n(-11.5%)", (-18, 12), "right"),
        (13, "v1.6-auto-400m", "v1.8-inv-auto-400m", "400 MiB (-8.4%)", (12, -16), "left"),
        (10, "v1.5-auto-435m", "v1.7-inv-auto-435m", "435 MiB (-7.7%)", (-6, -20), "center"),
        (4,  "v1.5-auto-485m", "v1.7-inv-auto-485m", "485m (-1.8%)", (14, -14), "left"),
        (4,  "v1.6-asym-495m", "v1.7-inv-asym-495m", "asym-495m (-1.0%)", (14, 15), "left"),
        (2,  "v1.5-auto-525m", "v1.7-inv-auto-525m", "525m (-4.7%)", (12, -24), "left"),
        (0,  "v1.6-auto-525m-no1b", "v1.8-inv-auto-525m-no1b", "525m-no1b (+5.1%)", (12, 4), "left"),
        (0,  "v1.6-auto-560m", "v1.8-inv-auto-560m", "560m (+11.7%)", (12, 2), "left"),
        (0,  "v1.6-auto-650m", "v1.8-inv-auto-650m", "650m (-3.6%)", (-2, -24), "left"),
    ]
    xs = np.array([p[0] for p in pts], dtype=float)
    ys = np.array([(float(allc[b]["mean_kld"]) / float(allc[a]["mean_kld"]) - 1.0) * 100.0 for _, a, b, _, _, _ in pts], dtype=float)
    colors = [TEAL if x > 0 else (TERRACOTTA if y > 0 else SLATE) for x, y in zip(xs, ys)]

    # Linear fit
    slope, intercept = np.polyfit(xs, ys, 1)
    r_val = np.corrcoef(xs, ys)[0, 1]
    xline = np.linspace(-1, 29.5, 100)
    ax.plot(xline, slope * xline + intercept, color=INK, linestyle="--", lw=1.1, alpha=0.55, label=f"Linear fit (r = {r_val:+.3f}, R^2 = {r_val**2:.2f})")
    ax.axhline(0, color=INK, lw=0.95)
    ax.scatter(xs, ys, c=colors, s=78, edgecolor=INK, linewidth=0.8, zorder=4)
    for x, y, (_, _, _, lbl, offs, ha) in zip(xs, ys, pts):
        ax.annotate(lbl, xy=(x, y), xytext=offs, textcoords="offset points", ha=ha, va="center", fontsize=7.1, color=INK, fontweight="bold" if abs(y) >= 7.5 else "normal", arrowprops=dict(arrowstyle="-", color="#9CA3AF", lw=0.55) if abs(offs[1]) >= 14 else None)
    ax.set_xlim(-2.2, 31.5)
    ax.set_ylim(-21.0, 16.0)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24, 28])
    ax.grid(True, color=GRID, linestyle="--", alpha=0.8)
    ax.set_xlabel("Number of ffn_gate tensors assigned iq1_s (1.56-bit) before swap")
    ax.set_ylabel("Mean KLD Change (%, negative = GPSQ wins)")
    ax.set_title("Phase Transition: 7/7 Wins When iq1_s Hits ffn_gate", fontsize=10.4, fontweight="bold")
    ax.legend(loc="upper right", fontsize=8.0, frameon=True)

    # Panel 2: 3-way surgical ablation at 484.99 MiB & 524.99 MiB (exact bytes_diff = +0)
    ax = axes[1]
    groups = [
        ("484.99 MiB\n(508,552,800 B)", "v1.5-auto-485m", "v1.7-inv-auto-485m", "v1.8-sel-485m", "4 pairs"),
        ("524.99 MiB\n(550,491,744 B)", "v1.5-auto-525m", "v1.7-inv-auto-525m", "v1.8-sel-525m", "2 pairs"),
    ]
    xg = np.arange(len(groups))
    w = 0.25
    d_def = [float(allc[g[1]]["mean_kld"]) for g in groups]
    d_ful = [float(allc[g[2]]["mean_kld"]) for g in groups]
    d_sel = [float(allc[g[3]]["mean_kld"]) for g in groups]
    e_def = [float(allc[g[1]]["kld_std"]) for g in groups]
    e_ful = [float(allc[g[2]]["kld_std"]) for g in groups]
    e_sel = [float(allc[g[3]]["kld_std"]) for g in groups]

    b1 = ax.bar(xg - w, d_def, w, yerr=e_def, capsize=4, color=SLATE, edgecolor=INK, lw=0.6, label="Default (llama-quantize, 0 flipped)")
    b2 = ax.bar(xg,     d_ful, w, yerr=e_ful, capsize=4, color=TERRACOTTA, edgecolor=INK, lw=0.6, label="Full GPSQ swap (26-28 pairs)")
    b3 = ax.bar(xg + w, d_sel, w, yerr=e_sel, capsize=4, color=TEAL, edgecolor=INK, lw=0.6, label="Surgical sGPSQ (--gate-types iq1_s)")

    # Reference line on 525m for v1.6-auto-525m-no1b (0.4732)
    no1b_kld = float(allc["v1.6-auto-525m-no1b"]["mean_kld"])
    ax.plot([1 - 0.42, 1 + 0.42], [no1b_kld, no1b_kld], color=INK, linestyle=":", lw=1.25)
    ax.text(1 + 0.44, no1b_kld, f"no-1bit\nref {no1b_kld:.3f}", ha="left", va="center", fontsize=6.7, color=MUTED)

    for grp_i, (lbl, vd, vf, vs, np_txt) in enumerate(zip(groups, d_def, d_ful, d_sel, [g[4] for g in groups])):
        ax.text(grp_i - w, vd + e_def[grp_i] + 0.012, f"{vd:.4f}", ha="center", va="bottom", fontsize=7.1, color=INK)
        ax.text(grp_i,     vf + e_ful[grp_i] + 0.012, f"{vf:.4f}\n({(vf/vd-1)*100:+.1f}%)", ha="center", va="bottom", fontsize=6.8, color=TERRACOTTA, fontweight="bold")
        vs_txt = f"{vs + 1e-9:.4f}"  # standard half-up display (0.611150 -> 0.6112)
        ax.text(grp_i + w, vs + e_sel[grp_i] + 0.012, f"{vs_txt}\n({(vs/vd-1)*100:+.1f}%)\n{np_txt}", ha="center", va="bottom", fontsize=6.9, color=TEAL, fontweight="bold")

    ax.set_xticks(xg)
    ax.set_xticklabels([g[0] for g in groups], fontsize=9.0, fontweight="bold")
    ax.set_xlim(-0.52, 1.72)
    ax.set_ylim(0, 0.87)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Mean KLD vs F16 (+/- 1 SE, lower is better)")
    ax.set_title("Surgical sGPSQ Beats Both Default & Full Swap (+0 B)", fontsize=10.4, fontweight="bold")
    ax.legend(loc="upper right", fontsize=7.6, frameon=True)

    fig.text(
        0.5, 0.016,
        "Rule: rescue ONLY iq1_s (1.56-bit) tensors on ffn_gate (bytes_diff = +0) via `python scripts/gpsq_swap.py --gate-types iq1_s`. "
        "At 484.99 MiB, v1.8-sel-485m also jumped from 4/20 to 9/20 deep tasks and hit 6/8 usability battery (660.1 MiB RAM @ 4K q8_0).",
        ha="center", fontsize=7.9, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_8_phase_transition.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


def chart_sub400_frontier() -> None:
    allc = load_4c()

    fig, axes = plt.subplots(1, 2, figsize=(15.4, 5.6))
    fig.suptitle(
        "How Low & How Well: QuantLab v1.8 Frontier From 940 MiB Down to 335 MiB",
        fontsize=13.7, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "Left: independent 4-chunk WikiText-2 PPL (1,020 tokens, log scale)  |  Right: real-world usability battery (/8) and 20-prompt deep eval (/20)",
        ha="center", fontsize=8.8, color=MUTED,
    )

    # Panel 1: Log PPL vs Size (MiB)
    ax = axes[0]
    series = [
        ("v1.8-floor-335m", "335 MiB floor\n(2,175)", CRIMSON, (10, 4), "left"),
        ("v1.8-gpsqx-368m-8x", "369 MiB (8.0x)\nPPL 101", TERRACOTTA, (-14, 34), "left"),
        ("v1.8-gpsqx-380m-g2xs", "380 MiB\nPPL 80.7", TERRACOTTA, (-12, -32), "right"),
        ("v1.8-gpsqx-391m", "392 MiB sGPSQ\nPPL 49.1", TEAL, (26, 8), "left"),
        ("v1.8-ctrl-391m-g1s", "392 MiB ctrl\nPPL 60.0", SLATE, (24, 42), "left"),
        ("v1.8-inv-auto-400m", "400 MiB (7.4x)\nPPL 37.0", TEAL, (-6, -34), "left"),
        ("v1.7-inv-auto-435m", "435 MiB\nPPL 26.3", TEAL, (6, -30), "center"),
        ("v1.7-ctrl-u1s-g2s-d2s", "475 MiB\nPPL 20.6", TEAL, (-22, -26), "center"),
        ("v1.8-sel-485m", "485 MiB sGPSQ\nPPL 16.6", TEAL, (-6, 42), "center"),
        ("v1.8-sel-525m", "525 MiB sGPSQ\nPPL 14.5", TEAL, (22, 22), "left"),
        ("v1.6-auto-560m", "560 MiB\nPPL 13.3", SLATE, (0, -28), "center"),
        ("v1.8-inv-auto-650m", "650 MiB\nPPL 11.0", TEAL, (-4, 28), "center"),
    ]
    # Shaded zones
    ax.axvspan(320, 396, color="#FEE2E2", alpha=0.45, zorder=0, label="Unusable / collapsed (<396 MiB)")
    ax.axvspan(396, 470, color="#FEF3C7", alpha=0.42, zorder=0, label="RAG-only / extreme edge (400-469 MiB)")
    ax.axvspan(470, 675, color="#CCFBF1", alpha=0.35, zorder=0, label="Usable chat/RAG zone (>=485 MiB)")

    # Line connecting GPSQ Pareto curve
    pareto_keys = ["v1.8-floor-335m", "v1.8-gpsqx-368m-8x", "v1.8-gpsqx-380m-g2xs", "v1.8-gpsqx-391m", "v1.8-inv-auto-400m", "v1.7-inv-auto-435m", "v1.8-sel-485m", "v1.8-sel-525m", "v1.6-auto-560m", "v1.8-inv-auto-650m"]
    px = [float(allc[k]["size_mib"]) for k in pareto_keys]
    py = [float(allc[k]["ppl_q"]) for k in pareto_keys]
    ax.plot(px, py, color=TEAL, lw=1.6, alpha=0.75, zorder=2)

    for k, lbl, col, offs, ha in series:
        sx = float(allc[k]["size_mib"])
        sy = float(allc[k]["ppl_q"])
        ax.scatter([sx], [sy], color=col, s=56, edgecolor=INK, lw=0.7, zorder=4)
        ax.annotate(
            lbl, xy=(sx, sy), xytext=offs, textcoords="offset points", ha=ha, va="center",
            fontsize=6.4, fontweight="bold" if k in ("v1.8-sel-485m", "v1.8-inv-auto-400m", "v1.8-floor-335m") else "normal",
            color=INK,
            arrowprops=dict(arrowstyle="-", color="#9CA3AF", lw=0.55, shrinkA=1, shrinkB=3) if k != "v1.8-floor-335m" else None,
        )

    ax.axhline(9.193442, color=INK, linestyle=":", lw=1.0, zorder=1)
    ax.text(668, 8.2, "F16 base (9.19)", ha="right", va="top", fontsize=6.7, color=MUTED)
    ax.set_yscale("log")
    ax.set_xlim(325, 675)
    ax.set_ylim(6, 5200)
    ax.grid(True, axis="y", color=GRID, linestyle="--", alpha=0.8)
    ax.set_xlabel("Model File Size (MiB, smaller is left)")
    ax.set_ylabel("4-Chunk WikiText-2 PPL (log scale, lower is better)")
    ax.set_title("Compression Cliff: 335 MiB Collapse vs 485 MiB Sweet Spot", fontsize=10.3, fontweight="bold")
    ax.legend(loc="upper right", fontsize=7.0, frameon=True)

    # Panel 2: Real-world Usability Battery (/8) and Deep Eval (/20) % bars
    ax = axes[1]
    models = [
        ("Q4_K_M\n940 MiB", 8/8*100, 15/20*100, "8/8", "15/20"),
        ("embiq3xxs\n643 MiB", 7/8*100, 14/20*100, "7/8", "14/20"),
        ("inv-650m\n650 MiB", 6/8*100, 11/20*100, "6/8", "11/20"),
        ("auto-525m\n525 MiB", 6/8*100, 12/20*100, "6/8", "12/20"),
        ("sel-525m\n525 MiB", 5/8*100, 8/20*100, "5/8", "8/20"),
        ("sel-485m*\n485 MiB", 6/8*100, 9/20*100, "6/8", "9/20"),
        ("inv-485m\n485 MiB", 4/8*100, 7/20*100, "4/8", "7/20"),
        ("inv-400m\n400 MiB", 1/8*100, 2/20*100, "1/8", "2/20"),
        ("gpsqx-391m\n392 MiB", 0/8*100, 1/20*100, "0/8", "1/20"),
    ]
    xm = np.arange(len(models))
    w = 0.37
    bat_pct = [m[1] for m in models]
    deep_pct = [m[2] for m in models]
    bb = ax.bar(xm - w/2, bat_pct, w, color=TEAL, edgecolor=INK, lw=0.55, label="Usability Battery (/8, incl. 3-fact RAG + exec Python)")
    bd = ax.bar(xm + w/2, deep_pct, w, color=SLATE, edgecolor=INK, lw=0.55, label="20-Prompt Deep Eval (/20)")
    for b, m in zip(bb, models):
        ax.text(b.get_x() + b.get_width()/2, m[1] + 2.0, m[3], ha="center", va="bottom", fontsize=6.4, fontweight="bold", color=TEAL)
    for b, m in zip(bd, models):
        ax.text(b.get_x() + b.get_width()/2, m[2] + 2.0, m[4], ha="center", va="bottom", fontsize=6.4, color=INK)
    ax.set_xticks(xm)
    ax.set_xticklabels([m[0] for m in models], fontsize=7.0, fontweight="bold")
    ax.set_ylim(0, 118)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Pass Rate (%)")
    ax.set_title("Capability Floor: *sel-485m Matches 650 MiB Battery (6/8)", fontsize=10.3, fontweight="bold")
    ax.legend(loc="upper right", fontsize=7.2, frameon=True)

    fig.text(
        0.5, 0.016,
        "Measured peak RAM @ -c 4096 q8_0 KV: sel-485m = 660.1 MiB | inv-400m = 576.9 MiB (still passes 3/3 1,554-tok RAG!) | gpsqx-391m = 567.6 MiB. "
        "Note: v1.1 IQ1_S-imatrix (416.3 MiB, 2-chunk PPL 491.3) is omitted from left log-PPL curve to keep 4-chunk pairing strict.",
        ha="center", fontsize=7.8, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_8_sub400_frontier.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


def main() -> None:
    setup()
    chart_phase_transition()
    chart_sub400_frontier()


if __name__ == "__main__":
    main()
