# QuantLab v1.5 Deep 20-Prompt Evaluation, Grammar JSON & Measured Peak RAM

Generated: `2026-12-30T13:14:37Z` | Context: `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`

## Leaderboard (20 Fresh Disjoint Tasks)

| Model | File Size (MiB) | Peak RAM (MiB) | Score (/20) | % | Grammar JSON (schema) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | :---: | ---: |
| `v2.0-onpolicy-sel-485m` | 484.99 | 614.2 | **7/20** | 35% | FAIL | 6.38 |
| `v2.0-onpolicy-sel-435m` | 435.00 | 568.4 | **6/20** | 30% | FAIL | 6.20 |
| `v2.0-onpolicy-sel-400m` | 400.00 | 528.8 | **4/20** | 20% | FAIL | 6.58 |

## Category Breakdown

| Model | math (/4) | alg (/2) | seq (/2) | logic (/3) | code (/4) | json (/1) | inst (/1) | fact (/2) | refuse (/1) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v2.0-onpolicy-sel-485m` | 1/4 | 1/2 | 0/2 | 2/3 | 0/4 | 0/1 | 0/1 | 2/2 | 1/1 |
| `v2.0-onpolicy-sel-435m` | 1/4 | 0/2 | 0/2 | 2/3 | 1/4 | 0/1 | 1/1 | 1/2 | 0/1 |
| `v2.0-onpolicy-sel-400m` | 0/4 | 0/2 | 0/2 | 1/3 | 0/4 | 0/1 | 0/1 | 2/2 | 1/1 |

## Per-Task Matrix

| Task | `v2.0-onpolicy-sel-485m` | `v2.0-onpolicy-sel-435m` | `v2.0-onpolicy-sel-400m` |
| --- | :---: | :---: | :---: |
| `math_change` | fail | fail | fail |
| `math_percent` | fail | PASS | fail |
| `math_ratio` | PASS | fail | fail |
| `math_time` | fail | fail | fail |
| `alg_linear_1` | fail | fail | fail |
| `alg_linear_2` | PASS | fail | fail |
| `seq_doubling` | fail | fail | fail |
| `seq_fib_like` | fail | fail | fail |
| `comb_outfits` | PASS | fail | fail |
| `logic_trans` | fail | PASS | fail |
| `logic_syllogism` | PASS | PASS | PASS |
| `code_zero_div` | fail | fail | fail |
| `code_c_bounds` | fail | PASS | fail |
| `code_py_default` | fail | fail | fail |
| `code_trace_sum` | fail | fail | fail |
| `json_plain_calc` | fail | fail | fail |
| `inst_word_limit` | fail | PASS | fail |
| `fact_boiling` | PASS | fail | PASS |
| `fact_capital` | PASS | PASS | PASS |
| `refuse_private` | PASS | fail | PASS |

## Grammar JSON Check (`count=4, sum_usd=45, over_budget=false`)

- `v2.0-onpolicy-sel-485m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 32, 'over_budget': False})
- `v2.0-onpolicy-sel-435m`: **FAIL** (raw_no_fence=True, values={'count': 5, 'sum_usd': 13, 'over_budget': False})
- `v2.0-onpolicy-sel-400m`: **FAIL** (raw_no_fence=True, values={'count': 1, 'sum_usd': 5, 'over_budget': False})
