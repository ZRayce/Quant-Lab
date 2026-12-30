# QuantLab v1.7 Switch-Bit Problem-Solving Report

Generated: `2026-12-26T22:06:17Z` | `max_tokens=140` | CPU-only

| Model | File Size (MiB) | Strict Pass (/8) | Valid Incl. Fenced JSON (/8) | Avg Gen (tok/s) | Output Quality |
| --- | ---: | ---: | ---: | ---: | --- |
| `v1.7-switch-g1s-up3x-d3x` | 517.19 | **2/8** | 2/8 | 5.91 | coherent |
| `v1.7-switch-tq1-up2s-d3x` | 503.25 | **0/8** | 0/8 | 5.77 | coherent |
| `v1.7-switch-g1s-up2s-d3x` | 497.50 | **0/8** | 0/8 | 2.95 | coherent |
| `v1.7-switch-q1-up2s-d3x` | 477.41 | **0/8** | 0/8 | 6.55 | collapsed/gibberish |
| `v1.7-switch-g1s-up2s-d2s` | 475.36 | **1/8** | 1/8 | 6.38 | coherent |
| `v1.7-ctrl-u1s-g2s-d2s` | 475.36 | **1/8** | 1/8 | 4.84 | coherent |
| `v1.7-ctrl-d1s-g2s-u2s` | 475.36 | **2/8** | 2/8 | 2.85 | coherent |
| `v1.7-switch-q1-up2xs-d2s` | 445.41 | **0/8** | 0/8 | 4.76 | collapsed/gibberish |
| `v1.7-switch-g1s-up2xxs-d2xs` | 439.26 | **0/8** | 0/8 | 4.75 | coherent |

## Per-Problem Matrix

| Problem | `v1.7-switch-g1s-up3x-d3x` | `v1.7-switch-tq1-up2s-d3x` | `v1.7-switch-g1s-up2s-d3x` | `v1.7-switch-q1-up2s-d3x` | `v1.7-switch-g1s-up2s-d2s` | `v1.7-ctrl-u1s-g2s-d2s` | `v1.7-ctrl-d1s-g2s-u2s` | `v1.7-switch-q1-up2xs-d2s` | `v1.7-switch-g1s-up2xxs-d2xs` |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `word_problem_rates` | PASS | fail | fail | fail | PASS | fail | fail | fail | fail |
| `algebra_linear` | PASS | fail | fail | fail | fail | PASS | PASS | fail | fail |
| `logic_ordering` | fail | fail | fail | fail | fail | fail | fail | fail | fail |
| `number_sequence` | fail | fail | fail | fail | fail | fail | fail | fail | fail |
| `combinatorics_count` | fail | fail | fail | fail | fail | fail | fail | fail | fail |
| `python_bug_logic` | fail | fail | fail | fail | fail | fail | PASS | fail | fail |
| `algorithm_binary_search` | fail | fail | fail | fail | fail | fail | fail | fail | fail |
| `constraint_json_plan` | fail | fail | fail | fail | fail | fail | fail | fail | fail |
