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
![QuantLab v1.1 Overview](../results/charts/quantlab_v1_1_overview.png)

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

![Before vs After imatrix Impact](../results/charts/quantlab_v1_1_imatrix_impact.png)

  - `Q5_K_M`: `0.0228` dropped to `0.0203` (**-11.1%**, **1.13x** closer to F16), and top-word match rose from `91.6%` to `94.7%` (though its single worst confidence drop went slightly from `-36.02%` to `-40.18%`).
  - `Q4_K_M`: `0.0532` dropped to `0.0332` (**-37.5%**, **1.60x** closer to F16).
  - `Q3_K_M`: `0.1968` dropped to `0.1056` (**-46.3%**, **1.86x** closer to F16), and its worst single-word confidence drop shrank from `-96.29%` to `-66.79%`.
- **Same top word (how often did it pick the exact same next word as F16?):** Higher is better. `Q5_K_M-imatrix` matched `94.7%` of top picks. Uncalibrated `Q3_K_M` and `IQ3_M-imatrix` matched `83.7%` (roughly 1 in 6 words changed).
- **How fast did it talk (`tok/s`)?** Tokens are roughly short word pieces (about 3/4 of a word). In our paired v1.1 CPU session (when Windows had only **903.0 MiB free RAM** with Discord, Brave, ProtonVPN, Antigravity, and WebView2 open), the quantized models wrote replies at roughly **3.75 to 6.79 tok/s**, and reading speed (`pp128`) had very wide error bars because background apps shared the CPU.

![Paired CPU Reading vs Writing Speed](../results/charts/quantlab_v1_1_cpu_speed.png)

- **Did it still follow directions? (8-prompt smoke test):** Numbers alone do not show real replies, so we asked 6 models the same 8 everyday questions at low-RAM settings (`-c 512 -np 1 --no-warmup`). Every single model ran with **zero crashes**.
  - All 6 answered `Canberra` (capital of Australia), solved `3 x 7 - 4 = 17`, summarized the power-outage paragraph, and honestly replied `I don't know.` when asked for a private laptop serial number.
  - All 6 wrapped the JSON answer in ````json ... ``` ` markdown fences even when told not to. The JSON inside was completely valid on every model, which tells us that habit comes from the base `1.5B` model, not from quantization.
  - **The clearest real-world bug gap:** on the Python off-by-one bug prompt, **uncalibrated `Q3_K_M` was the only model that failed**, inventing the broken code `range(len(items) + 1, len(items) + 2)`. Every `-imatrix` model (`Q5_K_M-imatrix`, `Q4_K_M-imatrix`, `Q3_K_M-imatrix`, `IQ3_M-imatrix`) and `Q8_0` gave the right fix `range(len(items))`.
  - Strict word counts were hit-or-miss for every 1.5B model: only `Q5_K_M-imatrix` stayed at 18 words AND included both `CPU` and `RAM` on the multi-constraint prompt.

![Memory Footprint and Smoke Test](../results/charts/quantlab_v1_1_smoke_ram.png)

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
- **Small prompt set:** Our 8-prompt smoke test is a practical inspection tool, not a statistical exam. Full side-by-side replies live in [smoke_test_report.md](../results/reports/smoke_test_report.md).

## 7. v1.2 Update: How Low Can We Go? (Pushing Down to 365 MiB)

After v1.1, we asked a follow-up question: **what is the absolute smallest size where `Qwen2.5-1.5B-Instruct` still solves real problems instead of turning into gibberish?**

We built **12 smaller `imatrix` models** all the way down to **`364.52 MiB`** (`Q1_0`, **8.09x smaller** than F16) and tested every single one on KLD/PPL and an 8-task problem-solving exam (word problem math, algebra, logic ordering, number sequence, combinatorics, Python bug fix, binary search, and JSON budget math).

![QuantLab v1.2 Compression Cliff](../results/charts/quantlab_v1_2_compression_cliff.png)

### The Big Secret Inside Qwen2.5-1.5B
Its word dictionary (tied `token_embd` table, `151,936` words) is **huge** for a tiny model (`445.12 MiB` in F16). Default tiny quantizations still leave that dictionary large (`~153 MiB`), squeezing the actual thinking layers instead. When we trimmed **only the dictionary** (`--token-embedding-type q4_K`) and kept the thinking layers at `IQ3_M`, we got:

- **`IQ3_M-embq4-imatrix` (`683.31 MiB`, 76.8% smaller than F16):**
  - **57.38 MiB smaller** than `IQ3_M-imatrix` (`740.69 MiB`) and **102.69 MiB smaller** than uncalibrated `Q3_K_M` (`786.00 MiB`).
  - **Lower KLD (`0.1684`) and lower PPL (`10.67`)** than uncalibrated `Q3_K_M` (`0.1968` / `10.87`).
  - **Faster CPU speed** than `IQ3_M-imatrix` (`7.57 +/- 0.04` vs `7.02 +/- 0.18 tok/s` decode, `93.67` prompt read).
  - **Still solved the practical tasks:** `$20` word problem, `95` sequence, `total += x` bug explanation + fix, exact JSON (`leftover: 7`, wrapped in fences), and reached `x = 35 / 5` on algebra before the 110-token cap.

![QuantLab v1.2 Problem-Solving Matrix and Speed](../results/charts/quantlab_v1_2_problem_solving.png)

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

![QuantLab v1.3 Breakthrough](../results/charts/quantlab_v1_3_breakthrough.png)

![QuantLab v1.3 Speed vs Capability](../results/charts/quantlab_v1_3_speed_vs_capability.png)

Honest catch: below `683 MiB`, JSON subtraction slips (`leftover: 8` or `1`), and `527 MiB` occasionally mixes up code explanations or copies summary sentences verbatim. Every deprecated model is saved safely under `models_archive/` and `models_archive/deprecated/` (see [V1_3_BREAKTHROUGH_REPORT.md](V1_3_BREAKTHROUGH_REPORT.md) and [DEPRECATED_MODELS.md](../metadata/DEPRECATED_MODELS.md)).

## 9. v1.4 Update: X-Raying the Brain & Measuring Real RAM

In v1.4, we took an X-ray inside the model using `llama-imatrix --show-statistics`. Imagine finding out that out of 28 storybook pages, only **4 pages** (`blk.1`, `blk.2`, `blk.26`, `blk.27`) hold giant neon highlights (outlier spikes up to **5,054** kurtosis in `blk.1.ffn_down`!), while the middle pages (`blk.6..20`) stay calm and quiet.

![X-Ray Inside Qwen2.5-1.5B-Instruct](../results/charts/quantlab_v1_4_xray_profile.png)

What we tested (and what actually worked vs flopped):
- **Protecting those 4 neon pages helped below 500 MiB:**
  - `v1.4-xray-486m` (`486.37 MiB`, **83.5% smaller** than F16) beat `IQ2_XXS-imatrix` (`487.35 MiB`) by **-33.64% KLD** (`1.0446 -> 0.6932`) and beat `target500m-imatrix` (`500.00 MiB`).
  - `v1.4-xray-436m` (`435.88 MiB`, **85.2% smaller**) cut KLD by **-59.44%** and dropped PPL **5.78x lower** (`156.80 -> 27.10`) vs `IQ1_M-imatrix`. (Both still struggle at problem solving below 500 MiB.)
- **Honest flop at 527 to 581 MiB:** Giving those 4 pages super-thick `q6_K` armor at `527 MiB` starved the quiet middle pages, making drift **34.09% worse** than `v1.3-surg-swiglu-d2s-g2xs`. Balanced sharing wins above 500 MiB; super-weight rescue shines below 500 MiB!
- **New real-world RAM champion (`v1.4-IQ3_M-embiq3xxs`, `643.32 MiB`):** By trimming just the word dictionary to `iq3_xxs`, it used only **`834.7 MiB` of real Windows peak RAM** (saving `164.7 MiB` vs `v1.3-IQ3_M-embq4` at `999.4 MiB`), scored **`6/8` on 8 brand-new unseen prompts**, and passed strict fence-free JSON (`total_usd: 41`) via `scripts/chat_structured.py`!
- **Layer pruning (`v1.4-prune-blk9`, 27 layers, `634.21 MiB`):** Removing the calmest layer (`blk.9`) kept worst confidence drop lowest under 900 MiB (`-74.95%`), though KLD climbed and JSON math slipped, so we archived it.

![QuantLab v1.4 Matched-Size KLD Comparisons](../results/charts/quantlab_v1_4_xray_gains.png)

![QuantLab v1.4 Measured Peak RAM vs Held-Out Score](../results/charts/quantlab_v1_4_ram_holdout.png)

Full technical details and negative ablations are in [V1_4_XRAY_REPORT.md](V1_4_XRAY_REPORT.md).

## 10. v1.5 Update: Letting the Math Tool Pick, 20-Prompt Exam & 4K Memory Mode

In v1.5, instead of guessing which storybook pages should be thick or thin by hand, we asked `llama-quantize`'s built-in optimizer (`--target-size --target-scoring estimated`) to decide for us using our multi-domain cheat sheet.

What it discovered surprised us:
- **It kept the word dictionary (`token_embd`) sharp (`3.44-4.25` bits).** And when we tested dropping that dictionary to `q2_0` at `621 MiB`, the model exploded into repeated Chinese characters (`10.9x` worse drift) even though all 28 thinking pages were intact `IQ3_M`!
- **It shrunk the "switch" (`ffn_gate`) way harder than the "volume knob" (`ffn_up`).** Across every size (`600m`, `525m`, `485m`, `435m`), it gave `ffn_gate` about **half a bit less** than `ffn_up`!
- **New tiny champion (`v1.5-auto-525m`, `524.99 MiB`, 5.62x smaller than F16):** On a fresh **20-question exam**, it scored **`12/20` (60%)** using only **`653.5 MiB` of peak RAM**, tying the bigger `600 MiB` model and beating our old `527 MiB` manual recipe (`10/20`)!
- **Big bonus for long chats (`q8_0` memory cache):** Turning on `-KvQuant` (`q8_0` KV cache + Flash Attention) let `v1.4-IQ3_M-embiq3xxs` remember a secret passcode hidden inside **2,153 tokens (`-c 4096`)** using **`797.0 MiB` RAM** (saving `75.7 MiB`) and talking **2x faster** (`5.55` vs `2.79 tok/s`)! (Skip `q4_0` KV cache: it turned answers into word soup.)
- **New extreme records (and honest flops):** `v1.5-auto-485m` (`0.6646` KLD) and `v1.5-auto-435m` (`24.89` PPL vs `156.80` on `IQ1_M`) set new size-vs-drift records, while `Q2_0`, `TQ2_0`, and `PTQ1_0` with trimmed embeddings collapsed completely (`0%` top-word match).

![QuantLab v1.5 Frontier and Deep 20-Prompt Eval](../results/charts/quantlab_v1_5_frontier.png)

![Two Structural Discoveries in Qwen2.5-1.5B-Instruct](../results/charts/quantlab_v1_5_embedding_cliff.png)

![QuantLab v1.5 KV-Cache Quantization](../results/charts/quantlab_v1_5_kvcache.png)

Full write-up and raw logs are in [V1_5_BREAKTHROUGH_REPORT.md](V1_5_BREAKTHROUGH_REPORT.md).

## 11. v1.6 Update: Beating the Tool at 485 MiB, Reaching 400 MiB & Real-Life Stress Tests

In v1.6, we used what v1.5 taught us (give the "switch" `ffn_gate` fewer bits than `ffn_up`, keep the word dictionary sharp at `iq3_s`) to write our **own** simple recipe: **`v1.6-asym-495m` (`485.49 MiB`, 6.08x smaller than F16)**.

It **beat** `llama-quantize`'s built-in optimizer (`v1.5-auto-485m`) on **every single test**: lower drift (`0.6594` vs `0.6646`), lower confusion (`17.09` vs `17.39`), better word match (`68.2%` vs `66.3%`), and **`10/20` vs `4/20` (2.5x higher!)** on the 20-question exam!

We also pushed the smallest non-gibberish file all the way down to **`400.00 MiB` (`v1.6-auto-400m`, 86.4% smaller / 7.38x smaller than F16!)**, cutting confusion **15.12x lower** than `IQ1_S` (`32.50` vs `491.27` PPL)!

![QuantLab v1.6 Extreme Curve and 13-Model 20-Prompt Eval](../results/charts/quantlab_v1_6_extreme_curve.png)

Then we threw our top 7 models into a **real-life usability obstacle course** (3-turn memory, picking the right tool, obeying system rules, writing real Python functions that actually pass unit tests, long non-repeating paragraphs, and finding **3 hidden facts inside 1,554 tokens** at `-c 4096` with `q8_0` memory cache):

![QuantLab v1.6 Real-World Usability Battery](../results/charts/quantlab_v1_6_usability_battery.png)

- **ALL 7/7 models down to `485.49 MiB`** remembered the 3-turn project settings, obeyed the 3-bullet "no coffee" rule, wrote smooth non-looping text, and found **all 3 hidden facts** (`Osaka`, `7`, `Elena`) inside 1,554 tokens!
- **`v1.4-IQ3_M-embiq3xxs` (`643.32 MiB`) scored `7/8`** in just **`883.0 MiB` of peak RAM at 4K context**, nearly matching `Q4_K_M-imatrix` (`8/8` at `1,230.6 MiB` RAM)!
- **Honest limit at `485 MiB`:** Great for memory and reading long notes in `661.4 MiB` RAM, but Python syntax breaks (`0/3`) and tool choice slips. For coding + tiny RAM, pick **`643 MiB` (`embiq3xxs`)** or **`525 MiB` (`auto-525m`)**!

Full technical report: [V1_6_USABILITY_REPORT.md](V1_6_USABILITY_REPORT.md).

## 12. v1.7 Breakthrough: A Free, Zero-Byte Rule ("Protect the Gate, Not Just the Value!")

Inside every thinking block of `Qwen2.5-1.5B-Instruct`, two big parts work together like a **faucet**:
- **`ffn_gate`** is the **faucet handle** (it passes through a sharp curved valve called `SiLU` that turns channels ON or OFF).
- **`ffn_up`** is the **water pipe** (straight multiplication, no sharp valve).

We noticed `llama-quantize`'s auto-tuner gave the faucet handle (`ffn_gate`) **fewer bits** than the water pipe (`ffn_up`)! When we first tried crushing the handle even harder (`iq1_s`), our own fair control test (same exact `498,445,920` bytes!) proved the **exact opposite**:
- Crushing **`ffn_gate`** to `iq1_s`: `0.9243` drift (`PPL 23.31`)
- Crushing **`ffn_down`** to `iq1_s`: `0.9162` drift (`PPL 22.17`)
- Crushing **`ffn_up`** to `iq1_s` (**GPSQ**): **`0.7826` drift (`-15.34%`, `PPL 20.56`!!)**

Then we flipped `ffn_gate <-> ffn_up` (**zero extra bytes!**) on 4 more models (`525m`, `485.5m`, `485m`, `435m`) and checked on **1,020 tokens (double our normal test)**. **All 5 out of 5** improved on both drift (`KLD`) AND top-word match!

![QuantLab v1.7 GPSQ Proof](../results/charts/quantlab_v1_7_gpsq_proof.png)

![QuantLab v1.7 Honesty Check](../results/charts/quantlab_v1_7_gpsq_robustness.png)

Honest limits: `Q1_0` and `TQ1_0` still break even if put only on `ffn_gate`, and on tiny greedy quizzes `v1.5-auto-525m` (`12/20`) still edged `v1.7-inv-auto-525m` (`9/20`), whereas `v1.7-inv-auto-485m` beat `auto-485m` across the board (`7/20` vs `4/20`). Anyone can test the exact rule with one command using `python scripts/gpsq_swap.py`. Full write-up: [V1_7_GPSQ_BREAKTHROUGH.md](V1_7_GPSQ_BREAKTHROUGH.md).

## 13. v1.8 Breakthrough: Surgical sGPSQ & Finding the True Floor (335 to 650 MiB)

In v1.7 we wondered: does flipping `ffn_gate <-> ffn_up` **always** help, at every file size? So in v1.8 we tested **10 exact-byte pairs** from `391.91 MiB` all the way up to `650.00 MiB`, and pushed the file size down past `400 MiB` to **`335.48 MiB` (`8.79x` smaller than F16!)**.

What we found was even cooler than "always flip everything":
- **It only helps when the faucet handle (`ffn_gate`) gets crushed down to tiny 1.56-bit `iq1_s`!**
  - **7 out of 7 wins** whenever `iq1_s` landed on `ffn_gate` (stronger as more handles were `iq1_s`: `r = -0.805`, `R^2 = 0.648`).
  - When **zero** handles were `iq1_s` (`525m-no1b`, `560m`), flipping everything actually made drift **worse** (`+5.11%` and `+11.71%`).
- **So we made it surgical (`--gate-types iq1_s`, exact zero extra bytes!):** Fix **only** the `iq1_s` faucet handles and leave the rest alone!
  - **`v1.8-sel-485m` (`484.99 MiB`, `6.08x` smaller, only `4` handles flipped!):** Drift dropped **`-11.10%` (`0.6874 -> 0.6112`, `z = -2.24`)**, the 20-question exam **more than doubled (`4/20 -> 9/20`)**, and the real-world obstacle course hit **`6/8`** in just **`660.1 MiB` of RAM at 4K context** (even passing a real Python `dedupe()` unit test + finding all 3 hidden facts inside 1,554 tokens!).
  - **`v1.8-sel-525m` (`524.99 MiB`, only `2` handles flipped!):** Lowest drift of any 525 MiB model (`0.4679`, beating default `0.4993`, full-swap `0.4759`, and no-1-bit `0.4732`), though `v1.5-auto-525m` still edged it on the 20-question greedy exam (`12/20` vs `8/20`).
- **Where does the model actually break?**
  - **`485 MiB` (`v1.8-sel-485m`)**: lowest **daily-usable** chat + long-notes model (`6/8` battery, `9/20` deep).
  - **`400 MiB` (`v1.8-inv-auto-400m`, `7.38x` smaller, `576.9 MiB` RAM)**: **RAG-only edge!** Still found all 3 hidden facts (`Osaka`, `7`, `Elena`) inside 1,554 tokens, but math, code, and loops broke (`1/8` battery, `2/20` deep).
  - **`392 MiB` down to `335 MiB` (`7.53x` to `8.79x` smaller)**: sGPSQ still cut drift (`-11.46%` at `391.91 MiB`!), yet answers turned repetitive and collapsed into numerical soup at `335.48 MiB` (`PPL 2,175`).

![QuantLab v1.8 Surgical GPSQ Phase Transition](../results/charts/quantlab_v1_8_phase_transition.png)

![QuantLab v1.8 Sub-400 MiB Frontier](../results/charts/quantlab_v1_8_sub400_frontier.png)

Full standalone breakthrough write-up: [BREAKTHROUGH.md](../BREAKTHROUGH.md).

## 14. v1.9 Update: Testing on Brand-New Unseen Text (1,530 Tokens)

To make sure we did not fool ourselves on the same 4 paragraphs, we tested **16 models** on a **brand-new unseen chunk of text** (`1,530` tokens never touched in v1.0 to v1.8):
- **Blindly flipping every handle/pipe pair HURT on unseen text** above `435 MiB`: `+16.99%` worse at `560 MiB` (`z = +2.95`), `+9.59%` worse at `525 MiB` (`z = +1.82`), and `+1.85%` worse at `485 MiB`.
- **Surgical sGPSQ (flip ONLY the tiny 1.56-bit `iq1_s` handles, `+0` extra bytes!) NEVER hurt anywhere:** `0.12%` tie at `525 MiB`, **`-8.58%` (`z = -1.98`) at `485 MiB`**, **`-11.07%` (`z = -3.24`) at `435 MiB`**, and **`-10.61%` (`z = -3.42`) at `400 MiB`**.
- **Bonus comparison (`v1.9-no1b-485m`):** Banning `iq1_s` completely at `485 MiB` tied `v1.8-sel-485m` on unseen drift (`0.7139` vs `0.7196`, `10/20` deep) yet **missed the 3-fact 4K RAG check (`4/8` vs `6/8`)**, and cannot physically fit below `~450 MiB`, where surgical sGPSQ still saves `-11%`.

![QuantLab v1.9 Out-of-Sample Proof](../results/charts/quantlab_v1_9_holdout_proof.png)

## 15. v2.0 Finish Line: On-Policy Self-Calibration Check

For our final `v2.0` test, we let our near-lossless `Q8_0` model write `24` brand-new answers, mixed them with WikiText-2 training text, built a fresh `imatrix`, and re-built `485m`, `435m`, and `400m` at the **exact same byte sizes**.

- On unseen held-out text (`1,530` tokens), it **tied** our `v1.3` multi-domain `imatrix` (`|z| <= 0.49`).
- On the 20-question exam, `435m` climbed `4/20 -> 6/20` and `400m` doubled `2/20 -> 4/20`, though `400m` lost its `3/3` long-notes recall (`0/3`) and `v1.8-sel-485m` stayed our undefeated sub-500 MiB winner (`6/8` battery, `9/20` deep).

![QuantLab v2.0 Capstone](../results/charts/quantlab_v2_0_capstone.png)

Full polished v1.0-v2.0 research paper: **[QUANTLAB_V2_0_PAPER.md](QUANTLAB_V2_0_PAPER.md)**.

## 16. How Anyone Can Run It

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
