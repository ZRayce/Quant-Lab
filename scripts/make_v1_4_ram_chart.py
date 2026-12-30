"""Plot QuantLab v1.4 measured peak process RAM (MiB) vs held-out score & JSON grammar."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
USAB_JSON = RESULTS / "data/v1_4_usability.json"

BG = "#FAF8F4"
PANEL = "#FFFFFF"
INK = "#1C1917"
MUTED = "#6B655D"
GRID = "#E6E0D5"
TERRACOTTA = "#C46243"
TEAL = "#0F766E"
SLATE = "#64748B"

SHORT_LABELS = {
    "Q4_K_M-imatrix": "Q4_K_M\nimatrix",
    "v1.3-IQ3_M-embq4": "v1.3 IQ3_M\nembq4",
    "v1.3-IQ3_M-embq3": "v1.3 IQ3_M\nembq3",
    "v1.4-IQ3_M-embiq3xxs": "v1.4 IQ3_M\nembiq3xxs",
    "v1.3-surg-swiglu-d2s-g2xs": "v1.3 SwiGLU\nd2s-g2xs",
    "v1.4-xray-486m": "v1.4 X-ray\n486m",
}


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
        "font.size": 9.3,
        "savefig.facecolor": BG,
    })


def main() -> None:
    setup()
    data = json.loads(USAB_JSON.read_text(encoding="utf-8"))
    models = data["models"]
    ctx = data.get("ctx_size", 512)

    labels = [SHORT_LABELS.get(m["variant"], m["variant"]) for m in models]
    file_mib = [float(m["size_mib"]) for m in models]
    peak_mib = [float(m["peak_working_set_mib"]) for m in models]
    holdout = [int(m["holdout_passed"]) for m in models]
    gram_ok = [bool(m["grammar_json_passed"]) for m in models]

    fig, axes = plt.subplots(1, 2, figsize=(14.4, 5.4))
    fig.suptitle(
        "QuantLab v1.4: Real Measured Peak Process RAM vs Unseen Held-Out Score",
        fontsize=14, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        f"Win32 PeakWorkingSet64 via llama-server (-c {ctx} -b 128 -ub 64 -np 1 -lm mmap --no-warmup)  |  8 fresh held-out prompts",
        ha="center", fontsize=9.0, color=MUTED,
    )

    # Panel 1: File Size vs Measured Peak Working Set RAM
    ax = axes[0]
    x = np.arange(len(models))
    w = 0.37
    b1 = ax.bar(x - w / 2, file_mib, w, color=SLATE, label="GGUF file size (MiB)")
    b2 = ax.bar(x + w / 2, peak_mib, w, color=TERRACOTTA, label="Peak process RAM (MiB)")
    ax.axhline(1024, color=TEAL, linestyle=":", linewidth=1.3, label="1,024 MiB (1 GiB free RAM line)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.0, fontweight="bold")
    ax.set_ylabel("Memory / Size (MiB)")
    ax.set_ylim(0, max(peak_mib) * 1.22)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_title("Disk Size vs Measured Peak Process RAM", fontsize=10.5, fontweight="bold")
    for bar, val in zip(b1, file_mib):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 18, f"{val:.0f}", ha="center", va="bottom", fontsize=7.6, color=INK)
    for bar, val in zip(b2, peak_mib):
        y_off = val - 68 if 980 <= val <= 1030 else val + 18
        txt_col = "#FFFFFF" if 980 <= val <= 1030 else TERRACOTTA
        va = "top" if 980 <= val <= 1030 else "bottom"
        ax.text(bar.get_x() + bar.get_width() / 2, y_off, f"{val:.0f}", ha="center", va=va, fontsize=7.6, fontweight="bold", color=txt_col)
    ax.legend(loc="upper right", fontsize=7.9, frameon=True)

    # Panel 2: Peak Process RAM vs Held-Out Score (/8) + JSON grammar marker
    ax = axes[1]
    for m, ram, sc, ok in zip(models, peak_mib, holdout, gram_ok):
        color = TEAL if ok else TERRACOTTA
        marker = "o" if ok else "s"
        ax.scatter(ram, sc, s=155, color=color, marker=marker, edgecolor=INK, linewidth=0.9, zorder=4)

    # Hand-tuned label offsets to guarantee zero overlaps
    offsets = {
        "Q4_K_M-imatrix": (-18, -28, "right"),
        "v1.3-IQ3_M-embq4": (-12, -26, "right"),
        "v1.3-IQ3_M-embq3": (14, -18, "left"),
        "v1.4-IQ3_M-embiq3xxs": (12, 12, "left"),
        "v1.3-surg-swiglu-d2s-g2xs": (10, 16, "left"),
        "v1.4-xray-486m": (12, 8, "left"),
    }
    for m, ram, sc in zip(models, peak_mib, holdout):
        dx, dy, ha = offsets.get(m["variant"], (0, 12, "center"))
        short = SHORT_LABELS[m["variant"]].replace("\n", " ")
        ax.annotate(
            f"{short}\n({ram:.0f} MiB, {sc}/8)",
            xy=(ram, sc),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=7.6,
            fontweight="bold" if m["variant"] == "v1.4-IQ3_M-embiq3xxs" else "normal",
            ha=ha,
            va="center",
            color=INK,
        )

    ax.axvline(1024, color=TEAL, linestyle=":", linewidth=1.3)
    ax.text(1032, 0.55, "1 GiB line", fontsize=7.6, color=TEAL, fontweight="bold", va="bottom")
    ax.set_xlim(560, 1440)
    ax.set_ylim(0.3, 7.2)
    ax.set_yticks(range(1, 8))
    ax.grid(True, color=GRID, linestyle="--")
    ax.set_xlabel("Peak Process Working Set RAM (MiB, lower = lighter)")
    ax.set_ylabel("Unseen Held-Out Prompts Passed (/8)")
    ax.set_title("Lighter RAM vs Fresh Held-Out Generalization", fontsize=10.5, fontweight="bold")

    # Legend proxies
    h_pass = plt.Line2D([], [], color=TEAL, marker="o", linestyle="None", markersize=8.5, markeredgecolor=INK, label="Grammar JSON: exact values (PASS)")
    h_fail = plt.Line2D([], [], color=TERRACOTTA, marker="s", linestyle="None", markersize=8.5, markeredgecolor=INK, label="Grammar JSON: valid syntax, math slip")
    ax.legend(handles=[h_pass, h_fail], loc="lower right", fontsize=7.9, frameon=True)

    fig.text(
        0.5, 0.018,
        "Note: holdout_shopping hit max_tokens=128 mid-step on the top 5 models (all computed $28 + $9 = $37 correctly). "
        "v1.4-IQ3_M-embiq3xxs leads unseen held-out (6/8) at 834.7 MiB peak RAM.",
        ha="center", fontsize=8.0, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_4_ram_holdout.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
