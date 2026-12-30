# QuantLab v1.6 Real-World Usability Battery Report

Generated: `2026-12-27T00:05:26Z`
Tests real multi-turn memory, typed tool-call JSON, system-prompt rules, **AST-validated executable Python unit tests**, anti-loop 4-gram stability, and **3-fact ~2,000-token RAG recall** (`-c 4096 -ctk q8_0 -ctv q8_0 -fa on`).

## Leaderboard

| Model | Size (MiB) | Peak RAM c512 | Peak RAM c4096 q8_0 | Passed (/8) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `v1.7-inv-auto-525m` | 524.99 | 653.5 MiB | 699.8 MiB | **5/8** | 5.50 |
| `v1.7-inv-asym-495m` | 485.49 | 613.9 MiB | 650.9 MiB | **4/8** | 8.45 |
| `v1.7-inv-auto-485m` | 484.99 | 612.4 MiB | 660.6 MiB | **4/8** | 8.30 |
| `v1.7-ctrl-u1s-g2s-d2s` | 475.36 | 602.5 MiB | 651.6 MiB | **2/8** | 7.40 |

## Per-Check Matrix

| Check | `v1.7-inv-auto-525m` | `v1.7-inv-asym-495m` | `v1.7-inv-auto-485m` | `v1.7-ctrl-u1s-g2s-d2s` |
| --- | :---: | :---: | :---: | :---: |
| `multiturn_memory` | PASS | PASS | PASS | fail |
| `tool_call_schema` | PASS | fail | fail | PASS |
| `sys_prompt_bullets` | PASS | PASS | PASS | PASS |
| `exec_code_palindrome` | fail | fail | fail | fail |
| `exec_code_clamp` | fail | fail | fail | fail |
| `exec_code_dedupe` | fail | fail | fail | fail |
| `stability_no_loops` | PASS | PASS | PASS | fail |
| `long_ctx_3fact_rag` | PASS | PASS | PASS | fail |

## Detailed Notes by Model

### `v1.7-inv-auto-525m` (524.99 MiB, 5/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: test is_palindrome('A man, a plan, a canal: Panama',) got False != True
- [FAIL] `exec_code_clamp`: test clamp(25, 0, 10) got 25 != 10
- [FAIL] `exec_code_dedupe`: syntax error: closing parenthesis ')' does not match opening parenthesis '['
- [PASS] `stability_no_loops`: uniq_4gram=0.982, words=116
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.7-inv-asym-495m` (485.49 MiB, 4/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'calc_math', 'query': '明天菲律宾的天气预报'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: syntax error: unterminated string literal (detected at line 3)
- [FAIL] `exec_code_clamp`: test clamp(5, 0, 10) got 10 != 5
- [FAIL] `exec_code_dedupe`: test dedupe([3, 1, 3, 2, 1, 4],) got [1, 2, 3, 4] != [3, 1, 2, 4]
- [PASS] `stability_no_loops`: uniq_4gram=0.991, words=109
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.7-inv-auto-485m` (484.99 MiB, 4/8)
- [PASS] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May 12', 'port': 9090}
- [FAIL] `tool_call_schema`: parsed={'tool': 'search_files', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: test is_palindrome('A man, a plan, a canal: Panama',) got False != True
- [FAIL] `exec_code_clamp`: syntax error: invalid syntax
- [FAIL] `exec_code_dedupe`: test dedupe([3, 1, 3, 2, 1, 4],) got [1, 1, 2, 3, 3, 4] != [3, 1, 2, 4]
- [PASS] `stability_no_loops`: uniq_4gram=1.000, words=66
- [PASS] `long_ctx_3fact_rag`: hits=['osaka', '7', 'elena']/3, ptoks=1554

### `v1.7-ctrl-u1s-g2s-d2s` (475.36 MiB, 2/8)
- [FAIL] `multiturn_memory`: parsed={'project': 'Helios', 'release_date': 'May', 'port': 9090}
- [PASS] `tool_call_schema`: parsed={'tool': 'get_weather', 'query': 'What is the weather forecast in Cebu tomorrow?'}
- [PASS] `sys_prompt_bullets`: bullets=3, all_b=True, no_coffee=True
- [FAIL] `exec_code_palindrome`: syntax error: unterminated string literal (detected at line 1)
- [FAIL] `exec_code_clamp`: syntax error: unterminated string literal (detected at line 1)
- [FAIL] `exec_code_dedupe`: runtime error: RecursionError: maximum recursion depth exceeded
- [FAIL] `stability_no_loops`: uniq_4gram=0.489, words=193
- [FAIL] `long_ctx_3fact_rag`: hits=['7', 'elena']/3, ptoks=1554
