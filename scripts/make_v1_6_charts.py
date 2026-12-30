"""Generate QuantLab v1.6 editorial research charts from real CSV/JSON files."""

from __future__ import annotations

import csv
import json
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


def load_csv(fn: str, key: str) -> dict[str, dict]:
    with (RESULTS / fn).open("r", encoding="utf-8", newline="") as f:
        return {r[key]: r for r in csv.DictReader(f)}


def chart_extreme_curve() -> None:
    v12 = load_csv("data/kld_summary_v1_2.csv", "variant")
    v14 = load_csv("data/v1_4_kld_summary.csv", "variant")
    v15 = load_csv("data/v1_5_kld_summary.csv", "variant")
    v16 = load_csv("data/v1_6_kld_summary.csv", "variant")

    # Left: Sub-560 MiB PPL comparison (log scale)
    bars_data = [
        ("IQ1_S\n416 MiB", float(v12["IQ1_S-imatrix"]["ppl_q"]), SLATE),
        ("v1.6 auto-400m\n400 MiB", float(v16["v1.6-auto-400m"]["ppl_q"]), TERRACOTTA),
        ("IQ1_M\n443 MiB", float(v12["IQ1_M-imatrix"]["ppl_q"]), SLATE),
        ("v1.5 auto-435m\n435 MiB", float(v15["v1.5-auto-435m"]["ppl_q"]), TEAL),
        ("v1.6 auto-460m\n460 MiB", float(v16["v1.6-auto-460m"]["ppl_q"]), TEAL),
        ("IQ2_XXS\n487 MiB", float(v12["IQ2_XXS-imatrix"]["ppl_q"]), SLATE),
        ("v1.5 auto-485m\n485 MiB", float(v15["v1.5-auto-485m"]["ppl_q"]), TEAL),
        ("v1.6 asym-495m\n485.5 MiB", float(v16["v1.6-asym-495m"]["ppl_q"]), TERRACOTTA),
    ]

    # Right: Combined n=20 Deep Eval across v1.5 + v1.6
    d15 = json.loads((RESULTS / "data/v1_5_deep_eval.json").read_text(encoding="utf-8"))["models"]
    d16 = json.loads((RESULTS / "data/v1_6_deep_eval.json").read_text(encoding="utf-8"))["models"]
    all_d = sorted(d15 + d16, key=lambda m: m["size_mib"], reverse=True)

    fig, axes = plt.subplots(1, 2, figsize=(15.4, 5.7))
    fig.suptitle(
        "QuantLab v1.6: Pushing Down to 400 MiB (15.1x Lower PPL) & Full 13-Model 20-Prompt Curve",
        fontsize=13.7, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "Qwen2.5-1.5B-Instruct (2,950.35 MiB F16)  |  Left: WikiText-2 PPL (log scale)  |  Right: 20 fresh disjoint prompts (all v1.5 + v1.6 tested)",
        ha="center", fontsize=8.8, color=MUTED,
    )

    ax = axes[0]
    x = np.arange(len(bars_data))
    bs = ax.bar(x, [b[1] for b in bars_data], color=[b[2] for b in bars_data], width=0.66, edgecolor=INK, linewidth=0.6)
    ax.set_yscale("log")
    ax.set_ylim(10, 1000)
    ax.set_xticks(x)
    ax.set_xticklabels([b[0] for b in bars_data], fontsize=7.1, fontweight="bold")
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Perplexity / PPL (log scale, lower is better)")
    ax.set_title("Sub-500 MiB Perplexity vs v1.2 Presets", fontsize=10.5, fontweight="bold")
    for bar, (_, val, col) in zip(bs, bars_data):
        ax.text(bar.get_x() + bar.get_width() / 2, val * 1.13, f"{val:.1f}", ha="center", va="bottom", fontsize=7.4, fontweight="bold", color=INK)

    ax = axes[1]
    sizes = [float(m["size_mib"]) for m in all_d]
    scores = [int(m["passed"]) for m in all_d]
    v_cols = [TERRACOTTA if m["variant"].startswith("v1.6") else (TEAL if m["variant"].startswith("v1.5-auto") else SLATE) for m in all_d]
    ax.scatter(sizes, scores, s=115, c=v_cols, edgecolor=INK, linewidth=0.8, zorder=4)
    ax.invert_xaxis()
    ax.set_xlim(985, 435)
    ax.set_ylim(2.0, 17.5)
    ax.set_yticks(range(4, 17, 2))
    ax.grid(True, color=GRID, linestyle="--")
    ax.set_xlabel("GGUF File Size (MiB, smaller is further right)")
    ax.set_ylabel("Fresh 20-Prompt Deep Eval (/20)")
    ax.set_title("Complete 20-Prompt Reasoning Curve (940 to 485 MiB)", fontsize=10.5, fontweight="bold")

    labels = {
        "Q4_K_M-imatrix": ("Q4_K_M-im", (0, -16, "center")),
        "v1.3-IQ3_M-embq4": ("v1.3 embq4", (-4, 15, "right")),
        "v1.4-IQ3_M-embiq3xxs": ("v1.4 embiq3xxs", (-6, 16, "center")),
        "v1.6-auto-650m": ("v1.6 auto-650m", (0, -18, "center")),
        "v1.5-auto-600m": ("v1.5 auto-600m", (0, 18, "center")),
        "v1.6-auto-560m": ("v1.6 auto-560m", (-18, -4, "right")),
        "v1.3-surg-swiglu-d2s-g2xs": ("d2s-g2xs", (-14, -18, "right")),
        "v1.5-auto-525m": ("v1.5 auto-525m", (0, 20, "center")),
        "v1.6-auto-525m-no1b": ("525m-no1b", (12, -4, "left")),
        "v1.5-swiglu-517m": ("swiglu-517m", (-14, -14, "right")),
        "v1.6-auto-505m": ("505m", (12, -16, "left")),
        "v1.6-asym-495m": ("v1.6 asym-495m\n(485.5 MiB)", (4, 24, "center")),
        "v1.5-auto-485m": ("auto-485m", (-10, -14, "right")),
    }
    for m in all_d:
        v = m["variant"]
        if v in labels:
            txt, (dx, dy, ha) = labels[v]
            ax.annotate(
                txt,
                xy=(float(m["size_mib"]), int(m["passed"])),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=6.7,
                ha=ha,
                fontweight="bold" if v in ("v1.6-asym-495m", "v1.5-auto-525m", "v1.4-IQ3_M-embiq3xxs") else "normal",
                color=TERRACOTTA if v == "v1.6-asym-495m" else INK,
                arrowprops=dict(arrowstyle="-", color="#A8A29E", lw=0.6, shrinkA=1, shrinkB=3),
            )

    h1 = plt.Line2D([], [], color=TERRACOTTA, marker="o", linestyle="None", markersize=8, markeredgecolor=INK, label="v1.6 builds")
    h2 = plt.Line2D([], [], color=TEAL, marker="o", linestyle="None", markersize=8, markeredgecolor=INK, label="v1.5 auto-Pareto")
    h3 = plt.Line2D([], [], color=SLATE, marker="o", linestyle="None", markersize=8, markeredgecolor=INK, label="v1.1-v1.5 baselines")
    ax.legend(handles=[h1, h2, h3], loc="lower left", fontsize=7.6, frameon=True)

    fig.text(
        0.5, 0.018,
        "v1.6-auto-400m cuts PPL 15.12x vs IQ1_S (491.3 -> 32.5) at 16.3 MiB smaller.  "
        "v1.6-asym-495m (485.5 MiB) beats v1.5-auto-485m on KLD (0.659 vs 0.665), PPL (17.1 vs 17.4), and deep eval (10/20 vs 4/20).",
        ha="center", fontsize=7.9, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_6_extreme_curve.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


def chart_usability_matrix() -> None:
    bat = json.loads((RESULTS / "data/v1_6_usability_battery.json").read_text(encoding="utf-8"))
    models = bat["models"]
    check_ids = [c["id"] for c in models[0]["checks"]]
    pretty_checks = {
        "multiturn_memory": "3-Turn Memory\n(JSON recall)",
        "tool_call_schema": "Tool-Call JSON\n(typed schema)",
        "sys_prompt_bullets": "System Rules\n(3 bullets, no coffee)",
        "exec_code_palindrome": "Exec Python\nis_palindrome()",
        "exec_code_clamp": "Exec Python\nclamp()",
        "exec_code_dedupe": "Exec Python\ndedupe()",
        "stability_no_loops": "No-Loop Stress\n(4-gram >= 0.85)",
        "long_ctx_3fact_rag": "3-Fact 1.5K RAG\n(c4096 q8_0 KV)",
    }
    row_labels = [
        f"{m['variant']}\n{m['size_mib']:.0f} MiB | {m['peak_ram_c4096_q8_mib']:.0f} MiB @4K  ({m['passed']}/8)"
        for m in models
    ]

    mat = np.array([[1 if c["passed"] else 0 for c in m["checks"]] for m in models], dtype=float)
    fig, ax = plt.subplots(figsize=(13.6, 5.5))
    fig.suptitle(
        "QuantLab v1.6 Real-World Usability Battery (Multi-Turn, Tool Call, Exec Python, 4K RAG)",
        fontsize=13.5, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "Strict automated grading  |  Python snippets AST-sandboxed (no imports allowed) and unit-tested  |  RAG run at -c 4096 -ctk q8_0 -ctv q8_0 -fa on",
        ha="center", fontsize=8.6, color=MUTED,
    )

    from matplotlib.colors import ListedColormap
    cmap = ListedColormap(["#E7D5CE", "#0F766E"])
    ax.imshow(mat, cmap=cmap, aspect="auto", vmin=0, vmax=1)

    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            ok = mat[i, j] == 1
            ax.text(
                j, i, "PASS" if ok else "FAIL",
                ha="center", va="center", fontsize=8.6, fontweight="bold",
                color="#FFFFFF" if ok else "#7C2D12",
            )

    ax.set_xticks(np.arange(len(check_ids)))
    ax.set_xticklabels([pretty_checks.get(c, c) for c in check_ids], fontsize=8.0, fontweight="bold")
    ax.set_yticks(np.arange(len(models)))
    ax.set_yticklabels(row_labels, fontsize=8.0, fontweight="bold")
    ax.set_xticks(np.arange(-0.5, len(check_ids), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(models), 1), minor=True)
    ax.grid(which="minor", color=BG, linestyle="-", linewidth=2.5)
    ax.tick_params(which="minor", bottom=False, left=False)
    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.text(
        0.5, 0.02,
        "7/7 models down to 485.5 MiB passed 3-turn memory, system bullets, anti-loop stability, and 3-fact 1,554-token RAG recall at <= 883 MiB (661 MiB @ 485 MiB).  "
        "Note: embq4 & auto-560m wrote working palindrome code using imports rejected by the no-import sandbox.",
        ha="center", fontsize=7.8, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.055, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_6_usability_battery.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


def main() -> None:
    setup()
    chart_extreme_curve()
    chart_usability_matrix()


if __name__ == "__main__":
    main()
