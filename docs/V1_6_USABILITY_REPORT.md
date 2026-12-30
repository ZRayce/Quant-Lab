# QuantLab v1.6 Research Report: Asymmetric SwiGLU Victory, 400 MiB Record & Real-World Usability Battery

*Push goal: apply v1.5's asymmetric SwiGLU discovery (`ffn_gate << ffn_up <= ffn_down`, `emb=iq3_s`) by hand, fill every remaining Pareto gap (`650m` down to `400m`), test forbidding 1-bit tensors at `525 MiB`, and run an 8-check real-world usability battery (multi-turn memory, typed tool-calling, system rules, AST-sandboxed executable Python unit tests, anti-loop stability, and 3-fact 1.5K-token `-c 4096 q8_0` RAG recall) across 7 champions.*

## 1. Headline Findings

1. **Hand-crafted asymmetric SwiGLU beat `llama-quantize`'s built-in Pareto solver at 485 MiB (`v1.6-asym-495m`, `485.49 MiB`, 83.5% shrink / 6.08x):**
   - Built strictly from [v1_6_asym_495m.txt](../configs/v1_6_asym_495m.txt) (`token_embd=iq3_s`, `ffn_gate << ffn_up <= ffn_down`, `attn_v/output=iq3_s`, `blk.1,2,26,27` guarded).
   - Beat `v1.5-auto-485m` (`484.99 MiB`) across **every metric**: Mean KLD **`0.6594` vs `0.6646`** (**-0.78%**), PPL **`17.09` vs `17.39`** (**-1.75%**), top-token match **`68.235%` vs `66.275%`** (**+1.96 pp**), and **20-prompt deep eval `10/20` vs `4/20` (2.5x higher!)**.
   - Cut KLD **-36.87%** (`1.0446 -> 0.6594`) and PPL **-29.79%** (`24.34 -> 17.09`) vs `IQ2_XXS-imatrix` (`487.35 MiB`), and **-4.87% KLD** vs `v1.4-xray-486m` (`486.37 MiB`).
2. **Real-world usability battery winner (`v1.4-IQ3_M-embiq3xxs`, `643.32 MiB`, `7/8` battery, `883.0 MiB` RAM @ `-c 4096 q8_0`):**
   - Only `Q4_K_M-imatrix` (`940.38 MiB`, `1,230.6 MiB` RAM @ 4K, **`8/8`**) scored higher.
   - `v1.4-IQ3_M-embiq3xxs` passed 3-turn memory, typed tool-call JSON, system-prompt bullets, **executable `is_palindrome()` (4/4) & `clamp()` (4/4)**, anti-loop stability (`1.000` unique 4-grams), and **3-fact `1,554`-token RAG recall (`Osaka, 7 attempts, Elena`)**.
3. **Every model from `940 MiB` down to `485.49 MiB` (`7/7`) passed 4 core everyday tests:**
   - 3-turn conversation memory -> JSON (`{'project': 'Helios', 'release_date': 'May 12', 'port': 9090}`)
   - System-prompt formatting (`3` bullets, all `- `, zero mention of `coffee`)
   - Anti-loop 4-gram stability (`0.857` to `1.000` unique 4-grams across 108 to 193 words)
   - **3-fact `1,554`-token RAG recall** hidden at 15%, 50%, and 85% of a log (`-c 4096 -ctk q8_0 -ctv q8_0 -fa on`), even at **`661.4 MiB` total peak RAM** on `v1.6-asym-495m`!
4. **New 400 MiB extreme record (`v1.6-auto-400m`, `400.00 MiB`, 86.4% shrink / 7.38x smaller than F16):**
   - `16.31 MiB` smaller than `IQ1_S-imatrix` (`416.31 MiB`, PPL `491.27`, KLD `3.9181`, `0/8` PS), yet achieved **15.12x lower PPL (`32.50`)**, **-66.22% KLD (`1.3236`)**, **+30.59 pp top-token match (`53.922%` vs `23.333%`)**, and **`1/8` PS (`binary_search = 11` + `total += x` fix)**.
5. **1-bit exclusion ablation (`v1.6-auto-525m-no1b`, `525.00 MiB`):**
   - Forbidding `iq1_s,iq1_m,q1_0` slightly lowered KLD (`0.4640 -> 0.4589`, **-1.11%**) and lifted top-token match (`70.000% -> 71.765%`), tying `v1.5-auto-525m` on the usability battery (`6/8`, `701.0` vs `701.3 MiB` RAM @ 4K) while scoring `11/20` vs `12/20` on the 20-prompt deep eval.

![QuantLab v1.6 Extreme Curve and 13-Model 20-Prompt Eval](../results/charts/quantlab_v1_6_extreme_curve.png)

## 2. All 7 v1.6 Models: Quality, Problem Solving & Paired CPU Speed

Raw data: [v1_6_kld_summary.csv](../results/data/v1_6_kld_summary.csv), [v1_6_problem_solving_report.md](../results/reports/v1_6_problem_solving_report.md), [v1_6_deep_eval_report.md](../results/reports/v1_6_deep_eval_report.md), [v1_6_benchmarks_cpu.csv](../results/data/v1_6_benchmarks_cpu.csv). Paired `Mean PPL(base)` = `9.048500 +/- 1.165730`.

| Model | Size (MiB) | Shrink vs F16 | BPW | PPL | Mean KLD | Same Top | PS (/8) | Deep (/20) | Paired v1.6 `tg128` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `v1.6-auto-650m` | 650.00 | 78.0% (4.54x) | 3.5012 | 10.78 | 0.1843 | 81.569% | **4/8** | 10/20 | 4.31 +/- 1.39 | Deprecated (saved) |
| **`v1.6-auto-560m`** | **559.99** | **81.0% (5.27x)** | **3.0121** | 12.76 | 0.3793 | 75.294% | **4/8** | 11/20 | 4.07 +/- 0.49 | **Kept (mid-500)** |
| **`v1.6-auto-525m-no1b`** | **525.00** | **82.2% (5.62x)** | **2.8220** | 13.58 | **0.4589** | 71.765% | 2/8 | 11/20 | 5.60 +/- 3.65 | **Kept (no-1b ablation)** |
| `v1.6-auto-505m` | 504.99 | 82.9% (5.84x) | 2.7132 | 14.95 | 0.5626 | 68.431% | 0/8 | 8/20 | 4.39 +/- 2.25 | Deprecated (cliff pt) |
| **`v1.6-asym-495m`** | **485.49** | **83.5% (6.08x)** | **2.6073** | **17.09** | **0.6594** | **68.235%** | 0/8 | **10/20** | 4.50 +/- 0.66 | **Kept (#1 Sub-500)** |
| `v1.6-auto-460m` | 459.99 | 84.4% (6.41x) | 2.4687 | 21.65 | 0.8709 | 62.157% | 1/8 | not run | 5.25 +/- 3.53 | Kept (460 MiB mid) |
| **`v1.6-auto-400m`** | **400.00** | **86.4% (7.38x)** | **2.1427** | **32.50** | **1.3236** | **53.922%** | 1/8 | not run | 7.96 +/- 3.17 | **Kept (400 MiB Record)** |

Note on `v1.6-auto-650m`: it scored `4/8` on the small 8-task suite (proving why `n=8` is noisy) but only `10/20` on the fresh 20-prompt deep eval (guessing on `refuse_private`), losing to `v1.4-IQ3_M-embiq3xxs` (`643.32 MiB`, `14/20`, `7/8` battery). It is preserved in `models_archive/deprecated/`.

Note on background load variance: wide `llama-bench` error bars (`+/- 3.17` to `3.65 tok/s` on `400m`, `460m`, `525m-no1b`) reflect active Windows background memory pressure during the run (`761.0 MiB` free RAM at session start).

## 3. Real-World Usability Battery (`results/reports/v1_6_usability_battery_report.md`)

![QuantLab v1.6 Real-World Usability Battery](../results/charts/quantlab_v1_6_usability_battery.png)

| Model | Size (MiB) | Peak RAM `-c 512` | Peak RAM `-c 4096 q8_0` | Battery (/8) | Exec Python (/3) |
| --- | ---: | ---: | ---: | ---: | :---: |
| **`Q4_K_M-imatrix`** | 940.38 | 998.9 MiB | 1,230.6 MiB | **8/8** | 3/3 |
| `v1.3-IQ3_M-embq4` | 683.31 | 978.8 MiB | 1,044.0 MiB | 6/8* | 1/3* |
| **`v1.4-IQ3_M-embiq3xxs`** | **643.32** | **834.7 MiB** | **883.0 MiB** | **7/8** | **2/3** |
| `v1.6-auto-560m` | 559.99 | 688.1 MiB | 735.9 MiB | 6/8* | 1/3* |
| **`v1.5-auto-525m`** | **524.99** | **653.3 MiB** | **701.3 MiB** | **6/8** | 1/3 |
| `v1.6-auto-525m-no1b` | 525.00 | 651.6 MiB | 701.0 MiB | 6/8 | 1/3 |
| `v1.6-asym-495m` | 485.49 | 613.6 MiB | 661.4 MiB | 4/8 | 0/3 |

`*` Honest raw-output audit of `exec_code_palindrome` (`forbidden import` in our strict no-import AST sandbox):
- `v1.3-IQ3_M-embq4` (`import re; s = re.sub('[\W_]', '', s).lower(); return s == s[::-1]`) and `v1.6-auto-560m` (`import string; ...`) wrote **valid palindrome logic** rejected only because the sandbox forbids imports.
- `v1.5-auto-525m` and `v1.6-auto-525m-no1b` hit the 160-token cap mid-line (`return cleane` / docstring overflow) and genuinely failed that test.
- `v1.6-asym-495m` (`485.49 MiB`) genuinely hallucinated `s.ispalindrome()` and hit syntax errors on `clamp()` and `dedupe()`, and picked `calc_math` instead of `get_weather`.

## 4. Honest Recommendations After 53 Total Indexed `.gguf` Files

- **Best overall (need ~1.2 GiB free RAM for 4K):** `qwen-1.5b-Q4_K_M-imatrix.gguf` (`940.38 MiB`, `15/20` deep, **`8/8` usability battery**).
- **Best daily-usable low-RAM champion (< 900 MiB RAM @ 4K!):** `qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf` (`643.32 MiB`, `14/20` deep, **`7/8` usability battery**, `883.0 MiB` peak RAM @ `-c 4096 -KvQuant`).
- **Best ultra-tiny usable model (~700 MiB RAM @ 4K!):** `qwen-1.5b-v1.5-auto-525m.gguf` (`524.99 MiB`, `12/20` deep, **`6/8` usability battery**, `701.3 MiB` RAM @ 4K; `v1.6-auto-525m-no1b` is a close tie with `-1.11%` lower KLD).
- **Best sub-500 MiB chat/RAG/memory model (NOT for coding!):** `qwen-1.5b-v1.6-asym-495m.gguf` (`485.49 MiB`, `10/20` deep, **passes 3-turn memory + bullets + stability + 3-fact 1.5K RAG at `661.4 MiB` RAM**, fails code & tool-calling).
- **Extreme proof-of-physics (`7.38x` smaller than F16):** `qwen-1.5b-v1.6-auto-400m.gguf` (`400.00 MiB`, PPL `32.50` vs `IQ1_S` `491.27`).

## 5. Reproducible Commands

```powershell
# 1. Generate hand-crafted asymmetric SwiGLU config and run all 7 v1.6 builds/KLD/PS
python scripts/make_v1_6_configs.py
python scripts/run_v1_6_suite.py

# 2. Rebuild the #1 sub-500 MiB asymmetric champion directly (485.49 MiB)
llama-quantize.exe --imatrix models\qwen-1.5b-imatrix-v1.3.gguf --tensor-type-file configs\v1_6_asym_495m.txt models\Qwen2.5-1.5B-Instruct-f16.gguf models\qwen-1.5b-v1.6-asym-495m.gguf IQ2_S 4

# 3. Run the 8-check real-world usability battery + 3-fact 4K q8_0 RAG recall
python scripts/eval_v1_6_usability_battery.py --models v1.4-IQ3_M-embiq3xxs=qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf v1.5-auto-525m=qwen-1.5b-v1.5-auto-525m.gguf v1.6-asym-495m=qwen-1.5b-v1.6-asym-495m.gguf
```
