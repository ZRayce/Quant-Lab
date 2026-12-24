# Deprecated and Superseded QuantLab Models (Preserved on Disk)

No quantized model was deleted or overwritten during QuantLab v1.1, v1.2, or v1.3. Every experimental or deprecated model remains intact in `models/` and archived under `models_archive/` (or `models_archive/deprecated/` for v1.3 superseded builds), with exact SHA256 hashes indexed in [MANIFEST.json](MANIFEST.json) and [SHA256SUMS.txt](SHA256SUMS.txt).

## v1.3 Superseded Surgical Experiments (`models_archive/deprecated/`)

| File | Size (MiB) | PPL | Mean KLD | PS (/8) | Why Deprecated / Kept |
| --- | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.3-surg-swiglu-d3xxs-g2s.gguf` | 605.48 | 11.33 | 0.2899 | 2/8 | Fast (`11.36 tok/s`), but superseded by `v1.3-IQ3_M-embq3` (`653.75 MiB`, `4/8` PS, `0.1634` KLD) for quality and `v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB`, `3/8` PS, `12.29 tok/s`) for size. |
| `qwen-1.5b-v1.3-surg-iq2s-attnQ4.gguf` | 585.80 | 12.17 | 0.3256 | 0/8 | Proved protecting attention alone without protecting SwiGLU `ffn_down` fails reasoning (`0/8`), even though it stayed coherent and kept valid JSON syntax. |
| `qwen-1.5b-v1.3-surg-swiglu-d2s-g2xxs.gguf` | 510.63 | 16.44 | 0.6283 | 0/8 | Beat `target500m-imatrix` (`500.00 MiB`, KLD `0.7666`) by `-18.0%` KLD and kept valid JSON syntax at `10.30 tok/s`, but lost reasoning accuracy (`0/8`). |

## v1.2 Superseded & Collapsed Compression-Floor Builds (`models_archive/`)

| File | Size (MiB) | PPL | Mean KLD | PS (/8) | Why Deprecated / Kept |
| --- | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-IQ3_M-embq4-imatrix.gguf` | 683.31 | 10.67 | 0.1684 | 3/8 (4/8 fenced) | Superseded at the exact same byte size by `v1.3-IQ3_M-embq4` (KLD `0.1357`, PPL `10.31`, `-19.4%` KLD). Kept as the Wiki-only imatrix control. |
| `qwen-1.5b-IQ2_XS-imatrix.gguf` | 524.84 | 17.25 | 0.6577 | 0/8 | Loops on problem solving; superseded by `v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB`, KLD `0.4406`, `3/8` PS, `5/8` smoke). |
| `qwen-1.5b-target500m-imatrix.gguf` | 500.00 | 19.05 | 0.7666 | 1/8 | Auto `--target-size 500m` baseline; kept for comparison against manual surgical recipes. |
| `qwen-1.5b-IQ2_XS-embq4-imatrix.gguf` | 497.02 | 17.13 | 0.6805 | 0/8 | Fastest v1.2 model (`10.99 tok/s`), beat `target500m-imatrix` KLD, but loops on problem solving. |
| `qwen-1.5b-IQ2_XXS-imatrix.gguf` | 487.35 | 24.34 | 1.0446 | 0/8 | Loses JSON syntax and loops. |
| `qwen-1.5b-IQ1_M-imatrix.gguf` | 442.95 | 156.80 | 2.7870 | 0/8 | Gibberish / severe loops. |
| `qwen-1.5b-IQ1_S-imatrix.gguf` | 416.31 | 491.27 | 3.9181 | 0/8 | Broken token soup. |
| `qwen-1.5b-Q1_0-imatrix.gguf` | 364.52 | 68.4B | 23.0308 | 0/8 | Extreme floor proof; total collapse into repeated garbage. |

## v1.0 Uncalibrated Baselines (`models_archive/`)

`qwen-1.5b-Q5_K_M.gguf`, `qwen-1.5b-Q4_K_M.gguf`, and `qwen-1.5b-Q3_K_M.gguf` are kept strictly as before/after controls against their `-imatrix` versions (which cost only +224 bytes for significantly lower KLD).
