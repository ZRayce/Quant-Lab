# Methodology (v1.0 Baseline)

Hardware and runtime baseline: Windows 11, Intel Core i5-1135G7 (4 physical cores / 8 logical threads; AVX-512, AVX512_VBMI, AVX512_VNNI), 8 GB RAM, `llama.cpp` build `b13494` (WinGet package with Vulkan support compiled in).

## 1. Symmetric Linear Quantization (`scripts/quant_math.py`)
Educational, from-scratch demo using naive per-tensor symmetric absmax quantization in pure Python. For a float32 weight vector `W` and signed bit-width `b`:
- `qmax = 2^(b - 1) - 1` (`127` for INT8, `7` for INT4)
- `scale = max(|W|) / qmax` (requires guarding against `max(|W|) == 0`)
- `Q = clamp(round(W / scale), -qmax, qmax)`
- `W_hat = Q * scale`

Error metrics reported: MSE and Max Absolute Error. Compression ratios (`4.0x` for INT8, `8.0x` for INT4) reflect payload bits only and exclude the shared FP32 scale scalar.

Scope note: `quant_math.py` illustrates core rounding error mechanics only. Production GGUF formats tested below (`Q5_K_M`, `Q4_K_M`, `Q3_K_M`) use block-wise quantization and mixed precision across layers rather than naive per-tensor symmetric scaling.

## 2. Model Provenance and Quantization (Uncalibrated Baseline)
- Source model: `Qwen2.5-1.5B-Instruct-f16.gguf` from [bartowski/Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/bartowski/Qwen2.5-1.5B-Instruct-GGUF).
- Quantized variants generated locally with default `llama-quantize` (no `--imatrix` calibration in v1.0): `Q8_0`, `Q5_K_M`, `Q4_K_M`, and `Q3_K_M`.
- File sizes in tables report binary MiB (`bytes / 1024^2`), labeled `MB` to match Windows reporting.
- Note on model warning: `llama.cpp` `b13494` logs `control-looking token: 128247 '</s>' was not control-type` and overrides its type automatically across all variants.

## 3. Speed Benchmarking (`scripts/benchmark.py`)
Tool: `llama-bench.exe` (`llama.cpp` build `b13494`).
- Fixed parameters: `-t 4` (physical cores), `-p 128`, `-n 128`, `-r 3`, `-fa off`. Warmup is left at default (not disabled with `--no-warmup`).
- CPU isolation: `-dev none -ngl 0` (explicitly prevents Vulkan offload on a Vulkan-enabled build).
- Vulkan iGPU comparison: `-ngl 99`.
- Reported metrics: mean throughput and sample variation (`avg_ts`, `stddev_ts`, `n=3`) for prompt processing (`PP`) and token generation (`TG`). Earlier `-r 1` timings were discarded due to single-run noise.
- End-to-end 128-prompt + 128-reply estimates assume `128 / PP + 128 / TG` (excluding process startup and model load time).
- Caveat: laptop thermals and Windows background load can widen variance, especially on high-memory F16 runs.

## 4. Quality Drift Evaluation (`llama-perplexity`)
Corpus: WikiText-2 `wiki.test.raw`, extracted from `https://huggingface.co/datasets/ggml-org/ci/resolve/main/wikitext-2-raw-v1.zip` into `data/eval_corpus.txt` (gitignored).

Commands executed on pure CPU (`-dev none -ngl 0 -t 4`):
1. Save F16 baseline logits:
   ```powershell
   llama-perplexity.exe -m .\models\Qwen2.5-1.5B-Instruct-f16.gguf -f .\data\eval_corpus.txt -dev none -ngl 0 -t 4 -c 512 --chunks 2 --save-all-logits .\results\f16_base.kld
   ```
2. Score each quantized variant against saved F16 logits:
   ```powershell
   llama-perplexity.exe -m .\models\qwen-1.5b-<FORMAT>.gguf -f .\data\eval_corpus.txt -dev none -ngl 0 -t 4 -c 512 --chunks 2 --kl-divergence --kl-divergence-base .\results\f16_base.kld
   ```

Scoring and precision rules:
- Context chunking: `--chunks 2` at `-c 512` processes 1,024 context tokens across two non-overlapping chunks. `llama-perplexity` evaluates only the second half of each chunk (`255` next-token predictions per chunk, `510` scored tokens total).
- Reference logit quantization: `--save-all-logits` stores reference log-probabilities as 16-bit unsigned integers (`uint16`) across a ~16-nat range to reduce disk usage. That quantization error can produce tiny negative KLD minima (such as `-0.000022` on `Q8_0`) and occasional near-tie flips in `Same top p`.
- Baseline discrepancy: standalone F16 printed `Final estimate: PPL = 9.1472 +/- 1.20340`; paired KLD comparisons report `Mean PPL(base) = 9.0485 +/- 1.1657`. Relative PPL penalties in `README.md` are computed against the paired `9.0485` baseline (matching `Mean PPL(Q) / PPL(base)` directly).
- Reported ratios in `README.md` (such as `2.34x` Mean KLD reduction from `Q4_K_M` to `Q5_K_M`) are computed from unrounded terminal outputs rather than rounded table cells.
- Sample size limitation: `510` scored tokens is a laptop-feasible baseline, not a full WikiText-2 leaderboard run. Absolute PPL error bars are wide (`+/- 1.17` to `+/- 1.47`), while paired KLD uncertainty cleanly separates every quantization tier.

## 5. Task-Level Smoke Test (`scripts/eval_quality.py`)
- Runtime: loopback `llama-server.exe` on pure CPU (`-dev none -ngl 0 -t 4 -c 2048`).
- Deterministic sampling: `temperature=0.0`, `seed=42`, `max_tokens=96`.
- Suite: 10 prompts covering JSON extraction, C pointers/strings, Python indexing, arithmetic, logic, constrained word-count writing, HTTP status codes, and log parsing.
- Role and limitations: used strictly for qualitative failure inspection (`results/data/quality_details.json`), not model ranking. With `n=10`, strict substring/fence grading penalized valid paraphrases while base 1.5B reasoning flaws (such as claiming `len(nums)` returns a list in `F16`, `Q8_0`, and `Q5_K_M`) and word-count misses outweighed quantization differences.