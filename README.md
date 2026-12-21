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

## Repository Layout
- `METHODOLOGY.md`: Quantization math, runtime constraints, and evaluation rules.
- `scripts/quant_math.py`: From-scratch symmetric INT8 and INT4 quantizer (Python stdlib).
- `scripts/benchmark.py`: Automated CPU vs Vulkan `llama-bench` runner (`-r 3`).
- `scripts/eval_quality.py`: Loopback `llama-server` 10-prompt deterministic smoke test.
- `results/`: Raw CSV and JSON outputs (`.kld` logits excluded via `.gitignore`).
- `models/` and `data/`: Local-only model weights and test corpus (gitignored).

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
Released under the [MIT License](LICENSE).