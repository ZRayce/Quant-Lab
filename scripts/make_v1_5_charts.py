"""Generate QuantLab v1.5 editorial research charts from real CSV/JSON/log files."""

from __future__ import annotations

import csv
import json
import re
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
AMBER = "#B45309"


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
        "font.size": 9.2,
        "savefig.facecolor": BG,
    })


def load_csv(fn: str, key: str) -> dict[str, dict]:
    with (RESULTS / fn).open("r", encoding="utf-8", newline="") as f:
        return {r[key]: r for r in csv.DictReader(f)}


def chart_frontier() -> None:
    v11 = load_csv("data/kld_summary_v1_1.csv", "variant")
    v12 = load_csv("data/kld_summary_v1_2.csv", "variant")
    v13 = load_csv("data/v1_3_kld_summary.csv", "variant")
    v14 = load_csv("data/v1_4_kld_summary.csv", "variant")
    v15 = load_csv("data/v1_5_kld_summary.csv", "variant")
    deep = json.loads((RESULTS / "data/v1_5_deep_eval.json").read_text(encoding="utf-8"))

    # Left panel: v1.1-v1.5 Pareto Frontier (size_mib vs mean_kld, log scale)
    v11_12_pts = [
        ("Q5_K_M-im", 1072.94, float(v11["Q5_K_M (imatrix)"]["mean_kld"])),
        ("Q4_K_M-im", 940.38, float(v11["Q4_K_M (imatrix)"]["mean_kld"])),
        ("Q3_K_M-im", 786.00, float(v11["Q3_K_M (imatrix)"]["mean_kld"])),
        ("IQ3_M-im", 740.69, float(v11["IQ3_M (imatrix)"]["mean_kld"])),
        ("IQ3_XS-im", float(v12["IQ3_XS-imatrix"]["size_mib"]), float(v12["IQ3_XS-imatrix"]["mean_kld"])),
        ("Q2_K-im", float(v12["Q2_K-imatrix"]["size_mib"]), float(v12["Q2_K-imatrix"]["mean_kld"])),
        ("IQ2_M-im", float(v12["IQ2_M-imatrix"]["size_mib"]), float(v12["IQ2_M-imatrix"]["mean_kld"])),
        ("IQ2_XS-im", float(v12["IQ2_XS-imatrix"]["size_mib"]), float(v12["IQ2_XS-imatrix"]["mean_kld"])),
        ("target500m", float(v12["target500m-imatrix"]["size_mib"]), float(v12["target500m-imatrix"]["mean_kld"])),
        ("IQ2_XXS-im", float(v12["IQ2_XXS-imatrix"]["size_mib"]), float(v12["IQ2_XXS-imatrix"]["mean_kld"])),
        ("IQ1_M-im", float(v12["IQ1_M-imatrix"]["size_mib"]), float(v12["IQ1_M-imatrix"]["mean_kld"])),
    ]
    v13_15_pts = [
        ("v1.3 embq4", float(v13["v1.3-IQ3_M-embq4"]["size_mib"]), float(v13["v1.3-IQ3_M-embq4"]["mean_kld"])),
        ("v1.3 embq3", float(v13["v1.3-IQ3_M-embq3"]["size_mib"]), float(v13["v1.3-IQ3_M-embq3"]["mean_kld"])),
        ("v1.4 embiq3xxs", float(v14["v1.4-IQ3_M-embiq3xxs"]["size_mib"]), float(v14["v1.4-IQ3_M-embiq3xxs"]["mean_kld"])),
        ("v1.5 auto-600m", float(v15["v1.5-auto-600m"]["size_mib"]), float(v15["v1.5-auto-600m"]["mean_kld"])),
        ("v1.3 d2s-g2xs", float(v13["v1.3-surg-swiglu-d2s-g2xs"]["size_mib"]), float(v13["v1.3-surg-swiglu-d2s-g2xs"]["mean_kld"])),
        ("v1.5 auto-525m", float(v15["v1.5-auto-525m"]["size_mib"]), float(v15["v1.5-auto-525m"]["mean_kld"])),
        ("v1.5 auto-485m", float(v15["v1.5-auto-485m"]["size_mib"]), float(v15["v1.5-auto-485m"]["mean_kld"])),
        ("v1.5 auto-435m", float(v15["v1.5-auto-435m"]["size_mib"]), float(v15["v1.5-auto-435m"]["mean_kld"])),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(15.0, 5.7))
    fig.suptitle(
        "QuantLab v1.5: Compression Frontier (1,073 MiB to 435 MiB) & 20-Prompt Deep Eval",
        fontsize=14, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "Qwen2.5-1.5B-Instruct (2,950.35 MiB F16)  |  WikiText-2 KLD (510 tokens)  |  20 fresh disjoint prompts + Win32 PeakWorkingSet64",
        ha="center", fontsize=8.9, color=MUTED,
    )

    ax = axes[0]
    ax.plot([p[1] for p in v11_12_pts], [p[2] for p in v11_12_pts], color=SLATE, marker="o", markersize=6.5, linewidth=1.6, linestyle="--", label="v1.1-v1.2 uniform imatrix presets")
    ax.plot([p[1] for p in v13_15_pts], [p[2] for p in v13_15_pts], color=TERRACOTTA, marker="D", markersize=7.0, linewidth=2.0, label="v1.3-v1.5 multi-domain + surgical / auto-target")
    ax.set_yscale("log")
    ax.invert_xaxis()
    ax.set_xlim(1140, 355)
    ax.set_ylim(0.012, 4.8)
    ax.grid(True, which="major", color=GRID, linestyle="--")
    ax.set_xlabel("GGUF File Size (MiB, smaller is further right)")
    ax.set_ylabel("Mean KLD vs F16 (log scale, lower is better)")
    ax.set_title("Quality Drift Frontier Across All Generations", fontsize=10.5, fontweight="bold")

    ann_l = {
        "Q4_K_M-im": (0, -18, "center"),
        "IQ1_M-im": (-6, 12, "right"),
        "IQ2_XXS-im": (-12, 12, "right"),
        "v1.3 embq4": (-22, 24, "right"),
        "v1.4 embiq3xxs": (-18, 22, "right"),
        "v1.5 auto-600m": (6, -24, "left"),
        "v1.5 auto-525m": (-2, -24, "left"),
        "v1.5 auto-485m": (-2, -28, "left"),
        "v1.5 auto-435m": (10, -8, "left"),
    }
    for name, sz, kld in v11_12_pts + v13_15_pts:
        if name in ann_l:
            dx, dy, ha = ann_l[name]
            ax.annotate(
                name,
                xy=(sz, kld),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=6.9,
                ha=ha,
                color=TERRACOTTA if name.startswith("v1.") else INK,
                fontweight="bold" if name.startswith("v1.5") or name == "v1.4 embiq3xxs" else "normal",
                arrowprops=dict(arrowstyle="-", color="#A8A29E", lw=0.65, shrinkA=1, shrinkB=3),
            )
    ax.legend(loc="upper left", fontsize=7.8, frameon=True)

    # Right panel: Peak RAM vs 20-prompt Deep Eval
    ax = axes[1]
    short = {
        "Q4_K_M-imatrix": "Q4_K_M-im\n(940 MiB)",
        "v1.3-IQ3_M-embq4": "v1.3 embq4\n(683 MiB)",
        "v1.4-IQ3_M-embiq3xxs": "v1.4 embiq3xxs\n(643 MiB)",
        "v1.5-auto-600m": "v1.5 auto-600m\n(600 MiB)",
        "v1.3-surg-swiglu-d2s-g2xs": "v1.3 d2s-g2xs\n(527 MiB)",
        "v1.5-auto-525m": "v1.5 auto-525m\n(525 MiB)",
        "v1.5-swiglu-517m": "v1.5 swiglu-517m\n(514 MiB)",
        "v1.5-auto-485m": "v1.5 auto-485m\n(485 MiB)",
    }
    off_r = {
        "Q4_K_M-imatrix": (-10, 16, "right"),
        "v1.3-IQ3_M-embq4": (-10, 16, "right"),
        "v1.4-IQ3_M-embiq3xxs": (10, -16, "left"),
        "v1.5-auto-600m": (12, 6, "left"),
        "v1.3-surg-swiglu-d2s-g2xs": (-12, 16, "right"),
        "v1.5-auto-525m": (10, 18, "left"),
        "v1.5-swiglu-517m": (12, -16, "left"),
        "v1.5-auto-485m": (12, 6, "left"),
    }
    for m in deep["models"]:
        v = m["variant"]
        ram = float(m["peak_working_set_mib"])
        sc = int(m["passed"])
        col = TERRACOTTA if v.startswith("v1.5") else (TEAL if v in ("v1.3-IQ3_M-embq4", "v1.4-IQ3_M-embiq3xxs") else SLATE)
        ax.scatter(ram, sc, s=155 if v in ("v1.5-auto-525m", "v1.4-IQ3_M-embiq3xxs", "v1.3-IQ3_M-embq4") else 115, color=col, edgecolor=INK, linewidth=0.9, zorder=4)
        dx, dy, ha = off_r.get(v, (0, 12, "center"))
        ax.annotate(f"{short[v]}\n{sc}/20", xy=(ram, sc), xytext=(dx, dy), textcoords="offset points", fontsize=7.1, ha=ha, va="center", fontweight="bold" if v in ("v1.5-auto-525m", "v1.4-IQ3_M-embiq3xxs", "v1.3-IQ3_M-embq4") else "normal", color=INK)

    ax.axvline(1024, color=TEAL, linestyle=":", linewidth=1.3)
    ax.text(1030, 3.3, "1 GiB RAM", fontsize=7.4, color=TEAL, fontweight="bold")
    ax.set_xlim(500, 1185)
    ax.set_ylim(2.5, 17.2)
    ax.set_yticks(range(4, 17, 2))
    ax.grid(True, color=GRID, linestyle="--")
    ax.set_xlabel("Peak Process RAM (MiB, lower is lighter)")
    ax.set_ylabel("Fresh 20-Prompt Deep Eval Passed (/20)")
    ax.set_title("Real Measured RAM vs 20-Prompt Reasoning Score", fontsize=10.5, fontweight="bold")

    fig.text(
        0.5, 0.018,
        "v1.3-IQ3_M-embq4 ties Q4_K_M-imatrix (15/20) at 257 MiB smaller.  v1.4-IQ3_M-embiq3xxs holds 14/20 at 833.4 MiB RAM.  "
        "v1.5-auto-525m ties 600 MiB (12/20) at 653.5 MiB RAM.",
        ha="center", fontsize=8.0, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.048, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_5_frontier.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


def chart_embedding_and_roles() -> None:
    v13 = load_csv("data/v1_3_kld_summary.csv", "variant")
    v14 = load_csv("data/v1_4_kld_summary.csv", "variant")
    v15 = load_csv("data/v1_5_kld_summary.csv", "variant")

    emb_pts = [
        ("q4_K\n683 MiB", float(v13["v1.3-IQ3_M-embq4"]["mean_kld"]), float(v13["v1.3-IQ3_M-embq4"]["ppl_q"])),
        ("q3_K\n654 MiB", float(v13["v1.3-IQ3_M-embq3"]["mean_kld"]), float(v13["v1.3-IQ3_M-embq3"]["ppl_q"])),
        ("iq3_xxs\n643 MiB", float(v14["v1.4-IQ3_M-embiq3xxs"]["mean_kld"]), float(v14["v1.4-IQ3_M-embiq3xxs"]["ppl_q"])),
        ("iq2_s\n629 MiB", float(v15["v1.5-IQ3_M-embiq2s"]["mean_kld"]), float(v15["v1.5-IQ3_M-embiq2s"]["ppl_q"])),
        ("q2_0\n621 MiB", float(v15["v1.5-IQ3_M-embq2_0"]["mean_kld"]), float(v15["v1.5-IQ3_M-embq2_0"]["ppl_q"])),
    ]

    # Parse auto role BPW directly from v1_5_auto_recipes.md
    rec_txt = (RESULTS / "reports/v1_5_auto_recipes.md").read_text(encoding="utf-8")
    roles = ["token_embd", "attn_output", "attn_v", "ffn_down", "attn_q/k", "ffn_up", "ffn_gate"]
    model_rows: dict[str, list[float]] = {}
    for m in re.finditer(r"^\|\s*`(v1\.5-auto-\d+m)`\s*\|\s*[\d.]+\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|", rec_txt, re.MULTILINE):
        name = m.group(1)
        vals = {
            "token_embd": float(m.group(2)),
            "ffn_down": float(m.group(3)),
            "ffn_up": float(m.group(4)),
            "ffn_gate": float(m.group(5)),
            "attn_q/k": float(m.group(6)),
            "attn_v": float(m.group(7)),
            "attn_output": float(m.group(8)),
        }
        model_rows[name] = [vals[r] for r in roles]

    fig, axes = plt.subplots(1, 2, figsize=(15.0, 5.4))
    fig.suptitle(
        "Two Structural Discoveries in Qwen2.5-1.5B-Instruct (QuantLab v1.5)",
        fontsize=14, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "Left: tied 152K-vocab embedding cliff with all 28 layers locked at IQ3_M  |  Right: average BPW chosen by llama-quantize Pareto solver",
        ha="center", fontsize=8.9, color=MUTED,
    )

    # Left: Tied-embedding cliff
    ax = axes[0]
    x = np.arange(len(emb_pts))
    cols = [TEAL, TEAL, TERRACOTTA, AMBER, "#991B1B"]
    bars = ax.bar(x, [p[1] for p in emb_pts], width=0.58, color=cols, edgecolor=INK, linewidth=0.7)
    ax.set_yscale("log")
    ax.set_ylim(0.08, 6.5)
    ax.set_xticks(x)
    ax.set_xticklabels([p[0] for p in emb_pts], fontsize=8.5, fontweight="bold")
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Mean KLD vs F16 (log scale, lower is better)")
    ax.set_title("Tied-Embedding Cliff (Pure IQ3_M Layers Locked)", fontsize=10.5, fontweight="bold")
    for b, p in zip(bars, emb_pts):
        ax.text(b.get_x() + b.get_width() / 2, p[1] * 1.15, f"{p[1]:.3f}\nPPL {p[2]:.1f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=INK)

    # Right: Average BPW by tensor role
    ax = axes[1]
    xr = np.arange(len(roles))
    w = 0.25
    colors_m = [("v1.5-auto-600m", SLATE), ("v1.5-auto-525m", TEAL), ("v1.5-auto-485m", TERRACOTTA)]
    for idx, (mname, col) in enumerate(colors_m):
        if mname in model_rows:
            ax.bar(xr + (idx - 1) * w, model_rows[mname], width=w, color=col, label=mname, edgecolor=INK, linewidth=0.4)
    ax.set_xticks(xr)
    ax.set_xticklabels(["token\nembd", "attn\noutput", "attn\nv", "ffn\ndown", "attn\nq/k", "ffn\nup", "ffn\ngate"], fontsize=8.3, fontweight="bold")
    ax.set_ylim(0, 4.95)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Average Bits Per Weight (BPW)")
    ax.set_title("Optimizer Allocation: ffn_gate Needs ~0.5 BPW Less Than ffn_up", fontsize=10.5, fontweight="bold")
    ax.legend(loc="upper right", fontsize=8.0, frameon=True)

    fig.text(
        0.5, 0.018,
        "At 621 MiB, dropping only token_embd to q2_0 collapses KLD 10.9x (0.256 -> 2.788). "
        "Separately, the solver keeps token_embd pinned at 3.44-4.25 BPW and trims ffn_gate below ffn_up/ffn_down.",
        ha="center", fontsize=8.0, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_5_embedding_cliff.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


def chart_kvcache() -> None:
    kv = json.loads((RESULTS / "data/v1_5_kvcache.json").read_text(encoding="utf-8"))
    runs = {r["label"]: r for r in kv["runs"] if r.get("status") == "ok"}

    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.2))
    fig.suptitle(
        "QuantLab v1.5: KV-Cache Quantization & Long-Context RAM (v1.4-IQ3_M-embiq3xxs)",
        fontsize=13.8, fontweight="bold", y=0.97, family="Georgia",
    )
    fig.text(
        0.5, 0.905,
        "Needle-in-a-haystack recall ('ORCHARD-4729')  |  q8_0/q4_0 run with -fa on; f16 with -fa off  |  Win32 PeakWorkingSet64",
        ha="center", fontsize=8.8, color=MUTED,
    )

    groups = [("c2048\n(1,119 tok)", "c2048"), ("c4096\n(2,153 tok)", "c4096")]
    types = [("f16", SLATE), ("q8_0", TEAL), ("q4_0", TERRACOTTA)]

    # Left: Peak RAM
    ax = axes[0]
    x = np.arange(len(groups))
    w = 0.25
    for idx, (kt, col) in enumerate(types):
        vals = [runs[f"{pfx}_{kt}"]["peak_working_set_mib"] for _, pfx in groups]
        oks = [runs[f"{pfx}_{kt}"]["needle_ok"] for _, pfx in groups]
        bars = ax.bar(x + (idx - 1) * w, vals, w, color=col, label=f"KV {kt}", edgecolor=INK, linewidth=0.5)
        for b, v, ok in zip(bars, vals, oks):
            tag = "PASS" if ok else "FAIL"
            ax.text(b.get_x() + b.get_width() / 2, v + 12, f"{v:.0f}\n{tag}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=TEAL if ok else "#991B1B")
    ax.set_xticks(x)
    ax.set_xticklabels([g[0] for g in groups], fontsize=9.0, fontweight="bold")
    ax.set_ylim(0, 1030)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Peak Process RAM (MiB, lower is better)")
    ax.set_title("Peak RAM & Needle Recall at 2K / 4K Context", fontsize=10.5, fontweight="bold")
    ax.legend(loc="lower right", fontsize=8.1, frameon=True)

    # Right: Decode speed
    ax = axes[1]
    for idx, (kt, col) in enumerate(types):
        vals = [runs[f"{pfx}_{kt}"]["gen_tok_s"] for _, pfx in groups]
        oks = [runs[f"{pfx}_{kt}"]["needle_ok"] for _, pfx in groups]
        bars = ax.bar(x + (idx - 1) * w, vals, w, color=col, label=f"KV {kt}", edgecolor=INK, linewidth=0.5)
        for b, v, ok in zip(bars, vals, oks):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.14, f"{v:.2f}\n{'PASS' if ok else 'FAIL'}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=TEAL if ok else "#991B1B")
    ax.set_xticks(x)
    ax.set_xticklabels([g[0] for g in groups], fontsize=9.0, fontweight="bold")
    ax.set_ylim(0, 7.0)
    ax.grid(True, axis="y", color=GRID, linestyle="--")
    ax.set_ylabel("Decode Speed (tok/s, higher is faster)")
    ax.set_title("Long-Context Decode Speed (q8_0 Is 2x Faster at 4K)", fontsize=10.5, fontweight="bold")
    ax.legend(loc="upper left", fontsize=8.1, frameon=True)

    fig.text(
        0.5, 0.018,
        "Baseline c512_f16 (273 tok): 690.2 MiB RAM, 6.89 tok/s, PASS.  At 4K context, q8_0 KV (-fa on) saved 75.7 MiB RAM and ran 1.99x faster than f16; q4_0 emitted garbage.",
        ha="center", fontsize=8.0, color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.88])
    out = RESULTS / "charts/quantlab_v1_5_kvcache.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"Wrote {out}")


def main() -> None:
    setup()
    chart_frontier()
    chart_embedding_and_roles()
    chart_kvcache()


if __name__ == "__main__":
    main()
