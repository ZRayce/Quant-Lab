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
    "qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf": {
        "variant": "v1.4-IQ3_M-embiq3xxs",
        "quant_method": "IQ3_M (emb=iq3_xxs, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "643 MiB #1 Held-Out & RAM Champion",
        "best_for": "643.32 MiB (834.7 MiB peak RAM); 6/8 held-out (#1!), exact JSON leftover=7 & grammar total_usd=41.",
        "notes": "Built with qwen-1.5b-imatrix-v1.3.gguf and --token-embedding-type iq3_xxs.",
    },
    "qwen-1.5b-v1.4-xray-486m.gguf": {
        "variant": "v1.4-xray-486m",
        "quant_method": "X-ray super-weight (blk.1,2,26,27 ffn_down=q5_K, calm=iq2_xxs/iq1_m, emb=iq3_xxs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Sub-500 MiB Research Breakthrough",
        "best_for": "486.37 MiB (629.4 MiB peak RAM); -33.6% KLD vs IQ2_XXS (0.6932 vs 1.0446), beats target500m KLD.",
        "notes": "Config: configs/v1_4_xray_sub500m.txt + qwen-1.5b-imatrix-v1.3.gguf. Held-out 2/8 (research use).",
    },
    "qwen-1.5b-v1.4-xray-436m.gguf": {
        "variant": "v1.4-xray-436m",
        "quant_method": "X-ray super-weight (blk.1,2,26,27 ffn_down=q5_K, calm=iq2_xxs/iq1_s, emb=iq2_s)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "436 MiB Extreme Proof-of-Physics",
        "best_for": "435.88 MiB (85.2% shrink); -59.4% KLD & 5.79x lower PPL vs IQ1_M (27.10 vs 156.80); 0/8 PS degraded.",
        "notes": "Config: configs/v1_4_xray_extreme460m.txt + qwen-1.5b-imatrix-v1.3.gguf.",
    },
    "qwen-1.5b-v1.4-prune-blk9.gguf": {
        "variant": "v1.4-prune-blk9",
        "quant_method": "IQ3_M (emb=q3_K, pruned blk.9 -> 27 layers)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, pruning test)",
        "best_for": "634.21 MiB, 27 layers; lowest worst-drop (-74.95%) under 900 MiB, but KLD 0.2395 trails em-iq3xxs.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.4-xray-581m.gguf": {
        "variant": "v1.4-xray-581m",
        "quant_method": "X-ray super-weight (q6_K monsters, calm=iq2_s/iq2_xs, emb=q3_K)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, ablation)",
        "best_for": "581.30 MiB, KLD 0.3409, 1/8 PS; showed q6_K monsters starve calm layers at ~580 MiB.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.4-xray-527m.gguf": {
        "variant": "v1.4-xray-527m",
        "quant_method": "X-ray super-weight (q6_K monsters, calm=iq2_xs/iq2_xxs, emb=iq3_xxs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, ablation)",
        "best_for": "527.47 MiB, KLD 0.5908, 1/8 PS; controlled ablation vs v1.3-surg-swiglu-d2s-g2xs (0.4406, 3/8).",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.5-auto-600m.gguf": {
        "variant": "v1.5-auto-600m",
        "quant_method": "Auto --target-size 600m (estimated scoring, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "600 MiB Auto-Pareto (729 MiB RAM)",
        "best_for": "600.00 MiB; -14.5% KLD vs v1.3 605 MiB, 80.0% top-token, 3/8 PS, 12/20 deep eval.",
        "notes": "Shared state-file Pareto allocation: emb=iq4_xs, ffn_gate trimmed below ffn_up/ffn_down.",
    },
    "qwen-1.5b-v1.5-auto-525m.gguf": {
        "variant": "v1.5-auto-525m",
        "quant_method": "Auto --target-size 525m (estimated scoring, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "525 MiB #1 Ultra-Tiny Champion (654 MiB RAM)",
        "best_for": "524.99 MiB (82.2% shrink, 5.62x); 12/20 deep eval (ties 600 MiB!), PPL 13.53, beats d2s-g2xs.",
        "notes": "Matches Q4_K_M grammar JSON values (3, 37, False); avg ffn_gate 2.17 vs ffn_up 2.71 bpw.",
    },
    "qwen-1.5b-v1.5-auto-485m.gguf": {
        "variant": "v1.5-auto-485m",
        "quant_method": "Auto --target-size 485m (estimated scoring, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "485 MiB Sub-500 Record (612 MiB RAM)",
        "best_for": "484.99 MiB (83.6% shrink); KLD 0.6646 (-36.4% vs IQ2_XXS, -4.1% vs v1.4 xray-486m); research only (4/20).",
        "notes": "Best sub-500 MiB KLD tested; reasoning drops sharply below 525 MiB.",
    },
    "qwen-1.5b-v1.5-auto-435m.gguf": {
        "variant": "v1.5-auto-435m",
        "quant_method": "Auto --target-size 435m (estimated scoring, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "435 MiB Extreme Proof-of-Physics",
        "best_for": "435.00 MiB (85.3% shrink, 6.78x); KLD 1.0679 (-61.7% vs IQ1_M), PPL 24.89 (6.30x lower).",
        "notes": "Best sub-450 MiB KLD/PPL tested; 0/8 PS coherent research artifact.",
    },
    "qwen-1.5b-v1.5-IQ3_M-embiq2s.gguf": {
        "variant": "v1.5-IQ3_M-embiq2s",
        "quant_method": "IQ3_M (emb=iq2_s, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, emb-cliff ablation)",
        "best_for": "629.41 MiB; KLD 0.2560 (+34.6% vs embiq3xxs for -13.9 MiB), 0/8 PS strict (fenced JSON ok).",
        "notes": "Archived in models_archive/deprecated/; maps tied-embedding cliff above q2_0.",
    },
    "qwen-1.5b-v1.5-IQ3_M-embq2_0.gguf": {
        "variant": "v1.5-IQ3_M-embq2_0",
        "quant_method": "IQ3_M (emb=q2_0, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, collapsed emb-cliff)",
        "best_for": "620.72 MiB; PPL 140.33, KLD 2.7876 (10.9x worse vs embiq2s), 0/8 repeated Chinese tokens.",
        "notes": "Archived in models_archive/deprecated/; proves q2_0 detonates tied 152K-vocab embedding.",
    },
    "qwen-1.5b-v1.5-swiglu-517m.gguf": {
        "variant": "v1.5-swiglu-517m",
        "quant_method": "Surgical SwiGLU (blk.1,26,27=iq3_s/xxs, blk.2=iq3_xxs, calm=iq2_s/xs, emb=iq3_xxs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, ablation)",
        "best_for": "513.85 MiB (640.7 MiB RAM); 9/20 deep eval, 0/8 PS; superseded by v1.5-auto-525m (12/20).",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.5-Q2_0-embiq3xxs.gguf": {
        "variant": "v1.5-Q2_0-embiq3xxs",
        "quant_method": "Q2_0 (group 64, emb=iq3_xxs, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Collapsed (saved, negative result)",
        "best_for": "442.86 MiB; PPL 6.30M, KLD 13.45, 0.000% top-token match; token-soup collapse.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.5-TQ2_0-embiq3xxs.gguf": {
        "variant": "v1.5-TQ2_0-embiq3xxs",
        "quant_method": "TQ2_0 (ternary, emb=iq3_xxs, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Collapsed (saved, negative result)",
        "best_for": "413.57 MiB; PPL 13.02M, KLD 14.15, 0.000% top-token match; token-soup collapse.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.5-PTQ1_0-embiq3xxs.gguf": {
        "variant": "v1.5-PTQ1_0-embiq3xxs",
        "quant_method": "PTQ1_0 (ternary group 128, emb=iq3_xxs, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Collapsed (saved, negative result)",
        "best_for": "364.76 MiB; PPL 9.65M, KLD 13.93, 0.000% top-token match; token-soup collapse.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.6-auto-650m.gguf": {
        "variant": "v1.6-auto-650m",
        "quant_method": "Auto --target-size 650m (estimated scoring, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, superseded by embiq3xxs)",
        "best_for": "650.00 MiB; 4/8 PS, 81.6% top-token, KLD 0.1843, but only 10/20 deep eval vs 14/20 on embiq3xxs.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.6-auto-560m.gguf": {
        "variant": "v1.6-auto-560m",
        "quant_method": "Auto --target-size 560m (estimated scoring, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "560 MiB Auto-Pareto (4/8 PS, 6/8 battery)",
        "best_for": "559.99 MiB (735.9 MiB RAM @ 4K q8_0); 4/8 PS, 11/20 deep eval, 6/8 usability battery.",
        "notes": "Strong mid-500 MiB option; ties 4/8 strict PS record.",
    },
    "qwen-1.5b-v1.6-auto-525m-no1b.gguf": {
        "variant": "v1.6-auto-525m-no1b",
        "quant_method": "Auto --target-size 525m --target-exclude iq1_s,iq1_m,q1_0",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "525 MiB No-1-Bit Variant (701 MiB RAM @ 4K)",
        "best_for": "525.00 MiB; KLD 0.4589 (-1.1% vs auto-525m), 71.8% top-token, 11/20 deep eval, 6/8 usability battery.",
        "notes": "Controlled ablation forbidding 1-bit tensors; slightly lower KLD, 1 prompt behind auto-525m on deep eval.",
    },
    "qwen-1.5b-v1.6-auto-505m.gguf": {
        "variant": "v1.6-auto-505m",
        "quant_method": "Auto --target-size 505m (estimated scoring, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, cliff midpoint)",
        "best_for": "504.99 MiB; maps exact cliff between 525m (12/20) and 485m (4/20) at 8/20 deep eval, 0/8 PS.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.6-asym-495m.gguf": {
        "variant": "v1.6-asym-495m",
        "quant_method": "Hand-crafted Asymmetric SwiGLU (ffn_gate << ffn_up <= ffn_down, emb=iq3_s)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "485.5 MiB #1 Sub-500 MiB Champion (661 MiB @ 4K)",
        "best_for": "485.49 MiB (83.5% shrink); beats auto-485m on KLD (0.6594), PPL (17.09), top-token (68.2%), and deep eval (10/20 vs 4/20)!",
        "notes": "Passes 3-turn memory, bullets, stability, and 3-fact 1.5K RAG at 661.4 MiB RAM; coding syntax breaks (4/8 battery).",
    },
    "qwen-1.5b-v1.6-auto-460m.gguf": {
        "variant": "v1.6-auto-460m",
        "quant_method": "Auto --target-size 460m (estimated scoring, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "460 MiB Extreme Research",
        "best_for": "459.99 MiB (84.4% shrink); PPL 21.65, KLD 0.8709, explains+fixes python_bug_logic (1/8 PS).",
        "notes": "Midpoint between 485m and 435m; coherent research artifact.",
    },
    "qwen-1.5b-v1.6-auto-400m.gguf": {
        "variant": "v1.6-auto-400m",
        "quant_method": "Auto --target-size 400m (estimated scoring, v1.3 imatrix)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "400 MiB Ultra-Extreme Record (7.38x shrink)",
        "best_for": "400.00 MiB (86.4% smaller); 15.12x lower PPL (32.50 vs 491.27) and -66.2% KLD vs IQ1_S; 1/8 PS degraded.",
        "notes": "Smallest non-soup build tested in QuantLab.",
    },
    "qwen-1.5b-v1.7-ctrl-u1s-g2s-d2s.gguf": {
        "variant": "v1.7-ctrl-u1s-g2s-d2s",
        "quant_method": "GPSQ 3-way winner (ffn_up=iq1_s, ffn_gate/down=iq2_s, emb=iq3_s)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "475 MiB GPSQ Causal Proof Winner (-3.33 sigma)",
        "best_for": "475.36 MiB (498,445,920 B); -15.34% KLD vs ffn_gate=iq1_s & -14.59% vs ffn_down=iq1_s (1,020 tok), 9/20 deep (541 MiB RAM).",
        "notes": "Exact-byte 3-way causal proof; 2/8 usability battery (loops on long paragraph at iq1_s).",
    },
    "qwen-1.5b-v1.7-inv-auto-525m.gguf": {
        "variant": "v1.7-inv-auto-525m",
        "quant_method": "GPSQ swap of v1.5-auto-525m (26 gate/up pairs flipped, +0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "525 MiB GPSQ Zero-Byte Variant (700 MiB @ 4K)",
        "best_for": "524.99 MiB (550,491,744 B); -4.70% KLD, -2.50% PPL, +1.57 pp top-1 vs auto-525m (1,020 tok); 9/20 deep, 5/8 battery.",
        "notes": "Zero-byte swap beats auto-525m on all 3 4-chunk WikiText-2 metrics; trails slightly on greedy n=20.",
    },
    "qwen-1.5b-v1.7-inv-asym-495m.gguf": {
        "variant": "v1.7-inv-asym-495m",
        "quant_method": "GPSQ swap of v1.6-asym-495m (28 gate/up pairs flipped, +0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "485.5 MiB GPSQ Zero-Byte Variant (651 MiB @ 4K)",
        "best_for": "485.49 MiB (509,068,896 B); -1.01% KLD & +0.69 pp top-1 vs asym-495m (1,020 tok), 4/8 battery (650.9 MiB @ 4K).",
        "notes": "Passes 3-turn memory, bullets, stability, 3-fact RAG; 5/20 deep eval.",
    },
    "qwen-1.5b-v1.7-inv-auto-485m.gguf": {
        "variant": "v1.7-inv-auto-485m",
        "quant_method": "GPSQ swap of v1.5-auto-485m (28 gate/up pairs flipped, +0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "485 MiB GPSQ Zero-Byte Winner (661 MiB @ 4K)",
        "best_for": "484.99 MiB (508,552,800 B); beats auto-485m on 4-chunk KLD (-1.76%), PPL (-2.10%), top-1 (+1.18 pp), PS (1/8 vs 0/8), deep (7/20 vs 4/20).",
        "notes": "Passes 3-turn memory, bullets, stability (1.000), and 3-fact RAG at 660.6 MiB RAM.",
    },
    "qwen-1.5b-v1.7-inv-auto-435m.gguf": {
        "variant": "v1.7-inv-auto-435m",
        "quant_method": "GPSQ swap of v1.5-auto-435m (11 gate/up pairs flipped, +0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "435 MiB GPSQ Extreme Record (-7.68% KLD)",
        "best_for": "435.00 MiB (456,126,048 B); 4-chunk KLD 1.0926 (-7.68%, -1.84 sigma) & PPL 26.34 (-9.79%) vs auto-435m; 1/8 PS (comb=36).",
        "notes": "Best 435 MiB build in QuantLab.",
    },
    "qwen-1.5b-v1.7-switch-g1s-up3x-d3x.gguf": {
        "variant": "v1.7-switch-g1s-up3x-d3x",
        "quant_method": "Switch-Bit control (ffn_gate=iq1_s, up/down=iq3_xxs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, GPSQ control)",
        "best_for": "517.19 MiB; KLD 0.6510, 2/8 PS; beat v1.2 IQ2_XS, trailed inv-u1s-g3x-d3x KLD/top-1.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.7-inv-u1s-g3x-d3x.gguf": {
        "variant": "v1.7-inv-u1s-g3x-d3x",
        "quant_method": "GPSQ swap of switch-g1s-up3x-d3x (ffn_up=iq1_s, gate/down=iq3_xxs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, GPSQ proof)",
        "best_for": "517.19 MiB; -1.53% KLD & +2.75 pp top-1 vs g1s twin (+0 B), 2/8 PS (full bug fix + x=7).",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.7-switch-g1s-up2s-d3x.gguf": {
        "variant": "v1.7-switch-g1s-up2s-d3x",
        "quant_method": "Switch-Bit ablation (ffn_gate=iq1_s, up=iq2_s, down=iq3_xxs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, ablation)",
        "best_for": "497.50 MiB; PPL 19.27, KLD 0.8173, 0/8 PS.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.7-switch-g1s-up2s-d2s.gguf": {
        "variant": "v1.7-switch-g1s-up2s-d2s",
        "quant_method": "GPSQ 3-way control 1 (ffn_gate=iq1_s)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, 3-way control)",
        "best_for": "475.36 MiB (498,445,920 B); 4-chunk KLD 0.9243, PPL 23.31 (worst of 3-way permutation).",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.7-ctrl-d1s-g2s-u2s.gguf": {
        "variant": "v1.7-ctrl-d1s-g2s-u2s",
        "quant_method": "GPSQ 3-way control 2 (ffn_down=iq1_s)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, 3-way control)",
        "best_for": "475.36 MiB (498,445,920 B); 4-chunk KLD 0.9162, PPL 22.17, 2/8 PS.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.7-switch-g1s-up2xxs-d2xs.gguf": {
        "variant": "v1.7-switch-g1s-up2xxs-d2xs",
        "quant_method": "Switch-Bit ablation (ffn_gate=iq1_s, up=iq2_xxs, down=iq2_xs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated (saved, ablation)",
        "best_for": "439.26 MiB; PPL 28.89, KLD 1.2272, 0/8 PS coherent.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.7-switch-tq1-up2s-d3x.gguf": {
        "variant": "v1.7-switch-tq1-up2s-d3x",
        "quant_method": "Ternary TQ1_0 isolated to ffn_gate (negative result)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Collapsed (saved, negative result)",
        "best_for": "503.25 MiB; PPL 670,026, KLD 11.49, top-1 1.569%; proves TQ1_0 fails even isolated to ffn_gate.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.7-switch-q1-up2s-d3x.gguf": {
        "variant": "v1.7-switch-q1-up2s-d3x",
        "quant_method": "1-bit Q1_0 isolated to ffn_gate (negative result)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Collapsed (saved, negative result)",
        "best_for": "477.41 MiB; PPL 2,261, KLD 5.53, top-1 10.39%; repeated gibberish.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.7-switch-q1-up2xs-d2s.gguf": {
        "variant": "v1.7-switch-q1-up2xs-d2s",
        "quant_method": "1-bit Q1_0 isolated to ffn_gate (negative result)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Collapsed (saved, negative result)",
        "best_for": "445.41 MiB; PPL 2,976, KLD 5.78, top-1 8.04%; repeated gibberish.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.8-inv-auto-650m.gguf": {
        "variant": "v1.8-inv-auto-650m",
        "quant_method": "GPSQ full-swap of v1.6-auto-650m (+0 B, 27 pairs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "650 MiB GPSQ (11/20 deep, 6/8 battery)",
        "best_for": "650.00 MiB (951.0 MiB @4K q8_0); lowest sub-660 KLD (0.1881 4c), 2/8 PS, 6/8 battery (clamp 4/4, dedupe 3/3, RAG 3/3).",
        "notes": "Exact-byte swap of v1.6-auto-650m (681,569,376 B, -3.57% KLD 4c).",
    },
    "qwen-1.5b-v1.8-sel-525m.gguf": {
        "variant": "v1.8-sel-525m",
        "quant_method": "Surgical GPSQ (--gate-types iq1_s, 2 pairs flipped, +0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "525 MiB Surgical GPSQ #1 KLD (0.4679 4c)",
        "best_for": "524.99 MiB (700.9 MiB @4K q8_0); beats auto-525m (-6.30% KLD), full-swap (0.4759), and no-1bit (0.4732); 5/8 battery.",
        "notes": "Exact-byte surgical rescue of only the 2 iq1_s ffn_gate layers in v1.5-auto-525m (550,491,744 B).",
    },
    "qwen-1.5b-v1.8-sel-485m.gguf": {
        "variant": "v1.8-sel-485m",
        "quant_method": "Surgical GPSQ (--gate-types iq1_s, 4 pairs flipped, +0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "485 MiB Surgical GPSQ CHAMPION (6/8 battery, 9/20 deep!)",
        "best_for": "484.99 MiB (660.1 MiB @4K q8_0, 83.6% shrink); -11.10% KLD (z=-2.24) vs default, 2.25x deep score (9/20 vs 4/20), 6/8 battery incl. dedupe 3/3 + RAG 3/3.",
        "notes": "Breakthrough flagship: exact-byte surgical rescue of only the 4 iq1_s ffn_gate layers in v1.5-auto-485m (508,552,800 B).",
    },
    "qwen-1.5b-v1.8-inv-auto-400m.gguf": {
        "variant": "v1.8-inv-auto-400m",
        "quant_method": "GPSQ full-swap of v1.6-auto-400m (+0 B, 13 pairs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "400 MiB GPSQ Record (7.38x shrink, RAG-only edge)",
        "best_for": "400.00 MiB (576.9 MiB @4K q8_0); -8.39% KLD (z=-2.22), PPL 36.97 vs 40.34, passes 3-fact 1.5K RAG; breaks on math/code/loops (1/8 battery).",
        "notes": "Exact-byte swap of v1.6-auto-400m (419,427,936 B).",
    },
    "qwen-1.5b-v1.8-inv-auto-560m.gguf": {
        "variant": "v1.8-inv-auto-560m",
        "quant_method": "GPSQ full-swap of v1.6-auto-560m (0 iq1_s gates, negative control)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated ablation (proves GPSQ reversal when iq1_gate=0)",
        "best_for": "559.99 MiB; +11.71% worse KLD (z=+1.70) when 0 iq1_s gates exist.",
        "notes": "Archived in models_archive/deprecated/. Critical phase-transition evidence.",
    },
    "qwen-1.5b-v1.8-inv-auto-525m-no1b.gguf": {
        "variant": "v1.8-inv-auto-525m-no1b",
        "quant_method": "GPSQ full-swap of v1.6-auto-525m-no1b (0 iq1_s gates, negative control)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated ablation (proves GPSQ reversal when iq1_gate=0)",
        "best_for": "525.00 MiB; +5.11% worse KLD (z=+0.82) when 0 iq1_s gates exist.",
        "notes": "Archived in models_archive/deprecated/. Critical phase-transition evidence.",
    },
    "qwen-1.5b-v1.8-gpsqx-435m.gguf": {
        "variant": "v1.8-gpsqx-435m",
        "quant_method": "GPSQ-Extreme (all 28 ffn_up=iq1_s, lifted gates)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated ablation (trailed selective swap)",
        "best_for": "434.89 MiB; PPL 28.37, KLD 1.1344 vs v1.7-inv-auto-435m PPL 26.34, KLD 1.0926.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.8-gpsqx-400m-emb3x.gguf": {
        "variant": "v1.8-gpsqx-400m-emb3x",
        "quant_method": "GPSQ-Extreme (emb=iq3_xxs, all 28 ffn_up=iq1_s)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated ablation (trailed inv-auto-400m)",
        "best_for": "399.79 MiB; PPL 40.52, KLD 1.4806 vs v1.8-inv-auto-400m PPL 36.97, KLD 1.3831.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.8-ctrl-391m-g1s.gguf": {
        "variant": "v1.8-ctrl-391m-g1s",
        "quant_method": "Sub-400 control (ffn_gate=iq1_s, ffn_up=iq2_xxs)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Deprecated exact-byte control (sub-400 MiB)",
        "best_for": "391.91 MiB; PPL 60.03, KLD 1.8488; 0/8 PS, collapsed.",
        "notes": "Archived in models_archive/deprecated/. Exact-byte twin of v1.8-gpsqx-391m.",
    },
    "qwen-1.5b-v1.8-gpsqx-391m.gguf": {
        "variant": "v1.8-gpsqx-391m",
        "quant_method": "Sub-400 GPSQ (ffn_up=iq1_s, ffn_gate=iq2_xxs, +0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Sub-400 Research Proof (7.53x shrink, unusable for chat)",
        "best_for": "391.91 MiB; -11.46% KLD (z=-3.26) & -18.14% PPL vs ctrl; 0/8 battery, 1/20 deep.",
        "notes": "Archived in models_archive/deprecated/ as below usable chat threshold.",
    },
    "qwen-1.5b-v1.8-gpsqx-380m-g2xs.gguf": {
        "variant": "v1.8-gpsqx-380m-g2xs",
        "quant_method": "Sub-400 GPSQ (gate=iq2_xs, up/down=iq1_s)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Degraded / Research only (7.75x shrink)",
        "best_for": "380.43 MiB; PPL 80.66, KLD 2.1353; 0/8 PS.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.8-gpsqx-368m-8x.gguf": {
        "variant": "v1.8-gpsqx-368m-8x",
        "quant_method": "Sub-400 GPSQ (8.00x shrink, gate=iq2_xxs, up/down=iq1_s)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Collapsed / Research only (8.00x shrink)",
        "best_for": "368.95 MiB; PPL 101.14, KLD 2.3666; 0/8 PS, gibberish.",
        "notes": "Archived in models_archive/deprecated/.",
    },
    "qwen-1.5b-v1.8-floor-335m.gguf": {
        "variant": "v1.8-floor-335m",
        "quant_method": "Absolute floor (emb=iq3_xxs, all 28 blocks iq1_s)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Broken / Collapsed floor (8.79x shrink)",
        "best_for": "335.48 MiB; PPL 2,175.09, KLD 5.4567, top-1 8.53%; numerical gibberish.",
        "notes": "Archived in models_archive/deprecated/. Documents the hard floor.",
    },
    "qwen-1.5b-v1.9-no1b-485m.gguf": {
        "variant": "v1.9-no1b-485m",
        "quant_method": "Auto 485m --target-exclude iq1_s,iq1_m,q1_0 (+6,144 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "485 MiB No-1-Bit (10/20 deep, 4/8 battery)",
        "best_for": "485.00 MiB (649.0 MiB @4K q8_0); held-out 6c KLD 0.7139 (-9.30%, z=-2.18), ties sel-485m on KLD (0.17 sigma), trails on battery (4/8, 0/3 RAG vs 6/8, 3/3 RAG).",
        "notes": "Global no-1-bit control at 485 MiB (508,558,944 B); impossible below ~450 MiB.",
    },
    "qwen-1.5b-v1.9-sel-435m.gguf": {
        "variant": "v1.9-sel-435m",
        "quant_method": "Surgical sGPSQ (--gate-types iq1_s, 10 pairs flipped, +0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "435 MiB Surgical sGPSQ Record (-11.07% held-out KLD)",
        "best_for": "435.00 MiB (615.6 MiB @4K q8_0, 6.78x shrink); held-out 6c KLD 1.2936 (z=-3.24), PPL 30.45 (-15.95%); research only (4/20 deep, 1/8 battery).",
        "notes": "Exact-byte surgical rescue of all 10 iq1_s ffn_gate layers in v1.5-auto-435m (456,126,048 B).",
    },
    "qwen-1.5b-v1.9-sel-400m.gguf": {
        "variant": "v1.9-sel-400m",
        "quant_method": "Surgical sGPSQ (--gate-types iq1_s, 13 pairs, byte-identical to v1.8-inv-auto-400m)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "Duplicate SHA256 control of v1.8-inv-auto-400m",
        "best_for": "400.00 MiB; identical SHA256 (76B3D3F1236CD4EA...) because all 13 gate<up pairs in auto-400m are iq1_s pairs.",
        "notes": "Archived in models_archive/deprecated/ as exact SHA256 verification twin of v1.8-inv-auto-400m.",
    },
    "qwen-1.5b-v2.0-onpolicy-sel-485m.gguf": {
        "variant": "v2.0-onpolicy-sel-485m",
        "quant_method": "Surgical sGPSQ + v2.0 Q8_0 on-policy imatrix (+0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "485 MiB On-Policy sGPSQ (5/8 battery, 7/20 deep)",
        "best_for": "484.99 MiB (661.0 MiB @4K q8_0); held-out 6c KLD 0.7146 (-0.69%, z=-0.15 vs v1.8-sel-485m), passes clamp 4/4 + 3/3 RAG.",
        "notes": "Calibrated with qwen-1.5b-imatrix-onpolicy-v2.0.gguf (24 Q8_0 proxy trajectories + WikiText-2 train prose).",
    },
    "qwen-1.5b-v2.0-onpolicy-sel-435m.gguf": {
        "variant": "v2.0-onpolicy-sel-435m",
        "quant_method": "Surgical sGPSQ + v2.0 Q8_0 on-policy imatrix (+0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "435 MiB On-Policy sGPSQ (6/20 deep, 2/8 battery)",
        "best_for": "435.00 MiB (615.3 MiB @4K q8_0, 6.78x shrink); tied held-out KLD (1.2947 vs 1.2936), lifted deep 4->6/20 & battery 1->2/8.",
        "notes": "Calibrated with qwen-1.5b-imatrix-onpolicy-v2.0.gguf; still below usable chat (loops, 1/3 RAG).",
    },
    "qwen-1.5b-v2.0-onpolicy-sel-400m.gguf": {
        "variant": "v2.0-onpolicy-sel-400m",
        "quant_method": "Surgical sGPSQ + v2.0 Q8_0 on-policy imatrix (+0 B)",
        "imatrix": True,
        "role": "quantized_model",
        "runnable": True,
        "quality_tier": "400 MiB On-Policy sGPSQ (4/20 deep, 1/8 battery)",
        "best_for": "400.00 MiB (518.8 MiB @4K q8_0, 7.38x shrink); lifted deep 2->4/20 & multi-turn memory, lost 3/3 RAG vs v1.8-inv-auto-400m.",
        "notes": "Calibrated with qwen-1.5b-imatrix-onpolicy-v2.0.gguf; research only.",
    },
    "qwen-1.5b-imatrix-onpolicy-v2.0.gguf": {
        "variant": "imatrix-onpolicy-v2.0",
        "quant_method": "imatrix",
        "imatrix": False,
        "role": "calibration_data",
        "runnable": False,
        "quality_tier": "Not a model",
        "best_for": "v2.0 importance matrix from 24 Q8_0 proxy answers + WikiText-2 train prose (20 chunks on F16).",
        "notes": "GGUF general.type=imatrix. Cannot be loaded for chat.",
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

    bench_cpu_v1_0 = load_csv_by_key(RESULTS_DIR / "data/benchmarks_cpu.csv", "quant_format")
    bench_vulkan_v1_0 = load_csv_by_key(RESULTS_DIR / "data/benchmarks_vulkan.csv", "quant_format")
    bench_cpu_v1_1 = load_csv_by_key(RESULTS_DIR / "data/benchmarks_cpu_v1_1.csv", "quant_format")
    bench_cpu_v1_2 = load_csv_by_key(RESULTS_DIR / "data/benchmarks_cpu_v1_2.csv", "quant_format")
    bench_cpu_v1_3 = load_csv_by_key(RESULTS_DIR / "data/v1_3_benchmarks_cpu.csv", "quant_format")
    bench_cpu_v1_4 = load_csv_by_key(RESULTS_DIR / "data/v1_4_benchmarks_cpu.csv", "quant_format")
    bench_cpu_v1_5 = load_csv_by_key(RESULTS_DIR / "data/v1_5_benchmarks_cpu.csv", "quant_format")
    bench_cpu_v1_6 = load_csv_by_key(RESULTS_DIR / "data/v1_6_benchmarks_cpu.csv", "quant_format")
    kld_v1_1_raw = load_csv_by_key(RESULTS_DIR / "data/kld_summary_v1_1.csv", "variant")
    kld_v1_1 = {KLD_LABEL_MAP.get(k, k): v for k, v in kld_v1_1_raw.items()}
    kld_v1_2 = load_csv_by_key(RESULTS_DIR / "data/kld_summary_v1_2.csv", "variant")
    kld_v1_3 = load_csv_by_key(RESULTS_DIR / "data/v1_3_kld_summary.csv", "variant")
    kld_v1_4 = load_csv_by_key(RESULTS_DIR / "data/v1_4_kld_summary.csv", "variant")
    kld_v1_5 = load_csv_by_key(RESULTS_DIR / "data/v1_5_kld_summary.csv", "variant")
    kld_v1_6 = load_csv_by_key(RESULTS_DIR / "data/v1_6_kld_summary.csv", "variant")
    kld_v1_7 = load_csv_by_key(RESULTS_DIR / "data/v1_7_kld_summary.csv", "variant")
    kld_v1_7_gpsq = load_csv_by_key(RESULTS_DIR / "data/v1_7_gpsq_kld_summary.csv", "variant")
    kld_v1_7_4c = load_csv_by_key(RESULTS_DIR / "data/v1_7_gpsq_4chunk_verify.csv", "variant")
    kld_v1_8_4c = load_csv_by_key(RESULTS_DIR / "data/v1_8_4chunk_verify.csv", "variant")
    kld_v1_9_holdout = load_csv_by_key(RESULTS_DIR / "data/v1_9_holdout_6chunk.csv", "variant")
    kld_v2_0_holdout = load_csv_by_key(RESULTS_DIR / "data/v2_0_onpolicy_holdout_6chunk.csv", "variant")

    ps_summary: dict[str, dict] = {}
    for ps_fn in ("data/problem_solving_results.json", "data/v1_3_problem_solving.json", "data/v1_4_problem_solving.json", "data/v1_5_problem_solving.json", "data/v1_6_problem_solving.json", "data/v1_7_problem_solving.json", "data/v1_7_gpsq_problem_solving.json", "data/v1_8_problem_solving.json"):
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
    for sm_fn in ("data/smoke_test_results.json", "data/v1_3_smoke_test.json"):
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

    usability_summary: dict[str, dict] = {}
    usab_path = RESULTS_DIR / "data/v1_4_usability.json"
    if usab_path.exists():
        usab_data = json.loads(usab_path.read_text(encoding="utf-8"))
        for entry in usab_data.get("models", []):
            usability_summary[entry["variant"]] = {
                "peak_working_set_mib": entry.get("peak_working_set_mib"),
                "holdout_passed": entry.get("holdout_passed"),
                "holdout_total": entry.get("holdout_total"),
                "grammar_json_passed": entry.get("grammar_json_passed"),
                "grammar_json_note": entry.get("grammar_json_note"),
                "ctx_size": usab_data.get("ctx_size"),
                "source": "results/data/v1_4_usability.json",
            }

    deep_summary: dict[str, dict] = {}
    for deep_fn in ("data/v1_5_deep_eval.json", "data/v1_6_deep_eval.json", "data/v1_7_gpsq_deep.json", "data/v1_8_deep.json", "data/v1_9_deep.json", "data/v2_0_deep.json"):
        deep_path = RESULTS_DIR / deep_fn
        if deep_path.exists():
            deep_data = json.loads(deep_path.read_text(encoding="utf-8"))
            for entry in deep_data.get("models", []):
                deep_summary[entry["variant"]] = {
                    "passed": entry.get("passed"),
                    "total": entry.get("total"),
                    "peak_working_set_mib": entry.get("peak_working_set_mib"),
                    "grammar_json_passed": entry.get("grammar_json_passed"),
                    "grammar_json_note": entry.get("grammar_json_note"),
                    "avg_gen_tok_s": entry.get("avg_gen_tok_s"),
                    "ctx_size": deep_data.get("ctx_size"),
                    "source": f"results/{deep_fn}",
                }

    battery_summary: dict[str, dict] = {}
    for bat_fn in ("data/v1_6_usability_battery.json", "data/v1_7_gpsq_battery.json", "data/v1_8_battery.json", "data/v1_9_battery.json", "data/v2_0_battery.json"):
        bat_path = RESULTS_DIR / bat_fn
        if bat_path.exists():
            bat_data = json.loads(bat_path.read_text(encoding="utf-8"))
            for entry in bat_data.get("models", []):
                battery_summary[entry["variant"]] = {
                    "passed": entry.get("passed"),
                    "total": entry.get("total"),
                    "peak_ram_c512_mib": entry.get("peak_ram_c512_mib"),
                    "peak_ram_c4096_q8_mib": entry.get("peak_ram_c4096_q8_mib"),
                    "avg_gen_tok_s": entry.get("avg_gen_tok_s"),
                    "source": f"results/{bat_fn}",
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
        elif variant in kld_v1_7_gpsq:
            row = kld_v1_7_gpsq[variant]
            ppl_measured = to_float(row.get("ppl_q"))
            ppl_std = to_float(row.get("ppl_q_std"))
            kld_mean = to_float(row.get("mean_kld"))
            kld_std = to_float(row.get("kld_std"))
            kld_max = to_float(row.get("max_kld"))
            same_top_p = to_float(row.get("same_top_p_pct"))
            rms_delta_p = to_float(row.get("rms_delta_p_pct"))
            worst_delta_p = to_float(row.get("worst_delta_p_pct"))
            quality_source = "results/data/v1_7_gpsq_kld_summary.csv"
        elif variant in kld_v1_7:
            row = kld_v1_7[variant]
            ppl_measured = to_float(row.get("ppl_q"))
            ppl_std = to_float(row.get("ppl_q_std"))
            kld_mean = to_float(row.get("mean_kld"))
            kld_std = to_float(row.get("kld_std"))
            kld_max = to_float(row.get("max_kld"))
            same_top_p = to_float(row.get("same_top_p_pct"))
            rms_delta_p = to_float(row.get("rms_delta_p_pct"))
            worst_delta_p = to_float(row.get("worst_delta_p_pct"))
            quality_source = "results/data/v1_7_kld_summary.csv"
        elif variant in kld_v1_6:
            row = kld_v1_6[variant]
            ppl_measured = to_float(row.get("ppl_q"))
            ppl_std = to_float(row.get("ppl_q_std"))
            kld_mean = to_float(row.get("mean_kld"))
            kld_std = to_float(row.get("kld_std"))
            kld_max = to_float(row.get("max_kld"))
            same_top_p = to_float(row.get("same_top_p_pct"))
            rms_delta_p = to_float(row.get("rms_delta_p_pct"))
            worst_delta_p = to_float(row.get("worst_delta_p_pct"))
            quality_source = "results/data/v1_6_kld_summary.csv"
        elif variant in kld_v1_5:
            row = kld_v1_5[variant]
            ppl_measured = to_float(row.get("ppl_q"))
            ppl_std = to_float(row.get("ppl_q_std"))
            kld_mean = to_float(row.get("mean_kld"))
            kld_std = to_float(row.get("kld_std"))
            kld_max = to_float(row.get("max_kld"))
            same_top_p = to_float(row.get("same_top_p_pct"))
            rms_delta_p = to_float(row.get("rms_delta_p_pct"))
            worst_delta_p = to_float(row.get("worst_delta_p_pct"))
            quality_source = "results/data/v1_5_kld_summary.csv"
        elif variant in kld_v1_4:
            row = kld_v1_4[variant]
            ppl_measured = to_float(row.get("ppl_q"))
            ppl_std = to_float(row.get("ppl_q_std"))
            kld_mean = to_float(row.get("mean_kld"))
            kld_std = to_float(row.get("kld_std"))
            kld_max = to_float(row.get("max_kld"))
            same_top_p = to_float(row.get("same_top_p_pct"))
            rms_delta_p = to_float(row.get("rms_delta_p_pct"))
            worst_delta_p = to_float(row.get("worst_delta_p_pct"))
            quality_source = "results/data/v1_4_kld_summary.csv"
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
            quality_source = "results/data/v1_3_kld_summary.csv"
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
            quality_source = "results/data/kld_summary_v1_2.csv"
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
                "source": "results/data/benchmarks_cpu.csv",
            }
        if variant in bench_vulkan_v1_0:
            r = bench_vulkan_v1_0[variant]
            bench_sessions["vulkan_v1_0"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/data/benchmarks_vulkan.csv",
            }
        if variant in bench_cpu_v1_1:
            r = bench_cpu_v1_1[variant]
            bench_sessions["cpu_v1_1"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/data/benchmarks_cpu_v1_1.csv",
            }
        if variant in bench_cpu_v1_2:
            r = bench_cpu_v1_2[variant]
            bench_sessions["cpu_v1_2"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/data/benchmarks_cpu_v1_2.csv",
            }

        if variant in bench_cpu_v1_3:
            r = bench_cpu_v1_3[variant]
            bench_sessions["cpu_v1_3"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/data/v1_3_benchmarks_cpu.csv",
            }

        if variant in bench_cpu_v1_4:
            r = bench_cpu_v1_4[variant]
            bench_sessions["cpu_v1_4"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/data/v1_4_benchmarks_cpu.csv",
            }

        if variant in bench_cpu_v1_5:
            r = bench_cpu_v1_5[variant]
            bench_sessions["cpu_v1_5"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/data/v1_5_benchmarks_cpu.csv",
            }

        if variant in bench_cpu_v1_6:
            r = bench_cpu_v1_6[variant]
            bench_sessions["cpu_v1_6"] = {
                "prompt_tok_s": to_float(r.get("prompt_tok_s")),
                "prompt_std": to_float(r.get("prompt_std")),
                "gen_tok_s": to_float(r.get("gen_tok_s")),
                "gen_std": to_float(r.get("gen_std")),
                "flags": r.get("notes"),
                "source": "results/data/v1_6_benchmarks_cpu.csv",
            }

        preferred_cpu = bench_sessions.get("cpu_v1_6") or bench_sessions.get("cpu_v1_5") or bench_sessions.get("cpu_v1_4") or bench_sessions.get("cpu_v1_3") or bench_sessions.get("cpu_v1_2") or bench_sessions.get("cpu_v1_1") or bench_sessions.get("cpu_v1_0")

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
            "usability_v1_4": usability_summary.get(variant),
            "deep_eval_v1_5": deep_summary.get(variant),
            "usability_battery_v1_6": battery_summary.get(variant),
            "kld_4chunk_v1_7": (
                {
                    "ppl_q": to_float(kld_v1_7_4c[variant].get("ppl_q")),
                    "mean_kld": to_float(kld_v1_7_4c[variant].get("mean_kld")),
                    "kld_std": to_float(kld_v1_7_4c[variant].get("kld_std")),
                    "same_top_p_pct": to_float(kld_v1_7_4c[variant].get("same_top_p_pct")),
                    "source": "results/data/v1_7_gpsq_4chunk_verify.csv",
                }
                if variant in kld_v1_7_4c else None
            ),
            "kld_4chunk_v1_8": (
                {
                    "ppl_q": to_float(kld_v1_8_4c[variant].get("ppl_q")),
                    "mean_kld": to_float(kld_v1_8_4c[variant].get("mean_kld")),
                    "kld_std": to_float(kld_v1_8_4c[variant].get("kld_std")),
                    "same_top_p_pct": to_float(kld_v1_8_4c[variant].get("same_top_p_pct")),
                    "source": "results/data/v1_8_4chunk_verify.csv",
                }
                if variant in kld_v1_8_4c else None
            ),
            "kld_holdout_6chunk_v1_9": (
                {
                    "ppl_q": to_float(kld_v1_9_holdout[variant].get("ppl_q")),
                    "mean_kld": to_float(kld_v1_9_holdout[variant].get("mean_kld")),
                    "kld_std": to_float(kld_v1_9_holdout[variant].get("kld_std")),
                    "same_top_p_pct": to_float(kld_v1_9_holdout[variant].get("same_top_p_pct")),
                    "source": "results/data/v1_9_holdout_6chunk.csv",
                }
                if variant in kld_v1_9_holdout else None
            ),
            "kld_holdout_6chunk_v2_0": (
                {
                    "ppl_q": to_float(kld_v2_0_holdout[variant].get("ppl_q")),
                    "mean_kld": to_float(kld_v2_0_holdout[variant].get("mean_kld")),
                    "kld_std": to_float(kld_v2_0_holdout[variant].get("kld_std")),
                    "same_top_p_pct": to_float(kld_v2_0_holdout[variant].get("same_top_p_pct")),
                    "source": "results/data/v2_0_onpolicy_holdout_6chunk.csv",
                }
                if variant in kld_v2_0_holdout else None
            ),
            "notes": meta["notes"],
        }
        entries.append(entry)
        rel_checksum_path = entry["archive_path"] or entry["models_path"] or name
        checksum_lines.append(f"{digest}  {rel_checksum_path}")

    manifest = {
        "project": "QuantLab v2.0",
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
