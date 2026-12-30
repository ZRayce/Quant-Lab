# QuantLab v1.3 Breakthrough Report: Multi-Domain Calibration & Surgical Mixed Precision

*Push goal: shrink `Qwen2.5-1.5B-Instruct` (`2,950.35 MiB` F16) as far below the v1.2 `683.31 MiB` floor as possible while preserving real reasoning, JSON syntax, code fixing, and chat coherence, and saving every deprecated model.*

## 1. Two Engineering Levers Combined in v1.3

1. **Leak-free multi-domain `imatrix` (`models/qwen-1.5b-imatrix-v1.3.gguf`):**
   - Previous builds used `qwen-1.5b-imatrix.gguf` (`20` chunks of raw Wikipedia only, without `--parse-special` or `--process-output`).
   - v1.3 built [calib_multidomain_v1_3.txt](../data/calib_multidomain_v1_3.txt) mixing ChatML tags, raw JSON, Python/C code, math/logic examples, and `data/calib_wiki_train.txt` prose (**never touching `data/eval_corpus.txt` or any benchmark prompt**), using the exact same `20`-chunk budget with `--parse-special --process-output`.
2. **Architecture-aware per-tensor surgery (`configs/v1_3_surg_*.txt`):**
   - On `Qwen2.5-1.5B-Instruct`, `token_embd.weight` (tied 152K-vocab) is `445.12 MiB` in F16 (~15% of params), attention projections are only ~10% of params, and FFN tensors (`ffn_gate`, `ffn_up`, `ffn_down`) are ~75% of params.
   - Our recipes trim `token_embd.weight` (`q4_K` or `q3_K`), protect attention projections (`q4_K`/`iq4_xs` + `attn_v=q5_K`), keep edge blocks (`blk.0, 1, 26, 27`) at `iq3_xxs`/`iq3_s`, and in SwiGLU recipes keep `ffn_down` one step higher than `ffn_gate`/`ffn_up` because `ffn_down` writes directly back into the residual stream.

Note: `llama-imatrix --dkl-probe` was intentionally skipped because probing 196 tensors x 2 chunks on CPU would take hours (392 perplexity passes).

## 2. Headline Results (Zero Data Leakage)

![QuantLab v1.3 Breakthrough](../results/charts/quantlab_v1_3_breakthrough.png)

| Model | Size (MiB) | Shrink vs F16 | PPL | Mean KLD vs F16 | Same Top Token | Paired v1.3 CPU `tg128` | PS (/8) | Smoke (/8) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `IQ3_M-imatrix` (v1.1 anchor) | 740.69 | 74.9% | 10.44 | 0.1371 | 83.73% | 7.58 +/- 0.18 | 4/8 (5/8 fenced) | 5/8 | Anchor |
| **`v1.3-IQ3_M-embq4`** | **683.31** | **76.8% (4.32x)** | **10.31** | **0.1357** | **82.16%** | **7.50 +/- 0.08** | **3/8 (4/8 fenced)** | **5/8** | **#1 Intact Champion** |
| **`v1.3-IQ3_M-embq3`** | **653.75** | **77.8% (4.51x)** | **10.59** | **0.1634** | **80.39%** | **8.13 +/- 0.80** | **4/8** | **5/8** | **Kept (654 MiB)** |
| `v1.3-surg-iq3xxs-attnQ4` | 644.86 | 78.1% | 10.79 | 0.1888 | 82.94% | 9.97 +/- 0.07 | 3/8 | 4/8 | Kept (fast surgical) |
| `v1.3-surg-swiglu-d3xxs-g2s` | 605.48 | 79.5% | 11.33 | 0.2899 | 77.06% | 11.36 +/- 0.12 | 2/8 | not run | Deprecated (saved) |
| `v1.3-surg-iq2s-attnQ4` | 585.80 | 80.1% | 12.17 | 0.3256 | 78.43% | not run | 0/8 | not run | Deprecated (saved) |
| **`v1.3-surg-swiglu-d2s-g2xs`** | **527.36** | **82.1% (5.59x)** | **14.14** | **0.4406** | **70.59%** | **12.29 +/- 1.22** | **3/8** | **5/8** | **Ultra-tiny breakthrough** |
| `v1.3-surg-swiglu-d2s-g2xxs` | 510.63 | 82.7% | 16.44 | 0.6283 | 64.90% | 10.30 +/- 0.09 | 0/8 | not run | Deprecated (saved) |

![QuantLab v1.3 Speed vs Capability](../results/charts/quantlab_v1_3_speed_vs_capability.png)

## 3. Matched-Size Wins vs v1.2

1. **Exact same `683.31 MiB`, zero extra bytes (`v1.3-IQ3_M-embq4` vs v1.2 `IQ3_M-embq4-imatrix`):**
   - Swapping only the 20-chunk calibration file cut Mean KLD by **19.4%** (`0.1684 -> 0.1357`), lowered PPL (`10.67 -> 10.31`), improved worst probability drop (`-94.56% -> -89.08%`), and **beat the larger `740.69 MiB` `IQ3_M-imatrix` (`57.38 MiB` bigger)** on both PPL (`10.31` vs `10.44`) and Mean KLD (`0.1357` vs `0.1371`).
   - Kept exact JSON (`{"total_items": 2, "fits_budget": true, "leftover": 7}`, fenced), `$20` word problem, `x = 7` algebra, `11` binary search, `total += x` fix, and `5/8` on the smoke test (`Canberra`, `17`, valid JSON, `range(len(items))`, summary, `I don't know.`).
2. **Exact same `645 MiB` (`v1.3-surg-iq3xxs-attnQ4` vs v1.2 `Q2_K-imatrix`):**
   - Cut Mean KLD by **40.9%** (`0.3196 -> 0.1888`), lowered PPL (`12.74 -> 10.79`), boosted top-token match (`76.08% -> 82.94%`), ran at **`9.97 tok/s`** CPU decode, and scored `3/8` PS vs `2/8`.
3. **Near-identical `525-527 MiB` (`v1.3-surg-swiglu-d2s-g2xs` vs v1.2 `IQ2_XS-imatrix`):**
   - Cut Mean KLD by **33.0%** (`0.6577 -> 0.4406`), lowered PPL (`17.25 -> 14.14`), lifted top-token match (`65.49% -> 70.59%`), turned **`0/8` repetition loops into `3/8` strict problem solving** (including `x = 7`, **`combinatorics_count = 36`**, and `total += x` with explanation), scored **`5/8` on the smoke test**, and ran at **`12.29 +/- 1.22 tok/s`**.
4. **Near `500-511 MiB` (`v1.3-surg-swiglu-d2s-g2xxs` vs v1.2 `target500m-imatrix`):**
   - Cut Mean KLD by **18.0%** (`0.7666 -> 0.6283`), lowered PPL (`19.05 -> 16.44`), and stayed coherent with valid JSON syntax (`total_items: 2, fits_budget: true`) instead of breaking syntax.
5. **Valid JSON syntax across ALL 7 v1.3 models:** Every v1.3 build down to `510.63 MiB` produced syntactically valid JSON with exact `total_items: 2` and `fits_budget: true` (a clear jump over v1.2 sub-525 MiB builds).

## 4. Honest Limitations and Where Quality Still Drops

Read the raw replies in [v1_3_problem_solving_report.md](../results/reports/v1_3_problem_solving_report.md) and [v1_3_smoke_test_report.md](../results/reports/v1_3_smoke_test_report.md):
- **Sub-683 MiB JSON arithmetic:** `v1.3-IQ3_M-embq4` (`683.31 MiB`) is still the smallest model that computed `leftover: 7` exactly. `v1.3-IQ3_M-embq3` (`653.75 MiB`) and `v1.3-surg-iq3xxs-attnQ4` (`644.86 MiB`) got `leftover: 8`, and the 511-605 MiB models got `leftover: 1`.
- **Nuance on `v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB`):** Despite scoring `5/8` on the smoke test, it got `bug_explanation`'s fix right (`range(len(items))`) with a confused rationale ("not a function in Python"), copied the summarization sentence verbatim, and hit the 128-token cap just before printing `17` on `arithmetic_logic`. It is an exciting ultra-tiny research breakthrough, not a replacement for `Q4_K_M-imatrix` or `v1.3-IQ3_M-embq4` when strict accuracy matters.
- **Nuance on `v1.3-surg-iq3xxs-attnQ4` (`644.86 MiB`):** Hallucinated "`len(items)` returns a float" on the smoke test bug prompt.
- **Base model ceiling:** All models tested across v1.1, v1.2, and v1.3 missed `logic_ordering` (`Gamma` instead of `Alpha`), reflecting the `1.5B` base model itself.
- **Deprecated models preserved:** All 3 superseded v1.3 builds live in `models_archive/deprecated/` (plus originals in `models/`); see [DEPRECATED_MODELS.md](../metadata/DEPRECATED_MODELS.md).

## 5. Reproducible Commands

```powershell
# 1. Build leak-free multi-domain calibration text + imatrix
python scripts/build_calib_v1_3.py
llama-imatrix.exe -m models\Qwen2.5-1.5B-Instruct-f16.gguf -f data\calib_multidomain_v1_3.txt -o models\qwen-1.5b-imatrix-v1.3.gguf -dev none -ngl 0 -t 4 -c 512 --chunks 20 --parse-special --process-output

# 2. Build the #1 sub-700 MiB champion (683.31 MiB)
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --token-embedding-type q4_K models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-v1.3-IQ3_M-embq4.gguf IQ3_M 4

# 3. Build the 527 MiB SwiGLU breakthrough
python scripts/make_surgical_configs.py
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --tensor-type-file configs\v1_3_surg_swiglu_d2s_g2xs_embQ3.txt models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf IQ2_S 4
```
