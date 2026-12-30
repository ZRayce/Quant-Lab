---
license: apache-2.0
base_model: Qwen/Qwen2.5-1.5B-Instruct
base_model_relation: quantized
tags:
  - gguf
  - llama.cpp
  - quantization
  - imatrix
  - cpu-inference
  - qwen2.5
language:
  - en
pipeline_tag: text-generation
---

# QuantLab v2.0: Qwen2.5-1.5B-Instruct GGUF Quantizations

Locally quantized and verified GGUF builds of [`Qwen/Qwen2.5-1.5B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) produced with `llama.cpp` build `b13494` for low-RAM CPU laptops. All Q3 builds (`Q3_K_M`, `Q3_K_M-imatrix`, `IQ3_M-imatrix`) are preserved alongside `Q4_K_M-imatrix`, `Q5_K_M-imatrix`, and `Q8_0`.

## Attribution and License

- **Base model:** [`Qwen/Qwen2.5-1.5B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) (Apache 2.0 License).
- **Source F16 GGUF:** [`bartowski/Qwen2.5-1.5B-Instruct-GGUF`](https://huggingface.co/bartowski/Qwen2.5-1.5B-Instruct-GGUF) (`Qwen2.5-1.5B-Instruct-f16.gguf`).
- **Derivative weights license:** Apache 2.0 (inherits base model license).
- **Companion scripts and benchmarks:** [github.com/ZRayce/Quant-Lab](https://github.com/ZRayce/Quant-Lab) (MIT License for code and docs).

## Included Files

Sizes are exact binary MiB (`bytes / 1,048,576`) measured directly from disk. Verify SHA256 hashes against `metadata/SHA256SUMS.txt` or `metadata/MANIFEST.json`.

| File | Exact Bytes | Size (MiB) | Method | imatrix | Mean KLD vs F16 | Same Top Token | Paired CPU `tg128` (tok/s) | Smoke Check (8 prompts) |
| --- | ---: | ---: | --- | :---: | ---: | ---: | ---: | ---: |
| `qwen-1.5b-Q8_0.gguf` | 1,646,579,584 | 1,570.30 | Q8_0 | No | 0.0022 | 98.43% | 3.75 +/- 0.55 | 5/8 |
| `qwen-1.5b-Q5_K_M-imatrix.gguf` | 1,125,057,120 | 1,072.94 | Q5_K_M | Yes | 0.020264 | 94.706% | 4.80 +/- 0.43 | 6/8 |
| `qwen-1.5b-Q4_K_M-imatrix.gguf` | 986,055,264 | 940.38 | Q4_K_M | Yes | 0.033238 | 93.725% | 6.16 +/- 2.32 | 5/8 |
| `qwen-1.5b-Q3_K_M.gguf` | 824,185,216 | 786.00 | Q3_K_M | No | 0.1968 | 83.73% | 6.23 +/- 0.70 | 5/8 |
| `qwen-1.5b-Q3_K_M-imatrix.gguf` | 824,185,440 | 786.00 | Q3_K_M | Yes | 0.105645 | 87.647% | 6.23 +/- 1.68 | 5/8 |
| `qwen-1.5b-IQ3_M-imatrix.gguf` | 776,670,816 | 740.69 | IQ3_M* | Yes | 0.137082 | 83.725% | 7.02 +/- 0.18 (v1.2) | 5/8 |
| `qwen-1.5b-IQ3_XS-imatrix.gguf` | 731,705,952 | 697.81 | IQ3_XS | Yes | 0.154898 | 87.059% | 7.25 +/- 0.18 (v1.2) | n/a (3/8 PS) |
| `qwen-1.5b-IQ3_M-embq4-imatrix.gguf` | 716,504,160 | 683.31 | IQ3_M (emb=q4_K, v1.2) | Yes | 0.168369 | 82.745% | 7.57 +/- 0.04 (v1.2) | n/a (3/8 PS, 4/8 fenced) |
| `qwen-1.5b-v1.3-IQ3_M-embq4.gguf` | 716,504,160 | 683.31 | IQ3_M (emb=q4_K, v1.3) | Yes | 0.135737 | 82.157% | 7.50 +/- 0.08 (v1.3) | 5/8 (3/8 PS, 4/8 fenced) |
| `qwen-1.5b-v1.3-IQ3_M-embq3.gguf` | 685,509,216 | 653.75 | IQ3_M (emb=q3_K, v1.3) | Yes | 0.163384 | 80.392% | 8.13 +/- 0.80 (v1.3) | 5/8 (4/8 PS) |
| `qwen-1.5b-v1.3-surg-iq3xxs-attnQ4.gguf` | 676,184,160 | 644.86 | Surgical IQ3_XXS (v1.3) | Yes | 0.188781 | 82.941% | 9.97 +/- 0.07 (v1.3) | 4/8 (3/8 PS) |
| `qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf` | 552,980,064 | 527.36 | Surgical SwiGLU (v1.3) | Yes | 0.440580 | 70.588% | 12.29 +/- 1.22 (v1.3) | 5/8 (3/8 PS, 5/8 held-out) |
| `qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf` | 674,569,824 | 643.32 | IQ3_M (emb=iq3_xxs, v1.4) | Yes | 0.190140 | 77.843% | 5.67 +/- 1.14 (v1.4) | 6/8 held-out (834.7 MiB RAM) |
| `qwen-1.5b-v1.4-xray-486m.gguf` | 509,999,712 | 486.37 | X-ray super-weight (v1.4) | Yes | 0.693195 | 62.353% | 2.50 +/- 0.40* (v1.4) | 2/8 held-out (629.4 MiB RAM) |
| `qwen-1.5b-v1.5-auto-600m.gguf` | 629,145,696 | 600.00 | Auto `--target-size 600m` (v1.5) | Yes | 0.247968 | 80.000% | 3.90 +/- 0.19 (v1.5) | 12/20 deep (729.4 MiB RAM) |
| `qwen-1.5b-v1.5-auto-525m.gguf` | 550,491,744 | 524.99 | Auto `--target-size 525m` (v1.5) | Yes | 0.464025 | 70.000% | 4.71 +/- 1.15 (v1.5) | 12/20 deep (653.5 MiB RAM) |
| `qwen-1.5b-v1.5-auto-485m.gguf` | 508,552,800 | 484.99 | Auto `--target-size 485m` (v1.5) | Yes | 0.664634 | 66.275% | 4.89 +/- 0.06 (v1.5) | 4/20 deep (612.1 MiB RAM) |
| `qwen-1.5b-v1.6-auto-560m.gguf` | 587,194,464 | 559.99 | Auto `--target-size 560m` (v1.6) | Yes | 0.379307 | 75.294% | 4.07 +/- 0.49 (v1.6) | 11/20 deep, 6/8* battery |
| `qwen-1.5b-v1.6-auto-525m-no1b.gguf` | 550,497,888 | 525.00 | Auto `525m` no-1-bit (v1.6) | Yes | 0.458897 | 71.765% | 5.60 +/- 3.65 (v1.6) | 11/20 deep, 6/8 battery |
| `qwen-1.5b-v1.6-asym-495m.gguf` | 509,068,896 | 485.49 | Asymmetric SwiGLU (v1.6) | Yes | 0.659426 | 68.235% | 4.50 +/- 0.66 (v1.6) | 10/20 deep, 4/8 battery (661 MiB @4K) |
| `qwen-1.5b-v1.6-auto-400m.gguf` | 419,427,936 | 400.00 | Auto `--target-size 400m` (v1.6) | Yes | 1.323635 | 53.922% | 7.96 +/- 3.17 (v1.6) | 1/8 PS (15.12x lower PPL vs `IQ1_S`) |
| `qwen-1.5b-v1.7-inv-auto-525m.gguf` | 550,491,744 | 524.99 | GPSQ zero-byte swap (v1.7) | Yes | 0.4759 (4c) | 70.490% (4c) | n/a (6.81 srv) | -4.70% 4c KLD vs `auto-525m`; 9/20 deep |
| `qwen-1.5b-v1.7-inv-auto-485m.gguf` | 508,552,800 | 484.99 | GPSQ zero-byte swap (v1.7) | Yes | 0.6753 (4c) | 65.686% (4c) | n/a (5.48 srv) | 7/20 deep vs 4/20 (`660.6 MiB` @4K) |
| `qwen-1.5b-v1.7-inv-auto-435m.gguf` | 456,126,048 | 435.00 | GPSQ zero-byte swap (v1.7) | Yes | 1.0926 (4c) | 53.922% (4c) | n/a (4.74 srv) | -7.68% 4c KLD vs `auto-435m`; 1/8 PS |
| `qwen-1.5b-v1.8-inv-auto-650m.gguf` | 681,569,376 | 650.00 | GPSQ full swap (v1.8) | Yes | 0.1881 (4c) | 81.961% (4c) | n/a (8.27 srv) | 11/20 deep, 6/8 battery (951 MiB @4K) |
| `qwen-1.5b-v1.8-sel-525m.gguf` | 550,491,744 | 524.99 | Surgical sGPSQ (`2` `iq1_s` gates, v1.8) | Yes | 0.4679 (4c) | 69.804% (4c) | n/a (8.79 srv) | Lowest 525 MiB KLD (`-6.30%`); 5/8 battery |
| `qwen-1.5b-v1.8-sel-485m.gguf` | 508,552,800 | 484.99 | Surgical sGPSQ (`4` `iq1_s` gates, v1.8) | Yes | 0.6112 (4c) | 65.490% (4c) | n/a (9.61 srv) | **6/8 battery, 9/20 deep (`660 MiB` @4K)** |
| `qwen-1.5b-v1.8-inv-auto-400m.gguf` | 419,427,936 | 400.00 | GPSQ full swap (v1.8) | Yes | 1.3831 (4c) | 49.804% (4c) | n/a (9.95 srv) | -8.39% 4c KLD, -10.61% held-out 6c, 3/3 RAG (`577 MiB` @4K) |
| `qwen-1.5b-v1.9-no1b-485m.gguf` | 508,558,944 | 485.00 | Auto 485m no-1-bit (v1.9) | Yes | 0.7139 (6c HO) | 62.353% (6c HO) | n/a (5.32 srv) | 10/20 deep, 4/8 battery (0/3 RAG, `649 MiB` @4K) |
| `qwen-1.5b-v1.9-sel-435m.gguf` | 456,126,048 | 435.00 | Surgical sGPSQ (`10` `iq1_s` gates, v1.9) | Yes | 1.2936 (6c HO) | 51.176% (6c HO) | n/a (4.42 srv) | -11.07% held-out KLD (`z=-3.24`); research only |
| `qwen-1.5b-v2.0-onpolicy-sel-485m.gguf` | 508,552,800 | 484.99 | Surgical sGPSQ + v2.0 on-policy (`+0 B`) | Yes | 0.7146 (6c HO) | 61.373% (6c HO) | n/a (7.00 srv) | 7/20 deep, 5/8 battery (`clamp` 4/4, `3/3` RAG) |
| `qwen-1.5b-v2.0-onpolicy-sel-435m.gguf` | 456,126,048 | 435.00 | Surgical sGPSQ + v2.0 on-policy (`+0 B`) | Yes | 1.2947 (6c HO) | 50.850% (6c HO) | n/a (5.36 srv) | 6/20 deep, 2/8 battery; research only |
| `qwen-1.5b-v2.0-onpolicy-sel-400m.gguf` | 419,427,936 | 400.00 | Surgical sGPSQ + v2.0 on-policy (`+0 B`) | Yes | 1.6742 (6c HO) | 42.418% (6c HO) | n/a (5.90 srv) | 4/20 deep, 1/8 battery (`0/3` RAG); research only |

`*` `llama-bench` internally labels `qwen-1.5b-IQ3_M-imatrix.gguf` as `qwen2 1.5B IQ3_S mix - 3.66 bpw`.

## Honest Evaluation Notes

- **Hardware baseline:** Windows 11, Intel Core i5-1135G7 (4 cores / 8 threads, AVX-512 / VNNI), 8 GB RAM.
- **Benchmark flags:** `llama-bench.exe -dev none -ngl 0 -t 4 -p 128 -n 128 -r 3 -fa off`. The v1.1 paired CPU session ran on AC power (High scheme) with `903.0 MiB` free RAM due to active background apps (Discord, Brave, ProtonVPN, Antigravity, WebView2), causing wide error bars on some runs.
- **Quality drift:** `llama-perplexity.exe` against WikiText-2 (`wiki.test.raw`, `-c 512 --chunks 2`, 510 scored tokens). Standalone F16 base PPL: `9.1472 +/- 1.20340` (paired `Mean PPL(base)`: `9.048500 +/- 1.165730`).
- **Smoke test nuance:** All 6 models wrapped strict JSON replies in markdown code fences despite valid JSON inside. On the Python off-by-one bug prompt, uncalibrated `Q3_K_M` was the only model to invent broken code (`range(len(items) + 1, len(items) + 2)`); every `-imatrix` model and `Q8_0` returned `range(len(items))`.
- **Small-footprint discovery (v1.2):** `qwen-1.5b-IQ3_M-embq4-imatrix.gguf` (`683.31 MiB`) trims only the tied 152K-vocab embedding (`--token-embedding-type q4_K`), saving `57.38 MiB` vs `IQ3_M-imatrix` and beating uncalibrated `Q3_K_M` (`786.00 MiB`) on PPL (`10.67` vs `10.87`), Mean KLD (`0.1684` vs `0.1968`), and speed (`7.57 tok/s`), while keeping JSON math (`leftover: 7`), `$20` word problem, `95` sequence, and `total += x` bug explanation intact.
- **Excluded large files:** `Qwen2.5-1.5B-Instruct-f16.gguf` (upstream base) and `results/f16_base.kld` (147.80 MiB saved F16 logits) are intentionally excluded from this repo. Regenerate `f16_base.kld` locally with:
  ```powershell
  llama-perplexity.exe -m models\Qwen2.5-1.5B-Instruct-f16.gguf -f data\eval_corpus.txt -dev none -ngl 0 -t 4 -c 512 --chunks 2 --save-all-logits results\f16_base.kld
  ```

## How to Run Locally

### `llama.cpp` (CPU-safe, low-RAM example)
```powershell
llama-cli.exe -m qwen-1.5b-Q4_K_M-imatrix.gguf -dev none -ngl 0 -t 4 -fa off -c 512 -b 128 -ub 64 -lm mmap
```

### `llama-server` (OpenAI-compatible API)
```powershell
llama-server.exe -m qwen-1.5b-Q4_K_M-imatrix.gguf -dev none -ngl 0 -t 4 -fa off -c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup --host 127.0.0.1 --port 8080
```

### Ollama
Use the templates in `ollama/` from the GitHub companion repo, or create a `Modelfile` pointing to your downloaded `.gguf`:
```text
FROM ./qwen-1.5b-Q4_K_M-imatrix.gguf
PARAMETER num_gpu 0
PARAMETER num_ctx 512
PARAMETER stop "<|im_end|>"
PARAMETER stop "<|endoftext|>"
```
Then run:
```powershell
ollama create quantlab-q4-imatrix -f Modelfile
ollama run quantlab-q4-imatrix
```

## Calibration Provenance

- **Calibration note:** v1.1 and v1.2 builds used `qwen-1.5b-imatrix.gguf` (`data/calib_wiki_train.txt`); v1.3 and v1.4 builds used the leak-free 20-chunk multi-domain `qwen-1.5b-imatrix-v1.3.gguf` (`data/calib_multidomain_v1_3.txt`, `--parse-special --process-output`).
- **`*` v1.4 late-session throttling note:** `v1.4-xray-486m` dropped to `2.50 +/- 0.40 tok/s` (`pp128 25.39`) during the tail of the 17m41s `llama-bench` session, whereas it averaged `7.83 tok/s` during `llama-server` problem-solving evaluation.
