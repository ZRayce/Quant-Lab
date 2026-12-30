# QuantLab v1.5: Tensor Allocations Chosen by `llama-quantize --target-size`

Parsed from `results/v1_5_build_logs/v1.5-auto-*.log` (`--target-scoring estimated`, shared `data/v1_5_target_state.bin`, `qwen-1.5b-imatrix-v1.3.gguf`).

## Average BPW by Tensor Role (Shows Why Optimizer Beat Hand-Guessed Rules)

| Model | File Size (MiB) | `token_embd` | `ffn_down` | `ffn_up` | `ffn_gate` | `attn_q/k` | `attn_v` | `attn_output` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `v1.5-auto-600m` | 600.00 | 4.25 | 3.26 | 3.10 | 2.63 | 3.14 | 3.48 | 3.64 |
| `v1.5-auto-525m` | 525.00 | 3.44 | 3.04 | 2.71 | 2.17 | 3.04 | 3.33 | 3.44 |
| `v1.5-auto-485m` | 485.00 | 3.44 | 2.63 | 2.51 | 2.01 | 2.75 | 3.10 | 3.17 |
| `v1.5-auto-435m` | 435.00 | 3.44 | 2.17 | 2.12 | 1.88 | 2.34 | 3.05 | 3.06 |

## `v1.5-auto-600m` (quant payload 594.32 MiB (3.2296 BPW))

Type counts across 197 tensors: `iq3_xxs`: 93, `iq3_s`: 74, `iq2_s`: 16, `iq4_xs`: 9, `iq2_xxs`: 4, `q4_K`: 1

| Tensor | Chosen Type | BPW | Est. Error |
| --- | :---: | ---: | ---: |
| `token_embd.weight` | `iq4_xs` | 4.2500 | 2517.93 |
| `blk.0.ffn_down.weight` | `iq3_xxs` | 3.0625 | 41.05 |
| `blk.0.ffn_gate.weight` | `iq2_s` | 2.5625 | 330.76 |
| `blk.0.ffn_up.weight` | `iq3_xxs` | 3.0625 | 259.99 |
| `blk.1.ffn_down.weight` | `iq3_xxs` | 3.0625 | 75.44 |
| `blk.1.ffn_gate.weight` | `iq2_xxs` | 2.0625 | 122.71 |
| `blk.1.ffn_up.weight` | `iq3_s` | 3.4375 | 386.48 |
| `blk.2.ffn_down.weight` | `iq3_xxs` | 3.0625 | 76.74 |
| `blk.2.ffn_gate.weight` | `iq2_xxs` | 2.0625 | 137.55 |
| `blk.2.ffn_up.weight` | `iq3_s` | 3.4375 | 311.65 |
| `blk.9.ffn_down.weight` | `iq3_s` | 3.4375 | 41.06 |
| `blk.9.ffn_gate.weight` | `iq2_s` | 2.5625 | 334.82 |
| `blk.9.ffn_up.weight` | `iq3_xxs` | 3.0625 | 284.74 |
| `blk.13.ffn_down.weight` | `iq3_s` | 3.4375 | 44.17 |
| `blk.13.ffn_gate.weight` | `iq2_s` | 2.5625 | 394.24 |
| `blk.13.ffn_up.weight` | `iq3_xxs` | 3.0625 | 277.54 |
| `blk.24.ffn_down.weight` | `iq3_xxs` | 3.0625 | 61.75 |
| `blk.26.ffn_down.weight` | `iq3_s` | 3.4375 | 46.87 |
| `blk.27.ffn_down.weight` | `iq3_xxs` | 3.0625 | 64.71 |
| `blk.27.attn_v.weight` | `iq3_xxs` | 3.0625 | 9.39 |
| `blk.27.attn_output.weight` | `iq4_xs` | 4.2500 | 22.11 |

## `v1.5-auto-525m` (quant payload 519.31 MiB (2.8219 BPW))

Type counts across 197 tensors: `iq3_xxs`: 99, `iq3_s`: 46, `iq2_s`: 26, `iq2_xxs`: 13, `iq2_xs`: 10, `iq1_s`: 2, `iq4_xs`: 1

| Tensor | Chosen Type | BPW | Est. Error |
| --- | :---: | ---: | ---: |
| `token_embd.weight` | `iq3_s` | 3.4375 | 7548.87 |
| `blk.0.ffn_down.weight` | `iq2_s` | 2.5625 | 84.18 |
| `blk.0.ffn_gate.weight` | `iq2_xxs` | 2.0625 | 612.18 |
| `blk.0.ffn_up.weight` | `iq2_s` | 2.5625 | 531.44 |
| `blk.1.ffn_down.weight` | `iq3_xxs` | 3.0625 | 75.44 |
| `blk.1.ffn_gate.weight` | `iq2_xxs` | 2.0625 | 122.71 |
| `blk.1.ffn_up.weight` | `iq3_xxs` | 3.0625 | 577.96 |
| `blk.2.ffn_down.weight` | `iq3_xxs` | 3.0625 | 76.74 |
| `blk.2.ffn_gate.weight` | `iq1_s` | 1.5625 | 448.86 |
| `blk.2.ffn_up.weight` | `iq3_xxs` | 3.0625 | 492.65 |
| `blk.9.ffn_down.weight` | `iq3_xxs` | 3.0625 | 69.72 |
| `blk.9.ffn_gate.weight` | `iq2_xxs` | 2.0625 | 618.58 |
| `blk.9.ffn_up.weight` | `iq2_s` | 2.5625 | 566.16 |
| `blk.13.ffn_down.weight` | `iq3_xxs` | 3.0625 | 75.18 |
| `blk.13.ffn_gate.weight` | `iq2_xs` | 2.3125 | 552.15 |
| `blk.13.ffn_up.weight` | `iq2_s` | 2.5625 | 557.70 |
| `blk.24.ffn_down.weight` | `iq3_xxs` | 3.0625 | 61.75 |
| `blk.26.ffn_down.weight` | `iq3_xxs` | 3.0625 | 73.71 |
| `blk.27.ffn_down.weight` | `iq3_xxs` | 3.0625 | 64.71 |
| `blk.27.attn_v.weight` | `iq3_xxs` | 3.0625 | 9.39 |
| `blk.27.attn_output.weight` | `iq3_xxs` | 3.0625 | 137.33 |

## `v1.5-auto-485m` (quant payload 479.31 MiB (2.6046 BPW))

Type counts across 197 tensors: `iq3_xxs`: 76, `iq2_s`: 64, `iq2_xxs`: 23, `iq2_xs`: 18, `iq3_s`: 12, `iq1_s`: 4

| Tensor | Chosen Type | BPW | Est. Error |
| --- | :---: | ---: | ---: |
| `token_embd.weight` | `iq3_s` | 3.4375 | 7548.87 |
| `blk.0.ffn_down.weight` | `iq2_xxs` | 2.0625 | 149.08 |
| `blk.0.ffn_gate.weight` | `iq2_xxs` | 2.0625 | 612.18 |
| `blk.0.ffn_up.weight` | `iq2_xs` | 2.3125 | 723.80 |
| `blk.1.ffn_down.weight` | `iq3_xxs` | 3.0625 | 75.44 |
| `blk.1.ffn_gate.weight` | `iq1_s` | 1.5625 | 473.23 |
| `blk.1.ffn_up.weight` | `iq3_xxs` | 3.0625 | 577.96 |
| `blk.2.ffn_down.weight` | `iq2_xs` | 2.3125 | 182.16 |
| `blk.2.ffn_gate.weight` | `iq1_s` | 1.5625 | 448.86 |
| `blk.2.ffn_up.weight` | `iq3_xxs` | 3.0625 | 492.65 |
| `blk.9.ffn_down.weight` | `iq2_s` | 2.5625 | 135.92 |
| `blk.9.ffn_gate.weight` | `iq2_xxs` | 2.0625 | 618.58 |
| `blk.9.ffn_up.weight` | `iq2_xs` | 2.3125 | 787.90 |
| `blk.13.ffn_down.weight` | `iq2_s` | 2.5625 | 148.61 |
| `blk.13.ffn_gate.weight` | `iq2_xxs` | 2.0625 | 728.30 |
| `blk.13.ffn_up.weight` | `iq2_xs` | 2.3125 | 774.42 |
| `blk.24.ffn_down.weight` | `iq2_s` | 2.5625 | 128.31 |
| `blk.26.ffn_down.weight` | `iq3_xxs` | 3.0625 | 73.71 |
| `blk.27.ffn_down.weight` | `iq2_xs` | 2.3125 | 175.86 |
| `blk.27.attn_v.weight` | `iq3_xxs` | 3.0625 | 9.39 |
| `blk.27.attn_output.weight` | `iq3_xxs` | 3.0625 | 137.33 |

## `v1.5-auto-435m` (quant payload 429.31 MiB (2.3329 BPW))

Type counts across 197 tensors: `iq2_xs`: 64, `iq2_xxs`: 58, `iq3_xxs`: 55, `iq1_s`: 10, `iq2_s`: 7, `q2_K`: 2, `iq3_s`: 1

| Tensor | Chosen Type | BPW | Est. Error |
| --- | :---: | ---: | ---: |
| `token_embd.weight` | `iq3_s` | 3.4375 | 7548.87 |
| `blk.0.ffn_down.weight` | `iq2_xxs` | 2.0625 | 149.08 |
| `blk.0.ffn_gate.weight` | `iq1_s` | 1.5625 | 1290.26 |
| `blk.0.ffn_up.weight` | `iq2_xxs` | 2.0625 | 966.53 |
| `blk.1.ffn_down.weight` | `iq2_xs` | 2.3125 | 199.21 |
| `blk.1.ffn_gate.weight` | `iq1_s` | 1.5625 | 473.23 |
| `blk.1.ffn_up.weight` | `q2_K` | 2.6250 | 1058.02 |
| `blk.2.ffn_down.weight` | `iq2_xs` | 2.3125 | 182.16 |
| `blk.2.ffn_gate.weight` | `iq1_s` | 1.5625 | 448.86 |
| `blk.2.ffn_up.weight` | `iq2_xs` | 2.3125 | 1293.80 |
| `blk.9.ffn_down.weight` | `iq2_xs` | 2.3125 | 188.77 |
| `blk.9.ffn_gate.weight` | `iq1_s` | 1.5625 | 1296.50 |
| `blk.9.ffn_up.weight` | `iq2_xxs` | 2.0625 | 1035.12 |
| `blk.13.ffn_down.weight` | `iq2_xs` | 2.3125 | 205.93 |
| `blk.13.ffn_gate.weight` | `iq2_xxs` | 2.0625 | 728.30 |
| `blk.13.ffn_up.weight` | `iq2_xxs` | 2.0625 | 1015.16 |
| `blk.24.ffn_down.weight` | `iq2_xxs` | 2.0625 | 224.74 |
| `blk.26.ffn_down.weight` | `iq2_xs` | 2.3125 | 195.21 |
| `blk.27.ffn_down.weight` | `iq2_xxs` | 2.0625 | 231.28 |
| `blk.27.attn_v.weight` | `iq3_xxs` | 3.0625 | 9.39 |
| `blk.27.attn_output.weight` | `iq3_xxs` | 3.0625 | 137.33 |
