"""Plot Qwen2.5-1.5B-Instruct X-ray super-weight profile + v1.4 matched-size wins."""

from __future__ import annotations

import csv
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
STATS_TXT = RESULTS / "reports/imatrix_v1_3_stats.txt"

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
        "font.size": 9.5,
        "savefig.facecolor": BG,
    })


def parse_ffn_down_stats() -> list[tuple[int, float, float, float]]:
    txt = STATS_TXT.read_text(encoding="utf-8", errors="replace")
    rows = []
    pat = re.compile(
        r"^\s*(\d+)\s*\|\s*blk\.(\d+)\.ffn_down\.weight\s*\|\s*[-\d.]+\s+[-\d.]+\s+[-\d.]+\s+([\d.]+)\s+([\d.]+)%\s*\|\s*([\d.]+)",
        re.MULTILINE,
    )
    for m in pat.finditer(txt):
        layer = int(m.group(2))
        kurt = float(m.group(3))
        hnorm = float(m.group(4))
        energy = float(m.group(5))
        rows.append((layer, kurt, energy, hnorm))
    rows.sort(key=lambda r: r[0])
    return rows


def main() -> None:
    setup()
    ffn = parse_ffn_down_stats()
    layers = [r[0] for r in ffn]
    kurt = [r[1] for r in ffn]
    energy = [r[2] for r in ffn]

    fig, axes = plt.subplots(1, 2, figsize=(14.6, 5.4))
    fig.suptitle(
        "X-Ray Inside Qwen2.5-1.5B-Instruct: Super-Weight Outlier Spikes Across All 28 Layers",
        fontsize=14, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "Measured via llama-imatrix --show-statistics on qwen-1.5b-imatrix-v1.3.gguf (ffn_down tensors)",
        ha="center", fontsize=9.2, color=MUTED,
    )

    # Panel 1: Kurtosis (outlier extremeness)
    ax = axes[0]
    cols = [TERRACOTTA if l in (1, 2, 24, 26, 27) else (TEAL if 6 <= l <= 20 else SLATE) for l in layers]
    ax.bar(layers, kurt, color=cols, width=0.72)
    ax.set_yscale("log")
    ax.set_xlim(-1.0, 28.4)
    ax.set_ylim(5, 16000)
    ax.set_xticks(range(0, 28, 2))
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_title("Activation Kurtosis (Log Scale, Higher = Extreme Outliers)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Transformer Layer (blk.0 .. blk.27)")
    ax.set_ylabel("Kurtosis (log scale)")
    for l, k, _, _ in ffn:
        if l == 1:
            ax.text(l - 0.15, k * 1.24, f"blk.{l}\n{k:,.0f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=TERRACOTTA)
        elif l == 2:
            ax.text(l + 0.35, k * 1.18, f"blk.{l}\n{k:,.0f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=TERRACOTTA)
        elif l == 24:
            ax.text(l, k * 1.18, f"blk.{l}\n{k:,.0f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=TERRACOTTA)
        elif l == 26:
            ax.text(l - 0.35, k * 1.22, f"blk.{l}\n{k:,.0f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=TERRACOTTA)
        elif l == 27:
            ax.text(l + 0.55, k * 1.12, f"blk.{l}\n{k:,.0f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=TERRACOTTA)

    # Panel 2: Sum E[A^2] energy
    ax = axes[1]
    ax.bar(layers, energy, color=cols, width=0.72)
    ax.set_yscale("log")
    ax.set_xlim(-1.0, 28.4)
    ax.set_ylim(80, 260000)
    ax.set_xticks(range(0, 28, 2))
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_title("Activation Energy (Log Scale, ∑ E[A²])", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Transformer Layer (blk.0 .. blk.27)")
    ax.set_ylabel("∑ E[A²] (log scale)")
    for l, _, e, _ in ffn:
        if l == 1:
            ax.text(l - 0.15, e * 1.26, f"blk.{l}\n{e:,.0f}", ha="right", va="bottom", fontsize=6.9, fontweight="bold", color=TERRACOTTA)
        elif l == 2:
            ax.text(l + 0.30, e * 1.18, f"blk.{l}\n{e:,.0f}", ha="left", va="bottom", fontsize=6.9, fontweight="bold", color=TERRACOTTA)
        elif l == 26:
            ax.text(l - 0.30, e * 1.24, f"blk.{l}\n{e:,.0f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=TERRACOTTA)
        elif l == 27:
            ax.text(l + 0.55, e * 1.12, f"blk.{l}\n{e:,.0f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=TERRACOTTA)

    fig.text(
        0.5, 0.02,
        "Terracotta: protected super-weight layers (blk.1, 2, 24, 26, 27).  Teal: calm middle zone (blk.6..20, low energy & high H Norm 85-98%).  "
        "Notice blk.0 ffn_down energy is only 126 vs 50,090 in blk.1 and 78,268 in blk.26.",
        ha="center", fontsize=8.0, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out1 = RESULTS / "charts/quantlab_v1_4_xray_profile.png"
    fig.savefig(out1, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out1}")

    # Chart 2: v1.4 matched-size comparison vs v1.2/v1.3 baselines
    def load_csv(fn: str, key: str) -> dict[str, dict]:
        with (RESULTS / fn).open("r", encoding="utf-8", newline="") as f:
            return {r[key]: r for r in csv.DictReader(f)}

    v12 = load_csv("data/kld_summary_v1_2.csv", "variant")
    v13 = load_csv("data/v1_3_kld_summary.csv", "variant")
    v14_p = RESULTS / "data/v1_4_kld_summary.csv"
    if not v14_p.exists():
        return
    v14 = load_csv("data/v1_4_kld_summary.csv", "variant")

    comps = []
    pairs = [
        ("643-645 MiB\n(embiq3xxs vs v1.3 surg)", float(v13["v1.3-surg-iq3xxs-attnQ4"]["mean_kld"]), v14.get("v1.4-IQ3_M-embiq3xxs")),
        ("581-586 MiB\n(vs v1.3 IQ2_S)", float(v13["v1.3-surg-iq2s-attnQ4"]["mean_kld"]), v14.get("v1.4-xray-581m")),
        ("527 MiB\n(vs v1.3 SwiGLU)", float(v13["v1.3-surg-swiglu-d2s-g2xs"]["mean_kld"]), v14.get("v1.4-xray-527m")),
        ("486-487 MiB\n(vs v1.2 IQ2_XXS)", float(v12["IQ2_XXS-imatrix"]["mean_kld"]), v14.get("v1.4-xray-486m")),
        ("436-443 MiB\n(vs v1.2 IQ1_M)", float(v12["IQ1_M-imatrix"]["mean_kld"]), v14.get("v1.4-xray-436m")),
    ]
    for label, prev_k, new_r in pairs:
        if new_r and new_r.get("mean_kld"):
            comps.append((label, prev_k, float(new_r["mean_kld"])))

    if comps:
        fig, ax = plt.subplots(figsize=(12.2, 5.2))
        fig.suptitle(
            "QuantLab v1.4: Matched-Size KLD vs Previous Best (Including Negative Ablations)",
            fontsize=13.5, fontweight="bold", y=0.97, family="Georgia",
        )
        x = np.arange(len(comps))
        w = 0.36
        b1 = ax.bar(x - w / 2, [c[1] for c in comps], w, color=SLATE, label="Previous best at matched size")
        b2 = ax.bar(x + w / 2, [c[2] for c in comps], w, color=TERRACOTTA, label="v1.4 build at matched size")
        ax.set_xticks(x)
        ax.set_xticklabels([c[0] for c in comps], fontsize=8.8, fontweight="bold")
        ax.set_ylabel("Mean KLD vs F16 (lower = better)")
        ax.set_ylim(0, max(c[1] for c in comps) * 1.24)
        ax.grid(True, axis="y", color=GRID, linestyle="--")
        for bar, c in zip(b1, comps):
            ax.text(bar.get_x() + bar.get_width() / 2, c[1] + 0.04, f"{c[1]:.3f}", ha="center", va="bottom", fontsize=8.0)
        for bar, c in zip(b2, comps):
            pct = (1.0 - c[2] / c[1]) * 100.0
            sign = f"-{pct:.0f}%" if pct >= 0 else f"+{abs(pct):.0f}%"
            ax.text(bar.get_x() + bar.get_width() / 2, c[2] + 0.04, f"{c[2]:.3f}\n({sign})", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=TERRACOTTA if pct > 0 else INK)
        ax.legend(loc="upper left", fontsize=8.8, frameon=True)
        fig.text(
            0.5, 0.015,
            "Negative % = lower KLD (improvement). Positive % = higher KLD (regression). "
            "q6_K monster overrides regressed at 527-581 MiB by starving calm middle layers.",
            ha="center", fontsize=8.0, color=MUTED,
        )
        plt.tight_layout(rect=[0, 0.045, 1, 0.91])
        out2 = RESULTS / "charts/quantlab_v1_4_xray_gains.png"
        fig.savefig(out2, dpi=150, facecolor=BG)
        plt.close(fig)
        print(f"Wrote {out2}")


if __name__ == "__main__":
    main()
