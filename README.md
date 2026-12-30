# QuantLab

Hands-on study of LLM weight quantization and low-RAM local inference on consumer CPU hardware.

## Target Hardware and Environment
- OS: Windows 11
- CPU: Intel Core i5-1135G7 (4 physical cores / 8 logical threads; AVX-512 / VNNI)
- RAM: 8 GB (CPU-only and integrated-graphics Vulkan comparison)
- Engine: `llama.cpp` build `b13494`
- Base Model: `Qwen2.5-1.5B-Instruct-f16.gguf` ([bartowski/Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/bartowski/Qwen2.5-1.5B-Instruct-GGUF))

## Key Findings
1. **Q5_K_M beat Q4_K_M as the overall sweet spot on 1.5B:** For +132.5 MB over Q4_K_M (1072.9 MB vs 940.4 MB), Q5_K_M delivered effectively tied CPU decode speed (6.32 +/- 0.53 vs 6.43 +/- 0.46 tok/s; overlapping +/- 1 stddev error bars at n=3) while cutting Mean KLD by 2.34x (0.0228 vs 0.0532, computed from unrounded logs).
2. **Sharp quality cliff at Q3_K_M without imatrix calibration:** Saving 154.4 MB from Q4_K_M to Q3_K_M pushed Mean KLD up 3.70x (0.0532 to 0.1968), Max KLD up 7.71x (0.7478 to 5.7627), relative PPL penalty from +3.86% to +20.17%, and dropped top-token agreement to 83.73% (roughly 1 in 6 tokens changed).
3. **Pure CPU beat Vulkan iGPU for interactive replies:** Vulkan read prompts 1.77x to 2.87x faster, but pure CPU generated tokens 2.02x to 2.32x faster. For a 128-token prompt plus 128-token reply on Q4_K_M, CPU completes in ~22.22 s vs ~41.14 s on Vulkan.
4. **Why single-run benchmarks and tiny quizzes mislead:** Initial `-r 1` timings falsely made Q3_K_M look slower than Q4_K_M; `-r 3` overturned that artifact. Likewise, a 10-prompt greedy quiz suffered from formatting-fence penalties and base-model reasoning noise (F16 3/10, Q8_0 3/10, Q5_K_M 4/10, Q4_K_M 6/10, Q3_K_M 3/10), so KL Divergence against F16 logits was used to measure true distribution drift.

## Benchmark Summary
![QuantLab Benchmark Summary](results/quantlab_benchmark.png)

### 1. Speed (`llama-bench`, `-t 4 -p 128 -n 128 -r 3 -fa off`)
| Format | Size (MB) | Shrink vs F16 | CPU PP (tok/s) | CPU TG (tok/s) | Vulkan PP (tok/s) | Vulkan TG (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| F16 | 2950.4 | baseline | 21.20 +/- 12.20 | 1.70 +/- 0.12 | 43.01 +/- 17.11 | 0.84 +/- 0.03 |
| Q8_0 | 1570.3 | 46.8% | 36.39 +/- 1.42 | 3.88 +/- 0.26 | 104.46 +/- 6.49 | 1.67 +/- 0.23 |
| Q5_K_M | 1072.9 | 63.6% | 71.25 +/- 11.12 | 6.32 +/- 0.53 | 126.24 +/- 4.51 | 2.72 +/- 0.18 |
| Q4_K_M | 940.4 | 68.1% | 55.29 +/- 8.63 | 6.43 +/- 0.46 | 143.76 +/- 2.24 | 3.18 +/- 0.34 |
| Q3_K_M | 786.0 | 73.4% | 76.02 +/- 9.83 | 7.94 +/- 0.56 | 152.10 +/- 9.81 | 3.78 +/- 0.04 |

### 2. Quality Drift vs F16 (`llama-perplexity`, WikiText-2 `wiki.test.raw`, `-c 512 --chunks 2`, CPU `-t 4`)
| Format | Paired PPL | vs Base (`9.0485`) | Mean KLD | Max KLD | Same Top Token | RMS Delta p | Worst Delta p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Q8_0 | 9.1466 +/- 1.2039 | +1.08% | 0.0022 +/- 0.0003 | 0.1331 | 98.43% | 1.47% | -4.57% |
| Q5_K_M | 9.3206 +/- 1.2285 | +3.01% | 0.0228 +/- 0.0020 | 0.7685 | 91.57% | 4.07% | -36.02% |
| Q4_K_M | 9.3976 +/- 1.2430 | +3.86% | 0.0532 +/- 0.0037 | 0.7478 | 91.37% | 6.08% | -52.78% |
| Q3_K_M | 10.8734 +/- 1.4678 | +20.17% | 0.1968 +/- 0.0203 | 5.7627 | 83.73% | 10.81% | -96.29% |

Notes on limitations:
- Standalone F16 run printed `PPL = 9.1472 +/- 1.20340`; paired KLD comparisons report `Mean PPL(base) = 9.0485 +/- 1.1657` over matched token positions.
- `--chunks 2` at `n_ctx=512` processes 1,024 context tokens, scoring the second half of each chunk (255 predictions per chunk, 510 scored tokens total). This is a laptop-feasible baseline, not a full WikiText-2 run: absolute PPL bars are wide, while paired KLD error bars clearly separate every tier.
- Default `llama-quantize` was used without an importance matrix (`imatrix`); future work will test whether `llama-imatrix` reduces the Q3_K_M KLD spike.

## QuantLab v2.0 Final Summary: Paper & Surgical sGPSQ Breakthrough

- **Full easy-to-read research paper (`v1.0` to `v2.0`):** **[docs/QUANTLAB_V2_0_PAPER.md](docs/QUANTLAB_V2_0_PAPER.md)**
- **Standalone breakthrough guide:** **[BREAKTHROUGH.md](BREAKTHROUGH.md)**
- **Reusable zero-byte CLI tool:** **[scripts/gpsq_swap.py](scripts/gpsq_swap.py)** (`--gate-types iq1_s`)
- **All `87` verified files indexed:** [metadata/MANIFEST.json](metadata/MANIFEST.json) and [metadata/SHA256SUMS.txt](metadata/SHA256SUMS.txt)

Across 10/10 `llama-quantize --target-size` builds (`400` to `650 MiB`), `0` layers gave `ffn_gate > ffn_up`. On `1,530` strictly held-out unseen WikiText-2 tokens (`v1.9`), blindly flipping all `gate < up` pairs **hurt** at `560 MiB` (`+16.99%`, `z = +2.95`), `525 MiB` (`+9.59%`, `z = +1.82`), and `485 MiB` (`+1.85%`), while **surgical `--gate-types iq1_s` (`bytes_diff = +0`) never hurt**: tying at `525m` (`+0.12%`), winning **`-8.58%` (`z = -1.98`) at `485m`**, **`-11.07%` (`z = -3.24`) at `435m`**, and **`-10.61%` (`z = -3.42`) at `400m`**. Flagship **`v1.8-sel-485m` (`484.99 MiB`, `660.1 MiB` peak RAM @ 4K `q8_0`)** scored **`9/20` deep (`2.25x` default)** and **`6/8` usability battery** (incl. `exec_code_dedupe` 3/3 + 3-fact 1,554-token RAG), outperforming both full swap (`4/8`) and global no-1-bit (`4/8`, `0/3` RAG). In `v2.0`, `Q8_0` on-policy self-calibration statistically tied `v1.3` multi-domain `imatrix` (`|z| <= 0.49`), nudging `435/400 MiB` deep scores up (`4->6/20`, `2->4/20`) while trading away `3/3` RAG at `400 MiB`.

- **Exact-byte 3-way causal permutation (`498,445,920 B`, `475.36 MiB`, `1,020` tok):** Putting `iq1_s` on **`ffn_up`** beat `ffn_gate=iq1_s` by **`-15.34%` KLD (`-3.33 sigma`)**, **`-11.79%` PPL (`20.56` vs `23.31`)**, and **`+4.90 pp` Top-1 (`62.65%` vs `57.75%`)**, and beat `ffn_down=iq1_s` by **`-14.59%` KLD (`-3.14 sigma`)**.
- **Zero-byte swaps vs `llama-quantize` auto-targets (`+0` B, `1,020` tok):**
  - `v1.7-inv-auto-525m` (`524.99 MiB`): **-4.70% KLD** (`0.4993 -> 0.4759`), **-2.50% PPL**, **+1.57 pp Top-1** (honest note: `9/20` deep vs `12/20` on `auto-525m`).
  - `v1.7-inv-auto-485m` (`484.99 MiB`): **-1.76% KLD**, **-2.10% PPL**, **+1.18 pp Top-1**, **`1/8` PS vs `0/8`**, **`7/20` deep vs `4/20`**, passes 3-turn memory/bullets/stability/RAG at `660.6 MiB` @ 4K.
  - `v1.7-inv-auto-435m` (`435.00 MiB`): **-7.68% KLD (`-1.84 sigma`)**, **-9.79% PPL (`26.34` vs `29.20`)**, **+1.18 pp Top-1**, `1/8` PS (`comb=36`).
- **Negative results preserved:** `Q1_0` (`PPL 2,261-2,976`) and `TQ1_0` (`PPL 670,026`) still collapse even when restricted strictly to `ffn_gate`.
- **New v1.7 charts:** `results/quantlab_v1_7_gpsq_proof.png` and `results/quantlab_v1_7_gpsq_robustness.png`.

## QuantLab v1.6 Update (Asymmetric SwiGLU Win, 400 MiB Record & Real-World Usability Battery)

Applied v1.5's asymmetric SwiGLU rule by hand, filled every remaining Pareto gap (`650m` to `400m`), tested forbidding 1-bit tensors at `525 MiB`, and ran an 8-check real-world usability battery (3-turn memory, typed tool-call JSON, system prompt rules, AST-sandboxed Python unit tests, anti-loop 4-gram check, and 3-fact `1,554`-token `-c 4096 q8_0` RAG recall). Full report: [docs/V1_6_USABILITY_REPORT.md](docs/V1_6_USABILITY_REPORT.md).

- **`v1.6-asym-495m` (`485.49 MiB`, 83.5% smaller / 6.08x):** Our hand-crafted asymmetric SwiGLU config (`ffn_gate << ffn_up <= ffn_down`, `emb=iq3_s`) **beat `v1.5-auto-485m` across every metric**: KLD `0.6594` vs `0.6646`, PPL `17.09` vs `17.39`, top-token `68.235%` vs `66.275%`, and **`10/20` vs `4/20` deep eval (2.5x higher!)**. Passed 3-turn memory, bullets, stability, and 3-fact RAG at `661.4 MiB` RAM (fails coding/tool-calling, `4/8` battery).
- **Usability battery leaderboard:** `Q4_K_M-imatrix` (**`8/8`**, `1,230.6 MiB` @ 4K), **`v1.4-IQ3_M-embiq3xxs` (`7/8`, `883.0 MiB` @ 4K)**, `v1.3-IQ3_M-embq4` (`6/8*`), `v1.6-auto-560m` (`6/8*`), `v1.5-auto-525m` (`6/8`, `701.3 MiB` @ 4K), `v1.6-auto-525m-no1b` (`6/8`, `701.0 MiB` @ 4K), `v1.6-asym-495m` (`4/8`, `661.4 MiB` @ 4K). **All 7/7 passed 3-turn memory, system bullets, stability, and 3-fact 1.5K RAG.**
- **400 MiB extreme record (`v1.6-auto-400m`, `400.00 MiB`, 86.4% smaller / 7.38x):** **15.12x lower PPL (`32.50` vs `491.27`)** and **-66.22% KLD** vs `IQ1_S-imatrix` (`416.31 MiB`), still fixing `total += x` and answering `binary_search = 11` (`1/8` PS).
- **New v1.6 charts:** `results/quantlab_v1_6_extreme_curve.png` and `results/quantlab_v1_6_usability_battery.png`.

## QuantLab v1.5 Update (Auto-Pareto Discovery, Tied-Embedding Cliff, 20-Prompt Eval & 4K `q8_0` KV)

Tested 10 new builds spanning `629.41 MiB` down to `364.76 MiB` (including `llama-quantize --target-size --target-scoring estimated` with a shared `--state-file`, pushed tied embeddings, and `Q2_0`/`TQ2_0`/`PTQ1_0`), ran a fresh 20-prompt disjoint evaluation with `PeakWorkingSet64` RAM, and benchmarked `f16`/`q8_0`/`q4_0` KV cache up to `-c 4096`. Full report: [docs/V1_5_BREAKTHROUGH_REPORT.md](docs/V1_5_BREAKTHROUGH_REPORT.md).

- **`v1.5-auto-525m` (`524.99 MiB`, 82.2% smaller / 5.62x):** **`12/20` deep eval** at **`653.5 MiB` peak RAM** (ties `600 MiB`, beats `v1.3-surg-swiglu-d2s-g2xs` at `10/20`), PPL `13.53` (**-4.33%** vs v1.3 `527 MiB`), matches `Q4_K_M-imatrix` grammar JSON values (`3, 37, False`).
- **`v1.3-IQ3_M-embq4` (`683.31 MiB`) & `v1.4-IQ3_M-embiq3xxs` (`643.32 MiB`) on 20 prompts:** `v1.3-IQ3_M-embq4` **tied `Q4_K_M-imatrix` (`15/20`, `998.6` vs `1,122.5 MiB` RAM)**; `v1.4-IQ3_M-embiq3xxs` hit **`14/20` at `833.4 MiB` RAM**.
- **New KLD records below 500 MiB:** `v1.5-auto-485m` (`484.99 MiB`, KLD `0.6646`, **-36.38%** vs `IQ2_XXS`, `4/20` deep eval) and `v1.5-auto-435m` (`435.00 MiB`, KLD `1.0679`, **-61.68%** & **6.30x lower PPL** vs `IQ1_M`).
- **Two structural discoveries:** (1) Dropping tied `token_embd.weight` to `q2_0` (`620.72 MiB`) detonates KLD `10.9x` (`0.256 -> 2.788`) despite intact `IQ3_M` layers; (2) the Pareto solver consistently trims `ffn_gate` `0.47-0.54 BPW` below `ffn_up`.
- **4K context KV-cache win (`-KvQuant` flag):** On `v1.4-IQ3_M-embiq3xxs` at `-c 4096` (`2,153` tok), `q8_0` KV (`-fa on`) passed needle recall using **`797.0 MiB` RAM** (`-75.7 MiB` vs `f16`) and **`5.55 tok/s` decode (1.99x faster)**; `q4_0` collapsed to garbage.
- **Failed formats archived honestly (`models_archive/deprecated/`):** `Q2_0`, `TQ2_0`, and `PTQ1_0` with trimmed embeddings collapsed (`PPL 6.30M-13.02M`, `0.000%` top-token match).
- **New v1.5 charts:** `results/quantlab_v1_5_frontier.png`, `results/quantlab_v1_5_embedding_cliff.png`, and `results/quantlab_v1_5_kvcache.png`.

## QuantLab v1.4 Update (X-Ray Super-Weights, Layer Pruning, Held-Out Suite & Real RAM)

Used `llama-imatrix --show-statistics` to inspect all 197 tensors in `Qwen2.5-1.5B-Instruct`, tested super-weight outlier overrides and 1-layer pruning, measured real Windows `PeakWorkingSet64` RAM, and verified 8 fresh unseen held-out prompts plus fence-free `json_schema` output via [scripts/chat_structured.py](scripts/chat_structured.py). Full report: [docs/V1_4_XRAY_REPORT.md](docs/V1_4_XRAY_REPORT.md).

- **`v1.4-IQ3_M-embiq3xxs` (`643.32 MiB`, 78.2% smaller than F16):** **`834.7 MiB` peak process RAM** (`-164.7 MiB` vs `v1.3-IQ3_M-embq4` at `999.4 MiB`), **`6/8` unseen held-out** (#1 overall), exact JSON `leftover: 7` & grammar `total_usd: 41`, `5.67 +/- 1.14 tok/s` paired v1.4 CPU decode.
- **`v1.4-xray-486m` (`486.37 MiB`, 83.5% smaller):** **`629.4 MiB` peak RAM**, **-33.64% KLD** (`0.6932` vs `1.0446`) and **-30.36% PPL** vs `IQ2_XXS-imatrix`, also beats `target500m-imatrix` (`500.00 MiB`). Research only (`2/8` held-out).
- **`v1.4-xray-436m` (`435.88 MiB`, 85.2% smaller):** **-59.44% KLD** (`1.1304` vs `2.7870`) and **5.78x lower PPL** (`27.10` vs `156.80`) vs `IQ1_M-imatrix`. Proof-of-physics (`0/8` PS degraded).
- **Honest negative results archived (`models_archive/deprecated/`):** Giving 4 `ffn_down` super-weights `q6_K` at `527-581 MiB` starved calm middle layers (`+34.09%` KLD vs `v1.3-surg-swiglu-d2s-g2xs` at `527 MiB`), and pruning `blk.9` (`634.21 MiB`, 27 layers) raised KLD to `0.2395` despite lowest worst-drop (`-74.95%`).
- **New v1.4 charts:** `results/quantlab_v1_4_xray_profile.png`, `results/quantlab_v1_4_xray_gains.png`, and `results/quantlab_v1_4_ram_holdout.png`.

## QuantLab v1.3 Breakthrough (Multi-Domain Calibration + Surgical Mixed Precision)

Combined a leak-free 20-chunk multi-domain `imatrix` (`--parse-special --process-output`) with per-tensor surgery protecting attention projections, edge layers (`blk.0,1,26,27`), and SwiGLU `ffn_down`. Full write-up: [docs/V1_3_BREAKTHROUGH_REPORT.md](docs/V1_3_BREAKTHROUGH_REPORT.md) and deprecated archive index: [metadata/DEPRECATED_MODELS.md](metadata/DEPRECATED_MODELS.md).

- **`v1.3-IQ3_M-embq4` (`683.31 MiB`, 76.8% smaller than F16):** Exact same byte size as v1.2, cut Mean KLD by **19.4%** (`0.1684 -> 0.1357`) and PPL (`10.67 -> 10.31`), **beating `740.69 MiB` `IQ3_M-imatrix`** (`0.1371` KLD, `10.44` PPL) while keeping JSON `leftover: 7`, `$20`, `x = 7`, `11`, and `5/8` smoke test intact.
- **`v1.3-IQ3_M-embq3` (`653.75 MiB`, 77.8% smaller than F16):** `4/8` strict problem solving, `5/8` smoke test (`IndexError` + `range(len(items))`), `8.13 tok/s` CPU decode.
- **`v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB`, 82.1% smaller than F16):** Cut Mean KLD by **33.0%** vs `524.84 MiB` `IQ2_XS-imatrix` (`0.6577 -> 0.4406`), turned `0/8` loops into `3/8` problem solving and `5/8` smoke test, at **`12.29 +/- 1.22 tok/s`** CPU decode (valid JSON syntax; `leftover` slips to `1`).
- **New v1.3 charts:** `results/quantlab_v1_3_breakthrough.png` and `results/quantlab_v1_3_speed_vs_capability.png`.

## QuantLab v1.2 Update (Compression Floor & Problem-Solving Cliff: Down to 364.52 MiB)

Built and tested 12 ultra-low-bit `imatrix` models spanning `697.81 MiB` down to `364.52 MiB` (`Q1_0`, 8.09x smaller than F16) across WikiText-2 KLD/PPL ([kld_summary_v1_2.csv](results/kld_summary_v1_2.csv)), paired CPU speed ([benchmarks_cpu_v1_2.csv](results/benchmarks_cpu_v1_2.csv)), and an 8-task problem-solving benchmark ([problem_solving_report.md](results/problem_solving_report.md)).

- **Sub-700 MiB champion (`qwen-1.5b-IQ3_M-embq4-imatrix.gguf`, `683.31 MiB`, 76.8% smaller than F16):** Trimming only the tied 152K-vocab embedding (`--token-embedding-type q4_K`) saved `57.38 MiB` vs `IQ3_M-imatrix` (`740.69 MiB`) and `102.69 MiB` vs uncalibrated `Q3_K_M` (`786.00 MiB`) while beating uncalibrated `Q3_K_M` on PPL (`10.67` vs `10.87`), Mean KLD (`0.1684` vs `0.1968`), speed (`7.57 +/- 0.04 tok/s`), and keeping exact JSON math (`leftover: 7`), `$20` word problem, `95` sequence, and `total += x` bug explanation intact.
- **Lowest coherent algebra:** `IQ2_M-imatrix` (`573.22 MiB`, `9.72 +/- 0.09 tok/s`, 1/8 strict). Below `525 MiB`, problem solving collapses into repetition loops (`0/8` to `1/8`), and `Q1_0-imatrix` (`364.52 MiB`) hits PPL `68.4 billion` (pure garbage).
- **New v1.2 charts:** `results/quantlab_v1_2_compression_cliff.png` and `results/quantlab_v1_2_problem_solving.png`.

## QuantLab v1.1 Update (imatrix, Archived Q3 Suite, Launchers, and ELI5 Paper)

All 8 quantized builds plus `qwen-1.5b-imatrix.gguf` are archived safely in `models_archive/` (originals in `models/` untouched) with verified SHA256 hashes in [metadata/MANIFEST.json](metadata/MANIFEST.json) and [metadata/SHA256SUMS.txt](metadata/SHA256SUMS.txt).

### New Docs and Guides
- [MODELS_GUIDE.md](MODELS_GUIDE.md): Plain-English picker, RAM math (including honest 1 GB free vs total RAM guidance), and Q3 watch-outs.
- [docs/RESEARCH_PAPER_ELI5.md](docs/RESEARCH_PAPER_ELI5.md): Beginner-friendly 7-section write-up with charts and honest limits.
- [docs/LM_EVAL_GUIDE.md](docs/LM_EVAL_GUIDE.md): Optional lightweight `lm_eval[api]` setup against `llama-server`.
- [ollama/README.md](ollama/README.md): Optional Ollama `Modelfile` templates for every quantized build.
- [hf_release/README.md](hf_release/README.md): Hugging Face Model Card (Apache 2.0 attribution to `Qwen/Qwen2.5-1.5B-Instruct`, excluding `f16_base.kld` and F16 weights).
- [results/smoke_test_report.md](results/smoke_test_report.md): Side-by-side raw replies from the 8-prompt practical sanity check (`-c 512`, CPU-only).

### v1.1 imatrix Quality Summary (`llama-perplexity`, WikiText-2 `-c 512 --chunks 2`, 510 scored tokens)
| Format | Size (MiB) | Paired PPL | Mean KLD vs F16 | Max KLD | Same Top Token | Worst Delta p | Paired v1.1 CPU `tg128` (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Q5_K_M-imatrix | 1,072.94 | 9.2705 +/- 1.2227 | 0.020264 +/- 0.003152 | 1.535041 | 94.706% | -40.181% | 4.80 +/- 0.43 |
| Q4_K_M-imatrix | 940.38 | 9.3274 +/- 1.2223 | 0.033238 +/- 0.002295 | 0.521712 | 93.725% | -29.006% | 6.16 +/- 2.32 |
| Q3_K_M-imatrix | 786.00 | 10.2373 +/- 1.3877 | 0.105645 +/- 0.009201 | 2.049697 | 87.647% | -66.791% | 6.23 +/- 1.68 |
| IQ3_M-imatrix | 740.69 | 10.4441 +/- 1.4019 | 0.137082 +/- 0.014800 | 5.393572 | 83.725% | -94.450% | 5.78 +/- 0.67 |

Full v1.1 charts live under `results/`: `quantlab_v1_1_overview.png`, `quantlab_v1_1_imatrix_impact.png`, `quantlab_v1_1_cpu_speed.png`, and `quantlab_v1_1_smoke_ram.png`. Note that `Q3_K_M` (uncalibrated) and `Q3_K_M-imatrix` tied at `6.23 tok/s` in the same v1.1 CPU session (`903.0 MiB` free RAM with background apps open; see [results/benchmarks_cpu_v1_1.csv](results/benchmarks_cpu_v1_1.csv)).

### v1.1 Quick Commands
```powershell
# Check RAM, power state, and active background apps
powershell -ExecutionPolicy Bypass -File scripts/check_env.ps1

# Interactive launcher (add -LowRam for -c 512 -b 128 -ub 64)
powershell -ExecutionPolicy Bypass -File scripts/run_model.ps1

# OpenAI-compatible local server on http://127.0.0.1:8080
powershell -ExecutionPolicy Bypass -File scripts/start_server.ps1 -Model qwen-1.5b-Q4_K_M-imatrix.gguf -LowRam

# Verify SHA256 hashes and run the 8-prompt smoke test
python scripts/verify_models.py --hash-only
python scripts/verify_models.py --ctx 512

# Dry-run Hugging Face upload plan (requires modern `hf` CLI only when using -Execute)
powershell -ExecutionPolicy Bypass -File scripts/publish_hf.ps1
```

## Repository Layout
- `METHODOLOGY.md`: Quantization math, runtime constraints, and evaluation rules.
- `MODELS_GUIDE.md`: Plain-English model guide and memory reality check.
- `docs/`: `RESEARCH_PAPER_ELI5.md`, `V1_3_BREAKTHROUGH_REPORT.md`, `V1_4_XRAY_REPORT.md`, `V1_5_BREAKTHROUGH_REPORT.md`, `V1_6_USABILITY_REPORT.md`, `V1_7_GPSQ_BREAKTHROUGH.md`, and `LM_EVAL_GUIDE.md`.
- `metadata/`: `MANIFEST.json`, `SHA256SUMS.txt`, and `DEPRECATED_MODELS.md`.
- `configs/`: Per-tensor surgical quantization recipes (`v1_3_surg_*.txt`, `v1_4_xray_*.txt`).
- `ollama/`: Optional Ollama `Modelfile` templates.
- `hf_release/`: Hugging Face Model Card (`README.md`) ready for upload staging.
- `scripts/`:
  - `quant_math.py`: From-scratch symmetric INT8 and INT4 quantizer (Python stdlib).
  - `benchmark.py`: v1.0 CPU vs Vulkan `llama-bench` runner (`-r 3`).
  - `eval_quality.py`: v1.0 loopback `llama-server` 10-prompt deterministic smoke test.
  - `bench_v1_1.py` .. `bench_v1_4.py`: Paired CPU `llama-bench` runners.
  - `build_manifest.py`: Rebuilds `metadata/MANIFEST.json` and `metadata/SHA256SUMS.txt`.
  - `verify_models.py`: SHA256 verifier, strict `llama-perplexity` error parser, and 8-prompt smoke test.
  - `chat_structured.py`: Stdlib helper enforcing fence-free `json_object` / `json_schema` output from `llama-server`.
  - `eval_v1_4_usability.py`, `eval_v1_5_deep.py`, `eval_v1_5_kvcache.py`, `eval_v1_6_usability_battery.py`: Held-out/20-prompt evals, multi-turn/tool-call/AST-Python/3-fact RAG battery, KV-cache tests, and Windows `PeakWorkingSet64` RAM measurement.
  - `gpsq_swap.py`: Reusable zero-byte CLI implementing Gate-Priority SwiGLU Quantization (`ffn_gate <-> ffn_up`).
  - `verify_gpsq_4chunk.py`: Independent 4-chunk (`1,020` scored tokens) WikiText-2 KLD verifier.
  - `make_charts.py` .. `make_v1_7_charts.py`: High-contrast matplotlib chart generators.
  - `run_model.ps1`, `start_server.ps1`, `check_env.ps1`, `publish_hf.ps1`: Windows launchers and helpers.
- `results/`: Raw CSV, JSON, Markdown reports, and PNG charts (`.kld` logits excluded via `.gitignore`).
- `models/`, `models_archive/`, and `data/`: Local-only weights, archive copies, and test corpus (gitignored).

## Quickstart
```powershell
# 1. Pure-Python INT8/INT4 math demo
python scripts/quant_math.py

# 2. Speed benchmarks (CPU vs Vulkan)
python scripts/benchmark.py cpu
python scripts/benchmark.py vulkan

# 3. 10-prompt smoke test
python scripts/eval_quality.py
```
## License
Code, scripts, and documentation are released under the [MIT License](LICENSE). Quantized `Qwen2.5-1.5B-Instruct` GGUF weights inherit the upstream Apache 2.0 License from `Qwen/Qwen2.5-1.5B-Instruct`.