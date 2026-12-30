"""Generate QuantLab v2.0 capstone chart:
Left: Controlled exact-byte A/B test of v1.3 multi-domain imatrix vs v2.0 Q8_0 on-policy
      self-calibration on 1,530 strictly held-out WikiText-2 tokens (|z| <= 0.49 tie!).
Right: QuantLab v1.0 -> v2.0 best Pareto picks (20-prompt deep eval & 8-check usability
       battery from 940 MiB down to 400 MiB).
"""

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
TEAL = "#0F766E"
SLATE = "#64748B"
TERRACOTTA = "#C46243"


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
        "font.size": 8.9,
        "savefig.facecolor": BG,
    })


def main() -> None:
    setup()
    v19 = {r["variant"]: r for r in csv.DictReader((RESULTS / "data/v1_9_holdout_6chunk.csv").open("r", encoding="utf-8"))}
    v20 = {r["variant"]: r for r in csv.DictReader((RESULTS / "data/v2_0_onpolicy_holdout_6chunk.csv").open("r", encoding="utf-8"))}

    fig, axes = plt.subplots(1, 2, figsize=(15.4, 5.65))
    fig.suptitle(
        "QuantLab v2.0 Capstone: On-Policy Calibration Check & Complete v1.0-v2.0 Frontier",
        fontsize=13.5, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "87 verified GGUF files on disk  |  Qwen2.5-1.5B-Instruct (2,950.35 MiB F16)  |  Intel i5-1135G7 CPU, 8 GB RAM, llama.cpp b13494",
        ha="center", fontsize=8.6, color=MUTED,
    )

    # Panel 1: Exact-byte A/B test (v1.3 imatrix vs v2.0 Q8_0 on-policy) on 1,530 held-out tokens
    ax = axes[0]
    pairs = [
        ("484.99 MiB\nsel-485m", "v1.8-sel-485m", "v2.0-onpolicy-sel-485m", "z=-0.15\n(-0.7%)"),
        ("435.00 MiB\nsel-435m", "v1.9-sel-435m", "v2.0-onpolicy-sel-435m", "z=+0.02\n(+0.1%)"),
        ("400.00 MiB\nsel-400m", "v1.8-inv-auto-400m", "v2.0-onpolicy-sel-400m", "z=+0.49\n(+1.6%)"),
    ]
    x = np.arange(len(pairs))
    w = 0.35
    k13 = [float(v19[a]["mean_kld"]) for _, a, _, _ in pairs]
    e13 = [float(v19[a]["kld_std"]) for _, a, _, _ in pairs]
    k20 = [float(v20[b]["mean_kld"]) for _, _, b, _ in pairs]
    e20 = [float(v20[b]["kld_std"]) for _, _, b, _ in pairs]

    ax.bar(x - w / 2, k13, w, yerr=e13, capsize=4, color=TEAL, edgecolor=INK, lw=0.6, label="v1.3 multi-domain imatrix (+0 B)")
    ax.bar(x + w / 2, k20, w, yerr=e20, capsize=4, color=TERRACOTTA, edgecolor=INK, lw=0.6, label="v2.0 Q8_0 on-policy imatrix (+0 B)")

    for i, (va, ea, vb, eb, (_, _, _, note)) in enumerate(zip(k13, e13, k20, e20, pairs)):
        ax.text(i - w / 2, va + ea + 0.03, f"{va:.3f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=TEAL)
        ax.text(i + w / 2, vb + eb + 0.03, f"{vb:.3f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=TERRACOTTA)
        top_y = max(va + ea, vb + eb) + 0.14
        ax.text(i, top_y, note, ha="center", va="bottom", fontsize=6.9, color=MUTED)

    ax.set_xticks(x)
    ax.set_xticklabels([p[0] for p in pairs], fontsize=8.8, fontweight="bold")
    ax.set_ylim(0, 2.08)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Held-Out Mean KLD (+/- 1 SE, lower is better)")
    ax.set_title("On-Policy Calibration Ties v1.3 imatrix (|z| <= 0.49)", fontsize=10.3, fontweight="bold")
    ax.legend(loc="upper left", fontsize=7.8, frameon=True)

    # Panel 2: Final QuantLab v1.0 -> v2.0 Picks (Deep /20 & Battery /8)
    ax = axes[1]
    picks = [
        ("Q4_K_M\n940 MiB", 8 / 8 * 100, 15 / 20 * 100, "8/8", "15/20"),
        ("embq4\n683 MiB", 6 / 8 * 100, 15 / 20 * 100, "6/8*", "15/20"),
        ("embiq3xxs\n643 MiB", 7 / 8 * 100, 14 / 20 * 100, "7/8", "14/20"),
        ("auto-525m\n525 MiB", 6 / 8 * 100, 12 / 20 * 100, "6/8", "12/20"),
        ("sel-485m\n485 MiB", 6 / 8 * 100, 9 / 20 * 100, "6/8", "9/20"),
        ("v2.0-485m\n485 MiB", 5 / 8 * 100, 7 / 20 * 100, "5/8", "7/20"),
        ("v2.0-435m\n435 MiB", 2 / 8 * 100, 6 / 20 * 100, "2/8", "6/20"),
        ("v2.0-400m\n400 MiB", 1 / 8 * 100, 4 / 20 * 100, "1/8", "4/20"),
    ]
    xp = np.arange(len(picks))
    wb = 0.37
    bb = ax.bar(xp - wb / 2, [p[1] for p in picks], wb, color=TEAL, edgecolor=INK, lw=0.55, label="Usability Battery (/8, @ 4K q8_0 KV)")
    bd = ax.bar(xp + wb / 2, [p[2] for p in picks], wb, color=SLATE, edgecolor=INK, lw=0.55, label="20-Prompt Deep Eval (/20)")
    for b, p in zip(bb, picks):
        ax.text(b.get_x() + b.get_width() / 2, p[1] + 2.0, p[3], ha="center", va="bottom", fontsize=6.5, fontweight="bold", color=TEAL)
    for b, p in zip(bd, picks):
        ax.text(b.get_x() + b.get_width() / 2, p[2] + 2.0, p[4], ha="center", va="bottom", fontsize=6.5, color=INK)
    ax.set_xticks(xp)
    ax.set_xticklabels([p[0] for p in picks], fontsize=7.2, fontweight="bold")
    ax.set_ylim(0, 118)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Pass Rate (%)")
    ax.set_title("Final v1.0-v2.0 Picks: Practical Capability vs Size", fontsize=10.3, fontweight="bold")
    ax.legend(loc="upper right", fontsize=7.4, frameon=True)

    fig.text(
        0.5, 0.016,
        "Left: Q8_0 proxy (KLD 0.0022 vs F16) generated 24 disjoint answers; imatrix itself ran on F16 (20 chunks). "
        "v2.0 nudged 435m/400m deep scores up (4->6/20, 2->4/20) but lost 3/3 RAG at 400m. "
        "*embq4 wrote valid palindrome code using `import re`.",
        ha="center", fontsize=7.7, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out = RESULTS / "charts/quantlab_v2_0_capstone.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
