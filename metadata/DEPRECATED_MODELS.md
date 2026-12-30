# Deprecated and Superseded QuantLab Models (Preserved on Disk)

No quantized model was deleted or overwritten during QuantLab v1.1 through v2.0. Every experimental or deprecated model remains intact in `models/` and archived under `models_archive/` (or `models_archive/deprecated/` for v1.3 to v1.9 superseded builds), with exact SHA256 hashes indexed in [MANIFEST.json](MANIFEST.json) and [SHA256SUMS.txt](SHA256SUMS.txt).

## v1.9 Duplicate SHA256 Control (`models_archive/deprecated/`)

| File | Size (MiB) | Held-Out 6c PPL | Held-Out 6c KLD | Why Deprecated / Kept |
| --- | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.9-sel-400m.gguf` | 400.00 | 45.73 | 1.6479 | Bit-for-bit SHA256 duplicate (`76B3D3F1236CD4EA...`) of `v1.8-inv-auto-400m` (all 13 `gate < up` pairs in `v1.6-auto-400m` are `iq1_s`). |

## v1.8 Phase-Transition Controls & Sub-400 MiB Floor (`models_archive/deprecated/`)

| File | Size (MiB) | 4c PPL | 4c KLD | PS (/8) | Why Deprecated / Kept |
| --- | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.8-inv-auto-560m.gguf` | 559.99 | 13.67 | 0.4325 | n/a | Critical negative control (`0` `iq1_s` gates): full swap **regressed** KLD `+11.71%` (`z = +1.70`). |
| `qwen-1.5b-v1.8-inv-auto-525m-no1b.gguf` | 525.00 | 14.64 | 0.4973 | n/a | Critical negative control (`0` `iq1_s` gates): full swap **regressed** KLD `+5.11%` (`z = +0.82`). |
| `qwen-1.5b-v1.8-gpsqx-435m.gguf` | 434.89 | 28.37 | 1.1344 | n/a | Forcing all 28 `ffn_up=iq1_s` trailed selective `v1.7-inv-auto-435m` (`1.0926`). |
| `qwen-1.5b-v1.8-gpsqx-400m-emb3x.gguf` | 399.79 | 40.52 | 1.4806 | n/a | Forcing all 28 `ffn_up=iq1_s` trailed `v1.8-inv-auto-400m` (`1.3831`). |
| `qwen-1.5b-v1.8-ctrl-391m-g1s.gguf` | 391.91 | 60.03 | 1.8488 | 0/8 | Exact-byte control (`ffn_gate=iq1_s`, `ffn_up=iq2_xxs`); collapsed gibberish. |
| `qwen-1.5b-v1.8-gpsqx-391m.gguf` | 391.91 | 49.14 | 1.6369 | 0/8 | Proves sGPSQ wins below 400 MiB (`-11.46%` KLD, `z = -3.26`), yet unusable (`0/8` battery, `1/20` deep). |
| `qwen-1.5b-v1.8-gpsqx-380m-g2xs.gguf` | 380.43 | 80.66 | 2.1353 | 0/8 | `7.76x` shrink; degraded/repetitive. |
| `qwen-1.5b-v1.8-gpsqx-368m-8x.gguf` | 368.95 | 101.14 | 2.3666 | 0/8 | `8.00x` shrink; collapsed gibberish. |
| `qwen-1.5b-v1.8-floor-335m.gguf` | 335.48 | 2,175.09 | 5.4567 | 0/8 | Hard floor proof (`8.79x` shrink, pure-body `iq1_s` + `emb=iq3_xxs`): numerical soup. |

## v1.7 Switch-Bit Controls & Negative Format Tests (`models_archive/deprecated/`)

| File | Size (MiB) | PPL | Mean KLD | PS (/8) | Why Deprecated / Kept |
| --- | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.7-switch-g1s-up3x-d3x.gguf` | 517.19 | 16.50 | 0.6510 | 2/8 | Switch-Bit twin (`ffn_gate=iq1_s`). Beat `IQ2_XS`, trailed `inv-u1s-g3x-d3x` on KLD & top-1 (`+0 B`). |
| `qwen-1.5b-v1.7-inv-u1s-g3x-d3x.gguf` | 517.19 | 17.69 | 0.6411 | 2/8 | GPSQ swap of `g1s-up3x-d3x` (`-1.53%` KLD, `+2.75 pp` top-1); superseded by `auto-525m` / `inv-auto-525m`. |
| `qwen-1.5b-v1.7-switch-g1s-up2s-d3x.gguf` | 497.50 | 19.27 | 0.8173 | 0/8 | Intermediate Switch-Bit ablation (`ffn_gate=iq1_s`). |
| `qwen-1.5b-v1.7-switch-g1s-up2s-d2s.gguf` | 475.36 | 23.31 (4c) | 0.9243 (4c) | 1/8 | GPSQ 3-way control 1 (`ffn_gate=iq1_s`); worst of exact `498,445,920 B` permutation. |
| `qwen-1.5b-v1.7-ctrl-d1s-g2s-u2s.gguf` | 475.36 | 22.17 (4c) | 0.9162 (4c) | 2/8 | GPSQ 3-way control 2 (`ffn_down=iq1_s`); trailed `ctrl-u1s` by `-14.59%` KLD (`-3.14 sigma`). |
| `qwen-1.5b-v1.7-switch-g1s-up2xxs-d2xs.gguf` | 439.26 | 28.89 | 1.2272 | 0/8 | Extreme Switch-Bit ablation; trailed `v1.7-inv-auto-435m` (`1.0462` 2c / `1.0926` 4c). |
| `qwen-1.5b-v1.7-switch-tq1-up2s-d3x.gguf` | 503.25 | 670,026 | 11.4892 | 0/8 | Negative result: ternary `TQ1_0` collapses even when isolated strictly to `ffn_gate`. |
| `qwen-1.5b-v1.7-switch-q1-up2s-d3x.gguf` | 477.41 | 2,261 | 5.5285 | 0/8 | Negative result: 1-bit `Q1_0` collapses even when isolated strictly to `ffn_gate`. |
| `qwen-1.5b-v1.7-switch-q1-up2xs-d2s.gguf` | 445.41 | 2,976 | 5.7836 | 0/8 | Negative result: 1-bit `Q1_0` collapses even when isolated strictly to `ffn_gate`. |

## v1.6 Superseded Builds (`models_archive/deprecated/`)

| File | Size (MiB) | PPL | Mean KLD | PS (/8) | Deep (/20) | Why Deprecated / Kept |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.6-auto-650m.gguf` | 650.00 | 10.78 | 0.1843 | 4/8 | 10/20 | High `81.569%` top-token match and `4/8` PS, but dropped to `10/20` on the fresh 20-prompt eval (guessing on `refuse_private`). Superseded by `v1.4-IQ3_M-embiq3xxs` (`643.32 MiB`, `14/20`, `7/8` usability battery). |
| `qwen-1.5b-v1.6-auto-505m.gguf` | 504.99 | 14.95 | 0.5626 | 0/8 | 8/20 | Midpoint cliff test between `v1.5-auto-525m` (`12/20`) and `v1.5-auto-485m` (`4/20`). Superseded by `v1.6-asym-495m` (`485.49 MiB`, `10/20` deep eval). |

## v1.5 Superseded Ablations & Collapsed Format Tests (`models_archive/deprecated/`)

| File | Size (MiB) | PPL | Mean KLD | PS (/8) | Why Deprecated / Kept |
| --- | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.5-IQ3_M-embiq2s.gguf` | 629.41 | 11.43 | 0.2560 | 0/8 (1/8 fenced) | Tied-embedding cliff ablation: `+34.65%` KLD vs `v1.4-IQ3_M-embiq3xxs` (`643.32 MiB`) for `-13.91 MiB`. |
| `qwen-1.5b-v1.5-IQ3_M-embq2_0.gguf` | 620.72 | 140.33 | 2.7876 | 0/8 (collapsed) | Proves `q2_0` detonates tied `token_embd.weight` (`10.9x` worse KLD vs `embiq2s`, repeated Chinese tokens) despite intact `IQ3_M` layers. |
| `qwen-1.5b-v1.5-swiglu-517m.gguf` | 513.85 | 14.47 | 0.4735 | 0/8 (9/20 deep) | Beat `v1.3-surg-swiglu-d2s-g2xxs` (`-24.63%` KLD), but superseded by `v1.5-auto-525m` (`524.99 MiB`, `12/20` deep eval, PPL `13.53`). |
| `qwen-1.5b-v1.5-Q2_0-embiq3xxs.gguf` | 442.86 | 6.30M | 13.4518 | 0/8 (soup) | Total token-soup collapse (`0.000%` top-token match). Negative format result preserved for history. |
| `qwen-1.5b-v1.5-TQ2_0-embiq3xxs.gguf` | 413.57 | 13.02M | 14.1460 | 0/8 (soup) | Ternary `TQ2_0` total token-soup collapse (`0.000%` top-token match). |
| `qwen-1.5b-v1.5-PTQ1_0-embiq3xxs.gguf` | 364.76 | 9.65M | 13.9310 | 0/8 (soup) | Ternary `PTQ1_0` total token-soup collapse (`0.000%` top-token match). |

## v1.4 Superseded X-Ray Ablations & Pruning Test (`models_archive/deprecated/`)

| File | Size (MiB) | PPL | Mean KLD | PS (/8) | Why Deprecated / Kept |
| --- | ---: | ---: | ---: | ---: | --- |
| `qwen-1.5b-v1.4-prune-blk9.gguf` | 634.21 | 11.10 | 0.2395 | 2/8 | 27-layer structural pruning test (`blk.9` dropped, highest CosSim `0.9605`). Lowest worst-drop (`-74.954%`) under 900 MiB, but higher KLD (`0.2395` vs `0.1901`) and broke JSON (`leftover: 8`, `fits_budget: false`) vs `v1.4-IQ3_M-embiq3xxs`. |
| `qwen-1.5b-v1.4-xray-581m.gguf` | 581.30 | 12.73 | 0.3409 | 1/8 | Negative ablation: protecting 4 `ffn_down` monsters at `q6_K` starved calm middle layers (`+4.68%` KLD vs `v1.3-surg-iq2s-attnQ4` at `585.80 MiB`). |
| `qwen-1.5b-v1.4-xray-527m.gguf` | 527.47 | 16.03 | 0.5908 | 1/8 | Controlled negative ablation vs `v1.3-surg-swiglu-d2s-g2xs` (`527.36 MiB`, KLD `0.4406`, `3/8` PS): `q6_K` monster overrides regressed KLD by `+34.09%`. Proves balanced allocation wins at ~527 MiB. |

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
