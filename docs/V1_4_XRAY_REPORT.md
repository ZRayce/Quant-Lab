# QuantLab v1.4 Research Report: X-Ray Super-Weights, Layer Pruning, Held-Out Generalization & Real RAM

*Push goal: look directly inside `Qwen2.5-1.5B-Instruct` activations with `llama-imatrix --show-statistics`, test whether protecting outlier "super-weight" tensors beats uniform compression below 500 MiB (including negative ablations), measure real Windows peak RAM (`PeakWorkingSet64`), verify unseen held-out prompts and fence-free grammar JSON, and archive every superseded model intact.*

## 1. X-Ray Inside `Qwen2.5-1.5B-Instruct` (`results/reports/imatrix_v1_3_stats.txt`)

Running `llama-imatrix.exe -m models\Qwen2.5-1.5B-Instruct-f16.gguf --in-file models\qwen-1.5b-imatrix-v1.3.gguf --show-statistics` revealed extreme concentration of outlier activations in five `ffn_down` tensors plus the tied embedding table, while the middle layers (`blk.6..20`) stay relatively calm:

![X-Ray Inside Qwen2.5-1.5B-Instruct](../results/charts/quantlab_v1_4_xray_profile.png)

| Tensor / Zone | Kurtosis | Activation Energy (`sum E[A^2]`) | H Norm | Gain | L2 Dist / Note |
| --- | ---: | ---: | ---: | ---: | --- |
| `blk.1.ffn_down.weight` | **5,054.68** | 50,089.82 | **8.11%** | **19.97** | #1 outlier spike |
| `blk.24.ffn_down.weight` | **3,561.21** | 1,933.26 | 86.42% | 1.12 | Late outlier spike |
| `blk.2.ffn_down.weight` | **2,198.35** | 36,531.26 | **16.03%** | 0.85 | #2 early outlier |
| `blk.26.ffn_down.weight` | 903.31 | **78,267.82** | **16.98%** | **5.70** | #1 total activation energy |
| `blk.27.ffn_down.weight` | 605.71 | 23,418.31 | 55.63% | 0.55 | L2 Dist `113.26` (output block) |
| `token_embd.weight` | 410.86 | 35,166.00 | 50.53% | n/a | StdDev `3.63`, tied 152K vocab (`445.12 MiB` F16) |
| `blk.0.ffn_down.weight` | 480.06 | **125.59** | 85.74% | n/a | Tiny energy compared to `blk.1` and `blk.26` |
| Calm zone (`blk.6..20` `ffn_down`) | 10.31 to 151.64 | 165.61 to 553.81 | 94.28% to 97.77% | 0.87 to 1.28 | Best candidates for aggressive compression |
| `blk.9` (full layer) | n/a | 3,934.25 | n/a | 0.96 | Highest layer `CosSim` (`0.9605`), prune candidate |

## 2. Full v1.4 Results (Quality, Problem Solving & Paired CPU Speed)

Every v1.4 build used the leak-free 20-chunk multi-domain `qwen-1.5b-imatrix-v1.3.gguf` (`--parse-special --process-output`). `data/eval_corpus.txt` was never used for calibration. Paired `Mean PPL(base)` = `9.048500 +/- 1.165730`. Raw logs: [v1_4_kld_summary.csv](../results/data/v1_4_kld_summary.csv), [v1_4_problem_solving_report.md](../results/reports/v1_4_problem_solving_report.md), [v1_4_benchmarks_cpu.csv](../results/data/v1_4_benchmarks_cpu.csv).

| Model | Size (MiB) | Shrink vs F16 | BPW | PPL | Mean KLD vs F16 | Same Top Token | Worst Drop | PS (/8) | Paired v1.4 `tg128` (tok/s) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `v1.3-IQ3_M-embq4` (anchor) | 683.31 | 76.8% | 3.6823 | 10.31 | 0.135737 | 82.157% | -89.084% | 3/8 (4/8 fenced) | 4.31 +/- 1.42 | v1.3 Champion |
| **`v1.4-IQ3_M-embiq3xxs`** | **643.32** | **78.2% (4.59x)** | **3.4650** | **10.84** | **0.190140** | **77.843%** | -83.255% | **2/8 (3/8 fenced)** | **5.67 +/- 1.14** | **Kept (#1 Held-Out)** |
| `v1.4-prune-blk9` (27 layers) | 634.21 | 78.5% (4.65x) | 3.4154 | 11.10 | 0.239523 | 77.843% | **-74.954%** | 2/8 | 6.78 +/- 0.83 | Deprecated (saved) |
| `v1.4-xray-581m` | 581.30 | 80.3% (5.08x) | 3.1279 | 12.73 | 0.340856 | 74.118% | -91.411% | 1/8 | 4.09 +/- 3.22 | Deprecated (ablation) |
| `v1.4-xray-527m` | 527.47 | 82.1% (5.59x) | 2.8354 | 16.03 | 0.590760 | 66.667% | -99.652% | 1/8 | 2.82 +/- 1.53 | Deprecated (ablation) |
| `v1.3-surg-swiglu-d2s-g2xs` (anchor) | 527.36 | 82.1% (5.59x) | 2.8348 | 14.14 | 0.440580 | 70.588% | -94.628% | 3/8 | 9.35 +/- 0.30 | v1.3 Ultra-Tiny |
| **`v1.4-xray-486m`** | **486.37** | **83.5% (6.07x)** | **2.6121** | **16.95** | **0.693195** | **62.353%** | -97.751% | 1/8 | 2.50 +/- 0.40* | **Kept (Research)** |
| **`v1.4-xray-436m`** | **435.88** | **85.2% (6.77x)** | **2.3377** | **27.10** | **1.130415** | **54.118%** | -99.365% | 0/8 degraded | 2.21 +/- 0.40* | **Kept (Proof-of-Physics)** |

`*` Heavy late-session background CPU/RAM throttling occurred near the end of the 17m41s `llama-bench` run (`v1.4-xray-581m` hit `+/- 3.22 tok/s` stddev; `v1.4-xray-486m` and `v1.4-xray-436m` dropped to `pp128` of `25.39` and `24.16 tok/s`, vs `89.62 tok/s` on `v1.4-xray-527m`). During the `llama-server` problem-solving run earlier in the session, `v1.4-xray-486m` averaged `7.83 tok/s` and `v1.4-xray-436m` averaged `5.60 tok/s`.

## 3. Matched-Size Comparisons (Wins AND Honest Negative Ablations)

![QuantLab v1.4 Matched-Size KLD Comparisons](../results/charts/quantlab_v1_4_xray_gains.png)

1. **Sub-500 MiB breakthrough (`v1.4-xray-486m` vs `IQ2_XXS-imatrix` & `target500m-imatrix`):**
   - vs `IQ2_XXS-imatrix` (`487.35 MiB`): Mean KLD dropped **-33.64%** (`1.044633 -> 0.693195`, **1.51x** closer to F16), PPL dropped **-30.36%** (`24.34 -> 16.95`, **1.44x**), top-token match rose `58.824% -> 62.353%`.
   - vs `target500m-imatrix` (`500.00 MiB`): **13.63 MiB smaller**, yet Mean KLD dropped **-9.58%** (`0.766631 -> 0.693195`) and PPL dropped **-11.00%** (`19.05 -> 16.95`).
   - Honest note: `v1.4-xray-486m` still fails multi-step reasoning (`1/8` PS, `Alpha` on `logic_ordering` while missing math/JSON, and `2/8` unseen held-out). Lower KLD below 500 MiB slows collapse sharply but does not preserve reliable reasoning.
2. **Extreme 436 MiB proof-of-physics (`v1.4-xray-436m` vs `IQ1_M-imatrix`):**
   - vs `IQ1_M-imatrix` (`442.95 MiB`): **7.07 MiB smaller**, Mean KLD dropped **-59.44%** (`2.786989 -> 1.130415`, **2.47x** closer to F16), PPL dropped **-82.71%** (`156.80 -> 27.10`, **5.78x lower**), top-token match jumped `32.745% -> 54.118%`.
   - Still degraded (`0/8` PS with repetition loops), though it produced recognizable JSON structure (`{"total_items": 1, "budget": 30, "left": 12}`) instead of token soup.
3. **Honest negative ablation at 527 to 581 MiB (`q6_K` monsters starved calm layers):**
   - `v1.4-xray-527m` (`527.47 MiB`) vs `v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB`): Mean KLD **regressed +34.09%** (`0.440580 -> 0.590760`), PPL **regressed +13.36%** (`14.14 -> 16.03`), and PS dropped `3/8 -> 1/8`.
   - `v1.4-xray-581m` (`581.30 MiB`) vs `v1.3-surg-iq2s-attnQ4` (`585.80 MiB`): Mean KLD **regressed +4.68%** (`0.325630 -> 0.340856`).
   - **Lesson:** At ~525 to 585 MiB, spending budget on `q6_K` for only 4 `ffn_down` super-weights starves the remaining calm layers too much. Balanced `iq2_s`/`iq2_xs` allocation (`v1.3-surg-swiglu-d2s-g2xs`) wins there. Super-weight protection (`q5_K` instead of `q6_K`) pays off specifically **below 500 MiB**, where uniform schemes otherwise fall off the cliff.
4. **643 MiB `v1.4-IQ3_M-embiq3xxs` vs `v1.3-surg-iq3xxs-attnQ4` and `v1.2` baselines:**
   - Nearly tied `v1.3-surg-iq3xxs-attnQ4` (`644.86 MiB`) on KLD (`0.190140` vs `0.188781`, `+0.72%`), crushed `Q2_K-imatrix` (`644.98 MiB`, **-40.50%** KLD) and `IQ3_XXS-imatrix` (`637.82 MiB`, **-21.72%** KLD), and kept exact JSON arithmetic (`leftover: 7`, fenced) plus `total += x` fix and `11` binary search on PS.
5. **Single-layer pruning (`v1.4-prune-blk9`, 27 layers, `634.21 MiB`):**
   - Dropping `blk.9` (highest `CosSim` `0.9605`) ran faster (`6.78 tok/s` vs `5.67` on `embiq3xxs` in the same session) and achieved the **lowest single-token worst probability drop under 900 MiB (`-74.954%`)**.
   - However, KLD jumped to `0.239523` (vs `0.190140` on `embiq3xxs`), and JSON math broke (`fits_budget: false, leftover: 8`), so it is archived as a deprecated experiment.

## 4. Fresh Held-Out Generalization, Grammar JSON & Real Measured RAM

To check against overfitting to our earlier 8-problem suite, [eval_v1_4_usability.py](../scripts/eval_v1_4_usability.py) ran 8 brand-new unseen prompts (`max_tokens=128`, `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`), a strict JSON-schema prompt via [chat_structured.py](../scripts/chat_structured.py), and recorded actual Windows `PeakWorkingSet64` RAM. Full report: [v1_4_usability_report.md](../results/reports/v1_4_usability_report.md).

![QuantLab v1.4 Measured Peak RAM vs Held-Out Score](../results/charts/quantlab_v1_4_ram_holdout.png)

| Model | File Size (MiB) | Peak Process RAM (MiB) | Held-Out (/8) | Grammar JSON (`response_format: json_schema`) | Observed Output |
| --- | ---: | ---: | ---: | :---: | --- |
| `Q4_K_M-imatrix` | 940.38 | 1,328.1 | 5/8 | PASS | raw JSON, `total_usd: 41` |
| `v1.3-IQ3_M-embq4` | 683.31 | 999.4 | 4/8 | PASS | raw JSON, `total_usd: 41` |
| `v1.3-IQ3_M-embq3` | 653.75 | 845.0 | 5/8 | PASS | raw JSON, `total_usd: 41` |
| **`v1.4-IQ3_M-embiq3xxs`** | **643.32** | **834.7** | **6/8** | **PASS** | **raw JSON, `total_usd: 41`** |
| `v1.3-surg-swiglu-d2s-g2xs` | 527.36 | 655.2 | 5/8 | FAIL (math) | raw JSON, no fences, `total_usd: 19` |
| `v1.4-xray-486m` | 486.37 | 629.4 | 2/8 | FAIL (math) | raw JSON, no fences, `total_usd: 23` |

Key practical takeaways:
- **Zero markdown fences with `chat_structured.py`:** All 6 tested models down to `486.37 MiB` emitted clean raw JSON starting with `{` when constrained by `response_format: json_schema`. Above 643 MiB, every model also got the arithmetic exact (`item_count: 3, total_usd: 41, under_fifty: true`).
- **Peak RAM surprise (`PeakWorkingSet64`):** `v1.3-IQ3_M-embq4` (`683.31 MiB`) peaked at **`999.4 MiB`**, while `v1.4-IQ3_M-embiq3xxs` (`643.32 MiB`) peaked at **`834.7 MiB`**, saving `164.7 MiB` of peak working set for only `40 MiB` less disk size. `v1.3-surg-swiglu-d2s-g2xs` peaked at **`655.2 MiB`**, and `v1.4-xray-486m` at **`629.4 MiB`**.
- **Honest prompt nuances:**
  - On `holdout_shopping`, the `128`-token cap stopped the top 5 models right after computing `$28 + $9 = $37` (before printing `50 - 37 = 13`).
  - On `holdout_factual`, `v1.4-xray-486m` passed the `"mercury"` substring check but violated the one-word rule with repetition (`"The planet in our solar system that is closest to the Sun is Mercury, also known as Mercury."`).
  - `holdout_python_trace` (`total = 2; [total := total + n for n in [4, 5, 7]]; print(total)`) stumped all 6 models (including `Q4_K_M-imatrix`), reflecting a 1.5B base-model walrus-operator limit.
  - Because `n=8` prompts is small, `6/8` vs `5/8` is within 1-prompt noise; what makes `v1.4-IQ3_M-embiq3xxs` stand out is the **combination** of `6/8` held-out, exact `leftover: 7` and `total_usd: 41`, and **`834.7 MiB` measured peak RAM**.

## 5. Honest 1 GB RAM Guidance

- On a machine with **1 GB of *free* RAM**, `v1.4-IQ3_M-embiq3xxs` (`834.7 MiB` peak WS), `v1.3-IQ3_M-embq3` (`845.0 MiB`), and `v1.3-surg-swiglu-d2s-g2xs` (`655.2 MiB`) all fit comfortably inside 1,024 MiB under `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`.
- On a machine with only **1 GB of *total* system RAM**, desktop Windows leaves well under 655 MiB free; pick a smaller base model (e.g., 0.5B) instead of 1.5B.

## 6. Preservation & Reproducible Commands

All 6 v1.4 `.gguf` files are preserved untouched in `models/`, with active builds copied to `models_archive/` (`embiq3xxs`, `xray-486m`, `xray-436m`) and superseded builds copied to `models_archive/deprecated/` (`prune-blk9`, `xray-581m`, `xray-527m`), SHA256-verified in [MANIFEST.json](../metadata/MANIFEST.json) and [SHA256SUMS.txt](../metadata/SHA256SUMS.txt). See [DEPRECATED_MODELS.md](../metadata/DEPRECATED_MODELS.md).

```powershell
# 1. Dump X-ray activation sensitivity statistics
llama-imatrix.exe -m models\Qwen2.5-1.5B-Instruct-f16.gguf --in-file models\qwen-1.5b-imatrix-v1.3.gguf --show-statistics > results\imatrix_v1_3_stats.txt

# 2. Generate v1.4 X-ray configs and build/score all 6 models
python scripts/make_v1_4_configs.py
python scripts/run_v1_4_suite.py

# 3. Build the #1 sub-650 MiB / 834.7 MiB RAM model directly
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --token-embedding-type iq3_xxs models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf IQ3_M 4

# 4. Run fresh held-out prompts, grammar JSON, and PeakWorkingSet64 RAM check
python scripts/eval_v1_4_usability.py --models Q4_K_M-imatrix=qwen-1.5b-Q4_K_M-imatrix.gguf v1.3-IQ3_M-embq4=qwen-1.5b-v1.3-IQ3_M-embq4.gguf v1.3-IQ3_M-embq3=qwen-1.5b-v1.3-IQ3_M-embq3.gguf v1.4-IQ3_M-embiq3xxs=qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf v1.3-surg-swiglu-d2s-g2xs=qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf v1.4-xray-486m=qwen-1.5b-v1.4-xray-486m.gguf

# 5. Enforce fence-free JSON from any running llama-server
python scripts/chat_structured.py --url http://127.0.0.1:8080 --prompt "Return JSON with keys total, ok for 12+11 vs budget 30."
```
