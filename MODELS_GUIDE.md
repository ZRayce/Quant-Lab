# QuantLab v2.0 Models Guide

Complete plain-English guide to all 87 verified files (see [docs/QUANTLAB_V2_0_PAPER.md](docs/QUANTLAB_V2_0_PAPER.md) for the full research paper and [BREAKTHROUGH.md](BREAKTHROUGH.md) for surgical sGPSQ).

Plain-English guide to every `.gguf` file saved in this project (`Qwen2.5-1.5B-Instruct`, base license Apache 2.0).

## Quick Picks

- **Best everyday quality (4 to 8 GB RAM laptops):** `qwen-1.5b-Q5_K_M-imatrix.gguf` (1,072.94 MiB)
- **Best under-1-GiB all-rounder (`8/8` usability battery):** `qwen-1.5b-Q4_K_M-imatrix.gguf` (940.38 MiB, `998.9 MiB` @ 512 / `1,230.6 MiB` @ 4K `q8_0`, `15/20` deep eval)
- **Best sub-700 MiB (ties `Q4_K_M-imatrix` on 20 prompts):** `qwen-1.5b-v1.3-IQ3_M-embq4.gguf` (**683.31 MiB**, `978.8 MiB` @ 512 / `1,044.0 MiB` @ 4K `q8_0`, **`15/20` deep eval**, `6/8` sandboxed battery)
- **Best sub-650 MiB daily-usable champion (`7/8` battery, < 900 MiB @ 4K!):** `qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf` (**643.32 MiB**, `834.7 MiB` @ 512 / **`883.0 MiB` @ 4K `q8_0`**, **`14/20` deep eval**, `7/8` battery incl. exec Python & 3-fact RAG)
- **Best ultra-tiny usable champion (`6/8` battery, ~700 MiB @ 4K!):** `qwen-1.5b-v1.5-auto-525m.gguf` (**524.99 MiB**, `653.3 MiB` @ 512 / **`701.3 MiB` @ 4K `q8_0`**, **`12/20` deep eval**, `6/8` battery)
- **Best sub-500 MiB usable CHAMPION (v1.8 Surgical sGPSQ, `6/8` battery, `9/20` deep!):** `qwen-1.5b-v1.8-sel-485m.gguf` (**484.99 MiB**, `613.0 MiB` @ 512 / **`660.1 MiB` @ 4K `q8_0`**, `-11.10%` 4c KLD vs default `z = -2.24`, passes 3-turn memory + tool call + bullets + **`exec_code_dedupe` 3/3** + `uniq_4gram = 1.000` + 3-fact 1.5K RAG!)
- **Best 525 MiB KLD (v1.8 Surgical sGPSQ):** `qwen-1.5b-v1.8-sel-525m.gguf` (**524.99 MiB**, `700.9 MiB` @ 4K `q8_0`, 4c KLD **`0.4679`** beating default `0.4993`, full-swap `0.4759`, and no-1bit `0.4732`; note `v1.5-auto-525m` still leads greedy `n=20`: `12/20` vs `8/20`)
- **Best 650 MiB GPSQ:** `qwen-1.5b-v1.8-inv-auto-650m.gguf` (**650.00 MiB**, `951.0 MiB` @ 4K `q8_0`, 4c KLD `0.1881`, `11/20` deep, `6/8` battery incl. `clamp` 4/4 + `dedupe` 3/3 + 3/3 RAG)
- **Best 400 MiB RAG-only record (`7.38x` shrink):** `qwen-1.5b-v1.8-inv-auto-400m.gguf` (**400.00 MiB**, `576.9 MiB` @ 4K `q8_0`, 4c PPL **`36.97`** vs `40.34`, `-8.39%` KLD `z = -2.22`; still recalls 3-fact 1.5K RAG, breaks on math/code/loops)
- **Previous sub-500 MiB chat/RAG pick (`10/20` deep):** `qwen-1.5b-v1.6-asym-495m.gguf` (**485.49 MiB**, `613.6 MiB` @ 512 / **`661.4 MiB` @ 4K `q8_0`**, `4/8` battery)
- **Best 435 MiB extreme record (GPSQ zero-byte swap):** `qwen-1.5b-v1.7-inv-auto-435m.gguf` (**435.00 MiB**, 4-chunk PPL `26.34` vs `29.20`, KLD `1.0926` vs `1.1835`, `1/8` PS `comb=36`; research only)
- **Best 485 MiB GPSQ zero-byte upgrade over `auto-485m`:** `qwen-1.5b-v1.7-inv-auto-485m.gguf` (**484.99 MiB**, `660.6 MiB` @ 4K, beats `auto-485m` on 4-chunk KLD/PPL/top-1, PS `1/8` vs `0/8`, deep `7/20` vs `4/20`, passes memory/bullets/RAG)
- **Smallest non-soup research record (7.38x shrink):** `qwen-1.5b-v1.6-auto-400m.gguf` (**400.00 MiB**, PPL `32.50` vs `IQ1_S` `491.27`, `1/8` PS)
- **Smallest K-quant worth running on tight RAM:** `qwen-1.5b-Q3_K_M-imatrix.gguf` (786.00 MiB)
- **Closest match to F16:** `qwen-1.5b-Q8_0.gguf` (1,570.30 MiB)

Tip: To force raw fence-free JSON from any tiny model running on `llama-server`, use [scripts/chat_structured.py](scripts/chat_structured.py). For 2K to 4K context on low RAM, pass `-KvQuant` (`-ctk q8_0 -ctv q8_0 -fa on`); avoid `q4_0` KV cache on CPU (it emits garbage).

## Honest Memory Reality Check (Including "1 GB RAM" Devices)

- In v1.4, we measured **actual Windows peak process RAM** (`PeakWorkingSet64` under `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`):
  - `Q4_K_M-imatrix` (`940.38 MiB` file): **`1,328.1 MiB`** peak RAM
  - `v1.3-IQ3_M-embq4` (`683.31 MiB` file): **`999.4 MiB`** peak RAM
  - `v1.3-IQ3_M-embq3` (`653.75 MiB` file): **`845.0 MiB`** peak RAM
  - `v1.4-IQ3_M-embiq3xxs` (`643.32 MiB` file): **`834.7 MiB`** peak RAM
  - `v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB` file): **`655.2 MiB`** peak RAM
  - `v1.4-xray-486m` (`486.37 MiB` file): **`629.4 MiB`** peak RAM
- Exact F16 KV cache math for `Qwen2.5-1.5B` (28 layers, 2 KV heads, head dimension 128, 2 bytes each for K and V) is `28 * 2 * 2 * 128 * 2 = 28,672 bytes/token` (28 KiB/token):
  - `-c 512` (`-LowRam` mode): **14 MiB** KV cache
  - `-c 2048` (default laptop mode): **56 MiB** KV cache
- On top of weights + KV cache, `llama.cpp` needs compute scratch buffers and your operating system needs memory too.
- **What this means honestly:**
  - With **1 GB of free RAM** (for example a 2 GB to 4 GB Linux box, or an 8 GB Windows laptop with heavy apps open), `v1.4-IQ3_M-embiq3xxs` (`834.7 MiB`), `v1.3-IQ3_M-embq3` (`845.0 MiB`), and `v1.3-surg-swiglu-d2s-g2xs` (`655.2 MiB`) all fit inside 1,024 MiB under `-LowRam` (`-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`).
  - On a machine with only **1 GB of total system RAM**, Windows (or a desktop Linux OS) leaves much less than 655 MiB free. It will either swap heavily or fail to allocate. For true 1 GB total RAM hardware, pick a smaller base model (such as a 0.5B model) rather than a 1.5B model.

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

Run on AC power (`High` scheme) with `903.0 MiB` free RAM (Discord, Brave, ProtonVPN, Antigravity, WebView2 active). Because background load shared CPU and RAM, expect wide run-to-run variance on `llama-bench` (`-dev none -ngl 0 -t 4 -p 128 -n 128 -r 3 -fa off`). Full outputs are in [benchmarks_cpu_v1_1.csv](results/data/benchmarks_cpu_v1_1.csv) and [smoke_test_report.md](results/reports/smoke_test_report.md).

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

## v2.0 On-Policy Self-Calibration Check (`Q8_0` Proxy, `+0` B)

See [results/data/v2_0_onpolicy_holdout_6chunk.csv](results/data/v2_0_onpolicy_holdout_6chunk.csv) (`1,530` held-out tokens). Statistically tied `v1.3` multi-domain `imatrix` (`|z| <= 0.49`).

| File | Size (MiB) | RAM @ 4K `q8_0` | Held-Out 6c KLD | Deep (/20) | Battery (/8) | Verdict |
| --- | ---: | ---: | ---: | :---: | :---: | --- |
| `qwen-1.5b-v2.0-onpolicy-sel-485m.gguf` | 484.99 | 661.0 MiB | 0.7146 (`-0.69%`, `z=-0.15`) | 7/20 | 5/8 | Passes `clamp` 4/4 + 3/3 RAG; `v1.8-sel-485m` still leads (`6/8`, `9/20`) |
| `qwen-1.5b-v2.0-onpolicy-sel-435m.gguf` | 435.00 | 615.3 MiB | 1.2947 (`+0.08%`, `z=+0.02`) | 6/20 | 2/8 | Lifted deep `4->6/20` & battery `1->2/8`; still below usable chat |
| `qwen-1.5b-v2.0-onpolicy-sel-400m.gguf` | 400.00 | 518.8 MiB | 1.6742 (`+1.60%`, `z=+0.49`) | 4/20 | 1/8 | Lifted deep `2->4/20` & memory; lost `3/3` RAG vs `v1.8-inv-auto-400m` |

## v1.9 Held-Out Replication (`1,530` Unseen Tokens) & Global No-1-Bit Check

See [BREAKTHROUGH.md](BREAKTHROUGH.md) and [results/data/v1_9_holdout_6chunk.csv](results/data/v1_9_holdout_6chunk.csv).

| File | Size (MiB) | RAM @ 4K `q8_0` | Held-Out 6c PPL | Held-Out 6c KLD | Top-1 | Deep (/20) | Battery (/8) | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | :---: | :---: | --- |
| `qwen-1.5b-v1.9-no1b-485m.gguf` | 485.00 | 649.0 MiB | 17.10 | **0.7139** | 62.35% | **10/20** | 4/8 | Ties `sel-485m` KLD (`0.17` sigma, `+6 KiB`); fails 4K RAG (`0/3`) & tool call |
| **`qwen-1.5b-v1.9-sel-435m.gguf`** | **435.00** | 615.6 MiB | **30.45** | **1.2936** | 51.18% | 4/20 | 1/8 | **435 MiB record (`-11.07%` held-out KLD, `z=-3.24`, `+0 B`); research only** |

*(Also verified: `qwen-1.5b-v1.9-sel-400m.gguf` is bit-for-bit SHA256-identical to `qwen-1.5b-v1.8-inv-auto-400m.gguf` because all 13 `gate < up` pairs in `v1.6-auto-400m` are `iq1_s` pairs.)*

## v1.8 Surgical sGPSQ (`--gate-types iq1_s`) & Sub-400 MiB Frontier

See [BREAKTHROUGH.md](BREAKTHROUGH.md) and [results/data/v1_8_4chunk_verify.csv](results/data/v1_8_4chunk_verify.csv) (`1,020` scored tokens).

| File | Size (MiB) | RAM @ 4K `q8_0` | 4c PPL | 4c KLD | Top-1 | Deep (/20) | Battery (/8) | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | :---: | :---: | --- |
| **`qwen-1.5b-v1.8-sel-485m.gguf`** | **484.99** | **660.1 MiB** | **16.59** | **0.6112** | **65.49%** | **9/20** | **6/8** | **Sub-500 MiB CHAMPION (`4` `iq1_s` gates flipped, `+0 B`, `dedupe` 3/3 + 3/3 RAG)** |
| `qwen-1.5b-v1.8-sel-525m.gguf` | 524.99 | 700.9 MiB | 14.49 | **0.4679** | 69.80% | 8/20 | 5/8 | Lowest 525 MiB KLD (`2` `iq1_s` gates flipped, `+0 B`) |
| `qwen-1.5b-v1.8-inv-auto-650m.gguf` | 650.00 | 951.0 MiB | 10.95 | 0.1881 | 81.96% | 11/20 | 6/8 | Clamp 4/4, dedupe 3/3, 3/3 RAG; `port: 9` slip on multi-turn |
| `qwen-1.5b-v1.8-inv-auto-400m.gguf` | 400.00 | 576.9 MiB | 36.97 | 1.3831 | 49.80% | 2/20 | 1/8 | **400 MiB RAG-only record** (`-8.39%` KLD, 3/3 1.5K RAG; breaks on math/code) |

*(Deprecated sub-400 MiB experiments `391m`, `380m`, `368m`, `335m` are preserved in `models_archive/deprecated/` and indexed in [metadata/DEPRECATED_MODELS.md](metadata/DEPRECATED_MODELS.md).)*

## v1.7 Gate-Priority SwiGLU Quantization (GPSQ, Zero Extra Bytes)

See [docs/V1_7_GPSQ_BREAKTHROUGH.md](docs/V1_7_GPSQ_BREAKTHROUGH.md) and reusable CLI [scripts/gpsq_swap.py](scripts/gpsq_swap.py). All numbers below are from the independent **4-chunk (`1,020` scored tokens)** check in [results/data/v1_7_gpsq_4chunk_verify.csv](results/data/v1_7_gpsq_4chunk_verify.csv).

| File | Size (MiB) | RAM @ 4K `q8_0` | 4c PPL | 4c KLD | 4c Top-1 | Deep (/20) | Battery (/8) | Status / Note |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.7-inv-auto-525m.gguf` | 524.99 | 699.8 MiB | **14.47** | **0.4759** | **70.49%** | 9/20 | 5/8 | Beats `auto-525m` on all 3 4c WikiText metrics (`+0 B`); `auto-525m` leads greedy `n=20` (`12/20`) |
| `qwen-1.5b-v1.7-inv-asym-495m.gguf` | 485.49 | 650.9 MiB | 18.19 | **0.6613** | **65.29%** | 5/20 | 4/8 | `-1.01%` 4c KLD vs `asym-495m` (`+0 B`); `asym-495m` leads `n=20` (`10/20`) |
| **`qwen-1.5b-v1.7-inv-auto-485m.gguf`** | **484.99** | **660.6 MiB** | **18.21** | **0.6753** | **65.69%** | **7/20** | **4/8** | **Clean win over `auto-485m`** (4c KLD/PPL/Top-1, PS `1/8`, deep `7/20` vs `4/20`) |
| **`qwen-1.5b-v1.7-ctrl-u1s-g2s-d2s.gguf`** | **475.36** | **651.6 MiB** | **20.56** | **0.7826** | **62.65%** | **9/20** | 2/8 | Exact 3-way causal proof winner (`-15.34%` KLD, `-3.33 sigma` vs `gate=iq1_s`) |
| **`qwen-1.5b-v1.7-inv-auto-435m.gguf`** | **435.00** | n/a | **26.34** | **1.0926** | **53.92%** | n/a | n/a | **Best 435 MiB build** (`-7.68%` 4c KLD, `-9.79%` PPL vs `auto-435m`, `1/8` PS) |

## v1.6 Asymmetric SwiGLU, 400 MiB Record & Real-World Usability Battery

See [docs/V1_6_USABILITY_REPORT.md](docs/V1_6_USABILITY_REPORT.md), [results/reports/v1_6_deep_eval_report.md](results/reports/v1_6_deep_eval_report.md), and [results/reports/v1_6_usability_battery_report.md](results/reports/v1_6_usability_battery_report.md).

| File | Size (MiB) | RAM @ 4K `q8_0` | PPL | Mean KLD | Deep (/20) | Battery (/8) | Status / Best For |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.6-auto-650m.gguf` | 650.00 | n/a | 10.78 | 0.1843 | 10/20 | n/a | Deprecated (`4/8` PS, trailed `embiq3xxs` `14/20`) |
| `qwen-1.5b-v1.6-auto-560m.gguf` | 559.99 | 735.9 MiB | 12.76 | 0.3793 | 11/20 | 6/8* | Mid-500 MiB (`4/8` PS) |
| `qwen-1.5b-v1.6-auto-525m-no1b.gguf` | 525.00 | 701.0 MiB | 13.58 | 0.4589 | 11/20 | 6/8 | No-1-bit ablation (`-1.11%` KLD vs `auto-525m`) |
| `qwen-1.5b-v1.6-auto-505m.gguf` | 504.99 | n/a | 14.95 | 0.5626 | 8/20 | n/a | Deprecated cliff midpoint |
| **`qwen-1.5b-v1.6-asym-495m.gguf`** | **485.49** | **661.4 MiB** | **17.09** | **0.6594** | **10/20** | **4/8** | **#1 sub-500 MiB!** Beats `auto-485m` everywhere (chat/RAG, not code) |
| `qwen-1.5b-v1.6-auto-460m.gguf` | 459.99 | n/a | 21.65 | 0.8709 | n/a | n/a | 460 MiB midpoint (`explains+fixes` bug, `1/8` PS) |
| **`qwen-1.5b-v1.6-auto-400m.gguf`** | **400.00** | n/a | **32.50** | **1.3236** | n/a | n/a | **400 MiB record** (`15.12x` lower PPL vs `IQ1_S`, `1/8` PS) |

`*` `v1.6-auto-560m` (and `v1.3-IQ3_M-embq4`) wrote valid `is_palindrome()` logic using `import string`/`import re`, rejected only by the no-import AST sandbox.

## v1.5 Auto-Pareto, Deep 20-Prompt Eval & 4K KV-Cache Results

See [docs/V1_5_BREAKTHROUGH_REPORT.md](docs/V1_5_BREAKTHROUGH_REPORT.md), [results/reports/v1_5_deep_eval_report.md](results/reports/v1_5_deep_eval_report.md), and [results/reports/v1_5_kvcache_report.md](results/reports/v1_5_kvcache_report.md).

| File | Size (MiB) | Deep Eval Peak RAM (MiB) | PPL | Mean KLD | Deep Eval (/20) | Status / Best For |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-Q4_K_M-imatrix.gguf` | 940.38 | 1,122.5 | 9.33 | 0.0332 | **15/20** | Reference under-1-GiB anchor |
| `qwen-1.5b-v1.3-IQ3_M-embq4.gguf` | 683.31 | 998.6 | 10.31 | 0.1357 | **15/20** | Ties `Q4_K_M-imatrix` at 257 MiB smaller |
| `qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf` | 643.32 | 833.4 | 10.84 | 0.1901 | **14/20** | Daily-usable sub-650 MiB (`797.0 MiB` @ 4K `q8_0` KV) |
| `qwen-1.5b-v1.5-auto-600m.gguf` | 600.00 | 729.4 | 11.52 | 0.2480 | **12/20** | `-14.47%` KLD vs v1.3 `605 MiB`, `3/8` PS |
| **`qwen-1.5b-v1.5-auto-525m.gguf`** | **524.99** | **653.5** | **13.53** | **0.4640** | **12/20** | **#1 ultra-tiny champion** (ties 600 MiB, beats `d2s-g2xs`!) |
| `qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf` | 527.36 | 606.4 | 14.14 | 0.4406 | 10/20 | Fast manual SwiGLU baseline (`8.26 tok/s` server) |
| `qwen-1.5b-v1.5-swiglu-517m.gguf` | 513.85 | 640.7 | 14.47 | 0.4735 | 9/20 | Deprecated ablation (`Tokyo -> Tokio`) |
| `qwen-1.5b-v1.5-auto-485m.gguf` | 484.99 | 612.1 | 17.39 | 0.6646 | 4/20 | Sub-500 MiB KLD record (`-36.38%` vs `IQ2_XXS`; research) |
| `qwen-1.5b-v1.5-auto-435m.gguf` | 435.00 | n/a | 24.89 | 1.0679 | n/a | Extreme proof-of-physics (`6.30x` lower PPL vs `IQ1_M`) |

## v1.4 X-Ray Super-Weight, Pruning & Measured Peak RAM Results

See [docs/V1_4_XRAY_REPORT.md](docs/V1_4_XRAY_REPORT.md) for the full write-up, `llama-imatrix --show-statistics` outlier profile, negative ablations at `527-581 MiB`, and [results/reports/v1_4_usability_report.md](results/reports/v1_4_usability_report.md) for raw held-out replies. Peak RAM is actual Windows `PeakWorkingSet64` at `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`.

| File | Size (MiB) | Peak RAM (MiB) | PPL | Mean KLD | Held-Out (/8) | Grammar JSON | Status / Best For |
| --- | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| `qwen-1.5b-Q4_K_M-imatrix.gguf` | 940.38 | 1,328.1 | 9.33 | 0.0332 | 5/8 | PASS | Reference under-1-GiB anchor |
| `qwen-1.5b-v1.3-IQ3_M-embq4.gguf` | 683.31 | 999.4 | 10.31 | 0.1357 | 4/8 | PASS | #1 sub-700 MiB KLD/PPL champion |
| `qwen-1.5b-v1.3-IQ3_M-embq3.gguf` | 653.75 | 845.0 | 10.59 | 0.1634 | 5/8 | PASS | `4/8` PS, `5/8` smoke, under 850 MiB RAM |
| **`qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf`** | **643.32** | **834.7** | **10.84** | **0.1901** | **6/8** | **PASS** | **#1 sub-650 MiB & held-out pick** (`leftover: 7`, `total_usd: 41`) |
| `qwen-1.5b-v1.4-prune-blk9.gguf` | 634.21 | n/a | 11.10 | 0.2395 | n/a | n/a | Deprecated (27 layers, worst drop `-74.95%`, JSON slips) |
| `qwen-1.5b-v1.4-xray-581m.gguf` | 581.30 | n/a | 12.73 | 0.3409 | n/a | n/a | Deprecated ablation (`+4.68%` KLD vs v1.3 `iq2s`) |
| `qwen-1.5b-v1.4-xray-527m.gguf` | 527.47 | n/a | 16.03 | 0.5908 | n/a | n/a | Deprecated ablation (`+34.09%` KLD vs v1.3 `d2s-g2xs`) |
| `qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf` | 527.36 | 655.2 | 14.14 | 0.4406 | 5/8 | FAIL (math) | Ultra-tiny coherent build (`total_usd: 19`, valid raw JSON) |
| `qwen-1.5b-v1.4-xray-486m.gguf` | 486.37 | 629.4 | 16.95 | 0.6932 | 2/8 | FAIL (math) | Sub-500 MiB research build (`-33.64%` KLD vs `IQ2_XXS`) |
| `qwen-1.5b-v1.4-xray-436m.gguf` | 435.88 | n/a | 27.10 | 1.1304 | n/a | n/a | Extreme proof-of-physics (`-59.44%` KLD vs `IQ1_M`, `0/8` PS) |

## v1.3 Breakthrough Builds (Multi-Domain `imatrix` + Surgical Mixed Precision)

See [docs/V1_3_BREAKTHROUGH_REPORT.md](docs/V1_3_BREAKTHROUGH_REPORT.md) for the full write-up and [metadata/DEPRECATED_MODELS.md](metadata/DEPRECATED_MODELS.md) for every saved deprecated build.

| File | Size (MiB) | Shrink vs F16 | PPL | Mean KLD | Paired CPU `tg128` | PS (/8) | Smoke (/8) | Best For |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.3-IQ3_M-embq4.gguf` | **683.31** | **76.8%** | **10.31** | **0.1357** | 7.50 +/- 0.08 | 3/8 (4/8 fenced) | **5/8** | **#1 sub-700 MiB pick:** beats `740.69 MiB` `IQ3_M-imatrix` KLD/PPL and keeps JSON `leftover: 7` intact. |
| `qwen-1.5b-v1.3-IQ3_M-embq3.gguf` | **653.75** | **77.8%** | 10.59 | 0.1634 | 8.13 +/- 0.80 | **4/8** | **5/8** | Cleanest `IndexError` explanation, `4/8` PS; JSON `leftover` slips to `8`. |
| `qwen-1.5b-v1.3-surg-iq3xxs-attnQ4.gguf` | 644.86 | 78.1% | 10.79 | 0.1888 | 9.97 +/- 0.07 | 3/8 | 4/8 | Fast surgical build crushing `Q2_K-imatrix` (`0.1888` vs `0.3196` KLD). |
| `qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf` | **527.36** | **82.1%** | 14.14 | 0.4406 | **12.29 +/- 1.22** | 3/8 | **5/8** | **Ultra-tiny breakthrough:** turns `IQ2_XS` loops into coherent `3/8` PS & `5/8` smoke; watch JSON math (`leftover: 1`) and rationale slips. |

## v1.2 Ultra-Low-Bit Compression Floor Results (698 MiB Down to 365 MiB)

In v1.2, we tested 12 additional `imatrix` builds spanning `697.81 MiB` down to `364.52 MiB` (`Q1_0`, 8.09x smaller than F16) on WikiText-2 KLD/PPL, paired CPU speed (`results/data/benchmarks_cpu_v1_2.csv`), and an 8-task problem-solving suite (`results/reports/problem_solving_report.md`).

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
