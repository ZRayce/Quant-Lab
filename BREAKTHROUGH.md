# QuantLab Breakthrough: Surgical Gate-Priority SwiGLU Quantization (sGPSQ)

A **zero-byte quantization fix (`bytes_diff = +0`)** that rescues `iq1_s` (1.56-bit) `ffn_gate` tensors in `llama.cpp` SwiGLU models, cutting Mean KLD by **`-11.10%` (`z = -2.24`)**, doubling 20-prompt deep accuracy (**`4/20 -> 9/20`**), and hitting **`6/8` on real-world usability** (`exec_code_dedupe` 3/3 unit tests + 3-fact 1,554-token RAG) at **`484.99 MiB`** (`660.1 MiB` peak RAM at 4K `q8_0`).

*Repo: QuantLab (`Qwen/Qwen2.5-1.5B-Instruct`, Apache 2.0 base; QuantLab code/docs MIT) | Engine: `llama.cpp` build `b13494` | All numbers verified directly from CSVs and logs on disk.*

> **Links:** [docs/QUANTLAB_V2_0_PAPER.md](docs/QUANTLAB_V2_0_PAPER.md) | [README.md](README.md) | [MODELS_GUIDE.md](MODELS_GUIDE.md) | [docs/V1_7_GPSQ_BREAKTHROUGH.md](docs/V1_7_GPSQ_BREAKTHROUGH.md) | [docs/RESEARCH_PAPER_ELI5.md](docs/RESEARCH_PAPER_ELI5.md) | [scripts/gpsq_swap.py](scripts/gpsq_swap.py)

---

## 1. The Discovery in One Sentence

> **In `llama-quantize --target-size --target-scoring estimated`, NEVER leave `iq1_s` (1.56-bit) on `ffn_gate`, and do NOT blindly swap non-1-bit pairs above the cliff: flip ONLY `ffn_gate == iq1_s <-> ffn_up` at exact zero extra bytes (`bytes_diff = +0`).**

```powershell
python scripts/gpsq_swap.py --input <build.log> --output <cfg.txt> --gate-types iq1_s
```

---

## 2. Why It Happens (Root Cause)

In a SwiGLU block:

$$
h = \operatorname{SiLU}(W_{\text{gate}} x) \odot (W_{\text{up}} x), \qquad y = W_{\text{down}} h
$$

- `ffn_gate` and `ffn_up` read the **exact same input vector `x`**, so `llama-imatrix` records **identical activation statistics** for both tensors (verified in [results/reports/imatrix_v1_3_stats.txt](results/reports/imatrix_v1_3_stats.txt): `blk.1` Kurt `321.6134`, `L2 61.0214` for both; `blk.9` Kurt `167.3638`, `L2 2.0880` for both).
- Across **10 out of 10** `llama-quantize --target-size` builds from `400 MiB` to `650 MiB` (`280` SwiGLU layer pairs), **`0` layers gave `ffn_gate > ffn_up`**. Every build starved `ffn_gate` roughly `0.24` to `0.60` BPW below `ffn_up`.
- At `>= iq2_xxs` (2.06 BPW+), `ffn_gate` retains enough resolution to preserve `SiLU()` gating decisions, so swapping `ffn_gate <-> ffn_up` becomes mixed or even **worse** (`+5.11%` at `525m-no1b`, `+11.71%` at `560m`).
- Once `ffn_gate` drops to **`iq1_s` (1.56 BPW)**, coarse rounding near zero flips the nonlinear `SiLU()` gate on/off across channels. Swapping `iq1_s` onto `ffn_up` keeps the error strictly linear, where `SiLU(W_gate x) ≈ 0` masks it.

---

## 3. Flagship Proof: Surgical sGPSQ Beats BOTH Default AND Full Swap (`+0` B)

![QuantLab v1.8 Surgical GPSQ Phase Transition](results/charts/quantlab_v1_8_phase_transition.png)

Independent 4-chunk WikiText-2 verification (`1,020` scored tokens, paired F16 base PPL `9.193442`). Raw CSVs: [results/data/v1_7_gpsq_4chunk_verify.csv](results/data/v1_7_gpsq_4chunk_verify.csv) and [results/data/v1_8_4chunk_verify.csv](results/data/v1_8_4chunk_verify.csv).

### A) 484.99 MiB (`508,552,800` B, `83.6%` shrink / `6.08x` smaller, `bytes_diff = +0`)

| Variant | Pairs Flipped | 4c PPL | 4c Mean KLD (+/- 1 SE) | Top-1 | PS (`/8`) | Deep (`/20`) | Battery (`/8`) | Peak RAM @ 4K `q8_0` |
| --- | :---: | ---: | ---: | ---: | :---: | :---: | :---: | ---: |
| `v1.5-auto-485m` (default) | 0 | 18.60 | 0.6874 +/- 0.0252 | 64.510% | 0/8 | 4/20 | not run | n/a |
| `v1.7-inv-auto-485m` (full swap) | 28 / 28 | 18.21 | 0.6753 +/- 0.0248 (-1.76%) | 65.686% | 1/8 | 7/20 | 4/8 | 660.6 MiB |
| **`v1.8-sel-485m` (surgical `iq1_s`)** | **4 / 28** | **16.59 (-10.79%)** | **0.6112 +/- 0.0230 (-11.10%, z = -2.24)** | **65.490%** | **1/8** | **9/20 (2.25x)** | **6/8** | **660.1 MiB** |

`v1.8-sel-485m` beat even the full 28-pair swap by **`-9.51%` KLD (`z = -1.90`)** and **`-8.88%` PPL**, and passed **6/8** real-world usability checks ([results/reports/v1_8_battery_report.md](results/reports/v1_8_battery_report.md)): `multiturn_memory`, `tool_call_schema`, `sys_prompt_bullets`, **`exec_code_dedupe` (3/3 AST unit tests)**, `stability_no_loops` (`uniq_4gram = 1.000`, `133` words), and `long_ctx_3fact_rag` (`3/3` hits: `Osaka, 7, Elena` at `1,554` prompt tokens). It matched `v1.8-inv-auto-650m` (`6/8`, `951.0 MiB` RAM) while being **`165.01 MiB` smaller on disk and `290.9 MiB` lighter in RAM**.

### B) 524.99 MiB (`550,491,744` B, `bytes_diff = +0`)

| Variant | Pairs Flipped | 4c PPL | 4c Mean KLD (+/- 1 SE) | Top-1 | Deep (`/20`) | Battery (`/8`) |
| --- | :---: | ---: | ---: | ---: | :---: | :---: |
| `v1.5-auto-525m` (default) | 0 | 14.84 | 0.4993 +/- 0.0217 | 68.922% | 12/20 | 6/8 |
| `v1.7-inv-auto-525m` (full swap) | 26 / 28 | 14.47 | 0.4759 +/- 0.0203 (-4.70%) | 70.490% | 9/20 | 5/8 |
| `v1.6-auto-525m-no1b` *(0 `iq1_s`, +6,144 B)* | 0 | 14.48 | 0.4732 +/- 0.0210 | 70.196% | 11/20 | 6/8 |
| **`v1.8-sel-525m` (surgical `iq1_s`)** | **2 / 28** | **14.49** | **0.4679 +/- 0.0196 (-6.30%, z = -1.08)** | **69.804%** | 8/20 | 5/8 |

On distribution fidelity, **`v1.8-sel-525m` achieved the lowest Mean KLD of any 525 MiB build** (`0.4679`), beating default, full-swap, and even the zero-1-bit build (`0.4732`). Honestly note that on small greedy task samples (`n = 20`), `v1.5-auto-525m` still led (`12/20`, `6/8`).

---

## 4. The Phase Transition Across All 10 Exact-Byte Full-Swap Pairs (`r = -0.8050`, `R^2 = 0.6480`)

In v1.7 we saw 5/5 wins and could have overclaimed "always swap `gate <-> up`." Testing the full `391.91` to `650.00 MiB` curve in v1.8 **falsified that overgeneralization** and exposed the exact `iq1_s`-on-`ffn_gate` boundary (`bytes_diff = +0`, `1,020` scored tokens on every row):

| Size (MiB) | `iq1_s` on `ffn_gate` (Before Swap) | Default -> Full-Swap Pair | KLD Change | z-score | PPL Change | Top-1 Change |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 475.36 | **28** | `v1.7-switch-g1s-up2s-d2s -> ctrl-u1s-g2s-d2s` | **-15.34%** | **-3.33** | -11.79% | +4.90 pp |
| 391.91 | **28** | `v1.8-ctrl-391m-g1s -> v1.8-gpsqx-391m` | **-11.46%** | **-3.26** | **-18.14%** | +2.55 pp |
| 400.00 | **13** | `v1.6-auto-400m -> v1.8-inv-auto-400m` | **-8.39%** | **-2.22** | -8.37% | +1.18 pp |
| 435.00 | **10** | `v1.5-auto-435m -> v1.7-inv-auto-435m` | **-7.68%** | -1.84 | -9.79% | +1.18 pp |
| 484.99 | **4** | `v1.5-auto-485m -> v1.7-inv-auto-485m` | -1.76% | -0.34 | -2.10% | +1.18 pp |
| 485.49 | **4** | `v1.6-asym-495m -> v1.7-inv-asym-495m` | -1.01% | -0.18 | +1.09% | +0.69 pp |
| 524.99 | **2** | `v1.5-auto-525m -> v1.7-inv-auto-525m` | -4.70% | -0.79 | -2.50% | +1.57 pp |
| 525.00 | **0** | `v1.6-auto-525m-no1b -> v1.8-inv-auto-525m-no1b` | **+5.11%** | +0.82 | +1.11% | -1.08 pp |
| 559.99 | **0** | `v1.6-auto-560m -> v1.8-inv-auto-560m` | **+11.71%** | +1.70 | +2.43% | -0.20 pp |
| 650.00 | **0** | `v1.6-auto-650m -> v1.8-inv-auto-650m` | -3.57% | -0.44 | -3.00% | +0.20 pp |

**Score:** **7/7 KLD wins & 7/7 Top-1 wins** when `iq1_gate > 0`. Mixed/reversed (`+5.11%`, `+11.71%`, `-3.57%`) when `iq1_gate == 0`.

Also verified in the 3-way exact-byte control at `498,445,920 B` (`475.36 MiB`): putting `iq1_s` on `ffn_up` (`KLD 0.7826`) beat `ffn_gate=iq1_s` (`0.9243`, **`-15.34%`, `z = -3.33`**) AND beat `ffn_down=iq1_s` (`0.9162`, **`-14.59%`, `z = -3.14`**).

---

## 5. Out-of-Sample Held-Out Replication (v1.9, 1,530 Unseen Tokens)

To rule out overfitting to WikiText-2 `chunks 0..3`, QuantLab v1.9 tested **16 models** on a **strictly disjoint held-out slice** ([data/eval_holdout_wikitext_v1_9.txt](data/eval_holdout_wikitext_v1_9.txt), bytes `250,249..370,533` of `eval_corpus.txt`, verified zero overlap with `chunks 0..3` and `calib_wiki_train.txt`, paired F16 base PPL `8.3423`, CSV: [results/data/v1_9_holdout_6chunk.csv](results/data/v1_9_holdout_6chunk.csv)).

![QuantLab v1.9 Out-of-Sample Proof](results/charts/quantlab_v1_9_holdout_proof.png)

| Budget | `iq1_s` on `ffn_gate` | Default KLD | Full Swap KLD (vs Default) | Surgical sGPSQ KLD (vs Default) | Ban 1-bit (`+6 KiB`) KLD |
| ---: | :---: | ---: | ---: | ---: | ---: |
| 559.99 MiB | 0 | 0.4291 | **0.5020 (+16.99%, z = +2.95)** | *(no-op, 0.0%)* | n/a |
| 524.99 MiB | 2 | 0.5203 | **0.5702 (+9.59%, z = +1.82)** | **0.5210 (+0.12%, z = +0.02)** | 0.4993 (-4.05%, z = -0.79) |
| 484.99 MiB | 4 | 0.7871 | 0.8017 (+1.85%, z = +0.41) | **0.7196 (-8.58%, z = -1.98)** | 0.7139 (-9.30%, z = -2.18) |
| 435.00 MiB | 10 | 1.4546 | 1.2992 (-10.68%, z = -3.12) | **1.2936 (-11.07%, z = -3.24)** | *impossible (< ~450 MiB)* |
| 400.00 MiB | 13 | 1.8435 | 1.6479 (-10.61%, z = -3.42) | **1.6479* (-10.61%, z = -3.42)** | *impossible (< ~450 MiB)* |

`*` At `400 MiB`, all `13` `gate < up` pairs in `v1.6-auto-400m` are `iq1_s` pairs, so `v1.8-inv-auto-400m` and `v1.9-sel-400m` are **bit-for-bit identical** (SHA256 `76B3D3F1236CD4EA...`).

**Key takeaways from unseen held-out data:**
1. **Full swap is retired above `435 MiB`:** On unseen text, blindly flipping all `gate < up` pairs **hurt** at `560 MiB` (`+16.99%`, `z = +2.95`), `525 MiB` (`+9.59%`, `z = +1.82`), and `485 MiB` (`+1.85%`, `z = +0.41`).
2. **Surgical sGPSQ (`--gate-types iq1_s`, `+0` B) never hurt any budget:** `0.12%` tie at `525 MiB` (`-8.64%` better than full swap, `z = -1.78`), **`-8.58%` (`z = -1.98`) at `485 MiB`** (`-10.24%` better than full swap, `z = -2.43`), **`-11.07%` (`z = -3.24`) at `435 MiB`**, and **`-10.61%` (`z = -3.42`) at `400 MiB`**.
3. **Why choose sGPSQ over banning `iq1_s` globally (`--target-exclude iq1_s,iq1_m,q1_0`)?** At `525 MiB`, banning 1-bit (`v1.6-auto-525m-no1b`) edged sGPSQ (`-4.05%` vs `+0.12%`). At `485 MiB`, `v1.9-no1b-485m` (`+6,144 B`) tied `v1.8-sel-485m` within `0.17 sigma` (`0.7139` vs `0.7196`), scored `10/20` vs `9/20` deep, **yet lost the usability battery `4/8` vs `6/8`** (`0/3` RAG vs `3/3` RAG, wrong tool call). Below `~450 MiB`, banning `iq1_s` is physically impossible, while sGPSQ keeps delivering `-11%` KLD gains.
4. **Honest limit at `435 MiB`:** `v1.9-sel-435m` (`435.00 MiB`, `615.6 MiB` @ 4K `q8_0`) cut held-out PPL **`-15.95%` (`36.22 -> 30.45`)**, yet remained below usable chat (`4/20` deep, `1/8` battery, `uniq_4gram = 0.254`).

---

## 6. How Low & How Well: The True Capability Floor (`650 MiB -> 335 MiB`)

![QuantLab v1.8 Sub-400 MiB Frontier](results/charts/quantlab_v1_8_sub400_frontier.png)

| Model | Size (MiB) | Shrink vs F16 | 4c PPL | 4c KLD | Top-1 | RAM @ 4K `q8_0` | Deep (`/20`) | Battery (`/8`) | Real-World Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | --- |
| `v1.8-inv-auto-650m` | 650.00 | 78.0% (`4.54x`) | 10.95 | 0.1881 | 81.96% | 951.0 MiB | 11/20 | 6/8 | Clamp 4/4, dedupe 3/3, 3/3 RAG; `port: 9` slip on multi-turn |
| `v1.8-sel-525m` | 524.99 | 82.2% (`5.62x`) | 14.49 | **0.4679** | 69.80% | 700.9 MiB | 8/20 | 5/8 | Lowest 525 MiB KLD; memory/tool/bullets/RAG pass |
| **`v1.8-sel-485m`** | **484.99** | **83.6% (`6.08x`)** | **16.59** | **0.6112** | **65.49%** | **660.1 MiB** | **9/20** | **6/8** | **Lowest daily-usable chat/RAG floor!** (`dedupe` 3/3, `uniq_4gram = 1.000`, 3/3 RAG) |
| `v1.8-inv-auto-400m` | 400.00 | 86.4% (`7.38x`) | 36.97 | 1.3831 | 49.80% | 576.9 MiB | 2/20 | 1/8 | **RAG-only edge:** still recalls `Osaka, 7, Elena` @ 1,554 tok; breaks on math/code/loops |
| `v1.8-gpsqx-391m` | 391.91 | 86.7% (`7.53x`) | 49.14 | 1.6369 | 44.51% | 567.6 MiB | 1/20 | 0/8 | Proves sGPSQ works below 400 MiB (`-11.46%` KLD vs ctrl), unusable for chat |
| `v1.8-gpsqx-380m-g2xs` | 380.43 | 87.1% (`7.76x`) | 80.66 | 2.1353 | 40.00% | n/a | n/a | n/a | `0/8` PS; degraded / repetitive |
| `v1.8-gpsqx-368m-8x` | 368.95 | 87.5% (`8.00x`) | 101.14 | 2.3666 | 35.69% | n/a | n/a | n/a | `0/8` PS; collapsed gibberish at `8.00x` |
| `v1.8-floor-335m` | 335.48 | 88.6% (`8.79x`) | 2,175.09 | 5.4567 | 8.53% | n/a | n/a | n/a | Hard floor: pure-body `iq1_s` + `emb=iq3_xxs` collapses into numerical soup |

Also tested and rejected (kept in `models_archive/deprecated/`):
- **GPSQ-Extreme (forcing all 28 `ffn_up = iq1_s`)** trailed selective swapping at both `435 MiB` (`1.1344` vs `1.0926`) and `400 MiB` (`1.4806` vs `1.3831`).
- **`TQ1_0` / `Q1_0` isolated strictly to `ffn_gate`** still collapsed (`PPL 670,026` and `2,261-2,976` in `llama.cpp b13494`).
- **Global `Q2_0`, `TQ2_0`, `PTQ1_0`** collapsed (`PPL 6.30M-13.02M`, Top-1 `0.000%`).

---

## 7. Reproduce Surgical sGPSQ in Two Commands

```powershell
# 1. Rescue ONLY ffn_gate == iq1_s pairs from any llama-quantize --target-size build log
python scripts/gpsq_swap.py --input results\v1_5_build_logs\v1.5-auto-485m.log --output configs\v1_8_sel_485m.txt --gate-types iq1_s

# 2. Quantize with identical byte count (+0 B)
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --tensor-type-file configs\v1_8_sel_485m.txt models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-v1.8-sel-485m.gguf IQ2_S 4
```

*(Omit `--gate-types iq1_s` only if you intentionally want the full `ffn_gate < ffn_up` swap, e.g. at `<= 400 MiB` or for ablations.)*

---

## 8. Capstone v2.0 Check: On-Policy Self-Calibration & Final Status

QuantLab v2.0 tested whether replacing our leak-free `v1.3` multi-domain `imatrix` with `qwen-1.5b-imatrix-onpolicy-v2.0.gguf` (`24` disjoint `Q8_0` proxy responses + WikiText-2 train prose, `20` chunks on F16) improves surgical sGPSQ at exact zero byte difference (`bytes_diff = +0`, `1,530` held-out tokens; CSV: [results/data/v2_0_onpolicy_holdout_6chunk.csv](results/data/v2_0_onpolicy_holdout_6chunk.csv)):

![QuantLab v2.0 Capstone](results/charts/quantlab_v2_0_capstone.png)

- `484.99 MiB`: KLD `0.7196 -> 0.7146` (`-0.69%`, `z = -0.15`), deep `9/20 -> 7/20`, battery `6/8 -> 5/8` (`clamp` 4/4, `3/3` RAG).
- `435.00 MiB`: KLD `1.2936 -> 1.2947` (`+0.08%`, `z = +0.02`), deep `4/20 -> 6/20`, battery `1/8 -> 2/8`.
- `400.00 MiB`: KLD `1.6479 -> 1.6742` (`+1.60%`, `z = +0.49`), deep `2/20 -> 4/20`, battery `1/8 -> 1/8` (`0/3` RAG vs `3/3`).

**Status: QuantLab v2.0 is complete on `Qwen2.5-1.5B-Instruct` (`87` verified files).** Our `v1.3` multi-domain `imatrix` was already right at the calibration ceiling (`|z| <= 0.49`), leaving `v1.8-sel-485m` as the undefeated sub-500 MiB champion. Cross-architecture replication (`Llama-3.2-3B`, `Qwen2.5-3B/7B`) and `llama-imatrix --dkl-probe` (`--target-scoring measured`) remain clean future work. See the complete easy-to-read paper in **[docs/QUANTLAB_V2_0_PAPER.md](docs/QUANTLAB_V2_0_PAPER.md)**.
