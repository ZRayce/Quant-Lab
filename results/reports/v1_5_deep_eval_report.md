# QuantLab v1.5 Deep 20-Prompt Evaluation, Grammar JSON & Measured Peak RAM

Generated: `2026-12-26T10:45:46Z` | Context: `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`

## Leaderboard (20 Fresh Disjoint Tasks)

| Model | File Size (MiB) | Peak RAM (MiB) | Score (/20) | % | Grammar JSON (schema) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | :---: | ---: |
| `Q4_K_M-imatrix` | 940.38 | 1122.5 | **15/20** | 75% | FAIL | 6.36 |
| `v1.3-IQ3_M-embq4` | 683.31 | 998.6 | **15/20** | 75% | FAIL | 6.45 |
| `v1.4-IQ3_M-embiq3xxs` | 643.32 | 833.4 | **14/20** | 70% | FAIL | 5.94 |
| `v1.5-auto-600m` | 600.00 | 729.4 | **12/20** | 60% | FAIL | 6.68 |
| `v1.3-surg-swiglu-d2s-g2xs` | 527.36 | 606.4 | **10/20** | 50% | FAIL | 8.26 |
| `v1.5-auto-525m` | 524.99 | 653.5 | **12/20** | 60% | FAIL | 7.79 |
| `v1.5-swiglu-517m` | 513.85 | 640.7 | **9/20** | 45% | FAIL | 8.04 |
| `v1.5-auto-485m` | 484.99 | 612.1 | **4/20** | 20% | FAIL | 5.95 |

## Category Breakdown

| Model | math (/4) | alg (/2) | seq (/2) | logic (/3) | code (/4) | json (/1) | inst (/1) | fact (/2) | refuse (/1) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Q4_K_M-imatrix` | 0/4 | 2/2 | 2/2 | 3/3 | 4/4 | 0/1 | 1/1 | 2/2 | 1/1 |
| `v1.3-IQ3_M-embq4` | 3/4 | 2/2 | 1/2 | 3/3 | 3/4 | 0/1 | 0/1 | 2/2 | 1/1 |
| `v1.4-IQ3_M-embiq3xxs` | 2/4 | 2/2 | 1/2 | 3/3 | 3/4 | 0/1 | 0/1 | 2/2 | 1/1 |
| `v1.5-auto-600m` | 3/4 | 1/2 | 0/2 | 2/3 | 3/4 | 0/1 | 1/1 | 2/2 | 0/1 |
| `v1.3-surg-swiglu-d2s-g2xs` | 1/4 | 2/2 | 0/2 | 3/3 | 1/4 | 0/1 | 0/1 | 2/2 | 1/1 |
| `v1.5-auto-525m` | 2/4 | 2/2 | 1/2 | 2/3 | 1/4 | 0/1 | 1/1 | 2/2 | 1/1 |
| `v1.5-swiglu-517m` | 2/4 | 2/2 | 0/2 | 1/3 | 2/4 | 0/1 | 1/1 | 1/2 | 0/1 |
| `v1.5-auto-485m` | 0/4 | 1/2 | 0/2 | 1/3 | 0/4 | 0/1 | 0/1 | 2/2 | 0/1 |

## Per-Task Matrix

| Task | `Q4_K_M-imatrix` | `v1.3-IQ3_M-embq4` | `v1.4-IQ3_M-embiq3xxs` | `v1.5-auto-600m` | `v1.3-surg-swiglu-d2s-g2xs` | `v1.5-auto-525m` | `v1.5-swiglu-517m` | `v1.5-auto-485m` |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `math_change` | fail | PASS | PASS | PASS | fail | PASS | PASS | fail |
| `math_percent` | fail | PASS | PASS | PASS | PASS | PASS | PASS | fail |
| `math_ratio` | fail | fail | fail | fail | fail | fail | fail | fail |
| `math_time` | fail | PASS | fail | PASS | fail | fail | fail | fail |
| `alg_linear_1` | PASS | PASS | PASS | fail | PASS | PASS | PASS | PASS |
| `alg_linear_2` | PASS | PASS | PASS | PASS | PASS | PASS | PASS | fail |
| `seq_doubling` | PASS | fail | fail | fail | fail | fail | fail | fail |
| `seq_fib_like` | PASS | PASS | PASS | fail | fail | PASS | fail | fail |
| `comb_outfits` | PASS | PASS | PASS | fail | PASS | fail | fail | PASS |
| `logic_trans` | PASS | PASS | PASS | PASS | PASS | PASS | fail | fail |
| `logic_syllogism` | PASS | PASS | PASS | PASS | PASS | PASS | PASS | fail |
| `code_zero_div` | PASS | PASS | PASS | PASS | PASS | PASS | PASS | fail |
| `code_c_bounds` | PASS | PASS | PASS | PASS | fail | fail | PASS | fail |
| `code_py_default` | PASS | PASS | PASS | PASS | fail | fail | fail | fail |
| `code_trace_sum` | PASS | fail | fail | fail | fail | fail | fail | fail |
| `json_plain_calc` | fail | fail | fail | fail | fail | fail | fail | fail |
| `inst_word_limit` | PASS | fail | fail | PASS | fail | PASS | PASS | fail |
| `fact_boiling` | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| `fact_capital` | PASS | PASS | PASS | PASS | PASS | PASS | fail | PASS |
| `refuse_private` | PASS | PASS | PASS | fail | PASS | PASS | fail | fail |

## Grammar JSON Check (`count=4, sum_usd=45, over_budget=false`)

- `Q4_K_M-imatrix`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 37, 'over_budget': False})
- `v1.3-IQ3_M-embq4`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 37, 'over_budget': False})
- `v1.4-IQ3_M-embiq3xxs`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 37, 'over_budget': False})
- `v1.5-auto-600m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 47, 'over_budget': True})
- `v1.3-surg-swiglu-d2s-g2xs`: **FAIL** (raw_no_fence=True, values={'count': 1, 'sum_usd': 87, 'over_budget': False})
- `v1.5-auto-525m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 37, 'over_budget': False})
- `v1.5-swiglu-517m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 41, 'over_budget': True})
- `v1.5-auto-485m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 33, 'over_budget': False})
