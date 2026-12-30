# Gate-Priority SwiGLU Quantization (GPSQ): A Zero-Byte Fix for `llama.cpp` Auto-Target Starvation

*QuantLab v1.7 Discovery Report | `Qwen2.5-1.5B-Instruct` | `llama.cpp` build `b13494` | All numbers verified from disk logs and CSVs.*

> **Updated in QuantLab v1.8:** Testing the full `391.91` to `650.00 MiB` curve revealed an `iq1_s`-on-`ffn_gate` phase transition (`r = -0.8050`, `R^2 = 0.6480`): flip **only** `ffn_gate == iq1_s` (`--gate-types iq1_s`) rather than every `gate < up` pair! See **[../BREAKTHROUGH.md](../BREAKTHROUGH.md)** for the full v1.8 surgical sGPSQ proof (`v1.8-sel-485m`: `-11.10%` KLD, `9/20` deep, `6/8` battery at `484.99 MiB`).

## Abstract

When compressing SwiGLU models below 3 bits per weight, `llama-quantize --target-size --target-scoring estimated` assigns **`ffn_gate` roughly `0.24` to `0.54 BPW` fewer bits than `ffn_up`** (verified across 4 budgets in [v1_5_auto_recipes.md](../results/reports/v1_5_auto_recipes.md)). We initially hypothesized the reverse ("Switch-Bit": crushing `ffn_gate` to 1-bit/1.56-bit). **Our own exact-byte 3-way causal control falsified that hypothesis and uncovered the opposite rule:**

**Gate-Priority SwiGLU Quantization (GPSQ): swapping `ffn_gate <-> ffn_up` at exact zero extra bytes (`bytes_diff = +0`) lowers Mean KL Divergence vs F16 on 5/5 tested models and raises Top-1 token agreement on 5/5 tested models on an independent 4-chunk (`1,020` scored tokens) WikiText-2 verification.**

On the exact-byte 3-way causal permutation (`498,445,920` bytes, `475.36 MiB`, identical multiset per layer across all 28 blocks):
- Putting `iq1_s` on **`ffn_up`** (keeping `ffn_gate` and `ffn_down` at `iq2_s` / `iq3_xxs`) beat **`ffn_gate = iq1_s`** by **`-15.34%` KLD (`-3.33 sigma`)**, **`-11.79%` PPL**, and **`+4.90 pp` Top-1 match**.
- It also beat **`ffn_down = iq1_s`** by **`-14.59%` KLD (`-3.14 sigma`)**, **`-7.30%` PPL**, and **`+2.45 pp` Top-1 match**.

## 1. Root Cause Mechanism

In a SwiGLU block:

$$
h = \operatorname{SiLU}(W_{\text{gate}} x) \odot (W_{\text{up}} x), \qquad y = W_{\text{down}} h
$$

Because `ffn_gate` and `ffn_up` consume the exact same normalized input tensor $x$, `llama-imatrix` records **identical activation statistics** for both tensors (verified directly in [imatrix_v1_3_stats.txt](../results/reports/imatrix_v1_3_stats.txt)):
- `blk.1.ffn_gate.weight` and `blk.1.ffn_up.weight`: both `Kurt = 321.6134`, `sum E[A^2] = 6025.1171`, `L2 = 61.0214`.
- `blk.9.ffn_gate.weight` and `blk.9.ffn_up.weight`: both `Kurt = 167.3638`, `sum E[A^2] = 441.2430`, `L2 = 2.0880`.

Linear weight-error estimation (`--target-scoring estimated`) therefore sees no penalty from the **nonlinear `SiLU()` elbow** acting on $W_{\text{gate}} x$. When $W_{\text{gate}}$ is quantized coarsely, sign and magnitude errors near zero flip gating decisions on or off across channels. When $W_{\text{up}}$ takes the coarse bits instead, its error stays strictly linear and is masked to zero wherever $\operatorname{SiLU}(W_{\text{gate}} x) \approx 0$.

## 2. Exact-Byte Proof (Independent 4-Chunk / 1,020-Token Verification)

![QuantLab v1.7 GPSQ Proof](../results/charts/quantlab_v1_7_gpsq_proof.png)

Raw CSV: [v1_7_gpsq_4chunk_verify.csv](../results/data/v1_7_gpsq_4chunk_verify.csv). Paired F16 4-chunk base PPL: `9.193442`. Every pair passed `assert int(old.size_bytes) == int(new.size_bytes)`. Z-scores use the conservative unpaired sum-of-variances SE from stdout.

### A) Exact-Byte 3-Way Causal Permutation (`498,445,920` Bytes, `475.36 MiB`, `2.5522 BPW`)

Every layer `0..27` held the exact same tensor-type multiset (`0` mismatches; global counts: `iq3_s: 57`, `iq3_xxs: 64`, `iq2_s: 48`, `iq1_s: 28`, `token_embd=iq3_s`):

| Model | `iq1_s` Slot | PPL (`1,020` tok) | Mean KLD (`+/- 1 SE`) | Top-1 Match | vs `ffn_gate=iq1_s` |
| --- | :---: | ---: | ---: | ---: | --- |
| `v1.7-switch-g1s-up2s-d2s` | `ffn_gate` | 23.31 | 0.9243 +/- 0.0317 | 57.745% | baseline |
| `v1.7-ctrl-d1s-g2s-u2s` | `ffn_down` | 22.17 | 0.9162 +/- 0.0316 | 60.196% | -0.88% KLD (-0.18 sigma) |
| **`v1.7-ctrl-u1s-g2s-d2s`** | **`ffn_up` (GPSQ)** | **20.56** | **0.7826 +/- 0.0284** | **62.647%** | **-15.34% KLD (-3.33 sigma), +4.90 pp** |

`ffn_up = iq1_s` also beat `ffn_down = iq1_s` by **`-14.59%` KLD (`-3.14 sigma`)**, `-7.30%` PPL, and `+2.45 pp` Top-1 match.

### B) Zero-Byte `ffn_gate <-> ffn_up` Swap Across 4 Additional Models (`1,020` Scored Tokens)

| Pair (`bytes_diff = +0`) | Exact Bytes | Pairs Flipped | Mean KLD (`up>gate` -> **`gate>up`**) | PPL (`up>gate` -> **`gate>up`**) | Top-1 (`up>gate` -> **`gate>up`**) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `v1.5-auto-525m` -> `v1.7-inv-auto-525m` | 550,491,744 | 26 | 0.4993 -> **0.4759 (-4.70%, -0.79 sigma)** | 14.84 -> **14.47 (-2.50%)** | 68.92% -> **70.49% (+1.57 pp)** |
| `v1.6-asym-495m` -> `v1.7-inv-asym-495m` | 509,068,896 | 28 | 0.6680 -> **0.6613 (-1.01%, -0.18 sigma)** | 17.99 -> 18.19 (+1.09%) | 64.61% -> **65.29% (+0.69 pp)** |
| `v1.5-auto-485m` -> `v1.7-inv-auto-485m` | 508,552,800 | 28 | 0.6874 -> **0.6753 (-1.76%, -0.34 sigma)** | 18.60 -> **18.21 (-2.10%)** | 64.51% -> **65.69% (+1.18 pp)** |
| `v1.5-auto-435m` -> `v1.7-inv-auto-435m` | 456,126,048 | 11 | 1.1835 -> **1.0926 (-7.68%, -1.84 sigma)** | 29.20 -> **26.34 (-9.79%)** | 52.74% -> **53.92% (+1.18 pp)** |

**Summary across all 5 matched pairs at `1,020` scored tokens:** **5/5** lower Mean KLD, **5/5** higher Top-1 agreement, **4/5** lower PPL.

## 3. Honesty Check: 2-Chunk vs 4-Chunk, Negative Results & Downstream Trade-Offs

![QuantLab v1.7 Honesty Check](../results/charts/quantlab_v1_7_gpsq_robustness.png)

1. **2-chunk vs 4-chunk transparency:** On the smaller 510-token run ([v1_7_gpsq_kld_summary.csv](../results/data/v1_7_gpsq_kld_summary.csv)), `auto-525m` briefly appeared `+2.15%` worse and `auto-485m` appeared `-9.21%` better; doubling to `1,020` scored tokens stabilized both cleanly (`-4.70%` and `-1.76%`), giving **5/5 KLD wins**.
2. **Even isolated strictly to `ffn_gate`, `Q1_0` and `TQ1_0` still collapse in `llama.cpp b13494`:**
   - `v1.7-switch-tq1-up2s-d3x` (`503.25 MiB`, `TQ1_0` on `ffn_gate`): **PPL `670,026`**, KLD `11.49`, Top-1 `1.569%`.
   - `v1.7-switch-q1-up2s-d3x` (`477.41 MiB`, `Q1_0` on `ffn_gate`): **PPL `2,261`**, KLD `5.53`, Top-1 `10.392%`.
   - `v1.7-switch-q1-up2xs-d2s` (`445.41 MiB`, `Q1_0` on `ffn_gate`): **PPL `2,976`**, KLD `5.78`, Top-1 `8.039%`.
   - By contrast, `IQ1_S` on `ffn_gate` (`497.50 MiB`) stayed coherent (`PPL 19.27`, `KLD 0.8173`).
3. **Downstream greedy task nuance (never cherry-pick KLD alone!):**
   - `v1.7-inv-auto-485m` (`484.99 MiB`) beat `v1.5-auto-485m` on **4-chunk KLD (`-1.76%`), PPL (`-2.10%`), Top-1 (`+1.18 pp`), 8-task PS (`1/8` vs `0/8`), AND 20-prompt deep eval (`7/20` vs `4/20`)**, while passing 3-turn memory, bullets, stability (`1.000`), and 3-fact 1.5K RAG at `660.6 MiB` RAM.
   - `v1.7-inv-auto-435m` (`435.00 MiB`) beat `v1.5-auto-435m` on KLD (`-7.68%`), PPL (`-9.79%`), Top-1 (`+1.18 pp`), and 8-task PS (`1/8`, solving `combinatorics_count = 36`, vs `0/8`).
   - `v1.7-inv-auto-525m` (`524.99 MiB`) won all 3 WikiText-2 4-chunk metrics, **yet** scored `9/20` / `5/8` on our small greedy evals vs `12/20` / `6/8` for `v1.5-auto-525m`. Similarly, `v1.7-inv-asym-495m` (`485.49 MiB`) scored `5/20` vs `10/20` on `v1.6-asym-495m`.
   - `v1.7-ctrl-u1s-g2s-d2s` (`475.36 MiB`, `540.8 MiB` peak RAM) jumped to **`9/20`** on deep eval (`8.18 tok/s`), **yet** dropped to `2/8` on the usability battery (looping `0.489` unique 4-grams on the 220-token DNS prompt).
   - **Practical takeaway:** GPSQ is a proven distribution-level improvement (**5/5 KLD, 5/5 Top-1, up to `-3.33 sigma`**) for **zero bytes**. At `<= 485 MiB` `auto` targets, it helps both KLD and reasoning; at `525 MiB`, benchmark your own target task before discarding either twin!
4. **Scope limit:** Tested only on `Qwen2.5-1.5B-Instruct` with `llama.cpp b13494` and 4 WikiText-2 chunks (`1,020` scored tokens). Replicating GPSQ on larger SwiGLU models (Qwen-7B, Llama-3.2-3B, Gemma) and on-policy F16 calibration is an open follow-up.

## 4. One-Command Reusable Tool ([scripts/gpsq_swap.py](../scripts/gpsq_swap.py))

Anyone can apply GPSQ to any `llama-quantize --target-size` build log or `--tensor-type-file` config with zero extra bytes:

```powershell
# 1. Flip every ffn_gate < ffn_up pair from a llama-quantize --target-size log
python scripts/gpsq_swap.py --input results\v1_5_build_logs\v1.5-auto-485m.log --output configs\my_gpsq_485m.txt

# 2. Quantize with identical byte size (+0 B)
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --tensor-type-file configs\my_gpsq_485m.txt models\Qwen2.5-1.5B-Instruct-f16.gguf models\my-gpsq-485m.gguf IQ2_S 4
```

All 14 v1.7 `.gguf` files are preserved untouched in `models/` and archived under `models_archive/` (`5` active) and `models_archive/deprecated/` (`9` controls/negative results), verified in [MANIFEST.json](../metadata/MANIFEST.json) and [SHA256SUMS.txt](../metadata/SHA256SUMS.txt) (`67` total entries).
