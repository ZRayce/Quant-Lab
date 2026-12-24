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
- `docs/`: `RESEARCH_PAPER_ELI5.md` and `LM_EVAL_GUIDE.md`.
- `metadata/`: `MANIFEST.json` and `SHA256SUMS.txt`.
- `ollama/`: Optional Ollama `Modelfile` templates.
- `hf_release/`: Hugging Face Model Card (`README.md`) ready for upload staging.
- `scripts/`:
  - `quant_math.py`: From-scratch symmetric INT8 and INT4 quantizer (Python stdlib).
  - `benchmark.py`: v1.0 CPU vs Vulkan `llama-bench` runner (`-r 3`).
  - `eval_quality.py`: v1.0 loopback `llama-server` 10-prompt deterministic smoke test.
  - `bench_v1_1.py`: Paired v1.1 CPU `llama-bench` runner (`results/benchmarks_cpu_v1_1.csv`).
  - `build_manifest.py`: Rebuilds `metadata/MANIFEST.json` and `metadata/SHA256SUMS.txt`.
  - `verify_models.py`: SHA256 verifier, strict `llama-perplexity` error parser, and 8-prompt smoke test.
  - `make_charts.py`: Generates v1.1 high-contrast matplotlib charts.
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