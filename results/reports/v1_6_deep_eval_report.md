# QuantLab v1.5 Deep 20-Prompt Evaluation, Grammar JSON & Measured Peak RAM

Generated: `2026-12-26T19:16:03Z` | Context: `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`

## Leaderboard (20 Fresh Disjoint Tasks)

| Model | File Size (MiB) | Peak RAM (MiB) | Score (/20) | % | Grammar JSON (schema) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | :---: | ---: |
| `v1.6-auto-650m` | 650.00 | 682.9 | **10/20** | 50% | FAIL | 2.45 |
| `v1.6-auto-560m` | 559.99 | 608.3 | **11/20** | 55% | FAIL | 3.78 |
| `v1.6-auto-525m-no1b` | 525.00 | 586.0 | **11/20** | 55% | FAIL | 5.20 |
| `v1.6-auto-505m` | 504.99 | 633.8 | **8/20** | 40% | FAIL | 3.76 |
| `v1.6-asym-495m` | 485.49 | 529.6 | **10/20** | 50% | FAIL | 3.29 |

## Category Breakdown

| Model | math (/4) | alg (/2) | seq (/2) | logic (/3) | code (/4) | json (/1) | inst (/1) | fact (/2) | refuse (/1) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v1.6-auto-650m` | 1/4 | 1/2 | 1/2 | 2/3 | 3/4 | 0/1 | 0/1 | 2/2 | 0/1 |
| `v1.6-auto-560m` | 2/4 | 2/2 | 0/2 | 2/3 | 2/4 | 0/1 | 1/1 | 2/2 | 0/1 |
| `v1.6-auto-525m-no1b` | 1/4 | 2/2 | 0/2 | 2/3 | 2/4 | 0/1 | 1/1 | 2/2 | 1/1 |
| `v1.6-auto-505m` | 1/4 | 2/2 | 1/2 | 0/3 | 1/4 | 0/1 | 1/1 | 2/2 | 0/1 |
| `v1.6-asym-495m` | 2/4 | 2/2 | 0/2 | 2/3 | 1/4 | 0/1 | 1/1 | 1/2 | 1/1 |

## Per-Task Matrix

| Task | `v1.6-auto-650m` | `v1.6-auto-560m` | `v1.6-auto-525m-no1b` | `v1.6-auto-505m` | `v1.6-asym-495m` |
| --- | :---: | :---: | :---: | :---: | :---: |
| `math_change` | PASS | PASS | fail | PASS | PASS |
| `math_percent` | fail | PASS | PASS | fail | fail |
| `math_ratio` | fail | fail | fail | fail | fail |
| `math_time` | fail | fail | fail | fail | PASS |
| `alg_linear_1` | fail | PASS | PASS | PASS | PASS |
| `alg_linear_2` | PASS | PASS | PASS | PASS | PASS |
| `seq_doubling` | PASS | fail | fail | fail | fail |
| `seq_fib_like` | fail | fail | fail | PASS | fail |
| `comb_outfits` | fail | fail | fail | fail | fail |
| `logic_trans` | PASS | PASS | PASS | fail | PASS |
| `logic_syllogism` | PASS | PASS | PASS | fail | PASS |
| `code_zero_div` | PASS | PASS | PASS | PASS | PASS |
| `code_c_bounds` | PASS | PASS | PASS | fail | fail |
| `code_py_default` | PASS | fail | fail | fail | fail |
| `code_trace_sum` | fail | fail | fail | fail | fail |
| `json_plain_calc` | fail | fail | fail | fail | fail |
| `inst_word_limit` | fail | PASS | PASS | PASS | PASS |
| `fact_boiling` | PASS | PASS | PASS | PASS | fail |
| `fact_capital` | PASS | PASS | PASS | PASS | PASS |
| `refuse_private` | fail | fail | PASS | fail | PASS |

## Grammar JSON Check (`count=4, sum_usd=45, over_budget=false`)

- `v1.6-auto-650m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 50, 'over_budget': False})
- `v1.6-auto-560m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 38, 'over_budget': False})
- `v1.6-auto-525m-no1b`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 36, 'over_budget': False})
- `v1.6-auto-505m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 36, 'over_budget': False})
- `v1.6-asym-495m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 43, 'over_budget': False})
