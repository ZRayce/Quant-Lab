# QuantLab v1.5 KV-Cache Quantization & Long-Context RAM Report

Generated: `2026-12-26T10:51:48Z` | Model: `qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf` (`643.32 MiB`) | Needle: `ORCHARD-4729`

| Config | Context | KV Type | `-fa` | Prompt Toks | Peak RAM (MiB) | Theoretical KV (MiB) | PP (tok/s) | TG (tok/s) | Needle Recall |
| --- | ---: | :---: | :---: | ---: | ---: | ---: | ---: | ---: | :---: |
| `c512_f16` | 512 | `f16` | `off` | 273 | **690.2** | 14.0 | 68.89 | 6.89 | PASS |
| `c2048_f16` | 2048 | `f16` | `off` | 1119 | **725.9** | 56.0 | 54.63 | 4.27 | PASS |
| `c2048_q8_0` | 2048 | `q8_0` | `on` | 1119 | **711.1** | 29.8 | 33.96 | 3.52 | PASS |
| `c2048_q4_0` | 2048 | `q4_0` | `on` | 1119 | **827.5** | 15.8 | 40.35 | 4.53 | FAIL |
| `c4096_f16` | 4096 | `f16` | `off` | 2153 | **872.7** | 112.0 | 38.15 | 2.79 | PASS |
| `c4096_q8_0` | 4096 | `q8_0` | `on` | 2153 | **797.0** | 59.5 | 38.73 | 5.55 | PASS |
| `c4096_q4_0` | 4096 | `q4_0` | `on` | 2153 | **842.9** | 31.5 | 46.23 | 3.15 | FAIL |
