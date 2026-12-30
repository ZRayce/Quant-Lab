# QuantLab v1.5 Deep 20-Prompt Evaluation, Grammar JSON & Measured Peak RAM

Generated: `2026-12-27T02:36:11Z` | Context: `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`

## Leaderboard (20 Fresh Disjoint Tasks)

| Model | File Size (MiB) | Peak RAM (MiB) | Score (/20) | % | Grammar JSON (schema) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | :---: | ---: |
| `v1.8-inv-auto-650m` | 650.00 | 814.0 | **11/20** | 55% | FAIL | 6.36 |
| `v1.8-sel-525m` | 524.99 | 652.1 | **8/20** | 40% | FAIL | 8.42 |
| `v1.8-sel-485m` | 484.99 | 613.6 | **9/20** | 45% | FAIL | 9.34 |
| `v1.8-inv-auto-400m` | 400.00 | 527.9 | **2/20** | 10% | FAIL | 10.64 |
| `v1.8-gpsqx-391m` | 391.91 | 517.9 | **1/20** | 5% | FAIL | 9.80 |

## Category Breakdown

| Model | math (/4) | alg (/2) | seq (/2) | logic (/3) | code (/4) | json (/1) | inst (/1) | fact (/2) | refuse (/1) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v1.8-inv-auto-650m` | 1/4 | 2/2 | 1/2 | 2/3 | 2/4 | 0/1 | 0/1 | 2/2 | 1/1 |
| `v1.8-sel-525m` | 1/4 | 2/2 | 0/2 | 1/3 | 1/4 | 0/1 | 1/1 | 2/2 | 0/1 |
| `v1.8-sel-485m` | 2/4 | 2/2 | 0/2 | 1/3 | 1/4 | 0/1 | 0/1 | 2/2 | 1/1 |
| `v1.8-inv-auto-400m` | 0/4 | 0/2 | 0/2 | 0/3 | 0/4 | 0/1 | 0/1 | 1/2 | 1/1 |
| `v1.8-gpsqx-391m` | 0/4 | 0/2 | 0/2 | 0/3 | 0/4 | 0/1 | 0/1 | 0/2 | 1/1 |

## Per-Task Matrix

| Task | `v1.8-inv-auto-650m` | `v1.8-sel-525m` | `v1.8-sel-485m` | `v1.8-inv-auto-400m` | `v1.8-gpsqx-391m` |
| --- | :---: | :---: | :---: | :---: | :---: |
| `math_change` | PASS | fail | PASS | fail | fail |
| `math_percent` | fail | PASS | PASS | fail | fail |
| `math_ratio` | fail | fail | fail | fail | fail |
| `math_time` | fail | fail | fail | fail | fail |
| `alg_linear_1` | PASS | PASS | PASS | fail | fail |
| `alg_linear_2` | PASS | PASS | PASS | fail | fail |
| `seq_doubling` | fail | fail | fail | fail | fail |
| `seq_fib_like` | PASS | fail | fail | fail | fail |
| `comb_outfits` | fail | fail | PASS | fail | fail |
| `logic_trans` | PASS | fail | fail | fail | fail |
| `logic_syllogism` | PASS | PASS | fail | fail | fail |
| `code_zero_div` | PASS | PASS | fail | fail | fail |
| `code_c_bounds` | PASS | fail | PASS | fail | fail |
| `code_py_default` | fail | fail | fail | fail | fail |
| `code_trace_sum` | fail | fail | fail | fail | fail |
| `json_plain_calc` | fail | fail | fail | fail | fail |
| `inst_word_limit` | fail | PASS | fail | fail | fail |
| `fact_boiling` | PASS | PASS | PASS | fail | fail |
| `fact_capital` | PASS | PASS | PASS | PASS | fail |
| `refuse_private` | PASS | fail | PASS | PASS | PASS |

## Grammar JSON Check (`count=4, sum_usd=45, over_budget=false`)

- `v1.8-inv-auto-650m`: **FAIL** (raw_no_fence=True, values={'count': 1, 'sum_usd': 37, 'over_budget': True})
- `v1.8-sel-525m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 35, 'over_budget': False})
- `v1.8-sel-485m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 32, 'over_budget': False})
- `v1.8-inv-auto-400m`: **FAIL** (raw_no_fence=True, values={'count': 5, 'sum_usd': 1, 'over_budget': False})
- `v1.8-gpsqx-391m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 3, 'over_budget': True})
