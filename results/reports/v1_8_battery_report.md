# QuantLab v1.6 Real-World Usability Battery Report

Generated: `2026-12-27T02:43:58Z`
Tests real multi-turn memory, typed tool-call JSON, system-prompt rules, **AST-validated executable Python unit tests**, anti-loop 4-gram stability, and **3-fact ~2,000-token RAG recall** (`-c 4096 -ctk q8_0 -ctv q8_0 -fa on`).

## Leaderboard

| Model | Size (MiB) | Peak RAM c512 | Peak RAM c4096 q8_0 | Passed (/8) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `v1.8-inv-auto-650m` | 650.00 | 900.6 MiB | 951.0 MiB | **6/8** | 8.27 |
| `v1.8-sel-525m` | 524.99 | 653.5 MiB | 700.9 MiB | **5/8** | 8.79 |
| `v1.8-sel-485m` | 484.99 | 613.0 MiB | 660.1 MiB | **6/8** | 9.61 |
| `v1.8-inv-auto-400m` | 400.00 | 529.6 MiB | 576.9 MiB | **1/8** | 9.95 |
| `v1.8-gpsqx-391m` | 391.91 | 519.1 MiB | 567.6 MiB | **0/8** | 9.02 |

## Per-Check Matrix

| Check | `v1.8-inv-auto-650m` | `v1.8-sel-525m` | `v1.8-sel-485m` | `v1.8-inv-auto-400m` | `v1.8-gpsqx-391m` |
| --- | :---: | :---: | :---: | :---: | :---: |
| `multiturn_memory` | fail | PASS | PASS | fail | fail |
| `tool_call_schema` | PASS | PASS | PASS | fail | fail |
| `sys_prompt_bullets` | PASS | PASS | PASS | fail | fail |
| `exec_code_palindrome` | fail | fail | fail | fail | fail |
| `exec_code_clamp` | PASS | fail | fail | fail | fail |
| `exec_code_dedupe` | PASS | fail | PASS | fail | fail |
| `stability_no_loops` | PASS | PASS | PASS | fail | fail |
| `long_ctx_3fact_rag` | PASS | PASS | PASS | PASS | fail |

## Detailed Notes by Model

### `v1.8-inv-auto-650m` (650.00 MiB, 6/8)
- [FAIL] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: forbidden import
- [PASS] `exec_code_clamp`: passed 4/4 unit tests
- [PASS] `exec_code_dedupe`: passed 3/3 unit tests
- [PASS] `stability_no_loops`: uniq_4gram=0.956, words=183
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.8-sel-525m` (524.99 MiB, 5/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: syntax error: invalid syntax
- [FAIL] `exec_code_clamp`: test clamp(5, 0, 10) got 10 != 5
- [FAIL] `exec_code_dedupe`: syntax error: invalid syntax
- [PASS] `stability_no_loops`: uniq_4gram=0.969, words=68
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.8-sel-485m` (484.99 MiB, 6/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: syntax error: invalid syntax
- [FAIL] `exec_code_clamp`: syntax error: invalid syntax
- [PASS] `exec_code_dedupe`: passed 3/3 unit tests
- [PASS] `stability_no_loops`: uniq_4gram=1.000, words=133
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.8-inv-auto-400m` (400.00 MiB, 1/8)
- [FAIL] `multiturn_memory`: parsed={'project': 'Helitos', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'calc_math', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [FAIL] `sys_prompt_bullets`: bullets=3, all_b=False, no_coffee=False
- [FAIL] `exec_code_palindrome`: runtime error: AttributeError: 'str' object has no attribute 'swapfast'
- [FAIL] `exec_code_clamp`: missing def clamp
- [FAIL] `exec_code_dedupe`: test dedupe([3, 1, 3, 2, 1, 4],) got [] != [3, 1, 2, 4]
- [FAIL] `stability_no_loops`: uniq_4gram=0.136, words=187
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.8-gpsqx-391m` (391.91 MiB, 0/8)
- [FAIL] `multiturn_memory`: parsed={'project': 'Helitos', 'release_date': 'May 1', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'calc_math', 'query': "''sweather'"}
- [FAIL] `sys_prompt_bullets`: bullets=2, all_b=False, no_coffee=False
- [FAIL] `exec_code_palindrome`: syntax error: invalid syntax
- [FAIL] `exec_code_clamp`: syntax error: invalid syntax
- [FAIL] `exec_code_dedupe`: syntax error: invalid syntax
- [FAIL] `stability_no_loops`: uniq_4gram=0.296, words=202
- [FAIL] `long_ctx_3fact_rag`: hits=['7', 'elena']/3, ptoks=1554
