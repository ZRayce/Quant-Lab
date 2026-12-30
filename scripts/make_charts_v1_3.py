"""Generate QuantLab v1.3 breakthrough comparison charts (matplotlib)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
MANIFEST_PATH = ROOT / "metadata" / "MANIFEST.json"

BG = "#F8F9FA"
PANEL_BG = "#FFFFFF"
TEXT = "#1B2430"
GRID = "#DCE3EA"
C_TEAL = "#0F766E"
C_BLUE = "#1D4ED8"
C_AMBER = "#D97706"
C_ORANGE = "#C2410C"
C_SLATE = "#475569"


def setup_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": BG,
        "axes.facecolor": PANEL_BG,
        "axes.edgecolor": "#CBD5E1",
        "axes.labelcolor": TEXT,
        "axes.titlecolor": TEXT,
        "xtick.color": TEXT,
        "ytick.color": TEXT,
        "text.color": TEXT,
        "font.size": 9.8,
        "font.family": "DejaVu Sans",
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "savefig.facecolor": BG,
    })


def load_csv_map(path: Path, key: str) -> dict[str, dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return {r[key]: r for r in csv.DictReader(f)}


def main() -> None:
    setup_style()
    v12 = load_csv_map(RESULTS / "data/kld_summary_v1_2.csv", "variant")
    v13 = load_csv_map(RESULTS / "data/v1_3_kld_summary.csv", "variant")
    v11 = load_csv_map(RESULTS / "data/kld_summary_v1_1.csv", "variant")
    v13_b = load_csv_map(RESULTS / "data/v1_3_benchmarks_cpu.csv", "quant_format")

    # Chart 1: Same-size / matched-budget v1.1/v1.2 vs v1.3 breakthrough chart
    fig, axes = plt.subplots(1, 2, figsize=(14.6, 5.6))
    fig.suptitle(
        "QuantLab v1.3 Breakthrough: Multi-Domain imatrix + Surgical Mixed Precision",
        fontsize=14,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.915,
        "Matched file sizes | Zero leakage (eval_corpus.txt untouched during calibration) | Lower Mean KLD = closer to F16",
        ha="center",
        fontsize=9.2,
        color=C_SLATE,
    )

    pairs = [
        ("683 MiB\n(IQ3_M-embq4)", float(v12["IQ3_M-embq4-imatrix"]["mean_kld"]), float(v13["v1.3-IQ3_M-embq4"]["mean_kld"]), "v1.2 Wiki-only", "v1.3 Multi-domain"),
        ("645 MiB\n(vs Q2_K)", float(v12["Q2_K-imatrix"]["mean_kld"]), float(v13["v1.3-surg-iq3xxs-attnQ4"]["mean_kld"]), "v1.2 Q2_K", "v1.3 Surg IQ3_XXS"),
        ("525-527 MiB\n(vs IQ2_XS)", float(v12["IQ2_XS-imatrix"]["mean_kld"]), float(v13["v1.3-surg-swiglu-d2s-g2xs"]["mean_kld"]), "v1.2 IQ2_XS", "v1.3 Surg SwiGLU"),
        ("500-511 MiB\n(vs target500m)", float(v12["target500m-imatrix"]["mean_kld"]), float(v13["v1.3-surg-swiglu-d2s-g2xxs"]["mean_kld"]), "v1.2 auto-500m", "v1.3 Surg SwiGLU"),
    ]

    ax = axes[0]
    x = np.arange(len(pairs))
    w = 0.35
    b1 = ax.bar(x - w / 2, [p[1] for p in pairs], w, color=C_ORANGE, label="Previous v1.2 baseline")
    b2 = ax.bar(x + w / 2, [p[2] for p in pairs], w, color=C_TEAL, label="New v1.3 multi-domain / surgical")
    ax.set_xticks(x)
    ax.set_xticklabels([p[0] for p in pairs], fontsize=8.6, fontweight="bold")
    ax.set_ylabel("Mean KLD vs F16 (lower = better)")
    ax.set_title("Matched-Size KLD Reductions (WikiText-2)", fontsize=10.8, fontweight="bold")
    ax.set_ylim(0, max(p[1] for p in pairs) * 1.24)
    ax.grid(True, axis="y", linestyle="--", alpha=0.65)
    for bar, p in zip(b1, pairs):
        ax.text(bar.get_x() + bar.get_width() / 2, p[1] + 0.015, f"{p[1]:.3f}", ha="center", va="bottom", fontsize=7.6)
    for bar, p in zip(b2, pairs):
        pct = (1.0 - p[2] / p[1]) * 100.0
        ax.text(bar.get_x() + bar.get_width() / 2, p[2] + 0.015, f"{p[2]:.3f}\n(-{pct:.0f}%)", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=C_TEAL)
    ax.axhline(float(v11["IQ3_M (imatrix)"]["mean_kld"]), color=C_BLUE, linestyle=":", linewidth=1.4, label="v1.1 IQ3_M (741 MiB): 0.137")
    ax.legend(loc="upper left", fontsize=8.0, frameon=True)

    # Panel 2: v1.3 Frontier (Size vs Mean KLD + Problem-Solving/Smoke badge)
    ax = axes[1]
    frontier = [
        ("v1.1 IQ3_M\n(741 MiB)", 740.69, float(v11["IQ3_M (imatrix)"]["mean_kld"]), C_BLUE),
        ("v1.3 IQ3_M-embq4\n(683 MiB)", 683.31, float(v13["v1.3-IQ3_M-embq4"]["mean_kld"]), C_TEAL),
        ("v1.3 IQ3_M-embq3\n(654 MiB)", 653.75, float(v13["v1.3-IQ3_M-embq3"]["mean_kld"]), C_TEAL),
        ("v1.3 Surg IQ3_XXS\n(645 MiB)", 644.86, float(v13["v1.3-surg-iq3xxs-attnQ4"]["mean_kld"]), C_TEAL),
        ("v1.3 Surg d3xxs/g2s\n(605 MiB)", 605.48, float(v13["v1.3-surg-swiglu-d3xxs-g2s"]["mean_kld"]), C_AMBER),
        ("v1.3 Surg IQ2_S\n(586 MiB)", 585.80, float(v13["v1.3-surg-iq2s-attnQ4"]["mean_kld"]), C_AMBER),
        ("v1.3 Surg d2s/g2xs\n(527 MiB)", 527.36, float(v13["v1.3-surg-swiglu-d2s-g2xs"]["mean_kld"]), C_TEAL),
        ("v1.3 Surg d2s/g2xxs\n(511 MiB)", 510.63, float(v13["v1.3-surg-swiglu-d2s-g2xxs"]["mean_kld"]), C_AMBER),
    ]
    xs = [f[1] for f in frontier]
    ys = [f[2] for f in frontier]
    ax.plot(xs, ys, "-", color="#94A3B8", linewidth=1.6, zorder=2)
    for lb, xv, yv, col in frontier:
        ax.scatter([xv], [yv], color=col, s=75, zorder=4)
    ann_offsets = {
        "v1.1 IQ3_M\n(741 MiB)": (-6, 18),
        "v1.3 IQ3_M-embq4\n(683 MiB)": (-4, -28),
        "v1.3 IQ3_M-embq3\n(654 MiB)": (-26, 20),
        "v1.3 Surg IQ3_XXS\n(645 MiB)": (24, -28),
        "v1.3 Surg d3xxs/g2s\n(605 MiB)": (-28, 16),
        "v1.3 Surg IQ2_S\n(586 MiB)": (34, -22),
        "v1.3 Surg d2s/g2xs\n(527 MiB)": (-36, 14),
        "v1.3 Surg d2s/g2xxs\n(511 MiB)": (-44, -14),
    }
    for lb, xv, yv, col in frontier:
        dx, dy = ann_offsets[lb]
        ax.annotate(
            lb.replace("\n", " "),
            (xv, yv),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=6.9,
            ha="center",
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="#CBD5E1", lw=0.5, alpha=0.92),
            arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.65),
        )
    ax.set_xlim(765, 480)
    ax.set_ylim(0.06, 0.72)
    ax.grid(True, linestyle="--", alpha=0.65)
    ax.set_xlabel("Model File Size (MiB, smaller moving right)")
    ax.set_ylabel("Mean KLD vs F16 (lower = better)")
    ax.set_title("v1.3 Pareto Frontier (511 to 741 MiB)", fontsize=10.8, fontweight="bold")
    ax.legend(
        handles=[
            Patch(facecolor=C_TEAL, label="Kept (models_archive/)"),
            Patch(facecolor=C_AMBER, label="Deprecated (models_archive/deprecated/)"),
            Patch(facecolor=C_BLUE, label="v1.1 IQ3_M anchor"),
        ],
        loc="upper left",
        fontsize=7.9,
        frameon=True,
    )

    plt.tight_layout(rect=[0, 0.03, 1, 0.89])
    out1 = RESULTS / "charts/quantlab_v1_3_breakthrough.png"
    fig.savefig(out1, dpi=150)
    plt.close(fig)
    print(f"Wrote {out1}")

    # Chart 2: Paired v1.3 CPU speed vs F16 shrink + problem-solving / smoke badge
    fig, ax = plt.subplots(figsize=(11.6, 5.2))
    fig.suptitle("QuantLab v1.3 Paired CPU Decode Speed (tg128) & Capability Badges", fontsize=13.5, fontweight="bold", y=0.97)
    order = [
        ("IQ3_M-imatrix", "v1.1 anchor | PS 4/8 | Smoke 5/8"),
        ("v1.3-IQ3_M-embq4", "NEW #1 INTACT | PS 3/8 (4/8 fenced) | Smoke 5/8"),
        ("v1.3-IQ3_M-embq3", "PS 4/8 | Smoke 5/8"),
        ("v1.3-surg-iq3xxs-attnQ4", "PS 3/8 | Smoke 4/8"),
        ("v1.3-surg-swiglu-d3xxs-g2s", "Deprecated | PS 2/8"),
        ("v1.3-surg-swiglu-d2s-g2xs", "ULTRA-TINY 527 MiB | PS 3/8 | Smoke 5/8"),
        ("v1.3-surg-swiglu-d2s-g2xxs", "Deprecated | PS 0/8"),
    ]
    labels = [f"{k}\n({float(v13_b[k]['file_size_mib']):.1f} MiB)" for k, _ in order]
    tg = [float(v13_b[k]["gen_tok_s"]) for k, _ in order]
    tgs = [float(v13_b[k]["gen_std"]) for k, _ in order]
    cols = [C_AMBER if "Deprecated" in note else (C_BLUE if "anchor" in note else C_TEAL) for _, note in order]
    y = np.arange(len(order))
    bars = ax.barh(y, tg, xerr=tgs, color=cols, height=0.62, capsize=3, ecolor="#0F172A")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.4)
    ax.invert_yaxis()
    ax.set_xlim(0, 24.5)
    ax.grid(True, axis="x", linestyle="--", alpha=0.65)
    for bar, v, e, (_, note) in zip(bars, tg, tgs, order):
        ax.text(v + e + 0.3, bar.get_y() + bar.get_height() / 2, f"{v:.2f} +/- {e:.2f} tok/s  |  {note}", va="center", fontsize=7.9, fontweight="bold" if "NEW" in note or "ULTRA" in note else "normal")
    ax.set_xlabel("CPU Token Generation Speed (tok/s, -dev none -ngl 0 -t 4 -p 128 -n 128 -r 3 -fa off)")
    plt.tight_layout(rect=[0, 0.02, 1, 0.91])
    out2 = RESULTS / "charts/quantlab_v1_3_speed_vs_capability.png"
    fig.savefig(out2, dpi=150)
    plt.close(fig)
    print(f"Wrote {out2}")


if __name__ == "__main__":
    main()
