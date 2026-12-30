"""Generate QuantLab v1.2 compression-cliff and problem-solving charts (matplotlib).

Reads strictly from results/data/kld_summary_v1_1.csv, results/data/kld_summary_v1_2.csv,
results/data/problem_solving_results.json, results/data/benchmarks_cpu_v1_2.csv, and
metadata/MANIFEST.json.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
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
C_RED = "#B91C1C"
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


def load_all_imatrix_kld() -> list[dict]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    rows = []
    for item in manifest.get("files", []):
        if item.get("role") != "quantized_model":
            continue
        if item.get("kld_vs_f16") is None or item.get("same_top_p_pct") is None:
            continue
        # Focus the v1.2 cliff curve on imatrix models + Q8_0 anchor
        if item["imatrix"] or item["variant"] == "Q8_0":
            rows.append({
                "variant": item["variant"],
                "size_mib": float(item["size_mib"]),
                "kld": float(item["kld_vs_f16"]),
                "kld_std": float(item.get("kld_std") or 0.0),
                "top_p": float(item["same_top_p_pct"]),
                "ppl": float(item.get("measured_ppl") or 0.0),
            })
    rows.sort(key=lambda r: r["size_mib"], reverse=True)
    return rows


def make_cliff_chart(rows: list[dict]) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(15.0, 5.9))
    fig.suptitle(
        "QuantLab v1.2: How Low Can Qwen2.5-1.5B Go? (1,570 MiB Down to 365 MiB)",
        fontsize=14,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.92,
        "imatrix ladder + Q8_0 anchor | WikiText-2 (-c 512 --chunks 2, 510 scored tokens) | Highlighted: sub-700 MiB sweet spot and collapse zone",
        ha="center",
        fontsize=9.2,
        color=C_SLATE,
    )

    xs = [r["size_mib"] for r in rows]
    klds = [r["kld"] for r in rows]
    tops = [r["top_p"] for r in rows]

    # Panel 1: Mean KLD (log scale)
    ax = axes[0]
    ax.axvspan(525, 340, color="#FEE2E2", alpha=0.55, label="Collapse zone (<525 MiB)")
    ax.axvspan(750, 675, color="#CCFBF1", alpha=0.55, label="Intact floor (683 to 741 MiB)")
    ax.plot(xs, klds, "-o", color=C_TEAL, linewidth=2.0, markersize=6.5, zorder=4)
    ax.set_yscale("log")
    ax.set_ylim(0.001, 55)
    ax.set_xlim(1640, 330)
    ax.grid(True, which="both", axis="both", linestyle="--", alpha=0.6)
    ax.set_title("Mean KLD vs F16 (Log Scale, Lower = Better)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Model File Size (MiB, smaller moving right)")
    ax.set_ylabel("Mean KLD vs F16 (log scale)")

    # Selective non-overlapping callouts
    key_labels = {
        "Q8_0": ("Q8_0\n0.002", (0, 18)),
        "Q5_K_M-imatrix": ("Q5_K_M*\n0.020", (-18, 22)),
        "Q4_K_M-imatrix": ("Q4_K_M*\n0.033", (18, -28)),
        "Q3_K_M-imatrix": ("Q3_K_M*\n0.106", (-48, 4)),
        "IQ3_M-embq4-imatrix": ("IQ3_M-embq4*\n683 MiB | 0.168", (8, -36)),
        "IQ2_M-imatrix": ("IQ2_M*\n0.41", (-58, 16)),
        "IQ2_XS-embq4-imatrix": ("IQ2_XS-embq4*\n497 MiB | 0.68", (28, -32)),
        "IQ1_M-imatrix": ("IQ1_M*\n2.79", (-60, 14)),
        "IQ1_S-imatrix": ("IQ1_S*\n3.92", (2, -32)),
        "Q1_0-imatrix": ("Q1_0*\n365 MiB\nKLD 23.0", (-56, 12)),
    }
    by_v = {r["variant"]: r for r in rows}
    for v, (txt, (dx, dy)) in key_labels.items():
        if v in by_v:
            r = by_v[v]
            ax.annotate(
                txt,
                (r["size_mib"], r["kld"]),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=7.0,
                ha="center",
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="#CBD5E1", lw=0.5, alpha=0.92),
                arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.7),
            )
    ax.legend(loc="upper left", fontsize=8.0, frameon=True)

    # Panel 2: Same top token agreement (%)
    ax = axes[1]
    ax.axvspan(525, 340, color="#FEE2E2", alpha=0.55)
    ax.axvspan(750, 675, color="#CCFBF1", alpha=0.55)
    ax.plot(xs, tops, "-s", color=C_BLUE, linewidth=2.0, markersize=6.5, zorder=4)
    ax.set_ylim(-4, 106)
    ax.set_xlim(1640, 330)
    ax.grid(True, axis="both", linestyle="--", alpha=0.6)
    ax.set_title("Same Top Next-Token vs F16 (Higher = Better)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Model File Size (MiB, smaller moving right)")
    ax.set_ylabel("Top-Token Agreement (%)")

    top_labels = {
        "Q8_0": ("Q8_0\n98.4%", (0, -26)),
        "Q5_K_M-imatrix": ("Q5_K_M*\n94.7%", (-20, -26)),
        "Q3_K_M-imatrix": ("Q3_K_M*\n87.6%", (-48, 16)),
        "IQ3_XS-imatrix": ("IQ3_XS*\n87.1%", (46, 16)),
        "IQ3_M-embq4-imatrix": ("IQ3_M-embq4*\n82.7%", (-46, -26)),
        "IQ2_M-imatrix": ("IQ2_M*\n73.7%", (38, 12)),
        "IQ2_XXS-imatrix": ("IQ2_XXS*\n58.8%", (-48, -14)),
        "IQ1_M-imatrix": ("IQ1_M*\n32.7%", (-46, 12)),
        "IQ1_S-imatrix": ("IQ1_S*\n23.3%", (-46, -4)),
        "Q1_0-imatrix": ("Q1_0*\n0.6%", (-48, 10)),
    }
    for v, (txt, (dx, dy)) in top_labels.items():
        if v in by_v:
            r = by_v[v]
            ax.annotate(
                txt,
                (r["size_mib"], r["top_p"]),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=7.0,
                ha="center",
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="#CBD5E1", lw=0.5, alpha=0.92),
                arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.7),
            )

    fig.text(
        0.5,
        0.015,
        "* = imatrix calibrated with data/calib_wiki_train.txt. Q1_0-imatrix PPL hits 68.4 billion (total noise). "
        "Note: IQ3_M-embq4-imatrix (683.31 MiB) trims only the tied 152K-vocab embedding to q4_K.",
        ha="center",
        fontsize=8.2,
        color=C_SLATE,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.89])
    out = RESULTS / "charts/quantlab_v1_2_compression_cliff.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def make_ps_and_speed_chart() -> Path:
    ps_data = json.loads((RESULTS / "data/problem_solving_results.json").read_text(encoding="utf-8"))
    models = ps_data["models"]
    probs = [
        ("word_problem_rates", "Rates $20"),
        ("algebra_linear", "Algebra x=7"),
        ("logic_ordering", "Logic Order"),
        ("number_sequence", "Seq 95"),
        ("combinatorics_count", "Combo 36"),
        ("python_bug_logic", "Py Bug Fix"),
        ("algorithm_binary_search", "BinSearch"),
        ("constraint_json_plan", "JSON Plan"),
    ]

    # Build matrix: 0 = fail, 1 = FENCE* (valid JSON wrapped in fences), 2 = PASS
    mat = np.zeros((len(models), len(probs)), dtype=int)
    for i, m in enumerate(models):
        rmap = {r["prompt_id"]: r for r in m["results"]}
        for j, (pid, _) in enumerate(probs):
            r = rmap[pid]
            if r["passed"]:
                mat[i, j] = 2
            elif "after stripping markdown fences" in r["check_note"]:
                mat[i, j] = 1
            else:
                mat[i, j] = 0

    fig, axes = plt.subplots(1, 2, figsize=(16.2, 7.2), gridspec_kw={"width_ratios": [1.35, 1.0]})
    fig.suptitle(
        "QuantLab v1.2: 8-Task Problem-Solving Matrix and Paired CPU Speed",
        fontsize=14,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.935,
        "Left: Every model from 1,073 MiB down to 365 MiB (strict grading, -c 512, max_tokens=110) | Right: Paired llama-bench CPU decode speed (tg128)",
        ha="center",
        fontsize=9.2,
        color=C_SLATE,
    )

    ax = axes[0]
    cmap = ListedColormap(["#E2E8F0", "#F59E0B", C_TEAL])
    ax.imshow(mat, aspect="auto", cmap=cmap, vmin=0, vmax=2)
    ax.set_xticks(np.arange(len(probs)))
    ax.set_xticklabels([lb for _, lb in probs], rotation=28, ha="right", fontsize=8.4)
    ax.set_yticks(np.arange(len(models)))
    ax.set_yticklabels([f"{m['variant']} ({m['size_mib']:.0f} MiB)" for m in models], fontsize=8.2)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            txt = "PASS" if v == 2 else ("FENCE*" if v == 1 else ".")
            col = "white" if v == 2 else ("#1B2430" if v == 1 else "#64748B")
            ax.text(j, i, txt, ha="center", va="center", fontsize=7.0, fontweight="bold" if v > 0 else "normal", color=col)
    ax.set_xticks(np.arange(-0.5, len(probs), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(models), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.4)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.legend(
        handles=[
            Patch(facecolor=C_TEAL, label="PASS (strict)"),
            Patch(facecolor="#F59E0B", label="FENCE* (valid JSON, markdown fences)"),
            Patch(facecolor="#E2E8F0", label="fail"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.18),
        ncol=3,
        fontsize=8.0,
        frameon=True,
    )
    ax.set_title("Problem-Solving Matrix (Sorted Largest to Smallest)", fontsize=10.8, fontweight="bold")

    # Right: Paired v1.2 CPU speed (tg128)
    ax = axes[1]
    bench_csv = RESULTS / "data/benchmarks_cpu_v1_2.csv"
    with bench_csv.open("r", encoding="utf-8", newline="") as f:
        brows = list(csv.DictReader(f))
    labels = [f"{r['quant_format']}\n({float(r['file_size_mib']):.0f} MiB)" for r in brows]
    tg = [float(r["gen_tok_s"]) for r in brows]
    tg_s = [float(r["gen_std"]) for r in brows]
    y_pos = np.arange(len(labels))
    colors = [C_AMBER if r["quant_format"] == "IQ3_M-embq4-imatrix" else (C_BLUE if "embq4" in r["quant_format"] else C_TEAL) for r in brows]
    bars = ax.barh(y_pos, tg, xerr=tg_s, color=colors, height=0.62, capsize=3, ecolor="#0F172A")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=8.1)
    ax.invert_yaxis()
    mx = max(v + e for v, e in zip(tg, tg_s)) * 1.24
    ax.set_xlim(0, mx)
    ax.grid(True, axis="x", linestyle="--", alpha=0.65)
    for bar, v, e in zip(bars, tg, tg_s):
        ax.text(v + e + mx * 0.02, bar.get_y() + bar.get_height() / 2, f"{v:.2f} +/- {e:.2f}", va="center", fontsize=8.0, fontweight="bold")
    ax.set_title("Paired v1.2 CPU Write Speed (tg128)\n-dev none -ngl 0 -t 4 -p 128 -n 128 -r 3 -fa off", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Tokens / sec (higher is faster)")
    ax.legend(
        handles=[
            Patch(facecolor=C_AMBER, label="IQ3_M-embq4 (683 MiB champion)"),
            Patch(facecolor=C_BLUE, label="IQ2_XS-embq4 (497 MiB, 0/8 PS)"),
            Patch(facecolor=C_TEAL, label="Standard imatrix / auto"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.15),
        ncol=1,
        fontsize=8.0,
        frameon=True,
    )

    plt.tight_layout(rect=[0, 0.08, 1, 0.91])
    out = RESULTS / "charts/quantlab_v1_2_problem_solving.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main() -> None:
    setup_style()
    rows = load_all_imatrix_kld()
    print(f"Loaded {len(rows)} models for v1.2 cliff chart.")
    print(f"Wrote {make_cliff_chart(rows)}")
    print(f"Wrote {make_ps_and_speed_chart()}")


if __name__ == "__main__":
    main()
