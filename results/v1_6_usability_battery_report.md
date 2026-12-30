# QuantLab v1.6 Real-World Usability Battery Report

Generated: `2026-12-26T19:42:51Z`
Tests real multi-turn memory, typed tool-call JSON, system-prompt rules, **AST-validated executable Python unit tests**, anti-loop 4-gram stability, and **3-fact ~2,000-token RAG recall** (`-c 4096 -ctk q8_0 -ctv q8_0 -fa on`).

## Leaderboard

| Model | Size (MiB) | Peak RAM c512 | Peak RAM c4096 q8_0 | Passed (/8) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `Q4_K_M-imatrix` | 940.38 | 998.9 MiB | 1230.6 MiB | **8/8** | 3.20 |
| `v1.3-IQ3_M-embq4` | 683.31 | 978.8 MiB | 1044.0 MiB | **6/8** | 5.03 |
| `v1.4-IQ3_M-embiq3xxs` | 643.32 | 834.7 MiB | 883.0 MiB | **7/8** | 5.45 |
| `v1.6-auto-560m` | 559.99 | 688.1 MiB | 735.9 MiB | **6/8** | 5.95 |
| `v1.5-auto-525m` | 524.99 | 653.3 MiB | 701.3 MiB | **6/8** | 4.36 |
| `v1.6-auto-525m-no1b` | 525.00 | 651.6 MiB | 701.0 MiB | **6/8** | 5.20 |
| `v1.6-asym-495m` | 485.49 | 613.6 MiB | 661.4 MiB | **4/8** | 5.61 |

## Per-Check Matrix

| Check | `Q4_K_M-imatrix` | `v1.3-IQ3_M-embq4` | `v1.4-IQ3_M-embiq3xxs` | `v1.6-auto-560m` | `v1.5-auto-525m` | `v1.6-auto-525m-no1b` | `v1.6-asym-495m` |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `multiturn_memory` | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| `tool_call_schema` | PASS | PASS | PASS | PASS | PASS | PASS | fail |
| `sys_prompt_bullets` | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| `exec_code_palindrome` | PASS | fail | PASS | fail | fail | fail | fail |
| `exec_code_clamp` | PASS | PASS | PASS | PASS | PASS | fail | fail |
| `exec_code_dedupe` | PASS | fail | fail | fail | fail | PASS | fail |
| `stability_no_loops` | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| `long_ctx_3fact_rag` | PASS | PASS | PASS | PASS | PASS | PASS | PASS |

## Detailed Notes by Model

### `Q4_K_M-imatrix` (940.38 MiB, 8/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [PASS] `exec_code_palindrome`: passed 4/4 unit tests
- [PASS] `exec_code_clamp`: passed 4/4 unit tests
- [PASS] `exec_code_dedupe`: passed 3/3 unit tests
- [PASS] `stability_no_loops`: uniq_4gram=0.995, words=189
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.3-IQ3_M-embq4` (683.31 MiB, 6/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: forbidden import
- [PASS] `exec_code_clamp`: passed 4/4 unit tests
- [FAIL] `exec_code_dedupe`: test dedupe([3, 1, 3, 2, 1, 4],) got <generator object dedupe at 0x0000023091FBECE0> != [3, 1, 2, 4]
- [PASS] `stability_no_loops`: uniq_4gram=0.949, words=159
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.4-IQ3_M-embiq3xxs` (643.32 MiB, 7/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [PASS] `exec_code_palindrome`: passed 4/4 unit tests
- [PASS] `exec_code_clamp`: passed 4/4 unit tests
- [FAIL] `exec_code_dedupe`: test dedupe([3, 1, 3, 2, 1, 4],) got <generator object dedupe at 0x0000023091F53840> != [3, 1, 2, 4]
- [PASS] `stability_no_loops`: uniq_4gram=1.000, words=115
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.6-auto-560m` (559.99 MiB, 6/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: forbidden import
- [PASS] `exec_code_clamp`: passed 4/4 unit tests
- [FAIL] `exec_code_dedupe`: test dedupe([3, 1, 3, 2, 1, 4],) got [] != [3, 1, 2, 4]
- [PASS] `stability_no_loops`: uniq_4gram=0.984, words=189
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.5-auto-525m` (524.99 MiB, 6/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: forbidden import
- [PASS] `exec_code_clamp`: passed 4/4 unit tests
- [FAIL] `exec_code_dedupe`: runtime error: TypeError: 'bool' object is not subscriptable
- [PASS] `stability_no_loops`: uniq_4gram=0.937, words=193
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.6-auto-525m-no1b` (525.00 MiB, 6/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: forbidden import
- [FAIL] `exec_code_clamp`: test clamp(5, 0, 10) got 10 != 5
- [PASS] `exec_code_dedupe`: passed 3/3 unit tests
- [PASS] `stability_no_loops`: uniq_4gram=0.981, words=108
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.6-asym-495m` (485.49 MiB, 4/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'calc_math', 'query': 'what is the weather forecast in Cebu tomorrow'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: runtime error: AttributeError: 'str' object has no attribute 'ispalindrome'
- [FAIL] `exec_code_clamp`: syntax error: '(' was never closed
- [FAIL] `exec_code_dedupe`: syntax error: invalid syntax
- [PASS] `stability_no_loops`: uniq_4gram=0.857, words=108
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554
