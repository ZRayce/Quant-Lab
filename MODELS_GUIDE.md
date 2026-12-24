# QuantLab v1.1 Models Guide

Plain-English guide to every `.gguf` file saved in this project (`Qwen2.5-1.5B-Instruct`, base license Apache 2.0).

## Quick Picks

- **Best everyday quality (4 to 8 GB RAM laptops):** `qwen-1.5b-Q5_K_M-imatrix.gguf` (1,072.94 MiB)
- **Best under-1-GiB balance:** `qwen-1.5b-Q4_K_M-imatrix.gguf` (940.38 MiB)
- **Smallest K-quant worth running on tight RAM:** `qwen-1.5b-Q3_K_M-imatrix.gguf` (786.00 MiB)
- **Smallest "still keeps JSON math + reasoning intact" champion (v1.2):** `qwen-1.5b-IQ3_M-embq4-imatrix.gguf` (**683.31 MiB**, 76.8% smaller than F16!)
- **Smallest build with coherent algebra (v1.2 extreme floor):** `qwen-1.5b-IQ2_M-imatrix.gguf` (**573.22 MiB**, `9.72 tok/s` CPU, JSON math breaks)
- **Closest match to F16:** `qwen-1.5b-Q8_0.gguf` (1,570.30 MiB)

## Honest Memory Reality Check (Including "1 GB RAM" Devices)

- Model **weights alone** for the smallest build (`IQ3_M-imatrix`) are **740.69 MiB** (`735.01 MiB` tensors as reported by `llama-bench`), and `Q3_K_M-imatrix` is **786.00 MiB**.
- Exact F16 KV cache math for `Qwen2.5-1.5B` (28 layers, 2 KV heads, head dimension 128, 2 bytes each for K and V) is `28 * 2 * 2 * 128 * 2 = 28,672 bytes/token` (28 KiB/token):
  - `-c 512` (`-LowRam` mode): **14 MiB** KV cache
  - `-c 2048` (default laptop mode): **56 MiB** KV cache
- On top of weights + KV cache, `llama.cpp` needs compute scratch buffers and your operating system needs memory too.
- **What this means honestly:**
  - With **1 GB of free RAM** (for example a 2 GB to 4 GB Linux box, or an 8 GB Windows laptop with heavy apps open), `IQ3_M-imatrix` and `Q3_K_M-imatrix` with `-LowRam` (`-c 512 -b 128 -ub 64 -np 1 -lm mmap`) can load and run without crashing, though heavy paging will slow generation down.
  - On a machine with only **1 GB of total system RAM**, Windows (or a desktop Linux OS) leaves much less than 740 MiB free. It will either swap heavily or fail to allocate. For true 1 GB total RAM hardware, pick a smaller base model (such as a 0.5B model) rather than a 1.5B model.

## Every `.gguf` File Explained

All sizes are measured directly from disk in binary MiB (`bytes / 1,048,576`).

| File | Size (MiB) | imatrix? | Mean KLD vs F16 | Same Top Token | Quality Tier | What It Is Good For / Watch-Outs |
| --- | ---: | :---: | ---: | ---: | --- | --- |
| `Qwen2.5-1.5B-Instruct-f16.gguf` | 2,950.35 | No | baseline | 100% | Reference | Original 16-bit baseline (standalone PPL `9.1472 +/- 1.20340`). Too heavy for everyday use on 8 GB laptops with browsers open. |
| `qwen-1.5b-Q8_0.gguf` | 1,570.30 | No | 0.0022 | 98.43% | Near-lossless | Almost indistinguishable from F16 in token distribution, but uses ~1.53 GiB for weights alone and runs slower on CPU. |
| `qwen-1.5b-Q5_K_M.gguf` | 1,072.94 | No | 0.0228 | 91.57% | High (v1.0) | Uncalibrated v1.0 baseline kept for comparison. Use the `-imatrix` version instead for the exact same size (+224 bytes). |
| `qwen-1.5b-Q5_K_M-imatrix.gguf` | 1,072.94 | Yes | 0.020264 | 94.706% | High (Recommended) | Best daily driver for 4 to 8 GB RAM laptops. Cutting-edge efficiency at ~1.05 GiB with higher top-token agreement than uncalibrated Q5_K_M. |
| `qwen-1.5b-Q4_K_M.gguf` | 940.38 | No | 0.0532 | 91.37% | Balanced (v1.0) | Uncalibrated v1.0 baseline kept for comparison. Use the `-imatrix` version instead for the exact same size (+224 bytes). |
| `qwen-1.5b-Q4_K_M-imatrix.gguf` | 940.38 | Yes | 0.033238 | 93.725% | Balanced (Sweet spot) | Under 1 GiB. `imatrix` cut Mean KLD from 0.0532 to 0.033238 (-37.5%) and worst confidence drop from -52.78% to -29.006%. |
| `qwen-1.5b-Q3_K_M.gguf` | 786.00 | No | 0.1968 | 83.73% | Tiny (v1.0 warning) | Kept for education and before/after proof. Without imatrix, 1 in ~6 top tokens flips and worst confidence drop hits -96.29%. |
| `qwen-1.5b-Q3_K_M-imatrix.gguf` | 786.00 | Yes | 0.105645 | 87.647% | Tiny / Low-RAM | Much safer than uncalibrated Q3_K_M (Mean KLD cut by ~46%, worst drop reduced from -96.29% to -66.791%). Still weaker than Q4_K_M-imatrix on strict tasks. |
| `qwen-1.5b-IQ3_M-imatrix.gguf` | 740.69 | Yes | 0.137082 | 83.725% | Smallest runnable | Saves 45.31 MiB over Q3_K_M-imatrix (`llama-bench` labels it `IQ3_S mix - 3.66 bpw`). Expect higher drift (max KLD `5.393572`, worst drop `-94.450%`). |
| `qwen-1.5b-imatrix.gguf` | 3.96 | n/a | n/a | n/a | Calibration file | **NOT a chat model.** `general.type=imatrix` metadata generated from `data/calib_wiki_train.txt`. Needed only if re-running `llama-quantize --imatrix`. |

## Paired v1.1 CPU Speed and Smoke Test Results

Run on AC power (`High` scheme) with `903.0 MiB` free RAM (Discord, Brave, ProtonVPN, Antigravity, WebView2 active). Because background load shared CPU and RAM, expect wide run-to-run variance on `llama-bench` (`-dev none -ngl 0 -t 4 -p 128 -n 128 -r 3 -fa off`). Full outputs are in [benchmarks_cpu_v1_1.csv](results/benchmarks_cpu_v1_1.csv) and [smoke_test_report.md](results/smoke_test_report.md).

| Variant | Paired `pp128` (tok/s) | Paired `tg128` (tok/s) | 8-Prompt Smoke Check (`-c 512`) | Smoke Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: |
| `Q8_0` | 22.68 +/- 2.44 | 3.75 +/- 0.55 | 5/8 | 4.22 |
| `Q5_K_M` | 52.76 +/- 16.72 | 6.79 +/- 0.16 | not run | n/a |
| `Q5_K_M-imatrix` | 68.75 +/- 18.70 | 4.80 +/- 0.43 | 6/8 | 5.05 |
| `Q4_K_M` | 46.88 +/- 29.05 | 4.95 +/- 0.44 | not run | n/a |
| `Q4_K_M-imatrix` | 42.37 +/- 10.06 | 6.16 +/- 2.32 | 5/8 | 5.71 |
| `Q3_K_M` | 60.42 +/- 3.23 | 6.23 +/- 0.70 | 5/8 | 9.22 |
| `Q3_K_M-imatrix` | 56.09 +/- 38.43 | 6.23 +/- 1.68 | 5/8 | 7.25 |
| `IQ3_M-imatrix` | 52.42 +/- 10.86 | 5.78 +/- 0.67 | 5/8 | 5.88 |

Key takeaway from inspecting raw replies: every tested model ran cleanly at `-c 512 -np 1 -lm mmap --no-warmup` with zero errors. All 6 wrapped JSON inside markdown fences (valid JSON inside), and uncalibrated `Q3_K_M` was the only model that gave broken code (`range(len(items) + 1, len(items) + 2)`) on the Python bug prompt; every `-imatrix` model and `Q8_0` returned `range(len(items))`.

## v1.3 Breakthrough Builds (Multi-Domain `imatrix` + Surgical Mixed Precision)

See [docs/V1_3_BREAKTHROUGH_REPORT.md](docs/V1_3_BREAKTHROUGH_REPORT.md) for the full write-up and [metadata/DEPRECATED_MODELS.md](metadata/DEPRECATED_MODELS.md) for every saved deprecated build.

| File | Size (MiB) | Shrink vs F16 | PPL | Mean KLD | Paired CPU `tg128` | PS (/8) | Smoke (/8) | Best For |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.3-IQ3_M-embq4.gguf` | **683.31** | **76.8%** | **10.31** | **0.1357** | 7.50 +/- 0.08 | 3/8 (4/8 fenced) | **5/8** | **#1 sub-700 MiB pick:** beats `740.69 MiB` `IQ3_M-imatrix` KLD/PPL and keeps JSON `leftover: 7` intact. |
| `qwen-1.5b-v1.3-IQ3_M-embq3.gguf` | **653.75** | **77.8%** | 10.59 | 0.1634 | 8.13 +/- 0.80 | **4/8** | **5/8** | Cleanest `IndexError` explanation, `4/8` PS; JSON `leftover` slips to `8`. |
| `qwen-1.5b-v1.3-surg-iq3xxs-attnQ4.gguf` | 644.86 | 78.1% | 10.79 | 0.1888 | 9.97 +/- 0.07 | 3/8 | 4/8 | Fast surgical build crushing `Q2_K-imatrix` (`0.1888` vs `0.3196` KLD). |
| `qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf` | **527.36** | **82.1%** | 14.14 | 0.4406 | **12.29 +/- 1.22** | 3/8 | **5/8** | **Ultra-tiny breakthrough:** turns `IQ2_XS` loops into coherent `3/8` PS & `5/8` smoke; watch JSON math (`leftover: 1`) and rationale slips. |

## v1.2 Ultra-Low-Bit Compression Floor Results (698 MiB Down to 365 MiB)

In v1.2, we tested 12 additional `imatrix` builds spanning `697.81 MiB` down to `364.52 MiB` (`Q1_0`, 8.09x smaller than F16) on WikiText-2 KLD/PPL, paired CPU speed (`results/benchmarks_cpu_v1_2.csv`), and an 8-task problem-solving suite (`results/problem_solving_report.md`).

Key discovery: `Qwen2.5-1.5B-Instruct` uses tied embeddings (`[1536, 151936]`, `445.12 MiB` in F16). Standard `IQ3_M` and `IQ1_S` leave `token_embd.weight` at high precision (~153+ MiB). Trimming only `--token-embedding-type q4_K` while keeping `IQ3_M`'s transformer layers intact (`qwen-1.5b-IQ3_M-embq4-imatrix.gguf`, **683.31 MiB**) beat uncalibrated `Q3_K_M` (`786.00 MiB`) on PPL, KLD, speed, and JSON math while saving **102.69 MiB**.

| Variant | Size (MiB) | Shrink vs F16 | PPL | Mean KLD | Same Top Token | Paired v1.2 CPU `tg128` | Problem Solving (8 tasks) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `IQ3_M-imatrix` (anchor) | 740.69 | 74.9% | 10.44 | 0.137082 | 83.73% | 7.02 +/- 0.18 | 4/8 strict (5/8 fenced JSON) | Intact floor (default) |
| `IQ3_XS-imatrix` | 697.81 | 76.3% | 10.61 | 0.154898 | 87.06% | 7.25 +/- 0.18 | 3/8 strict (JSON `leftover: 1`) | Coherent; slight math slip |
| **`IQ3_M-embq4-imatrix`** | **683.31** | **76.8%** | **10.67** | **0.168369** | **82.75%** | **7.57 +/- 0.04** | **3/8 strict (4/8 fenced JSON, `leftover: 7`)** | **Sub-700 MiB champion** |
| `Q2_K-imatrix` | 644.98 | 78.1% | 12.74 | 0.319561 | 76.08% | not run | 2/8 strict | Weaker than `IQ3_XXS` |
| `IQ3_XXS-imatrix` | 637.82 | 78.4% | 11.24 | 0.242902 | 80.20% | 7.74 +/- 0.29 | 2/8 strict | Coherent; JSON math breaks |
| `IQ2_M-imatrix` | 573.22 | 80.6% | 13.18 | 0.412961 | 73.73% | 9.72 +/- 0.09 | 1/8 strict | Lowest coherent algebra (`x=7`) |
| `IQ2_XS-imatrix` | 524.84 | 82.2% | 17.25 | 0.657675 | 65.49% | not run | 0/8 | Degraded / loops |
| `target500m-imatrix` | 500.00 | 83.1% | 19.05 | 0.766631 | 62.16% | 9.49 +/- 0.07 | 1/8 strict | Auto target-size test |
| `IQ2_XS-embq4-imatrix` | 497.02 | 83.2% | 17.13 | 0.680475 | 64.71% | 10.99 +/- 0.09 | 0/8 | Degraded / loops |
| `IQ2_XXS-imatrix` | 487.35 | 83.5% | 24.34 | 1.044633 | 58.82% | not run | 0/8 | Degraded / broken JSON |
| `IQ1_M-imatrix` | 442.95 | 85.0% | 156.80 | 2.786989 | 32.75% | not run | 0/8 | Collapsed / gibberish |
| `IQ1_S-imatrix` | 416.31 | 85.9% | 491.27 | 3.918144 | 23.33% | not run | 0/8 | Collapsed / token soup |
| `Q1_0-imatrix` | 364.52 | 87.6% | 68.4B | 23.030815 | 0.59% | not run | 0/8 | Total collapse / repeated garbage |

Note: Inspecting raw replies showed `IQ3_M-embq4-imatrix` also reached `x = 35 / 5` on `algebra_linear` before hitting the 110-token cap (while passing `$20` rates, `95` sequence, `total += x` explanation + fix, and exact JSON `leftover: 7`).

Reproducible command for the sub-700 MiB champion:
```powershell
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix.gguf --token-embedding-type q4_K models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-IQ3_M-embq4-imatrix.gguf IQ3_M 4
```

## Honest Warnings About 3-Bit Models (Q3 / IQ3)

Tiny 3-bit builds shrink a 1.5B model to roughly 741 to 786 MiB, which saves space and RAM, but they do slip up more often than Q4/Q5:
- Strict JSON requests can gain extra prose or markdown fences (failing `json.loads`).
- Short math, counting, and word-limit rules break more often (note that the 1.5B base F16 model itself also struggles with some of these).
- On harder or ambiguous questions, rare tokens can swing wildly (max KLD `2.05` on `Q3_K_M-imatrix`, `5.39` on `IQ3_M-imatrix`, `5.76` on uncalibrated `Q3_K_M`).
- If you can spare ~154 MiB more disk/RAM, `qwen-1.5b-Q4_K_M-imatrix.gguf` (940.38 MiB) cuts Mean KLD by more than 3x compared to `Q3_K_M-imatrix` (`0.033238` vs `0.105645`).

## Reproducible Commands (Already Built on Disk)

### `Q8_0` (already exists in `models/` and `models_archive/`)
```powershell
llama-quantize.exe models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-Q8_0.gguf Q8_0
```

### Regenerating `results/f16_base.kld` (do NOT commit or upload this 147.80 MiB file)
```powershell
llama-perplexity.exe -m models\Qwen2.5-1.5B-Instruct-f16.gguf -f data\eval_corpus.txt -dev none -ngl 0 -t 4 -c 512 --chunks 2 --save-all-logits results\f16_base.kld
```

### Running Any Model Locally
```powershell
# Interactive picker
powershell -ExecutionPolicy Bypass -File scripts/run_model.ps1

# Direct low-RAM launch
powershell -ExecutionPolicy Bypass -File scripts/run_model.ps1 -Model qwen-1.5b-Q3_K_M-imatrix.gguf -Mode cli -LowRam

# Local OpenAI-compatible server on http://127.0.0.1:8080
powershell -ExecutionPolicy Bypass -File scripts/start_server.ps1 -Model qwen-1.5b-Q4_K_M-imatrix.gguf -LowRam
```

See [ollama/README.md](ollama/README.md) for optional Ollama templates and [docs/LM_EVAL_GUIDE.md](docs/LM_EVAL_GUIDE.md) for optional `lm-evaluation-harness` testing.
