"""Generate QuantLab v1.1 high-contrast benchmark and quality charts (matplotlib).

Reads strictly from metadata/MANIFEST.json, results/data/benchmarks_cpu_v1_1.csv,
and results/data/smoke_test_results.json (leaving v1.0 results/charts/quantlab_benchmark.png untouched).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "metadata" / "MANIFEST.json"
BENCH_V1_1_CSV = ROOT / "results" / "data/benchmarks_cpu_v1_1.csv"
SMOKE_JSON = ROOT / "results" / "data/smoke_test_results.json"
RESULTS_DIR = ROOT / "results"

# High-contrast colorblind-safe palette
BG = "#F8F9FA"
PANEL_BG = "#FFFFFF"
TEXT = "#1B2430"
GRID = "#DCE3EA"
C_BASE = "#475569"
C_UNCAL = "#C2410C"
C_IMAT = "#0F766E"
C_PP = "#1D4ED8"
C_TG = "#0F766E"
C_WARN = "#B91C1C"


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
        "font.size": 10,
        "font.family": "DejaVu Sans",
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "savefig.facecolor": BG,
    })


def load_manifest_map() -> dict[str, dict]:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {item["variant"]: item for item in data.get("files", [])}


def load_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def make_overview_chart(by_variant: dict[str, dict], bench_rows: list[dict[str, str]]) -> Path:
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.8))
    fig.suptitle(
        "QuantLab v1.1: Qwen2.5-1.5B-Instruct Quality, Agreement, and Paired CPU Speed",
        fontsize=14,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.92,
        "Windows 11, 8 GB RAM, Intel Core i5-1135G7 | llama.cpp b13494 | Quality: WikiText-2 (-c 512 --chunks 2, 510 scored tokens)",
        ha="center",
        fontsize=9.5,
        color="#475569",
    )

    # Panel 1: Mean KLD vs File Size (lower is closer to F16)
    ax = axes[0]
    uncal_keys = ["Q8_0", "Q5_K_M", "Q4_K_M", "Q3_K_M"]
    imat_keys = ["Q5_K_M-imatrix", "Q4_K_M-imatrix", "Q3_K_M-imatrix", "IQ3_M-imatrix"]

    ux = [by_variant[k]["size_mib"] for k in uncal_keys if k in by_variant and by_variant[k].get("kld_vs_f16") is not None]
    uy = [by_variant[k]["kld_vs_f16"] for k in uncal_keys if k in by_variant and by_variant[k].get("kld_vs_f16") is not None]
    ue = [by_variant[k].get("kld_std") or 0.0 for k in uncal_keys if k in by_variant and by_variant[k].get("kld_vs_f16") is not None]

    ix = [by_variant[k]["size_mib"] for k in imat_keys if k in by_variant and by_variant[k].get("kld_vs_f16") is not None]
    iy = [by_variant[k]["kld_vs_f16"] for k in imat_keys if k in by_variant and by_variant[k].get("kld_vs_f16") is not None]
    ie = [by_variant[k].get("kld_std") or 0.0 for k in imat_keys if k in by_variant and by_variant[k].get("kld_vs_f16") is not None]

    ax.errorbar(ux, uy, yerr=ue, fmt="o--", color=C_UNCAL, capsize=4, linewidth=1.8, markersize=7, label="Uncalibrated (v1.0)")
    ax.errorbar(ix, iy, yerr=ie, fmt="s-", color=C_IMAT, capsize=4, linewidth=2.0, markersize=7, label="imatrix calibrated (v1.1)")

    offsets = {
        "Q8_0": (0, 12),
        "Q5_K_M": (4, 16),
        "Q4_K_M": (-28, 12),
        "Q3_K_M": (-30, 10),
        "Q5_K_M-imatrix": (0, -22),
        "Q4_K_M-imatrix": (16, -22),
        "Q3_K_M-imatrix": (24, -20),
        "IQ3_M-imatrix": (24, 16),
    }
    for k in uncal_keys + imat_keys:
        if k in by_variant and by_variant[k].get("kld_vs_f16") is not None:
            x = by_variant[k]["size_mib"]
            y = by_variant[k]["kld_vs_f16"]
            dx, dy = offsets.get(k, (0, 10))
            short = k.replace("-imatrix", "*")
            ax.annotate(
                f"{short}\n{y:.3f}",
                (x, y),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=7.1,
                ha="center",
                color=TEXT,
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.85),
            )

    ax.invert_xaxis()
    ax.grid(True, axis="both", linestyle="--", alpha=0.7)
    ax.set_title("Quality Drift vs Size (Mean KLD)\nLower is closer to F16 (* = imatrix)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("File Size (MiB, smaller to the right)")
    ax.set_ylabel("Mean KLD vs F16")
    ax.set_ylim(-0.015, 0.245)
    ax.legend(loc="upper left", fontsize=8.3, frameon=True)

    # Panel 2: Same Top Token Agreement (%)
    ax = axes[1]
    order = ["Q8_0", "Q5_K_M-imatrix", "Q5_K_M", "Q4_K_M-imatrix", "Q4_K_M", "Q3_K_M-imatrix", "Q3_K_M", "IQ3_M-imatrix"]
    present = [k for k in order if k in by_variant and by_variant[k].get("same_top_p_pct") is not None]
    vals = [by_variant[k]["same_top_p_pct"] for k in present]
    colors = [C_IMAT if "imatrix" in k else (C_BASE if k == "Q8_0" else C_UNCAL) for k in present]
    y_pos = np.arange(len(present))
    bars = ax.barh(y_pos, vals, color=colors, height=0.68, edgecolor="none")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(present, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(75, 102)
    ax.grid(True, axis="x", linestyle="--", alpha=0.7)
    for bar, v in zip(bars, vals):
        ax.text(v + 0.4, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8.2, fontweight="bold")
    ax.set_title("Same Top Next-Token vs F16\nHigher means fewer changed choices", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Top-Token Agreement (%)")

    # Panel 3: Paired CPU Speed from benchmarks_cpu_v1_1.csv
    ax = axes[2]
    if bench_rows:
        labels = [r["quant_format"] for r in bench_rows]
        tg = [float(r["gen_tok_s"]) for r in bench_rows]
        tg_std = [float(r["gen_std"]) for r in bench_rows]
        y_pos = np.arange(len(labels))
        bars = ax.barh(y_pos, tg, xerr=tg_std, color=C_TG, height=0.66, capsize=3, ecolor="#0F172A")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=8.3)
        ax.invert_yaxis()
        max_x = max(v + e for v, e in zip(tg, tg_std)) * 1.28
        ax.set_xlim(0, max_x)
        ax.grid(True, axis="x", linestyle="--", alpha=0.7)
        for bar, v, e in zip(bars, tg, tg_std):
            ax.text(v + e + max_x * 0.02, bar.get_y() + bar.get_height() / 2, f"{v:.2f}", va="center", fontsize=8.2, fontweight="bold")
        ax.set_title("Paired CPU Write Speed (tg128)\n-dev none -ngl 0 -t 4 -r 3 -fa off", fontsize=10.5, fontweight="bold")
        ax.set_xlabel("Tokens / sec (higher is faster)")
    else:
        ax.text(0.5, 0.5, "No results/data/benchmarks_cpu_v1_1.csv yet", ha="center", va="center", transform=ax.transAxes)
        ax.set_title("Paired CPU Write Speed (tg128)", fontsize=10.5, fontweight="bold")

    fig.text(
        0.5,
        0.015,
        "Sources: metadata/MANIFEST.json, results/data/kld_summary_v1_1.csv, README.md (v1.0 uncalibrated KLD), and results/benchmarks_cpu_v1_1.csv. "
        "Error bars show paired KLD uncertainty (Panel 1) and +/- 1 stddev across 3 benchmark runs (Panel 3).",
        ha="center",
        fontsize=8.0,
        color="#475569",
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.89])
    out = RESULTS_DIR / "charts/quantlab_v1_1_overview.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def make_imatrix_impact_chart(by_variant: dict[str, dict]) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.2))
    fig.suptitle("Does imatrix Help? Before vs After Calibration", fontsize=13.5, fontweight="bold", y=0.98)
    fig.text(
        0.5,
        0.915,
        "Same file sizes (+224 bytes metadata), calibrated using data/calib_wiki_train.txt | Lower is better on both panels",
        ha="center",
        fontsize=9.2,
        color="#475569",
    )

    tiers = ["Q5_K_M", "Q4_K_M", "Q3_K_M"]
    x = np.arange(len(tiers))
    width = 0.35

    # Panel 1: Mean KLD
    ax = axes[0]
    uncal_kld = [by_variant[t]["kld_vs_f16"] for t in tiers]
    uncal_std = [by_variant[t]["kld_std"] or 0.0 for t in tiers]
    imat_kld = [by_variant[f"{t}-imatrix"]["kld_vs_f16"] for t in tiers]
    imat_std = [by_variant[f"{t}-imatrix"]["kld_std"] or 0.0 for t in tiers]

    b1 = ax.bar(x - width / 2, uncal_kld, width, yerr=uncal_std, capsize=4, color=C_UNCAL, label="Without imatrix (v1.0)")
    b2 = ax.bar(x + width / 2, imat_kld, width, yerr=imat_std, capsize=4, color=C_IMAT, label="With imatrix (v1.1)")
    ax.set_xticks(x)
    ax.set_xticklabels(tiers, fontsize=10, fontweight="bold")
    ax.set_ylabel("Mean KLD vs F16 (lower = better)")
    ax.set_title("Average Prediction Drift (Mean KLD)", fontsize=10.8, fontweight="bold")
    ax.set_ylim(0, max(v + e for v, e in zip(uncal_kld, uncal_std)) * 1.24)
    ax.grid(True, axis="y", linestyle="--", alpha=0.7)
    for bar, v, e in zip(b1, uncal_kld, uncal_std):
        ax.text(bar.get_x() + bar.get_width() / 2, v + e + 0.005, f"{v:.4f}", ha="center", va="bottom", fontsize=7.8)
    for bar, v, e, u in zip(b2, imat_kld, imat_std, uncal_kld):
        pct = (1.0 - (v / u)) * 100.0
        ax.text(bar.get_x() + bar.get_width() / 2, v + e + 0.005, f"{v:.4f}\n(-{pct:.0f}%)", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=C_IMAT)
    ax.legend(loc="upper left", fontsize=8.8)

    # Panel 2: Worst single-token probability drop (abs value so taller = worse)
    ax = axes[1]
    uncal_wp = [abs(by_variant[t]["worst_delta_p_pct"]) for t in tiers]
    imat_wp = [abs(by_variant[f"{t}-imatrix"]["worst_delta_p_pct"]) for t in tiers]
    b1 = ax.bar(x - width / 2, uncal_wp, width, color=C_UNCAL, label="Without imatrix (v1.0)")
    b2 = ax.bar(x + width / 2, imat_wp, width, color=C_IMAT, label="With imatrix (v1.1)")
    ax.set_xticks(x)
    ax.set_xticklabels(tiers, fontsize=10, fontweight="bold")
    ax.set_ylabel("Worst Probability Drop (percentage points, lower = better)")
    ax.set_title("Worst Single-Token Confidence Drop", fontsize=10.8, fontweight="bold")
    ax.set_ylim(0, 112)
    ax.grid(True, axis="y", linestyle="--", alpha=0.7)
    for bar, v in zip(b1, uncal_wp):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 1.8, f"-{v:.1f}%", ha="center", va="bottom", fontsize=8.0)
    for bar, v in zip(b2, imat_wp):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 1.8, f"-{v:.1f}%", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=C_IMAT)
    ax.legend(loc="upper left", fontsize=8.8)

    fig.text(
        0.5,
        0.02,
        "Note: IQ3_M-imatrix (740.7 MiB) has no uncalibrated IQ3_M counterpart; its Mean KLD is "
        f"{by_variant['IQ3_M-imatrix']['kld_vs_f16']:.4f} and worst probability drop is {by_variant['IQ3_M-imatrix']['worst_delta_p_pct']:.1f}%.",
        ha="center",
        fontsize=8.3,
        color="#475569",
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.89])
    out = RESULTS_DIR / "charts/quantlab_v1_1_imatrix_impact.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def make_ram_and_smoke_chart(by_variant: dict[str, dict]) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.4))
    fig.suptitle("Footprint Reality Check and Practical 8-Prompt Smoke Test", fontsize=13.5, fontweight="bold", y=0.98)

    # Panel 1: Model weight size vs 1024 MiB free RAM line (honest check)
    ax = axes[0]
    keys = ["IQ3_M-imatrix", "Q3_K_M-imatrix", "Q3_K_M", "Q4_K_M-imatrix", "Q5_K_M-imatrix", "Q8_0", "F16"]
    present = [k for k in keys if k in by_variant]
    sizes = [by_variant[k]["size_mib"] for k in present]
    # Exact F16 KV cache math for Qwen2.5-1.5B (28 layers, 2 KV heads, head_dim 128, 2 bytes * 2 K/V):
    # 28 * 2 * 2 * 128 * 2 = 28,672 bytes per token -> 512 tokens = 14.0 MiB
    kv_512 = [14.0 for _ in present]
    y_pos = np.arange(len(present))
    ax.barh(y_pos, sizes, color=C_PP, height=0.62, label="Model file size (MiB)")
    ax.barh(y_pos, kv_512, left=sizes, color="#F59E0B", height=0.62, label="KV cache @ -c 512 (+14 MiB)")
    ax.axvline(1024, color=C_WARN, linestyle="--", linewidth=1.6, label="1,024 MiB (1 GiB) budget line")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(present, fontsize=8.8)
    ax.invert_yaxis()
    for i, s in enumerate(sizes):
        ax.text(
            s + 45,
            i,
            f"{s:.0f} MiB",
            va="center",
            fontsize=8.0,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.88),
        )
    ax.set_xlim(0, max(sizes) * 1.23)
    ax.grid(True, axis="x", linestyle="--", alpha=0.7)
    ax.set_title("Model Weights + Minimal KV Cache\n(OS and compute buffer RAM are extra!)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Memory Footprint Estimate (MiB)")
    ax.legend(loc="upper right", fontsize=8.0, frameon=True)

    # Panel 2: Smoke test results (if present)
    ax = axes[1]
    if SMOKE_JSON.exists():
        smoke = json.loads(SMOKE_JSON.read_text(encoding="utf-8"))
        models = smoke.get("models", [])
        labels = [m["variant"] for m in models]
        passed = [m["passed"] for m in models]
        totals = [m["total"] for m in models]
        y_pos = np.arange(len(labels))
        colors = [C_IMAT if "imatrix" in lb else C_BASE for lb in labels]
        bars = ax.barh(y_pos, passed, color=colors, height=0.62)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=8.8)
        ax.invert_yaxis()
        ax.set_xlim(0, 9.2)
        ax.set_xticks(range(0, 9))
        ax.grid(True, axis="x", linestyle="--", alpha=0.7)
        for bar, p, t, m in zip(bars, passed, totals, models):
            sp = m.get("avg_gen_tok_s")
            sp_txt = f" ({sp:.2f} tok/s)" if sp is not None else ""
            ax.text(p + 0.12, bar.get_y() + bar.get_height() / 2, f"{p}/{t}{sp_txt}", va="center", fontsize=8.0, fontweight="bold")
        from matplotlib.patches import Patch
        ax.legend(
            handles=[
                Patch(facecolor=C_IMAT, label="imatrix calibrated"),
                Patch(facecolor=C_BASE, label="uncalibrated"),
            ],
            loc="lower right",
            fontsize=8.0,
            frameon=True,
        )
        ax.set_title("8-Prompt Smoke Test (Strict Format Checks)\nInspect smoke_test_report.md for full replies", fontsize=10.5, fontweight="bold")
        ax.set_xlabel("Prompts Passing Automated Checks (out of 8)")
    else:
        ax.text(0.5, 0.5, "Run scripts/verify_models.py\nto populate smoke test results", ha="center", va="center", transform=ax.transAxes)
        ax.set_title("8-Prompt Smoke Test", fontsize=10.5, fontweight="bold")

    fig.text(
        0.5,
        0.02,
        "KV cache formula for Qwen2.5-1.5B (F16 K/V, 28 layers, 2 KV heads, dim 128): 28 KiB/token (14 MiB at ctx 512, 56 MiB at ctx 2048). "
        "OS and llama.cpp scratch buffers add extra RAM overhead.",
        ha="center",
        fontsize=8.0,
        color="#475569",
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.91])
    out = RESULTS_DIR / "charts/quantlab_v1_1_smoke_ram.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def make_pp_vs_tg_chart(bench_rows: list[dict[str, str]]) -> Path | None:
    if not bench_rows:
        return None
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2))
    fig.suptitle("Paired CPU Session Speed: Reading (pp128) vs Writing (tg128)", fontsize=13.5, fontweight="bold", y=0.98)
    ts = bench_rows[0].get("session_utc", "")
    fig.text(
        0.5,
        0.915,
        f"Session UTC: {ts} | Flags: -dev none -ngl 0 -t 4 -p 128 -n 128 -r 3 -fa off | Higher is faster",
        ha="center",
        fontsize=9.0,
        color="#475569",
    )

    labels = [r["quant_format"] for r in bench_rows]
    pp = [float(r["prompt_tok_s"]) for r in bench_rows]
    pp_s = [float(r["prompt_std"]) for r in bench_rows]
    tg = [float(r["gen_tok_s"]) for r in bench_rows]
    tg_s = [float(r["gen_std"]) for r in bench_rows]
    y_pos = np.arange(len(labels))

    for ax, vals, errs, title, color in [
        (axes[0], pp, pp_s, "Prompt Reading Speed (pp128)", C_PP),
        (axes[1], tg, tg_s, "Reply Writing Speed (tg128)", C_TG),
    ]:
        bars = ax.barh(y_pos, vals, xerr=errs, color=color, height=0.64, capsize=3, ecolor="#0F172A")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=8.8)
        ax.invert_yaxis()
        mx = max(v + e for v, e in zip(vals, errs)) * 1.25
        ax.set_xlim(0, mx)
        ax.grid(True, axis="x", linestyle="--", alpha=0.7)
        for bar, v, e in zip(bars, vals, errs):
            ax.text(v + e + mx * 0.02, bar.get_y() + bar.get_height() / 2, f"{v:.2f} +/- {e:.2f}", va="center", fontsize=7.9)
        ax.set_title(title, fontsize=10.8, fontweight="bold")
        ax.set_xlabel("Tokens / sec")

    plt.tight_layout(rect=[0, 0.02, 1, 0.89])
    out = RESULTS_DIR / "charts/quantlab_v1_1_cpu_speed.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main() -> None:
    setup_style()
    by_variant = load_manifest_map()
    bench_rows = load_csv(BENCH_V1_1_CSV)

    outputs = [
        make_overview_chart(by_variant, bench_rows),
        make_imatrix_impact_chart(by_variant),
        make_ram_and_smoke_chart(by_variant),
    ]
    sp = make_pp_vs_tg_chart(bench_rows)
    if sp:
        outputs.append(sp)
    for o in outputs:
        print(f"Wrote {o}")


if __name__ == "__main__":
    main()
