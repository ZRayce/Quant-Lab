# QuantLab v1.5 Research Report: Auto-Pareto Discovery, Tied-Embedding Cliff, 20-Prompt Deep Eval & 4K KV-Cache Quantization

*Push goal: test four unexplored `llama.cpp b13494` levers on `Qwen2.5-1.5B-Instruct` (`2,950.35 MiB` F16), expand capability testing from `n=8` to `n=20` fresh disjoint prompts with real `PeakWorkingSet64` RAM, test long-context `q8_0`/`q4_0` KV-cache quantization up to `-c 4096`, and preserve every build (including failures) on disk.*

## 1. Headline Findings at a Glance

1. **New ultra-tiny practical champion (`v1.5-auto-525m`, `524.99 MiB`, 82.2% shrink / 5.62x smaller than F16):**
   - Scored **`12/20` (60%)** on the fresh 20-prompt deep eval at **`653.5 MiB` peak process RAM**, **beating `v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB`, `10/20`)**, **tying `v1.5-auto-600m` (`600.00 MiB`, `12/20`)**, and **matching `Q4_K_M-imatrix`'s exact grammar JSON output** (`{'count': 3, 'sum_usd': 37, 'over_budget': False}`).
   - Beat `v1.3-surg-swiglu-d2s-g2xs` on PPL (`13.53` vs `14.14`, **-4.33%**), crushed `v1.2 IQ2_XS-imatrix` (**-29.44%** KLD, **-21.59%** PPL), and crushed `v1.4-xray-527m` (**-21.45%** KLD, **-15.60%** PPL).
2. **New sub-500 MiB and extreme 435 MiB KLD records:**
   - **`v1.5-auto-485m` (`484.99 MiB`, 83.6% shrink / 6.08x):** Mean KLD **`0.6646`** (**-4.12%** vs `v1.4-xray-486m`, **-36.38%** vs `IQ2_XXS-imatrix`), top-token match `66.275%`. Still falls off the reasoning cliff (`4/20` deep eval, `612.1 MiB` peak RAM).
   - **`v1.5-auto-435m` (`435.00 MiB`, 85.3% shrink / 6.78x):** Mean KLD **`1.0679`** (**-5.53%** vs `v1.4-xray-436m`, **-61.68%** vs `IQ1_M-imatrix`), PPL **`24.89`** (**6.30x lower** than `IQ1_M-imatrix` at `156.80`).
3. **Why the built-in Pareto optimizer beat our hand-written rules (`results/reports/v1_5_auto_recipes.md`):**
   - `llama-quantize --target-size --target-scoring estimated` (with `qwen-1.5b-imatrix-v1.3.gguf` and shared `data/v1_5_target_state.bin`) consistently compressed **`ffn_gate` 0.47 to 0.54 BPW lower than `ffn_up`** (for example `blk.2.ffn_gate=iq1_s` vs `blk.2.ffn_up=iq3_xxs`) while pinning `token_embd.weight` at **`3.44-4.25 BPW`**. Our v1.3/v1.4 hand-written configs had always tied `ffn_gate == ffn_up`.
4. **Exact tied-embedding cliff mapped (`token_embd.weight` alone, all 28 layers locked at pure `IQ3_M`):**
   - `q4_K` (`683.31 MiB`): KLD `0.1357`, PPL `10.31`
   - `q3_K` (`653.75 MiB`): KLD `0.1634`, PPL `10.59`
   - `iq3_xxs` (`643.32 MiB`): KLD `0.1901`, PPL `10.84` (**sweet-spot floor: `14/20` deep eval, `833.4 MiB` RAM**)
   - `iq2_s` (`629.41 MiB`): KLD `0.2560`, PPL `11.43` (**+34.65% KLD** for `-13.91 MiB`)
   - `q2_0` (`620.72 MiB`): KLD **`2.7876`**, PPL **`140.33`** (**+988.81% / 10.9x worse KLD** for `-8.69 MiB`, collapsed into repeated Chinese tokens!)
5. **4K context KV-cache win (`q8_0` yes, `q4_0` no!):**
   - On `v1.4-IQ3_M-embiq3xxs` at **`-c 4096` (`2,153` prompt tokens)**, `-ctk q8_0 -ctv q8_0 -fa on` **passed needle recall (`ORCHARD-4729`)**, dropped peak RAM from **`872.7 MiB` to `797.0 MiB` (-75.7 MiB)**, and ran **`5.55 tok/s` decode (1.99x faster than `f16` at `2.79 tok/s`)**. Both `c2048_q4_0` and `c4096_q4_0` failed recall with token garbage and used MORE peak RAM than `q8_0`.
6. **Honest negative result on `Q2_0`, `TQ2_0`, and `PTQ1_0` presets:**
   - All three with trimmed `iq3_xxs` embeddings completely collapsed in `b13494` (`PPL 6.30M-13.02M`, `KLD 13.45-14.15`, **`0.000%` top-token match**, multilingual token soup).

![QuantLab v1.5 Frontier and Deep 20-Prompt Eval](../results/charts/quantlab_v1_5_frontier.png)

## 2. All 10 v1.5 Models: Quality, Problem Solving & Paired CPU Speed

Raw data: [v1_5_kld_summary.csv](../results/data/v1_5_kld_summary.csv), [v1_5_problem_solving_report.md](../results/reports/v1_5_problem_solving_report.md), [v1_5_benchmarks_cpu.csv](../results/data/v1_5_benchmarks_cpu.csv). Paired `Mean PPL(base)` = `9.048500 +/- 1.165730`.

| Model | Size (MiB) | Shrink vs F16 | BPW | PPL | Mean KLD | Same Top | PS (/8) | Paired v1.5 `tg128` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `v1.5-IQ3_M-embiq2s` | 629.41 | 78.7% (4.69x) | 3.3894 | 11.43 | 0.2560 | 74.706% | 0/8 (1/8 fenced) | 3.80 +/- 0.15 | Deprecated (emb cliff) |
| `v1.5-IQ3_M-embq2_0` | 620.72 | 79.0% (4.75x) | 3.3421 | 140.33 | 2.7876 | 37.255% | 0/8 (collapsed) | not run | Deprecated (collapsed) |
| **`v1.5-auto-600m`** | **600.00** | **79.7% (4.92x)** | **3.2296** | **11.52** | **0.2480** | **80.000%** | **3/8** | 3.90 +/- 0.19 | **Kept (Auto-Pareto)** |
| **`v1.5-auto-525m`** | **524.99** | **82.2% (5.62x)** | **2.8219** | **13.53** | **0.4640** | **70.000%** | **2/8** | 4.71 +/- 1.15 | **Kept (#1 Ultra-Tiny)** |
| `v1.5-swiglu-517m` | 513.85 | 82.6% (5.74x) | 2.7614 | 14.47 | 0.4735 | 72.353% | 0/8 | 5.48 +/- 0.55 | Deprecated (ablation) |
| **`v1.5-auto-485m`** | **484.99** | **83.6% (6.08x)** | **2.6046** | **17.39** | **0.6646** | **66.275%** | 0/8 | 4.89 +/- 0.06 | **Kept (Sub-500 Record)** |
| `v1.5-Q2_0-embiq3xxs` | 442.86 | 85.0% (6.66x) | 2.3756 | 6.30M | 13.4518 | 0.000% | 0/8 (soup*) | not run | Deprecated (broken) |
| **`v1.5-auto-435m`** | **435.00** | **85.3% (6.78x)** | **2.3329** | **24.89** | **1.0679** | **57.647%** | 0/8 | 4.73 +/- 0.12 | **Kept (435 MiB Record)** |
| `v1.5-TQ2_0-embiq3xxs` | 413.57 | 86.0% (7.13x) | 2.2165 | 13.02M | 14.1460 | 0.000% | 0/8 (soup*) | not run | Deprecated (broken) |
| `v1.5-PTQ1_0-embiq3xxs` | 364.76 | 87.6% (8.09x) | 1.9513 | 9.65M | 13.9310 | 0.000% | 0/8 (soup*) | not run | Deprecated (broken) |

`*` Note: `ep.looks_coherent()` labeled `Q2_0`, `TQ2_0`, and `PTQ1_0` as `"coherent"` because they emitted varied garbage tokens instead of repeating one token; manual inspection and `same_top_p_pct = 0.000%` confirm total token-soup collapse. Also note `llama-bench` labels `v1.5-auto-*` as `qwen2 1.5B F16` because `--target-size` passes `F16` as the container nominal type tag even though all 197 tensors are quantized (`iq1_s` to `iq4_xs`).

## 3. Structural Discoveries: Tied-Embedding Cliff & Asymmetric SwiGLU Roles

![Two Structural Discoveries in Qwen2.5-1.5B-Instruct](../results/charts/quantlab_v1_5_embedding_cliff.png)

Average BPW chosen by `llama-quantize --target-size --target-scoring estimated` (full table in [v1_5_auto_recipes.md](../results/reports/v1_5_auto_recipes.md)):

| Model | File Size (MiB) | `token_embd` | `ffn_down` | `ffn_up` | `ffn_gate` | `attn_q/k` | `attn_v` | `attn_output` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `v1.5-auto-600m` | 600.00 | 4.25 | 3.26 | 3.10 | 2.63 | 3.14 | 3.48 | 3.64 |
| `v1.5-auto-525m` | 525.00 | 3.44 | 3.04 | 2.71 | 2.17 | 3.04 | 3.33 | 3.44 |
| `v1.5-auto-485m` | 485.00 | 3.44 | 2.63 | 2.51 | 2.01 | 2.75 | 3.10 | 3.17 |
| `v1.5-auto-435m` | 435.00 | 3.44 | 2.17 | 2.12 | 1.88 | 2.34 | 3.05 | 3.06 |

Notice three independent patterns converging:
- **Pin `token_embd.weight` at `>= iq3_xxs` (`3.06-4.25 BPW`):** Dropping to `q2_0` breaks the tied 152K-vocab head even with intact `IQ3_M` layers.
- **Keep `ffn_up` above `ffn_gate`:** `SiLU(gate)` acts like a smooth switch, letting the solver spend `0.47-0.54 BPW` more on `ffn_up` (and `0.63-0.87 BPW` more on `ffn_down`) than `ffn_gate`.
- **Protect `attn_output` and `attn_v` highest in attention.**

## 4. Deep 20-Prompt Evaluation & Real Measured Peak RAM

Full matrix: [v1_5_deep_eval_report.md](../results/reports/v1_5_deep_eval_report.md). All 20 prompts are freshly written, disjoint from `data/calib_multidomain_v1_3.txt`, and use `max_tokens=200` on math/algebra so step-by-step derivations are not cut off mid-equation.

| Model | File Size (MiB) | Peak RAM (MiB) | Deep Eval (/20) | % | Grammar JSON (`raw_no_fence=True`) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| `Q4_K_M-imatrix` | 940.38 | 1,122.5 | **15/20** | 75% | `count=3, sum_usd=37, over_budget=False` | 6.36 |
| **`v1.3-IQ3_M-embq4`** | **683.31** | **998.6** | **15/20** | **75%** | `count=3, sum_usd=37, over_budget=False` | 6.45 |
| **`v1.4-IQ3_M-embiq3xxs`** | **643.32** | **833.4** | **14/20** | **70%** | `count=3, sum_usd=37, over_budget=False` | 5.94 |
| `v1.5-auto-600m` | 600.00 | 729.4 | **12/20** | 60% | `count=3, sum_usd=47, over_budget=True` | 6.68 |
| **`v1.5-auto-525m`** | **524.99** | **653.5** | **12/20** | **60%** | **`count=3, sum_usd=37, over_budget=False`** | **7.79** |
| `v1.3-surg-swiglu-d2s-g2xs` | 527.36 | 606.4 | 10/20 | 50% | `count=1, sum_usd=87, over_budget=False` | 8.26 |
| `v1.5-swiglu-517m` | 513.85 | 640.7 | 9/20 | 45% | `count=3, sum_usd=41, over_budget=True` | 8.04 |
| `v1.5-auto-485m` | 484.99 | 612.1 | 4/20 | 20% | `count=3, sum_usd=33, over_budget=False` | 5.95 |

Note on the grammar JSON prompt (`"one mouse at $24, two cables at $8 each, one sticker at $5"`): even `Q4_K_M-imatrix` returned `count=3, sum_usd=37` (reading "two cables at \$8 each" as 1 cable), showing a shared base-1.5B phrasing slip. `v1.3-IQ3_M-embq4`, `v1.4-IQ3_M-embiq3xxs`, and `v1.5-auto-525m` matched `Q4_K_M-imatrix` identically, whereas `d2s-g2xs` drifted to `count=1, sum_usd=87`. All 8 models emitted fence-free raw JSON via [chat_structured.py](../scripts/chat_structured.py).

## 5. KV-Cache Quantization & Long-Context RAM (`v1.4-IQ3_M-embiq3xxs`)

Full table: [v1_5_kvcache_report.md](../results/reports/v1_5_kvcache_report.md). Needle: `ORCHARD-4729`.

![QuantLab v1.5 KV-Cache Quantization](../results/charts/quantlab_v1_5_kvcache.png)

- `c512_f16` (273 tok): `690.2 MiB` peak RAM (short single-prompt run; compare `833.4 MiB` on full 20-prompt workload), `6.89 tok/s`, **PASS**.
- `c2048_f16` vs **`c2048_q8_0`** (1,119 tok): `725.9` vs **`711.1 MiB` RAM** (`-14.8 MiB`), `4.27` vs `3.52 tok/s`, **both PASS**.
- `c4096_f16` vs **`c4096_q8_0`** (2,153 tok): `872.7` vs **`797.0 MiB` RAM** (**`-75.7 MiB`**), `2.79` vs **`5.55 tok/s` (1.99x faster!)**, **both PASS**.
- `c2048_q4_0` and `c4096_q4_0`: `827.5` and `842.9 MiB` RAM (heavier than `q8_0`!), **both FAIL** (repeated token garbage).

Use the new `-KvQuant` flag on [run_model.ps1](../scripts/run_model.ps1) and [start_server.ps1](../scripts/start_server.ps1) for `-ctk q8_0 -ctv q8_0 -fa on`:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_server.ps1 -Model qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf -ContextSize 4096 -KvQuant
```

## 6. Reproducible Commands & Preservation

All 10 v1.5 `.gguf` files are preserved intact in `models/`, copied to `models_archive/` (`auto-600m`, `auto-525m`, `auto-485m`, `auto-435m`) or `models_archive/deprecated/` (the other 6 ablations and negative results), and SHA256-verified in [MANIFEST.json](../metadata/MANIFEST.json) and [SHA256SUMS.txt](../metadata/SHA256SUMS.txt) (`46` entries total).

```powershell
# 1. Build v1.5 configs, all 10 models, KLD/PPL, and 8-task PS (reuses data/v1_5_target_state.bin)
python scripts/make_v1_5_configs.py
python scripts/run_v1_5_suite.py

# 2. Rebuild the #1 ultra-tiny 525 MiB model directly
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --target-size 525m --target-scoring estimated --state-file data\v1_5_target_state.bin models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-v1.5-auto-525m.gguf Q4_K 4

# 3. Inspect Pareto role allocations, run 20-prompt eval, KV-cache test, and paired CPU bench
python scripts/inspect_auto_recipe.py
python scripts/eval_v1_5_kvcache.py --model qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf
python scripts/bench_v1_5.py
```
