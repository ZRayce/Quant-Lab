# QuantLab v1.6 Real-World Usability Battery Report

Generated: `2026-12-27T23:19:13Z`
Tests real multi-turn memory, typed tool-call JSON, system-prompt rules, **AST-validated executable Python unit tests**, anti-loop 4-gram stability, and **3-fact ~2,000-token RAG recall** (`-c 4096 -ctk q8_0 -ctv q8_0 -fa on`).

## Leaderboard

| Model | Size (MiB) | Peak RAM c512 | Peak RAM c4096 q8_0 | Passed (/8) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `v1.9-no1b-485m` | 485.00 | 612.3 MiB | 649.0 MiB | **4/8** | 5.32 |
| `v1.9-sel-435m` | 435.00 | 545.3 MiB | 615.6 MiB | **1/8** | 4.42 |
| `v1.9-sel-400m` | 400.00 | 556.6 MiB | 576.7 MiB | **1/8** | 6.70 |

## Per-Check Matrix

| Check | `v1.9-no1b-485m` | `v1.9-sel-435m` | `v1.9-sel-400m` |
| --- | :---: | :---: | :---: |
| `multiturn_memory` | PASS | PASS | fail |
| `tool_call_schema` | fail | fail | fail |
| `sys_prompt_bullets` | PASS | fail | fail |
| `exec_code_palindrome` | fail | fail | fail |
| `exec_code_clamp` | fail | fail | fail |
| `exec_code_dedupe` | PASS | fail | fail |
| `stability_no_loops` | PASS | fail | fail |
| `long_ctx_3fact_rag` | fail | fail | PASS |

## Detailed Notes by Model

### `v1.9-no1b-485m` (485.00 MiB, 4/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'calc_math', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: syntax error: invalid syntax. Perhaps you forgot a comma?
- [FAIL] `exec_code_clamp`: syntax error: invalid syntax
- [PASS] `exec_code_dedupe`: passed 3/3 unit tests
- [PASS] `stability_no_loops`: uniq_4gram=0.941, words=139
- [FAIL] `long_ctx_3fact_rag`: hits=[]/3, ptoks=1554

### `v1.9-sel-435m` (435.00 MiB, 1/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'search_files', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [FAIL] `sys_prompt_bullets`: bullets=1, all_b=False, no_coffee=True
- [FAIL] `exec_code_palindrome`: syntax error: 'in' expected after for-loop variables
- [FAIL] `exec_code_clamp`: runtime error: AttributeError: 'int' object has no attribute 'clip'
- [FAIL] `exec_code_dedupe`: syntax error: invalid syntax
- [FAIL] `stability_no_loops`: uniq_4gram=0.254, words=200
- [FAIL] `long_ctx_3fact_rag`: hits=['osaka', 'elena']/3, ptoks=1554

### `v1.9-sel-400m` (400.00 MiB, 1/8)
- [FAIL] `multiturn_memory`: parsed={'project': 'Helitos', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'calc_math', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [FAIL] `sys_prompt_bullets`: bullets=3, all_b=False, no_coffee=False
- [FAIL] `exec_code_palindrome`: runtime error: AttributeError: 'str' object has no attribute 'swapfast'
- [FAIL] `exec_code_clamp`: missing def clamp
- [FAIL] `exec_code_dedupe`: test dedupe([3, 1, 3, 2, 1, 4],) got [] != [3, 1, 2, 4]
- [FAIL] `stability_no_loops`: uniq_4gram=0.136, words=187
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554
