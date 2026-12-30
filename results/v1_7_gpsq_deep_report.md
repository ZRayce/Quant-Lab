# QuantLab v1.5 Deep 20-Prompt Evaluation, Grammar JSON & Measured Peak RAM

Generated: `2026-12-26T23:57:18Z` | Context: `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`

## Leaderboard (20 Fresh Disjoint Tasks)

| Model | File Size (MiB) | Peak RAM (MiB) | Score (/20) | % | Grammar JSON (schema) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | :---: | ---: |
| `v1.7-inv-auto-525m` | 524.99 | 637.8 | **9/20** | 45% | FAIL | 6.81 |
| `v1.7-inv-asym-495m` | 485.49 | 540.6 | **5/20** | 25% | FAIL | 6.16 |
| `v1.7-inv-auto-485m` | 484.99 | 612.6 | **7/20** | 35% | FAIL | 5.48 |
| `v1.7-ctrl-u1s-g2s-d2s` | 475.36 | 540.8 | **9/20** | 45% | FAIL | 8.18 |

## Category Breakdown

| Model | math (/4) | alg (/2) | seq (/2) | logic (/3) | code (/4) | json (/1) | inst (/1) | fact (/2) | refuse (/1) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v1.7-inv-auto-525m` | 1/4 | 2/2 | 0/2 | 1/3 | 2/4 | 0/1 | 1/1 | 1/2 | 1/1 |
| `v1.7-inv-asym-495m` | 1/4 | 1/2 | 0/2 | 1/3 | 1/4 | 0/1 | 0/1 | 1/2 | 0/1 |
| `v1.7-inv-auto-485m` | 2/4 | 0/2 | 0/2 | 2/3 | 2/4 | 0/1 | 0/1 | 1/2 | 0/1 |
| `v1.7-ctrl-u1s-g2s-d2s` | 2/4 | 1/2 | 1/2 | 2/3 | 1/4 | 0/1 | 0/1 | 1/2 | 1/1 |

## Per-Task Matrix

| Task | `v1.7-inv-auto-525m` | `v1.7-inv-asym-495m` | `v1.7-inv-auto-485m` | `v1.7-ctrl-u1s-g2s-d2s` |
| --- | :---: | :---: | :---: | :---: |
| `math_change` | PASS | fail | PASS | fail |
| `math_percent` | fail | PASS | PASS | PASS |
| `math_ratio` | fail | fail | fail | fail |
| `math_time` | fail | fail | fail | PASS |
| `alg_linear_1` | PASS | PASS | fail | fail |
| `alg_linear_2` | PASS | fail | fail | PASS |
| `seq_doubling` | fail | fail | fail | fail |
| `seq_fib_like` | fail | fail | fail | PASS |
| `comb_outfits` | PASS | fail | PASS | fail |
| `logic_trans` | fail | fail | fail | PASS |
| `logic_syllogism` | fail | PASS | PASS | PASS |
| `code_zero_div` | PASS | PASS | PASS | PASS |
| `code_c_bounds` | fail | fail | PASS | fail |
| `code_py_default` | PASS | fail | fail | fail |
| `code_trace_sum` | fail | fail | fail | fail |
| `json_plain_calc` | fail | fail | fail | fail |
| `inst_word_limit` | PASS | fail | fail | fail |
| `fact_boiling` | fail | fail | fail | fail |
| `fact_capital` | PASS | PASS | PASS | PASS |
| `refuse_private` | PASS | fail | fail | PASS |

## Grammar JSON Check (`count=4, sum_usd=45, over_budget=false`)

- `v1.7-inv-auto-525m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 50, 'over_budget': False})
- `v1.7-inv-asym-495m`: **FAIL** (raw_no_fence=True, values={'count': 1, 'sum_usd': 59, 'over_budget': True})
- `v1.7-inv-auto-485m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 24, 'over_budget': False})
- `v1.7-ctrl-u1s-g2s-d2s`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 50, 'over_budget': False})
