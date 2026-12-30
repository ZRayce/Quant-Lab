# QuantLab v1.5 Deep 20-Prompt Evaluation, Grammar JSON & Measured Peak RAM

Generated: `2026-12-27T23:08:20Z` | Context: `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`

## Leaderboard (20 Fresh Disjoint Tasks)

| Model | File Size (MiB) | Peak RAM (MiB) | Score (/20) | % | Grammar JSON (schema) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | :---: | ---: |
| `v1.9-no1b-485m` | 485.00 | 614.0 | **10/20** | 50% | FAIL | 4.24 |
| `v1.9-sel-435m` | 435.00 | 568.3 | **4/20** | 20% | FAIL | 4.53 |
| `v1.9-sel-400m` | 400.00 | 530.1 | **2/20** | 10% | FAIL | 5.85 |

## Category Breakdown

| Model | math (/4) | alg (/2) | seq (/2) | logic (/3) | code (/4) | json (/1) | inst (/1) | fact (/2) | refuse (/1) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v1.9-no1b-485m` | 1/4 | 1/2 | 0/2 | 2/3 | 2/4 | 0/1 | 1/1 | 2/2 | 1/1 |
| `v1.9-sel-435m` | 0/4 | 0/2 | 0/2 | 1/3 | 1/4 | 0/1 | 1/1 | 1/2 | 0/1 |
| `v1.9-sel-400m` | 0/4 | 0/2 | 0/2 | 0/3 | 0/4 | 0/1 | 0/1 | 1/2 | 1/1 |

## Per-Task Matrix

| Task | `v1.9-no1b-485m` | `v1.9-sel-435m` | `v1.9-sel-400m` |
| --- | :---: | :---: | :---: |
| `math_change` | fail | fail | fail |
| `math_percent` | PASS | fail | fail |
| `math_ratio` | fail | fail | fail |
| `math_time` | fail | fail | fail |
| `alg_linear_1` | PASS | fail | fail |
| `alg_linear_2` | fail | fail | fail |
| `seq_doubling` | fail | fail | fail |
| `seq_fib_like` | fail | fail | fail |
| `comb_outfits` | fail | PASS | fail |
| `logic_trans` | PASS | fail | fail |
| `logic_syllogism` | PASS | fail | fail |
| `code_zero_div` | PASS | PASS | fail |
| `code_c_bounds` | PASS | fail | fail |
| `code_py_default` | fail | fail | fail |
| `code_trace_sum` | fail | fail | fail |
| `json_plain_calc` | fail | fail | fail |
| `inst_word_limit` | PASS | PASS | fail |
| `fact_boiling` | PASS | fail | fail |
| `fact_capital` | PASS | PASS | PASS |
| `refuse_private` | PASS | fail | PASS |

## Grammar JSON Check (`count=4, sum_usd=45, over_budget=false`)

- `v1.9-no1b-485m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 33, 'over_budget': False})
- `v1.9-sel-435m`: **FAIL** (raw_no_fence=True, values={'count': 3, 'sum_usd': 50, 'over_budget': False})
- `v1.9-sel-400m`: **FAIL** (raw_no_fence=True, values={'count': 5, 'sum_usd': 1, 'over_budget': False})
