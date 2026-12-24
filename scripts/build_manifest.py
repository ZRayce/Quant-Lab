"""Build metadata/MANIFEST.json and metadata/SHA256SUMS.txt from disk and CSV logs.

Stdlib only. Does not modify, move, or delete any model file.
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
ARCHIVE_DIR = ROOT / "models_archive"
DEPRECATED_DIR = ARCHIVE_DIR / "deprecated"
RESULTS_DIR = ROOT / "results"
METADATA_DIR = ROOT / "metadata"

# Catalog metadata: static descriptions and v1.0 baseline KLD cited from README.md.
# All file sizes, hashes, v1.1 KLD values, and benchmark speeds are read directly from disk/CSVs.
CATALOG: dict[str, dict] = {
    "Qwen2.5-1.5B-Instruct-f16.gguf": {
        "variant": "F16",
        "quant_method": "F16",
        "imatrix": False,
        "role": "base_model",
        "runnable": True,
        "quality_tier": "Reference (full 16-bit)",
        "best_for": "Reference baseline only; too heavy for 8 GB laptops with other apps open.",
        "notes": "Downloaded from bartowski/Qwen2.5-1.5B-Instruct-GGUF (base weights: Qwen/Qwen2.5-1.5B-Instruct, Apache 2.0).",
    },
    "qwen-1.5b-Q8_0.gguf": {
        "variant": "Q8_0",
        "quant_method": "Q8_0",
        "imatrix": False,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Near-lossless",
        "best_for": "Closest match to F16 when you have extra RAM (~2+ GB free) and storage.",
        "notes": "Generated in v1.0 with default llama-quantize (no imatrix).",
    },
    "qwen-1.5b-Q5_K_M.gguf": {
        "variant": "Q5_K_M",
        "quant_method": "Q5_K_M",
        "imatrix": False,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "High (v1.0 uncalibrated)",
        "best_for": "v1.0 baseline comparison against Q5_K_M-imatrix.",
        "notes": "Generated in v1.0 without imatrix calibration.",
    },
    "qwen-1.5b-Q5_K_M-imatrix.gguf": {
        "variant": "Q5_K_M-imatrix",
        "quant_method": "Q5_K_M",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "High (Recommended daily driver)",
        "best_for": "Best overall quality on 4 GB to 8 GB RAM laptops while staying ~1.05 GiB.",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (data/calib_wiki_train.txt).",
    },
    "qwen-1.5b-Q4_K_M.gguf": {
        "variant": "Q4_K_M",
        "quant_method": "Q4_K_M",
        "imatrix": False,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Balanced (v1.0 uncalibrated)",
        "best_for": "v1.0 baseline comparison against Q4_K_M-imatrix.",
        "notes": "Generated in v1.0 without imatrix calibration.",
    },
    "qwen-1.5b-Q4_K_M-imatrix.gguf": {
        "variant": "Q4_K_M-imatrix",
        "quant_method": "Q4_K_M",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Balanced (Recommended sweet spot)",
        "best_for": "Strong quality-per-MB trade-off under 1 GiB for everyday CPU chat and JSON tasks.",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (data/calib_wiki_train.txt).",
    },
    "qwen-1.5b-Q3_K_M.gguf": {
        "variant": "Q3_K_M",
        "quant_method": "Q3_K_M",
        "imatrix": False,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Tiny / Experimental (uncalibrated)",
        "best_for": "Before/after comparison showing why imatrix matters at 3-bit.",
        "notes": "Generated in v1.0 without imatrix; sharp KLD jump vs F16.",
    },
    "qwen-1.5b-Q3_K_M-imatrix.gguf": {
        "variant": "Q3_K_M-imatrix",
        "quant_method": "Q3_K_M",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Tiny / Low-RAM pick",
        "best_for": "Tight RAM budgets (~1 GB+ free RAM) when Q4_K_M-imatrix is too large.",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf; much lower KLD than uncalibrated Q3_K_M.",
    },
    "qwen-1.5b-IQ3_M-imatrix.gguf": {
        "variant": "IQ3_M-imatrix",
        "quant_method": "IQ3_M",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Small (Default intact floor)",
        "best_for": "741 MiB; keeps JSON math, code bug fixes, word problems, and sequences intact.",
        "notes": "llama-bench internally labels this build 'qwen2 1.5B IQ3_S mix - 3.66 bpw'.",
    },
    "qwen-1.5b-IQ3_XS-imatrix.gguf": {
        "variant": "IQ3_XS-imatrix",
        "quant_method": "IQ3_XS",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Sub-700 MiB (High top-p)",
        "best_for": "698 MiB; 87.06% top-token match and lower KLD than uncalibrated Q3_K_M, slight JSON math slip.",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (v1.2).",
    },
    "qwen-1.5b-IQ3_M-embq4-imatrix.gguf": {
        "variant": "IQ3_M-embq4-imatrix",
        "quant_method": "IQ3_M (emb=q4_K)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Sub-700 MiB Champion",
        "best_for": "683 MiB; smallest model keeping exact JSON math (leftover=7), bug explanation, word problem, and sequence intact.",
        "notes": "Built with --imatrix and --token-embedding-type q4_K to trim tied 152K-vocab embedding without hurting transformer layers.",
    },
    "qwen-1.5b-IQ3_XXS-imatrix.gguf": {
        "variant": "IQ3_XXS-imatrix",
        "quant_method": "IQ3_XXS",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Ultra-small (Partial)",
        "best_for": "638 MiB; coherent text and algebra, better than Q2_K-imatrix, JSON math slips.",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (v1.2).",
    },
    "qwen-1.5b-Q2_K-imatrix.gguf": {
        "variant": "Q2_K-imatrix",
        "quant_method": "Q2_K",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Ultra-small (2-bit K-quant)",
        "best_for": "645 MiB; coherent comparison baseline against IQ3_XXS-imatrix.",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (v1.2).",
    },
    "qwen-1.5b-IQ2_M-imatrix.gguf": {
        "variant": "IQ2_M-imatrix",
        "quant_method": "IQ2_M",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Extreme floor (573 MiB)",
        "best_for": "573 MiB; lowest tested build with coherent algebra (x=7) and ~9.72 tok/s CPU decode.",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (v1.2).",
    },
    "qwen-1.5b-IQ2_XS-imatrix.gguf": {
        "variant": "IQ2_XS-imatrix",
        "quant_method": "IQ2_XS",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Experimental (below floor)",
        "best_for": "Research reference only; enters repetition loops and scores 0/8 on problem solving.",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (v1.2).",
    },
    "qwen-1.5b-target500m-imatrix.gguf": {
        "variant": "target500m-imatrix",
        "quant_method": "auto target-size 500m",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Experimental (500 MiB auto)",
        "best_for": "Research comparison of llama-quantize --target-size 500m; 1/8 problem solving.",
        "notes": "Built with --target-size 500m --imatrix (v1.2).",
    },
    "qwen-1.5b-IQ2_XS-embq4-imatrix.gguf": {
        "variant": "IQ2_XS-embq4-imatrix",
        "quant_method": "IQ2_XS (emb=q4_K)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Experimental (497 MiB)",
        "best_for": "Beat target500m-imatrix on KLD/PPL at 10.99 tok/s CPU, but loops on problem solving (0/8).",
        "notes": "Built with --token-embedding-type q4_K --imatrix (v1.2).",
    },
    "qwen-1.5b-IQ2_XXS-imatrix.gguf": {
        "variant": "IQ2_XXS-imatrix",
        "quant_method": "IQ2_XXS",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Experimental (collapsed)",
        "best_for": "Research reference showing collapse into loops and broken JSON syntax (0/8).",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (v1.2).",
    },
    "qwen-1.5b-IQ1_M-imatrix.gguf": {
        "variant": "IQ1_M-imatrix",
        "quant_method": "IQ1_M",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Cliff test",
        "best_for": "Compression-cliff reference only; PPL 156.80, gibberish/loops (0/8).",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (v1.2).",
    },
    "qwen-1.5b-IQ1_S-imatrix.gguf": {
        "variant": "IQ1_S-imatrix",
        "quant_method": "IQ1_S",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Cliff test",
        "best_for": "Compression-cliff reference only; PPL 491.27, broken token soup (0/8).",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (v1.2).",
    },
    "qwen-1.5b-Q1_0-imatrix.gguf": {
        "variant": "Q1_0-imatrix",
        "quant_method": "Q1_0",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Extreme floor (deprecated)",
        "best_for": "364.52 MiB extreme floor test; PPL 68.4 billion, pure repeated garbage (0/8).",
        "notes": "Calibrated with qwen-1.5b-imatrix.gguf (v1.2). Saved for research history.",
    },
    "qwen-1.5b-imatrix-v1.3.gguf": {
        "variant": "imatrix-calibration-v1.3",
        "quant_method": "imatrix",
        "imatrix": False,
        "role": "calibration_data",
        "runnable": False,
        "quality_tier": "Not a model",
        "best_for": "Multi-domain ChatML/JSON/code/math + WikiText-2 train calibration (--parse-special --process-output).",
        "notes": "Built from data/calib_multidomain_v1_3.txt (20 chunks, leak-free). Cannot be loaded for chat.",
    },
    "qwen-1.5b-v1.3-IQ3_M-embq4.gguf": {
        "variant": "v1.3-IQ3_M-embq4",
        "quant_method": "IQ3_M (emb=q4_K, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Sub-700 MiB #1 Champion",
        "best_for": "683.31 MiB; beats 740.69 MiB IQ3_M-imatrix on PPL (10.31) & KLD (0.1357); keeps JSON leftover=7, $20, x=7, 11 intact.",
        "notes": "Built with qwen-1.5b-imatrix-v1.3.gguf and --token-embedding-type q4_K.",
    },
    "qwen-1.5b-v1.3-IQ3_M-embq3.gguf": {
        "variant": "v1.3-IQ3_M-embq3",
        "quant_method": "IQ3_M (emb=q3_K, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "654 MiB Champion (4/8 PS, 5/8 smoke)",
        "best_for": "653.75 MiB (77.8% smaller than F16); 4/8 PS, 5/8 smoke (clean IndexError fix), 8.13 tok/s; JSON leftover slips to 8.",
        "notes": "Built with qwen-1.5b-imatrix-v1.3.gguf and --token-embedding-type q3_K.",
    },
    "qwen-1.5b-v1.3-surg-iq3xxs-attnQ4.gguf": {
        "variant": "v1.3-surg-iq3xxs-attnQ4",
        "quant_method": "Surgical IQ3_XXS + attn Q4_K/Q5_K + edge IQ3_S + emb q4_K",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "645 MiB Fast Surgical",
        "best_for": "644.86 MiB, 9.97 tok/s CPU; crushes Q2_K-imatrix (KLD 0.1888 vs 0.3196), 3/8 PS, 4/8 smoke.",
        "notes": "Config: configs/v1_3_surg_iq3xxs_attnQ4_embQ4.txt + qwen-1.5b-imatrix-v1.3.gguf.",
    },
    "qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf": {
        "variant": "v1.3-surg-swiglu-d2s-g2xs",
        "quant_method": "Surgical SwiGLU (d=iq2_s, gu=iq2_xs, edge=iq3, attn=iq4_xs/q5_K, emb=q3_K)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "527 MiB Ultra-Tiny Breakthrough",
        "best_for": "527.36 MiB (82.1% smaller than F16, 12.29 tok/s CPU); 3/8 PS, 5/8 smoke, valid JSON syntax (leftover=1).",
        "notes": "Config: configs/v1_3_surg_swiglu_d2s_g2xs_embQ3.txt + qwen-1.5b-imatrix-v1.3.gguf.",
    },
    "qwen-1.5b-v1.3-surg-swiglu-d3xxs-g2s.gguf": {
        "variant": "v1.3-surg-swiglu-d3xxs-g2s",
        "quant_method": "Surgical SwiGLU (d=iq3_xxs, gu=iq2_s, edge=iq3_s, attn=q4_K/q5_K, emb=q4_K)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved)",
        "best_for": "605.48 MiB, 11.36 tok/s; superseded by v1.3-IQ3_M-embq3 (654 MiB) for quality and d2s-g2xs (527 MiB) for size.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.3-surg-iq2s-attnQ4.gguf": {
        "variant": "v1.3-surg-iq2s-attnQ4",
        "quant_method": "Surgical IQ2_S + attn Q4_K/Q5_K + edge IQ3_S + emb q4_K",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved)",
        "best_for": "585.80 MiB, 0/8 PS; superseded by v1.3-surg-swiglu-d2s-g2xs (527 MiB, 3/8 PS, 5/8 smoke).",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.3-surg-swiglu-d2s-g2xxs.gguf": {
        "variant": "v1.3-surg-swiglu-d2s-g2xxs",
        "quant_method": "Surgical SwiGLU (d=iq2_s, gu=iq2_xxs, edge=iq3, attn=q4_K, emb=q3_K)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved)",
        "best_for": "510.63 MiB, 0/8 PS; beat target500m KLD (-18.0%) and stayed coherent, but lost reasoning accuracy.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-imatrix.gguf": {
        "variant": "imatrix-calibration",
        "quant_method": "imatrix",
        "imatrix": False,
        "role": "calibration_data",
        "runnable": False,
        "quality_tier": "Not a model",
        "best_for": "Importance-matrix calibration data used with llama-quantize --imatrix.",
        "notes": "GGUF general.type=imatrix built from data/calib_wiki_train.txt. Cannot be loaded for chat.",
    },
}

# v1.0 uncalibrated KLD and PPL values recorded in README.md (same WikiText-2, -c 512 --chunks 2).
V1_0_QUALITY_FROM_README: dict[str, dict] = {
    "F16": {
        "ppl_standalone": 9.1472,
        "ppl_standalone_std": 1.20340,
        "ppl_paired_base": 9.0485,
        "ppl_paired_base_std": 1.1657,
        "source": "README.md / models/v1.1_step4_log.txt",
    },
    "Q8_0": {
        "ppl_q": 9.1466,
        "ppl_q_std": 1.2039,
        "mean_kld": 0.0022,
        "kld_std": 0.0003,
        "max_kld": 0.1331,
        "same_top_p_pct": 98.43,
        "rms_delta_p_pct": 1.47,
        "worst_delta_p_pct": -4.57,
        "source": "README.md (v1.0 terminal run)",
    },
    "Q5_K_M": {
        "ppl_q": 9.3206,
        "ppl_q_std": 1.2285,
        "mean_kld": 0.0228,
        "kld_std": 0.0020,
        "max_kld": 0.7685,
        "same_top_p_pct": 91.57,
        "rms_delta_p_pct": 4.07,
        "worst_delta_p_pct": -36.02,
        "source": "README.md (v1.0 terminal run)",
    },
    "Q4_K_M": {
        "ppl_q": 9.3976,
        "ppl_q_std": 1.2430,
        "mean_kld": 0.0532,
        "kld_std": 0.0037,
        "max_kld": 0.7478,
        "same_top_p_pct": 91.37,
        "rms_delta_p_pct": 6.08,
        "worst_delta_p_pct": -52.78,
        "source": "README.md (v1.0 terminal run)",
    },
    "Q3_K_M": {
        "ppl_q": 10.8734,
        "ppl_q_std": 1.4678,
        "mean_kld": 0.1968,
        "kld_std": 0.0203,
        "max_kld": 5.7627,
        "same_top_p_pct": 83.73,
        "rms_delta_p_pct": 10.81,
        "worst_delta_p_pct": -96.29,
        "source": "README.md (v1.0 terminal run)",
    },
}

# Mapping from kld_summary_v1_1.csv labels to catalog variant keys.
KLD_LABEL_MAP = {
    "Q5_K_M (imatrix)": "Q5_K_M-imatrix",
    "Q4_K_M (imatrix)": "Q4_K_M-imatrix",
    "Q3_K_M (imatrix)": "Q3_K_M-imatrix",
    "IQ3_M (imatrix)": "IQ3_M-imatrix",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().upper()


def load_csv_by_key(path: Path, key_col: str) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    out: dict[str, dict[str, str]] = {}
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            out[row[key_col].strip()] = row
    return out


def to_float(val: str | None) -> float | None:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except ValueError:
        return None


def main() -> None:
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    bench_cpu_v1_0 = load_csv_by_key(RESULTS_DIR / "benchmarks_cpu.csv", "quant_format")
    bench_vulkan_v1_0 = load_csv_by_key(RESULTS_DIR / "benchmarks_vulkan.csv", "quant_format")
    bench_cpu_v1_1 = load_csv_by_key(RESULTS_DIR / "benchmarks_cpu_v1_1.csv", "quant_format")
    bench_cpu_v1_2 = load_csv_by_key(RESULTS_DIR / "benchmarks_cpu_v1_2.csv", "quant_format")
    bench_cpu_v1_3 = load_csv_by_key(RESULTS_DIR / "v1_3_benchmarks_cpu.csv", "quant_format")
    kld_v1_1_raw = load_csv_by_key(RESULTS_DIR / "kld_summary_v1_1.csv", "variant")
    kld_v1_1 = {KLD_LABEL_MAP.get(k, k): v for k, v in kld_v1_1_raw.items()}
    kld_v1_2 = load_csv_by_key(RESULTS_DIR / "kld_summary_v1_2.csv", "variant")
    kld_v1_3 = load_csv_by_key(RESULTS_DIR / "v1_3_kld_summary.csv", "variant")

    ps_summary: dict[str, dict] = {}
    for ps_fn in ("problem_solving_results.json", "v1_3_problem_solving.json"):
        ps_path = RESULTS_DIR / ps_fn
        if ps_path.exists():
            ps_data = json.loads(ps_path.read_text(encoding="utf-8"))
            for entry in ps_data.get("models", []):
                ps_summary[entry["variant"]] = {
                    "strict_passed": entry.get("passed"),
                    "total": entry.get("total"),
                    "avg_gen_tok_s": entry.get("avg_gen_tok_s"),
                    "source": f"results/{ps_fn}",
                }

    smoke_summary: dict[str, dict] = {}
    for sm_fn in ("smoke_test_results.json", "v1_3_smoke_test.json"):
        smoke_path = RESULTS_DIR / sm_fn
        if smoke_path.exists():
            smoke_data = json.loads(smoke_path.read_text(encoding="utf-8"))
            for entry in smoke_data.get("models", []):
                smoke_summary[entry["variant"]] = {
                    "format_passed": entry.get("passed"),
                    "total": entry.get("total"),
                    "avg_gen_tok_s": entry.get("avg_gen_tok_s"),
                    "source": f"results/{sm_fn}",
                }

    seen_names: list[str] = []
    for folder in (MODELS_DIR, ARCHIVE_DIR, DEPRECATED_DIR):
        if folder.exists():
            for p in sorted(folder.glob("*.gguf")):
                if p.name not in seen_names:
                    seen_names.append(p.name)

    entries: list[dict] = []
    checksum_lines: list[str] = []

    for name in sorted(seen_names):
        src_path = MODELS_DIR / name
        arch_path = ARCHIVE_DIR / name
        dep_path = DEPRECATED_DIR / name
        active_path = arch_path if arch_path.exists() else (dep_path if dep_path.exists() else src_path)
        meta = CATALOG.get(name, {
            "variant": Path(name).stem,
            "quant_method": "unknown",
            "imatrix": "imatrix" in name.lower(),
            "role": "unknown",
            "runnable": "imatrix" not in name.lower() or Path(name).stem.endswith("-imatrix"),
            "quality_tier": "Unclassified",
            "best_for": "",
            "notes": "",
        })
        variant = meta["variant"]
        size_bytes = active_path.stat().st_size
        digest = sha256_file(active_path)

        archive_rel = f"models_archive/{name}" if arch_path.exists() else (f"models_archive/deprecated/{name}" if dep_path.exists() else None)
        archive_status = "archived_deprecated_verified" if dep_path.exists() else ("archived_verified" if arch_path.exists() else "indexed_in_models_only")
        if archive_rel and src_path.exists():
            if active_path.stat().st_size != src_path.stat().st_size:
                archive_status = "size_mismatch"
            elif sha256_file(src_path) != digest:
                archive_status = "sha256_mismatch"

        ppl_measured = None
        ppl_std = None
        kld_mean = None
        kld_std = None
        kld_max = None
        same_top_p = None
        rms_delta_p = None
        worst_delta_p = None
        quality_source = None

        if variant in kld_v1_1:
            row = kld_v1_1[variant]
            ppl_measured = to_float(row.get("ppl_q"))
            ppl_std = to_float(row.get("ppl_q_std"))
            kld_mean = to_float(row.get("mean_kld"))
            kld_std = to_float(row.get("kld_std"))
            kld_max = to_float(row.get("max_kld"))
            same_top_p = to_float(row.get("same_top_p_pct"))
            rms_delta_p = to_float(row.get("rms_delta_p_pct"))
            worst_delta_p = to_float(row.get("worst_delta_p_pct"))
            quality_source = row.get("source")
        elif variant in kld_v1_3:
            row = kld_v1_3[variant]
            ppl_measured = to_float(row.get("ppl_q"))
            ppl_std = to_float(row.get("ppl_q_std"))
            kld_mean = to_float(row.get("mean_kld"))
            kld_std = to_float(row.get("kld_std"))
            kld_max = to_float(row.get("max_kld"))
            same_top_p = to_float(row.get("same_top_p_pct"))
            rms_delta_p = to_float(row.get("rms_delta_p_pct"))
            worst_delta_p = to_float(row.get("worst_delta_p_pct"))
            quality_source = "results/v1_3_kld_summary.csv"
        elif variant in kld_v1_2:
            row = kld_v1_2[variant]
            ppl_measured = to_float(row.get("ppl_q"))
            ppl_std = to_float(row.get("ppl_q_std"))
            kld_mean = to_float(row.get("mean_kld"))
            kld_std = to_float(row.get("kld_std"))
            kld_max = to_float(row.get("max_kld"))
            same_top_p = to_float(row.get("same_top_p_pct"))
            rms_delta_p = to_float(row.get("rms_delta_p_pct"))
            worst_delta_p = to_float(row.get("worst_delta_p_pct"))
            quality_source = "results/kld_summary_v1_2.csv"
        elif variant in V1_0_QUALITY_FROM_README:
            q = V1_0_QUALITY_FROM_README[variant]
            ppl_measured = q.get("ppl_standalone", q.get("ppl_q"))
            ppl_std = q.get("ppl_standalone_std", q.get("ppl_q_std"))
            kld_mean = q.get("mean_kld")
            kld_std = q.get("kld_std")
            kld_max = q.get("max_kld")
            same_top_p = q.get("same_top_p_pct")
            rms_delta_p = q.get("rms_delta_p_pct")
            worst_delta_p = q.get("worst_delta_p_pct")
            quality_source = q.get("source")

        bench_sessions: dict[str, dict] = {}
        if variant in bench_cpu_v1_0:
            r = bench_cpu_v1_0[variant]
            bench_sessions["cpu_v1_0"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/benchmarks_cpu.csv",
            }
        if variant in bench_vulkan_v1_0:
            r = bench_vulkan_v1_0[variant]
            bench_sessions["vulkan_v1_0"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/benchmarks_vulkan.csv",
            }
        if variant in bench_cpu_v1_1:
            r = bench_cpu_v1_1[variant]
            bench_sessions["cpu_v1_1"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/benchmarks_cpu_v1_1.csv",
            }
        if variant in bench_cpu_v1_2:
            r = bench_cpu_v1_2[variant]
            bench_sessions["cpu_v1_2"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/benchmarks_cpu_v1_2.csv",
            }

        if variant in bench_cpu_v1_3:
            r = bench_cpu_v1_3[variant]
            bench_sessions["cpu_v1_3"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/v1_3_benchmarks_cpu.csv",
            }

        preferred_cpu = bench_sessions.get("cpu_v1_3") or bench_sessions.get("cpu_v1_2") or bench_sessions.get("cpu_v1_1") or bench_sessions.get("cpu_v1_0")

        entry = {
            "filename": name,
            "variant": variant,
            "role": meta["role"],
            "runnable": meta["runnable"],
            "quant_method": meta["quant_method"],
            "imatrix": meta["imatrix"],
            "size_bytes": size_bytes,
            "size_mib": round(size_bytes / (1024 * 1024), 2),
            "size_mb_decimal": round(size_bytes / 1_000_000, 2),
            "sha256": digest,
            "models_path": f"models/{name}" if src_path.exists() else None,
            "archive_path": archive_rel,
            "status": archive_status,
            "quality_tier": meta["quality_tier"],
            "best_for": meta["best_for"],
            "measured_ppl": ppl_measured,
            "measured_ppl_std": ppl_std,
            "kld_vs_f16": kld_mean,
            "kld_std": kld_std,
            "kld_max": kld_max,
            "same_top_p_pct": same_top_p,
            "rms_delta_p_pct": rms_delta_p,
            "worst_delta_p_pct": worst_delta_p,
            "quality_source": quality_source,
            "bench_cpu_gen_tok_s": preferred_cpu["gen_tok_s"] if preferred_cpu else None,
            "bench_cpu_prompt_tok_s": preferred_cpu["prompt_tok_s"] if preferred_cpu else None,
            "bench_cpu_source": preferred_cpu["source"] if preferred_cpu else None,
            "benchmarks": bench_sessions,
            "smoke_test": smoke_summary.get(variant),
            "problem_solving": ps_summary.get(variant),
            "notes": meta["notes"],
        }
        entries.append(entry)
        rel_checksum_path = entry["archive_path"] or entry["models_path"] or name
        checksum_lines.append(f"{digest}  {rel_checksum_path}")

    manifest = {
        "project": "QuantLab v1.3",
        "base_model": "Qwen/Qwen2.5-1.5B-Instruct",
        "base_gguf_source": "bartowski/Qwen2.5-1.5B-Instruct-GGUF",
        "base_license": "Apache-2.0",
        "code_license": "MIT",
        "llama_cpp_build": "b13494",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "hardware_baseline": {
            "os": "Windows 11",
            "cpu": "Intel Core i5-1135G7 (4 cores / 8 threads, AVX-512 / VNNI)",
            "ram_gb": 8,
            "igpu": "Intel Iris Xe Graphics",
            "baseline_bench_flags": "-dev none -ngl 0 -t 4 -p 128 -n 128 -r 3 -fa off",
        },
        "total_files": len(entries),
        "total_size_bytes": sum(e["size_bytes"] for e in entries),
        "files": entries,
    }

    manifest_path = METADATA_DIR / "MANIFEST.json"
    sums_path = METADATA_DIR / "SHA256SUMS.txt"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    sums_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    print(f"Wrote {manifest_path} ({len(entries)} entries)")
    print(f"Wrote {sums_path} ({len(checksum_lines)} checksums)")
    bad = [e["filename"] for e in entries if "mismatch" in e["status"]]
    if bad:
        raise SystemExit(f"ERROR: Integrity mismatch detected for: {', '.join(bad)}")


if __name__ == "__main__":
    main()
