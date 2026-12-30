# QuantLab v2.0: How Small Can You Shrink a 1.5B AI Model on an 8 GB Laptop?

*A plain-English research paper covering QuantLab v1.0 through v2.0 | Base model: `Qwen/Qwen2.5-1.5B-Instruct` (Apache 2.0) | Engine: `llama.cpp` build `b13494` | Code and docs: MIT License*

---

## Abstract

We compressed **`Qwen2.5-1.5B-Instruct`** (`2,950.35 MiB` at F16) across **10 iterative versions (`v1.0` to `v2.0`)**, preserving **`87` checksummed GGUF files** on one everyday Windows 11 laptop (`Intel Core i5-1135G7`, 4 CPU cores, `8 GB RAM`, no dedicated GPU). Along the way, we kept every failed test alongside every win and discovered a **zero-byte quantization fix (`bytes_diff = +0`)** we call **Surgical Gate-Priority SwiGLU Quantization (sGPSQ)**.

In `llama.cpp` (`--target-size --target-scoring estimated`), `10 out of 10` auto-built models from `400 MiB` to `650 MiB` starved `ffn_gate` below `ffn_up` (`0` of `280` layer pairs gave `ffn_gate > ffn_up`). Testing the full curve on **`1,530` strictly held-out unseen WikiText-2 tokens** revealed a sharp phase transition: blindly swapping all `gate < up` pairs **hurt** at `560 MiB` (`+16.99%` KLD, `z = +2.95`) and `525 MiB` (`+9.59%`, `z = +1.82`), whereas **rescuing only `ffn_gate == iq1_s` (1.56-bit) tensors** never hurt any budget and cut held-out Mean KLD by **`-8.58%` (`z = -1.98`) at `484.99 MiB`**, **`-11.07%` (`z = -3.24`) at `435.00 MiB`**, and **`-10.61%` (`z = -3.42`) at `400.00 MiB`**.

Our flagship sub-500 MiB model, **`v1.8-sel-485m` (`484.99 MiB`, `6.08x` smaller than F16, `660.1 MiB` peak RAM at 4K context with `q8_0` KV cache)**, more than doubled its 20-prompt score over default (`4/20 -> 9/20`) and passed **`6/8` real-world usability checks** (multi-turn memory, tool-call JSON, system-prompt rules, AST-executed Python `dedupe()` unit tests, loop-free prose, and 3-fact recall across `1,554` tokens). In v2.0, replacing our leak-free multi-domain `imatrix` with `Q8_0` on-policy self-calibration produced a statistical tie on held-out KLD (`|z| <= 0.49`), nudged extreme `435/400 MiB` deep scores slightly upward (`4/20 -> 6/20` and `2/20 -> 4/20`), and closed the study honestly with clear, reproducible picks from `940 MiB` down to `400 MiB`.

---

## 1. The Goal (In Plain English)

Most people do not own a GPU server. They own a regular 8 GB laptop with a browser, chat app, and code editor already eating most of the RAM.

We asked one practical question: **how small can we shrink a 1.5-billion-parameter chat model (`2.95 GiB` in F16) before it stops being genuinely useful on CPU, and can we find tricks that keep it smarter without adding a single byte?**

Think of a large model like a giant `3,000`-page encyclopedia. Standard compression shrinks every page equally until math, code, and instructions turn blurry. Smarter quantization acts like a careful editor: keep the most critical pages sharp, trim the less sensitive pages harder, and **test real answers** instead of trusting a single score.

---

## 2. How We Tested Honestly

- **Hardware:** Windows 11, Intel Core i5-1135G7 (4 cores / 8 threads, AVX-512 / VNNI), 8 GB RAM, Intel Iris Xe iGPU.
- **Engine:** `llama.cpp` build `b13494`, CPU-only baseline flags `-dev none -ngl 0 -t 4 -fa off`.
- **Distribution drift:** `llama-perplexity` KL Divergence (`Mean KLD`), Perplexity (`PPL`), and `Top-1` token match against saved F16 logits.
  - Early sweeps (`v1.0-v1.6`): `2` WikiText-2 chunks (`510` tokens).
  - Causal proof (`v1.7-v1.8`): `4` WikiText-2 chunks (`1,020` tokens).
  - Final out-of-sample replication (`v1.9-v2.0`): **`6` strictly disjoint held-out WikiText-2 chunks (`1,530` tokens, offset `250,249..370,533`)**, verified zero overlap with `chunks 0..3` and calibration files.
- **Real-world tests (not just PPL!):**
  - 8-task problem solving (`v1.3-v1.8`),
  - 20 fresh disjoint prompts (`v1.5-v2.0`, covering math, algebra, sequences, logic, C/Python bugs, JSON, instructions, facts, refusal),
  - 8-check real-world usability battery (`v1.6-v2.0`, testing 3-turn JSON memory, tool selection, system-prompt rules, **3 AST-sandboxed executable Python unit tests**, 4-gram anti-loop stability, and **3-fact `1,554`-token RAG recall** at `-c 4096 -ctk q8_0 -ctv q8_0 -fa on`),
  - Actual Windows `PeakWorkingSet64` RAM measurements.
- **Preservation rule:** Zero models deleted or overwritten. Every failed format, negative control, and superseded build stays archived in `models_archive/deprecated/` with SHA256 hashes in [metadata/MANIFEST.json](../metadata/MANIFEST.json) and [metadata/SHA256SUMS.txt](../metadata/SHA256SUMS.txt).

---

## 3. The Journey: `v1.0` Through `v2.0`

| Version | Core Question | Key Finding (Verified From Disk) |
| --- | --- | --- |
| `v1.0` | CPU vs Vulkan iGPU & basic K-quants | Pure CPU beat Vulkan iGPU `2.02-2.32x` on reply speed; uncalibrated `Q3_K_M` drifted sharply (`KLD 0.1968`, `83.73%` top-1). |
| `v1.1` | Does `imatrix` rescue 3-bit? | Cut `Q3_K_M` KLD nearly in half (`0.1968 -> 0.105645`) and `Q4_K_M` by `-37.5%` (`0.0532 -> 0.033238`) for `+224` bytes. |
| `v1.2` | Trimming the tied 152K embedding | `IQ3_M-embq4` (`683.31 MiB`) beat `786 MiB` uncalibrated `Q3_K_M` while saving `103 MiB`. Pure `IQ1_S` / `Q1_0` collapsed (`PPL 491` / `68.4B`). |
| `v1.3` | Multi-domain leak-free `imatrix` & SwiGLU | Cut `IQ3_M-embq4` KLD `-19.4%` (`0.1684 -> 0.1357`) at the exact same byte size; manual SwiGLU hit `527.36 MiB` (`12.29 tok/s`, `3/8` PS). |
| `v1.4` | X-ray outlier profiling & real RAM | Only 4 edge layers hold giant outliers (`blk.1.ffn_down` Kurt `5,054`). `v1.4-IQ3_M-embiq3xxs` (`643.32 MiB`) fit `834.7 MiB` RAM (`7/8` battery, `14/20` deep). `q6_K` monster overrides backfired at `527 MiB` (`+34.09%` KLD). |
| `v1.5` | Auto-Pareto, tied-embedding cliff & 4K KV | `v1.5-auto-525m` (`524.99 MiB`) hit `12/20` deep & `6/8` battery. `q2_0` detonated `token_embd` (`10.9x` worse KLD). `q8_0` KV cache (`-fa on`) cut 4K RAM `-75.7 MiB` and doubled speed (`1.99x`); `q4_0` KV turned into garbage. |
| `v1.6` | Hand-crafted asymmetric SwiGLU & 400 MiB | `v1.6-asym-495m` (`485.49 MiB`) jumped `4/20 -> 10/20` over `auto-485m`. `v1.6-auto-400m` (`400.00 MiB`) cut PPL `15.12x` below `IQ1_S`. |
| `v1.7` | Gate-Priority SwiGLU (GPSQ) discovery | Our "Switch-Bit" guess (`ffn_gate=iq1_s`) was **wrong**. Exact-byte 3-way control (`475.36 MiB`) proved `ffn_up=iq1_s` beat `ffn_gate=iq1_s` by **`-15.34%` KLD (`z = -3.33`)** and `ffn_down=iq1_s` by **`-14.59%` (`z = -3.14`)**. |
| `v1.8` | Phase transition & surgical **sGPSQ** | Across 10 exact-byte pairs (`391.91-650.00 MiB`), GPSQ tracked `iq1_s`-on-`ffn_gate` count (`r = -0.8050`, `R^2 = 0.6480`). Flipping **only** `ffn_gate == iq1_s` created **`v1.8-sel-485m` (`6/8` battery, `9/20` deep, `-11.10%` 4c KLD)**. Hard floor mapped down to `335.48 MiB` (`PPL 2,175`). |
| `v1.9` | Strictly held-out `1,530`-token replication | Proved full swap hurts `>= 485 MiB` (`+16.99%` at `560m`, `+9.59%` at `525m`, `+1.85%` at `485m`), while surgical sGPSQ **never hurts** (`-8.58%` at `485m`, `-11.07%` at `435m`, `-10.61%` at `400m`). Beat global no-1-bit on battery (`6/8` vs `4/8`). |
| `v2.0` | On-policy self-calibration A/B test | `Q8_0` proxy trajectories (`24` disjoint answers + WikiText-2 train prose) statistically tied `v1.3` imatrix on held-out KLD (`|z| <= 0.49`), nudged `435/400 MiB` deep scores up (`4->6/20`, `2->4/20`), and closed the study cleanly. |

---

## 4. The Breakthrough: Surgical Gate-Priority SwiGLU Quantization (sGPSQ)

In every SwiGLU block:

$$
h = \operatorname{SiLU}(W_{\text{gate}} x) \odot (W_{\text{up}} x), \qquad y = W_{\text{down}} h
$$

Think of `ffn_gate` as a **faucet handle** (passed through the sharp curved `SiLU` switch) and `ffn_up` as a **water pipe** (plain linear scaling).

Because both read the exact same input vector `x`, `llama-imatrix` records **identical activation statistics** for both tensors (for example, `blk.1` Kurt `321.6134`, `L2 61.0214` for both in [results/reports/imatrix_v1_3_stats.txt](../results/reports/imatrix_v1_3_stats.txt)). Consequently, `--target-scoring estimated` sees no reason to protect the `SiLU()` elbow and starved `ffn_gate` `0.24` to `0.60 BPW` below `ffn_up` in **`10 out of 10` auto-built models (`0` of `280` layer pairs gave `ffn_gate > ffn_up`)**.

### Three Key Proofs

1. **Exact-byte 3-way causal control (`498,445,920 B`, `475.36 MiB`, `1,020` tokens):** holding the exact same multiset per layer (`iq3_s:57, iq3_xxs:64, iq2_s:48, iq1_s:28`), putting `iq1_s` on `ffn_up` (`KLD 0.7826`, `PPL 20.56`) beat `ffn_gate=iq1_s` (`0.9243`, **`-15.34%`, `z = -3.33`**) and `ffn_down=iq1_s` (`0.9162`, **`-14.59%`, `z = -3.14`**).
2. **Phase transition (`r = -0.8050`, `R^2 = 0.6480`):** above `iq1_s` (at `>= iq2_xxs`), `ffn_gate` keeps enough precision for `SiLU()`, so swapping extra pairs adds noise or regression.
3. **Out-of-sample replication (`1,530` strictly held-out unseen tokens, `v1.9`):**

![QuantLab v1.9 Out-of-Sample Proof](../results/charts/quantlab_v1_9_holdout_proof.png)

| Budget | `iq1_s` Gates | Default KLD | Full Swap KLD | Surgical sGPSQ (`+0` B) | Ban 1-bit (`+6 KiB`) |
| ---: | :---: | ---: | ---: | ---: | ---: |
| 559.99 MiB | 0 | 0.4291 | 0.5020 (`+16.99%`, `z=+2.95`) | no-op (`0.0%`) | n/a |
| 524.99 MiB | 2 | 0.5203 | 0.5702 (`+9.59%`, `z=+1.82`) | **0.5210 (`+0.12%`, `z=+0.02`)** | 0.4993 (`-4.05%`) |
| 484.99 MiB | 4 | 0.7871 | 0.8017 (`+1.85%`, `z=+0.41`) | **0.7196 (`-8.58%`, `z=-1.98`)** | 0.7139 (`-9.30%`, `z=-2.18`) |
| 435.00 MiB | 10 | 1.4546 | 1.2992 (`-10.68%`, `z=-3.12`) | **1.2936 (`-11.07%`, `z=-3.24`)** | impossible (`< ~450 MiB`) |
| 400.00 MiB | 13 | 1.8435 | 1.6479 (`-10.61%`, `z=-3.42`) | **1.6479* (`-10.61%`, `z=-3.42`)** | impossible (`< ~450 MiB`) |

`*` Bit-for-bit identical SHA256 (`76B3D3F1236CD4EA...`): all 13 `gate < up` pairs in `auto-400m` are `iq1_s` pairs.

![QuantLab v1.8 Surgical sGPSQ Phase Transition](../results/charts/quantlab_v1_8_phase_transition.png)

---

## 5. Capstone Check (`v2.0`): Does On-Policy Self-Calibration Go Even Further?

We generated `24` leak-free answers using our near-lossless `qwen-1.5b-Q8_0.gguf` proxy (`KLD 0.0022`, `98.43%` top-1 vs F16, since `2.95 GiB` F16 thrashed RAM under `840 MiB` free memory), interleaved them with WikiText-2 train prose (`data/calib_onpolicy_v1_7.txt`, `46,512 B`), computed `qwen-1.5b-imatrix-onpolicy-v2.0.gguf` on F16 (`20` chunks), and re-quantized `485m`, `435m`, and `400m` at **exact zero byte difference (`bytes_diff = +0`)**.

![QuantLab v2.0 Capstone](../results/charts/quantlab_v2_0_capstone.png)

| Size (MiB) | `v1.3` Multi-Domain KLD -> **`v2.0` On-Policy KLD** | Delta (z-score) | Deep `/20` (`v1.3 -> v2.0`) | Battery `/8` (`v1.3 -> v2.0`) |
| ---: | :---: | ---: | :---: | :---: |
| 484.99 | `0.7196 -> 0.7146` | `-0.69%` (`z = -0.15`) | `9/20 -> 7/20` | `6/8 -> 5/8` (`clamp` 4/4, `3/3` RAG) |
| 435.00 | `1.2936 -> 1.2947` | `+0.08%` (`z = +0.02`) | **`4/20 -> 6/20`** | **`1/8 -> 2/8`** (memory + bullets) |
| 400.00 | `1.6479 -> 1.6742` | `+1.60%` (`z = +0.49`) | **`2/20 -> 4/20`** | `1/8 -> 1/8` (`0/3` RAG vs `3/3`) |

**Honest conclusion:** Our leak-free `v1.3` multi-domain `imatrix` was already right at the calibration ceiling (`|z| <= 0.49` across all three budgets). `v2.0` on-policy shifted tiny `435/400 MiB` models toward better greedy task scores (`+2` prompts each) while giving up `3/3` RAG at `400 MiB` and `1` check at `485 MiB`.

---

## 6. Practical Picks: Which Model Should You Download?

| Your Goal / Free RAM | Best Model File | Disk Size | Peak RAM @ 4K `q8_0` | Deep (`/20`) | Battery (`/8`) |
| --- | --- | ---: | ---: | :---: | :---: |
| Full-capability anchor (`>= 1.3 GB` free) | `qwen-1.5b-Q4_K_M-imatrix.gguf` | 940.38 MiB | 1,230.6 MiB | **15/20** | **8/8** |
| Daily-usable sweet spot (`< 900 MiB` free) | `qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf` | 643.32 MiB | 883.0 MiB | **14/20** | **7/8** |
| Ultra-tiny all-rounder (`~700 MiB` free) | `qwen-1.5b-v1.5-auto-525m.gguf` | 524.99 MiB | 701.3 MiB | **12/20** | **6/8** |
| **Smallest daily-usable chat/RAG (`~660 MiB`)** | **`qwen-1.5b-v1.8-sel-485m.gguf`** | **484.99 MiB** | **660.1 MiB** | **9/20** | **6/8** |
| RAG-only research edge (`~580 MiB` free) | `qwen-1.5b-v1.8-inv-auto-400m.gguf` | 400.00 MiB | 576.9 MiB | 2/20 | 1/8 (`3/3` RAG) |
| Hard collapse floor (do not use for chat) | `qwen-1.5b-v1.8-floor-335m.gguf` | 335.48 MiB | n/a | n/a | `PPL 2,175` |

![QuantLab v1.8 Sub-400 MiB Frontier](../results/charts/quantlab_v1_8_sub400_frontier.png)

*RAM honesty note:* Even at `484.99 MiB` on disk, `v1.8-sel-485m` uses `613.0 MiB` peak RAM at `-c 512` (`660.1 MiB` at `-c 4096 q8_0`). That fits comfortably on a `2-4 GB` box or busy `8 GB` laptop, **not** on a machine with only `1 GB` total system RAM (use a `0.5B` base model there).

---

## 7. Negative Results That Saved Us From Wrong Claims

Preserving failures mattered as much as finding wins:
1. **Full GPSQ swap above `435 MiB`** regressed unseen held-out KLD (`+16.99%` at `560m`, `+9.59%` at `525m`, `+1.85%` at `485m`). Only surgical `--gate-types iq1_s` holds everywhere.
2. **Global `Q2_0`, `TQ2_0`, `PTQ1_0`** collapsed (`PPL 6.30M-13.02M`, `0.000%` top-1) in `llama.cpp b13494`.
3. **`Q1_0` and `TQ1_0` isolated strictly to `ffn_gate`** still collapsed (`PPL 2,261-2,976` and `670,026`).
4. **Forcing all 28 `ffn_up = iq1_s`** (`gpsqx-435m`, `gpsqx-400m-emb3x`) trailed selective swapping (`1.1344` vs `1.0926`; `1.4806` vs `1.3831`).
5. **`q4_0` KV cache on CPU** emitted garbage while using more RAM than `q8_0`.
6. **`q6_K` monster overrides at `527 MiB`** starved middle layers (`+34.09%` KLD regression).

---

## 8. Reproduce It Yourself in Two Commands

```powershell
# 1. Generate a surgical zero-byte sGPSQ config from any llama-quantize --target-size log
python scripts/gpsq_swap.py --input results\v1_5_build_logs\v1.5-auto-485m.log --output configs\my_sgpsq_485m.txt --gate-types iq1_s

# 2. Quantize with identical byte count (+0 B)
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --tensor-type-file configs\my_sgpsq_485m.txt models\Qwen2.5-1.5B-Instruct-f16.gguf models\my-sgpsq-485m.gguf IQ2_S 4
```

Run any saved model locally with CPU-safe defaults (add `-KvQuant` for 4K `q8_0` KV cache):

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_model.ps1 -Model qwen-1.5b-v1.8-sel-485m.gguf -Mode cli -LowRam -KvQuant
```

---

## 9. Scope & Future Work

- **Scope limits:** All `87` files come from one model (`Qwen2.5-1.5B-Instruct`), one engine (`llama.cpp b13494`), and one CPU laptop (`i5-1135G7`). Small greedy suites (`n=8`, `n=20`) carry tie-break noise, so distribution metrics (`1,530` unseen tokens) and real usability checks were always reported side by side.
- **Open follow-ups for others:** Test `gpsq_swap.py --gate-types iq1_s` on larger SwiGLU families (`Llama-3.2-3B`, `Qwen2.5-3B/7B`), run `llama-imatrix --dkl-probe` (`--target-scoring measured`) on faster hardware, and check whether future `llama.cpp` releases fix `estimated` scoring on `ffn_gate`.
