# QuantLab (v1.0 to v2.0)

Hands-on study of how small you can shrink **`Qwen2.5-1.5B-Instruct`** (`2,950.35 MiB` at F16) on an everyday 8 GB CPU laptop before it stops being useful, preserving **`87` checksummed GGUF files** (including every failed test and negative control).

> **Start here:** [Full Research Paper (`v1.0` to `v2.0`)](docs/QUANTLAB_V2_0_PAPER.md) | [Breakthrough Guide (`sGPSQ`)](BREAKTHROUGH.md) | [Beginner ELI5 Paper](docs/RESEARCH_PAPER_ELI5.md) | [Models Guide](MODELS_GUIDE.md) | [Manifest (`87` files)](metadata/MANIFEST.json)

![QuantLab v2.0 Capstone](results/charts/quantlab_v2_0_capstone.png)

## Target Hardware and Environment
- **OS:** Windows 11
- **CPU:** Intel Core i5-1135G7 (4 physical cores / 8 logical threads; AVX-512 / VNNI)
- **RAM:** 8 GB (CPU-only and integrated-graphics Vulkan comparison)
- **Engine:** `llama.cpp` build `b13494`
- **Base Model:** `Qwen2.5-1.5B-Instruct-f16.gguf` ([bartowski/Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/bartowski/Qwen2.5-1.5B-Instruct-GGUF), upstream Apache 2.0)

---

## Final Model Picks (`v1.0` to `v2.0`)

Measured with actual Windows `PeakWorkingSet64` RAM, a 20-prompt disjoint exam, and an 8-check real-world usability battery (3-turn JSON memory, tool selection, system rules, AST-executed Python unit tests, loop check, and 3-fact recall across `1,554` tokens at `-c 4096 -ctk q8_0 -ctv q8_0 -fa on`).

| Goal / Free RAM | Recommended File | Size (MiB) | Peak RAM @ 4K `q8_0` | Deep (`/20`) | Battery (`/8`) |
| --- | --- | ---: | ---: | :---: | :---: |
| Full-capability anchor (`>= 1.3 GB` free) | `qwen-1.5b-Q4_K_M-imatrix.gguf` | 940.38 | 1,230.6 MiB | **15/20** | **8/8** |
| Daily-usable sweet spot (`< 900 MiB` free) | `qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf` | 643.32 | 883.0 MiB | **14/20** | **7/8** |
| Ultra-tiny all-rounder (`~700 MiB` free) | `qwen-1.5b-v1.5-auto-525m.gguf` | 524.99 | 701.3 MiB | **12/20** | **6/8** |
| **Smallest daily-usable chat/RAG (`~660 MiB`)** | **`qwen-1.5b-v1.8-sel-485m.gguf`** | **484.99** | **660.1 MiB** | **9/20** | **6/8** |
| RAG-only research edge (`~580 MiB` free) | `qwen-1.5b-v1.8-inv-auto-400m.gguf` | 400.00 | 576.9 MiB | 2/20 | 1/8 (`3/3` RAG) |
| Hard collapse floor (not for chat) | `qwen-1.5b-v1.8-floor-335m.gguf` | 335.48 | n/a | n/a | `PPL 2,175` |

### Where to Get the Models

**Prebuilt `.gguf` weights are not hosted on GitHub or Hugging Face yet.** The `33` active release weights total `19.767 GiB` (well above GitHub Free's `10 GiB` Git LFS limit), so `models/` and `models_archive/` stay local and gitignored. A dry-run upload script (`scripts/publish_hf.ps1 -TopPicksOnly`) is ready whenever we decide to publish just the `4` usable winners (`2.533 GiB` total).

Until then, anyone can rebuild the usable models locally from `Qwen2.5-1.5B-Instruct-f16.gguf` (`bartowski/Qwen2.5-1.5B-Instruct-GGUF`) plus your own `imatrix` file (see `METHODOLOGY.md`):

```powershell
# 1. Build Q4_K_M-imatrix (940.38 MiB, 8/8 battery)
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix.gguf models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-Q4_K_M-imatrix.gguf Q4_K_M 4

# 2. Build v1.4-IQ3_M-embiq3xxs (643.32 MiB, 7/8 battery)
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --token-embedding-type iq3_xxs models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf IQ3_M 4

# 3. Build v1.8-sel-485m (484.99 MiB, 6/8 battery, surgical sGPSQ)
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --tensor-type-file configs\v1_8_sel_485m.txt models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-v1.8-sel-485m.gguf IQ2_S 4
```

*(Note: exact SHA256 hashes of every original build are logged in [metadata/SHA256SUMS.txt](metadata/SHA256SUMS.txt). Because `v1.5-auto-525m` depends on `--target-size 525m`, generate your own `imatrix` first and pass it through `llama-quantize --imatrix <file> --target-size 525m --target-scoring estimated`.)*

---

## Key Breakthrough: Surgical Gate-Priority SwiGLU Quantization (sGPSQ, Zero Extra Bytes)

Across **10 out of 10** `llama-quantize --target-size --target-scoring estimated` builds (`400` to `650 MiB`), **`0` of `280`** SwiGLU layer pairs gave `ffn_gate > ffn_up`. Because `ffn_gate` and `ffn_up` read the same input vector `x`, `llama-imatrix` records identical activation stats for both, ignoring the nonlinear `SiLU()` elbow on `ffn_gate`.

On **`1,530` strictly held-out unseen WikiText-2 tokens** (`v1.9`, zero overlap with `chunks 0..3` or calibration data):
- **Blindly flipping all `gate < up` pairs hurt above `435 MiB`:** `+16.99%` KLD (`z = +2.95`) at `560 MiB`, `+9.59%` (`z = +1.82`) at `525 MiB`, and `+1.85%` (`z = +0.41`) at `485 MiB`.
- **Surgical `--gate-types iq1_s` (`bytes_diff = +0`) never hurt any budget:** `+0.12%` tie at `525 MiB`, **`-8.58%` (`z = -1.98`) at `485 MiB`**, **`-11.07%` (`z = -3.24`) at `435 MiB`**, and **`-10.61%` (`z = -3.42`) at `400 MiB`**.
- **Flagship `v1.8-sel-485m` (`484.99 MiB`, `6.08x` smaller, only `4` `iq1_s` gates flipped)** jumped from `4/20` to **`9/20`** deep eval and passed **`6/8`** usability battery checks (including `exec_code_dedupe` 3/3 unit tests and 3-fact 1,554-token RAG), beating both full swap (`4/8`) and global no-1-bit `v1.9-no1b-485m` (`4/8`, `0/3` RAG).

![QuantLab v1.9 Out-of-Sample Proof](results/charts/quantlab_v1_9_holdout_proof.png)

![QuantLab v1.8 Surgical sGPSQ Phase Transition](results/charts/quantlab_v1_8_phase_transition.png)

![QuantLab v1.8 Sub-400 MiB Frontier](results/charts/quantlab_v1_8_sub400_frontier.png)

### Reproduce sGPSQ in Two Commands
```powershell
# 1. Flip ONLY ffn_gate == iq1_s pairs from any llama-quantize --target-size build log
python scripts/gpsq_swap.py --input results\v1_5_build_logs\v1.5-auto-485m.log --output configs\my_sgpsq_485m.txt --gate-types iq1_s

# 2. Quantize with identical byte count (+0 B)
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --tensor-type-file configs\my_sgpsq_485m.txt models\Qwen2.5-1.5B-Instruct-f16.gguf models\my-sgpsq-485m.gguf IQ2_S 4
```

---

## v2.0 Capstone Check: On-Policy Self-Calibration (`+0` B)

Replacing `v1.3` multi-domain `imatrix` with `qwen-1.5b-imatrix-onpolicy-v2.0.gguf` (`24` disjoint `Q8_0` proxy answers, `KLD 0.0022` vs F16, interleaved with WikiText-2 train prose; `20` chunks on F16) produced a **statistical tie on `1,530` held-out unseen tokens (`|z| <= 0.49`)**:
- `v2.0-onpolicy-sel-485m` (`484.99 MiB`, `661.0 MiB` @ 4K): KLD `0.7146` vs `0.7196` (`-0.69%`, `z = -0.15`), `7/20` deep, `5/8` battery (`clamp` 4/4, `3/3` RAG).
- `v2.0-onpolicy-sel-435m` (`435.00 MiB`, `615.3 MiB` @ 4K): KLD `1.2947` vs `1.2936` (`+0.08%`, `z = +0.02`), lifted deep `4/20 -> 6/20` and battery `1/8 -> 2/8`.
- `v2.0-onpolicy-sel-400m` (`400.00 MiB`, `518.8 MiB` @ 4K): KLD `1.6742` vs `1.6479` (`+1.60%`, `z = +0.49`), lifted deep `2/20 -> 4/20`, lost `3/3` RAG (`0/3`).

---

## v1.0 Baseline: CPU vs Vulkan iGPU & Uncalibrated K-Quants

Pure CPU beat Vulkan iGPU `2.02x` to `2.32x` on reply speed (`llama-bench -t 4 -p 128 -n 128 -r 3 -fa off`), while uncalibrated `Q3_K_M` hit a sharp KLD spike (`0.1968`, `83.73%` top-token match).

![QuantLab Benchmark Summary](results/charts/quantlab_benchmark.png)

| Format | Size (MB) | Shrink vs F16 | CPU PP (tok/s) | CPU TG (tok/s) | Vulkan PP (tok/s) | Vulkan TG (tok/s) | Uncal Mean KLD | Same Top Token |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| F16 | 2950.4 | baseline | 21.20 +/- 12.20 | 1.70 +/- 0.12 | 43.01 +/- 17.11 | 0.84 +/- 0.03 | baseline | 100.00% |
| Q8_0 | 1570.3 | 46.8% | 36.39 +/- 1.42 | 3.88 +/- 0.26 | 104.46 +/- 6.49 | 1.67 +/- 0.23 | 0.0022 | 98.43% |
| Q5_K_M | 1072.9 | 63.6% | 71.25 +/- 11.12 | 6.32 +/- 0.53 | 126.24 +/- 4.51 | 2.72 +/- 0.18 | 0.0228 | 91.57% |
| Q4_K_M | 940.4 | 68.1% | 55.29 +/- 8.63 | 6.43 +/- 0.46 | 143.76 +/- 2.24 | 3.18 +/- 0.34 | 0.0532 | 91.37% |
| Q3_K_M | 786.0 | 73.4% | 76.02 +/- 9.83 | 7.94 +/- 0.56 | 152.10 +/- 9.81 | 3.78 +/- 0.04 | 0.1968 | 83.73% |

---

## Complete Visual History (`v1.1` to `v1.7`, Expand to View)

<details>
<summary><b>v1.7: Initial GPSQ Discovery (3-Way Causal Proof & 1-Bit/Ternary Limits)</b></summary>

Exact-byte 3-way permutation (`498,445,920 B`, `475.36 MiB`, `1,020` tok): `ffn_up=iq1_s` beat `ffn_gate=iq1_s` by `-15.34%` KLD (`z = -3.33`) and `ffn_down=iq1_s` by `-14.59%` (`z = -3.14`). Even isolated strictly to `ffn_gate`, `Q1_0` (`PPL 2,261-2,976`) and `TQ1_0` (`PPL 670,026`) collapsed. Report: [docs/V1_7_GPSQ_BREAKTHROUGH.md](docs/V1_7_GPSQ_BREAKTHROUGH.md).

![QuantLab v1.7 GPSQ Proof](results/charts/quantlab_v1_7_gpsq_proof.png)
![QuantLab v1.7 Honesty Check](results/charts/quantlab_v1_7_gpsq_robustness.png)
</details>

<details>
<summary><b>v1.6: Asymmetric SwiGLU Win (`485.49 MiB`), `400 MiB` Record & Real-World Usability Battery</b></summary>

`v1.6-asym-495m` beat `v1.5-auto-485m` across every metric (`10/20` vs `4/20` deep eval). `v1.6-auto-400m` (`400.00 MiB`, `7.38x` smaller) achieved `15.12x` lower PPL vs `IQ1_S`. All `7/7` tested models down to `485.49 MiB` passed 3-turn memory, bullets, stability, and 3-fact 1.5K RAG. Report: [docs/V1_6_USABILITY_REPORT.md](docs/V1_6_USABILITY_REPORT.md).

![QuantLab v1.6 Extreme Curve](results/charts/quantlab_v1_6_extreme_curve.png)
![QuantLab v1.6 Usability Battery](results/charts/quantlab_v1_6_usability_battery.png)
</details>

<details>
<summary><b>v1.5: Auto-Pareto, Tied-Embedding Cliff & 4K `q8_0` KV-Cache Win</b></summary>

`v1.5-auto-525m` (`524.99 MiB`) scored `12/20` deep at `653.5 MiB` RAM. Dropping `token_embd` to `q2_0` detonated KLD `10.9x` (`0.256 -> 2.788`), and `Q2_0`/`TQ2_0`/`PTQ1_0` collapsed (`0.000%` top-1). Enabling `-KvQuant` (`q8_0` KV cache + Flash Attention) cut 4K RAM `-75.7 MiB` and doubled speed (`1.99x`); `q4_0` KV broke. Report: [docs/V1_5_BREAKTHROUGH_REPORT.md](docs/V1_5_BREAKTHROUGH_REPORT.md).

![QuantLab v1.5 Frontier](results/charts/quantlab_v1_5_frontier.png)
![QuantLab v1.5 Embedding Cliff](results/charts/quantlab_v1_5_embedding_cliff.png)
![QuantLab v1.5 KV Cache](results/charts/quantlab_v1_5_kvcache.png)
</details>

<details>
<summary><b>v1.4: X-Ray Super-Weights, Layer Pruning & Real Windows Peak RAM</b></summary>

Only 4 edge layers hold giant outliers (`blk.1.ffn_down` Kurt `5,054`). `v1.4-IQ3_M-embiq3xxs` (`643.32 MiB`) fit `834.7 MiB` peak RAM (`6/8` unseen held-out, `14/20` deep, `7/8` battery). `q6_K` overrides backfired at `527 MiB` (`+34.09%` KLD), and pruning `blk.9` raised KLD to `0.2395`. Report: [docs/V1_4_XRAY_REPORT.md](docs/V1_4_XRAY_REPORT.md).

![QuantLab v1.4 X-Ray Profile](results/charts/quantlab_v1_4_xray_profile.png)
![QuantLab v1.4 X-Ray Gains](results/charts/quantlab_v1_4_xray_gains.png)
![QuantLab v1.4 RAM vs Holdout](results/charts/quantlab_v1_4_ram_holdout.png)
</details>

<details>
<summary><b>v1.3: Leak-Free Multi-Domain `imatrix` & Surgical Mixed Precision</b></summary>

`v1.3-IQ3_M-embq4` (`683.31 MiB`) cut Mean KLD `-19.4%` (`0.1684 -> 0.1357`) at the exact same byte size, beating `740.69 MiB` `IQ3_M-imatrix`. `v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB`) cut KLD `-33.0%` vs `IQ2_XS-imatrix` at `12.29 tok/s`. Report: [docs/V1_3_BREAKTHROUGH_REPORT.md](docs/V1_3_BREAKTHROUGH_REPORT.md).

![QuantLab v1.3 Breakthrough](results/charts/quantlab_v1_3_breakthrough.png)
![QuantLab v1.3 Speed vs Capability](results/charts/quantlab_v1_3_speed_vs_capability.png)
</details>

<details>
<summary><b>v1.2: Compression Floor (`698 MiB` Down to `365 MiB` `Q1_0`)</b></summary>

`IQ3_M-embq4-imatrix` (`683.31 MiB`) beat `786 MiB` uncalibrated `Q3_K_M` while saving `102.69 MiB`. Below `525 MiB`, default problem solving collapsed into loops, and `Q1_0` (`364.52 MiB`) hit PPL `68.4 billion`.

![QuantLab v1.2 Compression Cliff](results/charts/quantlab_v1_2_compression_cliff.png)
![QuantLab v1.2 Problem Solving](results/charts/quantlab_v1_2_problem_solving.png)
</details>

<details>
<summary><b>v1.1: `imatrix` Calibration, Q3 Rescue & Smoke Checks</b></summary>

`imatrix` cut `Q3_K_M` KLD nearly in half (`0.1968 -> 0.105645`) and `Q4_K_M` by `-37.5%` (`0.0532 -> 0.033238`) for `+224` bytes. Full raw outputs: [results/reports/smoke_test_report.md](results/reports/smoke_test_report.md).

| Format | Size (MiB) | Paired PPL | Mean KLD vs F16 | Same Top Token | Worst Delta p | Paired v1.1 `tg128` (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Q5_K_M-imatrix | 1,072.94 | 9.2705 +/- 1.2227 | 0.020264 +/- 0.003152 | 94.706% | -40.181% | 4.80 +/- 0.43 |
| Q4_K_M-imatrix | 940.38 | 9.3274 +/- 1.2223 | 0.033238 +/- 0.002295 | 93.725% | -29.006% | 6.16 +/- 2.32 |
| Q3_K_M-imatrix | 786.00 | 10.2373 +/- 1.3877 | 0.105645 +/- 0.009201 | 87.647% | -66.791% | 6.23 +/- 1.68 |
| IQ3_M-imatrix | 740.69 | 10.4441 +/- 1.4019 | 0.137082 +/- 0.014800 | 83.725% | -94.450% | 5.78 +/- 0.67 |

![QuantLab v1.1 Overview](results/charts/quantlab_v1_1_overview.png)
![QuantLab v1.1 imatrix Impact](results/charts/quantlab_v1_1_imatrix_impact.png)
![QuantLab v1.1 CPU Speed](results/charts/quantlab_v1_1_cpu_speed.png)
![QuantLab v1.1 Smoke and RAM](results/charts/quantlab_v1_1_smoke_ram.png)
</details>

---

## Quick Commands

```powershell
# Check RAM, power state, and active background apps
powershell -ExecutionPolicy Bypass -File scripts/check_env.ps1

# Interactive launcher (add -LowRam for -c 512, -KvQuant for 4K q8_0 KV cache)
powershell -ExecutionPolicy Bypass -File scripts/run_model.ps1 -Model qwen-1.5b-v1.8-sel-485m.gguf -Mode cli -LowRam -KvQuant

# OpenAI-compatible local server on http://127.0.0.1:8080
powershell -ExecutionPolicy Bypass -File scripts/start_server.ps1 -Model qwen-1.5b-Q4_K_M-imatrix.gguf -LowRam

# Verify SHA256 hashes of all 87 local files
python scripts/verify_models.py --hash-only

# Dry-run Hugging Face upload plan (modern `hf` CLI only with -Execute)
powershell -ExecutionPolicy Bypass -File scripts/publish_hf.ps1
```

## Repository Layout
- `BREAKTHROUGH.md`: Standalone guide to Surgical Gate-Priority SwiGLU Quantization (sGPSQ).
- `MODELS_GUIDE.md`: Plain-English model picker and honest RAM reality check.
- `METHODOLOGY.md`: Quantization math, runtime constraints, and evaluation rules.
- `docs/`: `QUANTLAB_V2_0_PAPER.md`, `RESEARCH_PAPER_ELI5.md`, `V1_3_BREAKTHROUGH_REPORT.md`, `V1_4_XRAY_REPORT.md`, `V1_5_BREAKTHROUGH_REPORT.md`, `V1_6_USABILITY_REPORT.md`, `V1_7_GPSQ_BREAKTHROUGH.md`, and `LM_EVAL_GUIDE.md`.
- `metadata/`: `MANIFEST.json` (`87` entries), `SHA256SUMS.txt` (`87` hashes), and `DEPRECATED_MODELS.md`.
- `configs/`: Per-tensor surgical quantization configs (`v1_3` through `v1_9`).
- `ollama/`: Optional Ollama `Modelfile` templates.
- `hf_release/`: Hugging Face Model Card (`README.md`) with Apache 2.0 attribution.
- `scripts/`:
  - Core & launchers: `quant_math.py`, `run_model.ps1`, `start_server.ps1`, `check_env.ps1`, `publish_hf.ps1`, `chat_structured.py`, `verify_models.py`, `build_manifest.py`.
  - sGPSQ tool: `gpsq_swap.py` (`--gate-types iq1_s`).
  - Benchmarks & evals: `benchmark.py`, `eval_quality.py`, `bench_v1_1.py` .. `bench_v1_6.py`, `eval_v1_4_usability.py`, `eval_v1_5_deep.py`, `eval_v1_5_kvcache.py`, `eval_v1_6_usability_battery.py`.
  - Experiment runners: `run_v1_4_suite.py` .. `run_v1_9_suite.py`, `build_onpolicy_calib_v1_7.py`, `run_v2_0_onpolicy_suite.py`.
  - Chart builders: `make_charts.py` .. `make_v2_0_chart.py`.
- `results/`: Raw CSV/JSON/Markdown reports and all `23` tracked PNG charts (`.kld` logits excluded via `.gitignore`).
- `models/`, `models_archive/`, and `data/`: Local-only weights, archive copies, and calibration/eval datasets (gitignored).

## Conclusion (`v1.0` to `v2.0`, Explained Simply)

Imagine a giant **`2,950`-page storybook** that teaches your laptop how to chat, do math, and fix code. On a normal 8 GB laptop, that giant book is way too heavy to carry around with a browser open.

So across **10 rounds (`v1.0` to `v2.0`)** and **87 saved book copies**, we tried shrinking that book smaller and smaller without losing the story. Here is what we actually learned:

1. **You can shrink it a lot, if you shrink the smart way.** Just squeezing every page equally makes the story blurry fast. Studying which pages matter most first (`imatrix`) and protecting the important pages kept almost all the smarts at **`643 MiB` (`7/8` real-world checks, `14/20` exam)** instead of `2,950 MiB`.
2. **One tiny mistake was hurting small books for free.** Inside the model's thinking blocks, a faucet handle (`ffn_gate`) turns information on or off, and a straight pipe (`ffn_up`) just carries it. Because both see the same input, `llama.cpp`'s auto-tuner starved the handle down to tiny `1.56-bit` (`iq1_s`) pieces. **Moving just those tiny `iq1_s` handles onto the pipe (zero extra bytes!)** kept our **`485 MiB` book (`6x` smaller!)** smart enough to pass **`6/8` real-world checks and `9/20` exam questions** (`2.25x` better than default `4/20`).
3. **Do not overdo a good trick.** Flipping *every* handle and pipe pair hurt bigger books (`+17%` worse at `560 MiB`, `+9.6%` worse at `525 MiB`) when we checked on brand-new unseen text (`1,530` tokens). Only fix the tiny `iq1_s` handles.
4. **There is a real floor, and we found it.**
   - **`940 MiB` (`Q4_K_M-imatrix`):** gets almost everything right (`8/8` checks).
   - **`643 MiB` (`v1.4-IQ3_M-embiq3xxs`):** best everyday tiny helper (`7/8` checks, `< 900 MiB` RAM).
   - **`485 MiB` (`v1.8-sel-485m`):** smallest book you should actually chat with (`6/8` checks, `660 MiB` RAM).
   - **`400 MiB` (`v1.8-inv-auto-400m`):** still remembers facts hidden in long notes, but stumbles on math and code.
   - **`335 MiB` (`v1.8-floor-335m`):** completely garbled (`PPL 2,175`). That is the bottom of the cliff.
5. **Knowing when to stop matters too.** In `v2.0`, teaching the model from its own `Q8_0` answers tied our `v1.3` study guide on unseen text, telling us we had already hit the practical ceiling for this `1.5B` model on this laptop.

**The big lesson in one sentence:** Making AI smaller is not about chopping pages blindly. It is about saving your sharpness for the parts that actually flip decisions, checking real answers instead of trusting one number, keeping your mistakes honest, and knowing exactly where the floor is.

## License
Code, scripts, and documentation are released under the [MIT License](LICENSE). Quantized `Qwen2.5-1.5B-Instruct` GGUF weights inherit the upstream Apache 2.0 License from `Qwen/Qwen2.5-1.5B-Instruct`.
