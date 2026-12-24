# QuantLab v1.1: Shrinking a Small AI Model for Everyday Laptops (ELI5)

*A plain-English research write-up anyone can read, based only on real tests run on `Qwen2.5-1.5B-Instruct` inside `C:\Users\Acer\Desktop\Quant-LAB`.*

## 1. The Big Idea

Imagine trying to pack a giant, thick storybook into a small school backpack. If you cram the whole book in, it weighs too much and barely fits. If you copy only the key words and draw quick sketches of the pictures, it shrinks to a quarter of the size and slips right into the bag.

An AI model works the same way. Its brain is just a huge list of decimal numbers (called **weights**). On disk, the original `Qwen2.5-1.5B-Instruct-f16.gguf` takes **2,950.35 MiB** (almost 3 GiB). On a normal 8 GB Windows laptop that already has a browser, chat app, and code editor open, keeping a 3 GiB model comfortable is hard and slow.

Our goal in QuantLab v1.1 was simple: shrink that model into smaller backpacks (down to **740.69 MiB**), keep every tiny 3-bit version safely archived so we can compare them honestly, and test whether they still think clearly, answer usefully, and run smoothly without errors.

## 2. What "Quantization" and "imatrix" Mean

- **Quantization (using fewer decimal places):** Instead of storing every number with high 16-bit precision (`F16`), we round those numbers to simpler 8-bit (`Q8_0`), 5-bit (`Q5_K_M`), 4-bit (`Q4_K_M`), or 3-bit (`Q3_K_M`, `IQ3_M`) steps. Fewer bits means a smaller file and less memory, just like rounding `$12.4839` to `$12.50`.
- **imatrix (the "importance matrix" cheat sheet):** If you shrink every page of a storybook the exact same way, important sentences get blurry too. With `imatrix`, we first let the model read a sample book (`data/calib_wiki_train.txt`) and mark which numbers matter the most. Then, when we shrink the model, the important pages stay sharper and the less important pages get sketched faster.
- **Best part about `imatrix`:** It added only **224 bytes** to each quantized file size (practically zero extra space) and **no measurable slowdown** on CPU (`Q3_K_M` and `Q3_K_M-imatrix` both generated at `6.23 tok/s` in the same paired session).

## 3. What We Tested

We kept and SHA256-verified all **9 runnable `.gguf` models** plus **1 calibration file** (`qwen-1.5b-imatrix.gguf`, 3.96 MiB, which is only used to build quantized models and is not a chat model).

| Model | Size (MiB) | Shrink vs F16 | Uses `imatrix`? | Plain-English Label |
| --- | ---: | ---: | :---: | --- |
| `Qwen2.5-1.5B-Instruct-f16.gguf` | 2,950.35 | baseline | No | Full-size teacher model |
| `qwen-1.5b-Q8_0.gguf` | 1,570.30 | 46.8% | No | Almost identical copy |
| `qwen-1.5b-Q5_K_M.gguf` | 1,072.94 | 63.6% | No | High quality (old v1.0) |
| `qwen-1.5b-Q5_K_M-imatrix.gguf` | 1,072.94 | 63.6% | Yes | High quality daily driver |
| `qwen-1.5b-Q4_K_M.gguf` | 940.38 | 68.1% | No | Balanced (old v1.0) |
| `qwen-1.5b-Q4_K_M-imatrix.gguf` | 940.38 | 68.1% | Yes | Balanced under-1-GiB pick |
| `qwen-1.5b-Q3_K_M.gguf` | 786.00 | 73.4% | No | Tiny 3-bit (old v1.0 warning) |
| `qwen-1.5b-Q3_K_M-imatrix.gguf` | 786.00 | 73.4% | Yes | Tiny 3-bit, much safer |
| `qwen-1.5b-IQ3_M-imatrix.gguf` | 740.69 | 74.9% | Yes | Smallest runnable file |

Every test ran on pure CPU (`-dev none -ngl 0 -t 4 -fa off`) with `llama.cpp` build `b13494` on a Windows 11 laptop (Intel Core i5-1135G7, 8 GB RAM).

## 4. What Happened

### Overview Chart
![QuantLab v1.1 Overview](../results/quantlab_v1_1_overview.png)

### Numbers at a Glance

| Model | File Size (MiB) | How Confused? (PPL) | Drift vs F16 (Mean KLD) | Same Top Word? | Paired CPU Write Speed (`tg128`, tok/s) | 8-Prompt Smoke Check |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `F16` (base) | 2,950.35 | 9.15 (paired: 9.05) | 0.0000 (ref) | 100.0% | n/a (v1.0: 1.70) | not re-run |
| `Q8_0` | 1,570.30 | 9.15 | 0.0022 | 98.4% | 3.75 +/- 0.55 | 5/8 |
| `Q5_K_M` | 1,072.94 | 9.32 | 0.0228 | 91.6% | 6.79 +/- 0.16 | not run |
| `Q5_K_M-imatrix` | 1,072.94 | 9.27 | 0.0203 | 94.7% | 4.80 +/- 0.43 | 6/8 |
| `Q4_K_M` | 940.38 | 9.40 | 0.0532 | 91.4% | 4.95 +/- 0.44 | not run |
| `Q4_K_M-imatrix` | 940.38 | 9.33 | 0.0332 | 93.7% | 6.16 +/- 2.32 | 5/8 |
| `Q3_K_M` | 786.00 | 10.87 | 0.1968 | 83.7% | 6.23 +/- 0.70 | 5/8 |
| `Q3_K_M-imatrix` | 786.00 | 10.24 | 0.1056 | 87.6% | 6.23 +/- 1.68 | 5/8 |
| `IQ3_M-imatrix` | 740.69 | 10.44 | 0.1371 | 83.7% | 5.78 +/- 0.67 | 5/8 |

### Plain-English Meaning of Every Metric

- **File size (how big is the backpack?):** Smaller files save disk space and fit more easily in tight RAM. `IQ3_M-imatrix` shrinks the original model by **74.9%** (nearly 4x smaller).
- **Perplexity / PPL (how confused was it?):** Lower means less surprised by real English text. Moving from `F16` (`9.05` paired base) to `Q5_K_M-imatrix` (`9.27`) or `Q4_K_M-imatrix` (`9.33`) barely moves confusion (+2.45% and +3.08%). Moving down to 3-bit raises confusion more clearly (`Q3_K_M-imatrix` `10.24`, +13.14%; `IQ3_M-imatrix` `10.44`, +15.42%; uncalibrated `Q3_K_M` `10.87`, +20.17%).
- **KL Divergence / Mean KLD (how far did it drift from the teacher?):** Lower means its word guesses match the full-size `F16` model more closely. This is where `imatrix` shines brightest:

![Before vs After imatrix Impact](../results/quantlab_v1_1_imatrix_impact.png)

  - `Q5_K_M`: `0.0228` dropped to `0.0203` (**-11.1%**, **1.13x** closer to F16), and top-word match rose from `91.6%` to `94.7%` (though its single worst confidence drop went slightly from `-36.02%` to `-40.18%`).
  - `Q4_K_M`: `0.0532` dropped to `0.0332` (**-37.5%**, **1.60x** closer to F16).
  - `Q3_K_M`: `0.1968` dropped to `0.1056` (**-46.3%**, **1.86x** closer to F16), and its worst single-word confidence drop shrank from `-96.29%` to `-66.79%`.
- **Same top word (how often did it pick the exact same next word as F16?):** Higher is better. `Q5_K_M-imatrix` matched `94.7%` of top picks. Uncalibrated `Q3_K_M` and `IQ3_M-imatrix` matched `83.7%` (roughly 1 in 6 words changed).
- **How fast did it talk (`tok/s`)?** Tokens are roughly short word pieces (about 3/4 of a word). In our paired v1.1 CPU session (when Windows had only **903.0 MiB free RAM** with Discord, Brave, ProtonVPN, Antigravity, and WebView2 open), the quantized models wrote replies at roughly **3.75 to 6.79 tok/s**, and reading speed (`pp128`) had very wide error bars because background apps shared the CPU.

![Paired CPU Reading vs Writing Speed](../results/quantlab_v1_1_cpu_speed.png)

- **Did it still follow directions? (8-prompt smoke test):** Numbers alone do not show real replies, so we asked 6 models the same 8 everyday questions at low-RAM settings (`-c 512 -np 1 --no-warmup`). Every single model ran with **zero crashes**.
  - All 6 answered `Canberra` (capital of Australia), solved `3 x 7 - 4 = 17`, summarized the power-outage paragraph, and honestly replied `I don't know.` when asked for a private laptop serial number.
  - All 6 wrapped the JSON answer in ````json ... ``` ` markdown fences even when told not to. The JSON inside was completely valid on every model, which tells us that habit comes from the base `1.5B` model, not from quantization.
  - **The clearest real-world bug gap:** on the Python off-by-one bug prompt, **uncalibrated `Q3_K_M` was the only model that failed**, inventing the broken code `range(len(items) + 1, len(items) + 2)`. Every `-imatrix` model (`Q5_K_M-imatrix`, `Q4_K_M-imatrix`, `Q3_K_M-imatrix`, `IQ3_M-imatrix`) and `Q8_0` gave the right fix `range(len(items))`.
  - Strict word counts were hit-or-miss for every 1.5B model: only `Q5_K_M-imatrix` stayed at 18 words AND included both `CPU` and `RAM` on the multi-constraint prompt.

![Memory Footprint and Smoke Test](../results/quantlab_v1_1_smoke_ram.png)

## 5. Which One Should You Pick?

- **Normal laptop (8 GB+ RAM):** Pick **`Q5_K_M-imatrix` (1,072.94 MiB)**. It stays very close to the teacher (`0.0203` Mean KLD, `94.7%` top-word match) and scored highest (`6/8`) on our practical smoke test.
- **Tighter disk or RAM (under 1 GiB file):** Pick **`Q4_K_M-imatrix` (940.38 MiB)**. For only `154.38 MiB` more than `Q3_K_M-imatrix`, it cuts drift by **3.18x** (`0.0332` vs `0.1056`).
- **Very tight free RAM (~1 GB free RAM available):** Pick **`Q3_K_M-imatrix` (786.00 MiB)** with `-LowRam` (`-c 512 -b 128 -ub 64 -np 1`).
- **Smallest file possible:** Pick **`IQ3_M-imatrix` (740.69 MiB)**, which saves `45.31 MiB` more than `Q3_K_M-imatrix`, while remembering its rare-token drift is higher (`max KLD 5.39`, worst drop `-94.45%`).
- **Extra RAM and want the closest match to F16:** Pick **`Q8_0` (1,570.30 MiB)**.
- **Can a 1 GB *total* RAM computer run these smoothly?** Honestly, no. Even `IQ3_M-imatrix` weights take `740.69 MiB`, plus `14.0 MiB` KV cache at `-c 512`, plus `llama.cpp` scratch buffers and the operating system. With 1 GB of *free* RAM (for example a 2 GB+ machine), `-LowRam` works. With 1 GB of *total* RAM, you need a smaller base model (like 0.5B).

## 6. Honest Limits

- **One small model only:** Everything here is `Qwen2.5-1.5B-Instruct`. Larger models (7B, 8B, 14B) behave differently when shrunk to 3-bit or 4-bit.
- **One laptop:** Tested on a single Windows 11 laptop (`i5-1135G7`, 8 GB RAM) with real background apps open (`903.0 MiB` free RAM during the v1.1 CPU speed run). That explains why the v1.1 speed error bars are wide and why speed rankings between `Q4_K_M` and `Q5_K_M` shifted compared to the cleaner v1.0 session.
- **Short text test:** WikiText-2 KLD used `--chunks 2` at `-c 512` (`510` scored tokens). That separates the quantization tiers cleanly with paired KLD error bars, but it is not a full leaderboard run.
- **Small prompt set:** Our 8-prompt smoke test is a practical inspection tool, not a statistical exam. Full side-by-side replies live in [smoke_test_report.md](../results/smoke_test_report.md).

## 7. v1.2 Update: How Low Can We Go? (Pushing Down to 365 MiB)

After v1.1, we asked a follow-up question: **what is the absolute smallest size where `Qwen2.5-1.5B-Instruct` still solves real problems instead of turning into gibberish?**

We built **12 smaller `imatrix` models** all the way down to **`364.52 MiB`** (`Q1_0`, **8.09x smaller** than F16) and tested every single one on KLD/PPL and an 8-task problem-solving exam (word problem math, algebra, logic ordering, number sequence, combinatorics, Python bug fix, binary search, and JSON budget math).

![QuantLab v1.2 Compression Cliff](../results/quantlab_v1_2_compression_cliff.png)

### The Big Secret Inside Qwen2.5-1.5B
Its word dictionary (tied `token_embd` table, `151,936` words) is **huge** for a tiny model (`445.12 MiB` in F16). Default tiny quantizations still leave that dictionary large (`~153 MiB`), squeezing the actual thinking layers instead. When we trimmed **only the dictionary** (`--token-embedding-type q4_K`) and kept the thinking layers at `IQ3_M`, we got:

- **`IQ3_M-embq4-imatrix` (`683.31 MiB`, 76.8% smaller than F16):**
  - **57.38 MiB smaller** than `IQ3_M-imatrix` (`740.69 MiB`) and **102.69 MiB smaller** than uncalibrated `Q3_K_M` (`786.00 MiB`).
  - **Lower KLD (`0.1684`) and lower PPL (`10.67`)** than uncalibrated `Q3_K_M` (`0.1968` / `10.87`).
  - **Faster CPU speed** than `IQ3_M-imatrix` (`7.57 +/- 0.04` vs `7.02 +/- 0.18 tok/s` decode, `93.67` prompt read).
  - **Still solved the practical tasks:** `$20` word problem, `95` sequence, `total += x` bug explanation + fix, exact JSON (`leftover: 7`, wrapped in fences), and reached `x = 35 / 5` on algebra before the 110-token cap.

![QuantLab v1.2 Problem-Solving Matrix and Speed](../results/quantlab_v1_2_problem_solving.png)

### Where Everything Breaks (The Real Cliff)
- **`IQ3_XXS-imatrix` (`637.82 MiB`) and `Q2_K-imatrix` (`644.98 MiB`):** Still speak clearly and solve algebra (`x = 7`), but JSON math breaks (`leftover: 8` or `1`).
- **`IQ2_M-imatrix` (`573.22 MiB`):** Fast (`9.72 tok/s` CPU) and the **lowest build** that still got algebra (`x = 7`) and `total += x` right (1/8 strict).
- **`target500m-imatrix` (`500.00 MiB`) & `IQ2_XS-embq4-imatrix` (`497.02 MiB`):** Fast (`9.49` to `10.99 tok/s`), proving trimming embeddings beat `--target-size 500m` on KLD (`0.6805` vs `0.7666`), **but** problem solving collapses (`0/8` to `1/8`, looping replies).
- **`IQ1_M` (`442.95 MiB`), `IQ1_S` (`416.31 MiB`), and `Q1_0` (`364.52 MiB`):** Total collapse. `Q1_0` hit PPL **68.4 billion** and repeated garbage characters (`Почем'gc'gc...`).

**Bottom line:** On `Qwen2.5-1.5B-Instruct`, **~683 MiB (`IQ3_M-embq4-imatrix`)** is the lowest size we tested that keeps JSON math, code bug fixing, and basic word problems intact.

## 8. v1.3 Breakthrough: Smarter Teaching + Layer Surgery (Down to 527 MiB)

In v1.3, we asked: **can we teach the `imatrix` cheat sheet better stuff (code, JSON, math, and chat, not just Wikipedia) AND protect only the smallest, most important thinking parts?**

Yes! Keeping `eval_corpus.txt` completely untouched (zero cheating):
- **`v1.3-IQ3_M-embq4` (`683.31 MiB`, 76.8% smaller than F16):** Exact same file size as v1.2, yet Mean KLD dropped **19.4%** (`0.1684 -> 0.1357`) and PPL dropped (`10.67 -> 10.31`). That **beat the bigger `740.69 MiB` `IQ3_M-imatrix`** (`57.38 MiB` larger!) while keeping JSON `leftover: 7`, `$20`, `x = 7`, `11`, and `5/8` on the smoke test.
- **`v1.3-IQ3_M-embq3` (`653.75 MiB`, 77.8% smaller than F16):** Tighter dictionary (`q3_K`), scoring **`4/8` strict on problem solving** and **`5/8` on the smoke test** at `8.13 tok/s` (JSON `leftover` slipped to `8`).
- **`v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB`, 82.1% smaller than F16):** By protecting attention, the first/last 2 layers, and `ffn_down`, this **527 MiB** build cut KLD by **33.0%** vs `524.84 MiB` `IQ2_XS` (`0.6577 -> 0.4406`), jumped from `0/8` loops to **`3/8` problem solving** and **`5/8` smoke test**, and ran at **`12.29 tok/s`** on pure CPU!

![QuantLab v1.3 Breakthrough](../results/quantlab_v1_3_breakthrough.png)

![QuantLab v1.3 Speed vs Capability](../results/quantlab_v1_3_speed_vs_capability.png)

Honest catch: below `683 MiB`, JSON subtraction slips (`leftover: 8` or `1`), and `527 MiB` occasionally mixes up code explanations or copies summary sentences verbatim. Every deprecated model is saved safely under `models_archive/` and `models_archive/deprecated/` (see [V1_3_BREAKTHROUGH_REPORT.md](V1_3_BREAKTHROUGH_REPORT.md) and [DEPRECATED_MODELS.md](../metadata/DEPRECATED_MODELS.md)).

## 9. How Anyone Can Run It

1. Download the code repo (no giant model files live in Git):
   ```powershell
   git clone https://github.com/ZRayce/Quant-Lab.git
   cd Quant-Lab
   ```
2. Grab a `.gguf` file from Hugging Face (planned host: `ZRayce/QuantLab-Qwen2.5-1.5B-Instruct-GGUF`) and place it in `models_archive/`.
3. Check your RAM and power state first:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/check_env.ps1
   ```
4. Launch the model with one command (CPU-safe defaults, add `-LowRam` for tight memory):
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/run_model.ps1 -Model qwen-1.5b-Q4_K_M-imatrix.gguf -Mode cli -LowRam
   ```

To verify file integrity before or after downloading, compare hashes against [SHA256SUMS.txt](../metadata/SHA256SUMS.txt) or run `python scripts/verify_models.py --hash-only`.
