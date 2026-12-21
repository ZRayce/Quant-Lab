# Methodology

## 1. Symmetric Linear Quantization (`scripts/quant_math.py`)
For a float32 weight vector `W` and signed target bit-width `b`:
- `qmax = 2^(b - 1) - 1` (`127` for INT8, `7` for INT4)
- `scale = max(|W|) / qmax`
- `Q = clamp(round(W / scale), -qmax, qmax)`
- `W_hat = Q * scale`

Error metrics reported: MSE and Max Absolute Error.

## 2. Speed Benchmarking (`scripts/benchmark.py`)
Tool: `llama-bench.exe` (`llama.cpp` build `b13494`).
- Fixed parameters: `-t 4` (physical cores on i5-1135G7), `-p 128`, `-n 128`, `-r 3`, `-fa off`.
- CPU baseline isolated explicitly with `-dev none -ngl 0`.
- Vulkan iGPU comparison executed with `-ngl 99`.
- Reported metrics: mean tokens/sec and standard deviation (`avg_ts`, `stddev_ts`) for prompt processing (`PP`) and token generation (`TG`).

## 3. Quality Drift Evaluation (`llama-perplexity`)
Corpus: WikiText-2 (`wiki.test.raw`, from `ggml-org/ci`).
- Baseline `F16` logits saved with `-dev none -ngl 0 -t 4 -c 512 --chunks 2 --save-all-logits`.
- Each quantized variant scored against the saved `F16` logits using `--kl-divergence --kl-divergence-base`.
- Metrics reported: paired PPL, relative PPL change vs paired base (`9.0485`), Mean KLD, Max KLD, Same Top Token %, RMS Delta p, and Worst Delta p.

## 4. Task-Level Smoke Test (`scripts/eval_quality.py`)
- Executed via loopback `llama-server.exe` on pure CPU (`-dev none -ngl 0 -t 4 -c 2048`, `temperature=0.0`, `seed=42`, `max_tokens=96`).
- 10 deterministic prompts covering JSON extraction, C pointers/strings, Python indexing, arithmetic, logic, constrained writing, HTTP status codes, and log parsing.
- Used strictly for qualitative failure analysis due to small sample size (`n=10`) and formatting sensitivity.