# QuantLab v1.6 Real-World Usability Battery Report

Generated: `2026-12-30T13:25:13Z`
Tests real multi-turn memory, typed tool-call JSON, system-prompt rules, **AST-validated executable Python unit tests**, anti-loop 4-gram stability, and **3-fact ~2,000-token RAG recall** (`-c 4096 -ctk q8_0 -ctv q8_0 -fa on`).

## Leaderboard

| Model | Size (MiB) | Peak RAM c512 | Peak RAM c4096 q8_0 | Passed (/8) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `v2.0-onpolicy-sel-485m` | 484.99 | 613.3 MiB | 661.0 MiB | **5/8** | 7.00 |
| `v2.0-onpolicy-sel-435m` | 435.00 | 567.4 MiB | 615.3 MiB | **2/8** | 5.36 |
| `v2.0-onpolicy-sel-400m` | 400.00 | 548.2 MiB | 518.8 MiB | **1/8** | 5.90 |

## Per-Check Matrix

| Check | `v2.0-onpolicy-sel-485m` | `v2.0-onpolicy-sel-435m` | `v2.0-onpolicy-sel-400m` |
| --- | :---: | :---: | :---: |
| `multiturn_memory` | PASS | PASS | PASS |
| `tool_call_schema` | fail | fail | fail |
| `sys_prompt_bullets` | PASS | PASS | fail |
| `exec_code_palindrome` | fail | fail | fail |
| `exec_code_clamp` | PASS | fail | fail |
| `exec_code_dedupe` | fail | fail | fail |
| `stability_no_loops` | PASS | fail | fail |
| `long_ctx_3fact_rag` | PASS | fail | fail |

## Detailed Notes by Model

### `v2.0-onpolicy-sel-485m` (484.99 MiB, 5/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'search_files', 'query': 'weather forecast in Cebu tomorrow'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: runtime error: TypeError: str.isalnum() takes no arguments (1 given)
- [PASS] `exec_code_clamp`: passed 4/4 unit tests
- [FAIL] `exec_code_dedupe`: syntax error: invalid syntax
- [PASS] `stability_no_loops`: uniq_4gram=1.000, words=89
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v2.0-onpolicy-sel-435m` (435.00 MiB, 2/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'calc_math', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: runtime error: NameError: name 'find' is not defined
- [FAIL] `exec_code_clamp`: missing def clamp
- [FAIL] `exec_code_dedupe`: syntax error: invalid syntax
- [FAIL] `stability_no_loops`: uniq_4gram=0.221, words=193
- [FAIL] `long_ctx_3fact_rag`: hits=['elena']/3, ptoks=1554

### `v2.0-onpolicy-sel-400m` (400.00 MiB, 1/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'search_files', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [FAIL] `sys_prompt_bullets`: bullets=1, all_b=False, no_coffee=True
- [FAIL] `exec_code_palindrome`: syntax error: invalid syntax
- [FAIL] `exec_code_clamp`: syntax error: invalid syntax
- [FAIL] `exec_code_dedupe`: syntax error: invalid syntax
- [FAIL] `stability_no_loops`: uniq_4gram=0.214, words=185
- [FAIL] `long_ctx_3fact_rag`: hits=[]/3, ptoks=1554
