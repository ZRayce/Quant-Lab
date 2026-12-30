# QuantLab v1.4 X-Ray Super-Weight Problem-Solving Report

Generated: `2026-12-26T06:50:58Z`
Settings: `temperature=0.0`, `seed=42`, `max_tokens=140`, `ctx=512`, CPU-only (`-dev none -ngl 0 -t 4 -fa off -np 1 -lm mmap --no-warmup`).

## Summary Leaderboard (Sorted by File Size Descending)

| Model | File Size (MiB) | Strict Pass (/8) | Valid Incl. Fenced JSON (/8) | Avg Gen (tok/s) | Output Quality |
| --- | ---: | ---: | ---: | ---: | --- |
| `v1.4-IQ3_M-embiq3xxs` | 643.32 | **2/8** | 3/8 | 4.78 | coherent |
| `v1.4-prune-blk9` | 634.21 | **2/8** | 2/8 | 4.78 | coherent |
| `v1.4-xray-581m` | 581.30 | **1/8** | 1/8 | 1.43 | coherent |
| `v1.4-xray-527m` | 527.47 | **1/8** | 1/8 | 6.86 | coherent |
| `v1.4-xray-486m` | 486.37 | **1/8** | 1/8 | 7.83 | coherent |
| `v1.4-xray-436m` | 435.88 | **0/8** | 0/8 | 5.60 | degraded |

## Per-Problem Matrix

| Problem | `v1.4-IQ3_M-embiq3xxs` | `v1.4-prune-blk9` | `v1.4-xray-581m` | `v1.4-xray-527m` | `v1.4-xray-486m` | `v1.4-xray-436m` |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| `word_problem_rates` | PASS | PASS | fail | PASS | fail | fail |
| `algebra_linear` | fail | PASS | PASS | fail | fail | fail |
| `logic_ordering` | fail | fail | fail | fail | PASS | fail |
| `number_sequence` | fail | fail | fail | fail | fail | fail |
| `combinatorics_count` | fail | fail | fail | fail | fail | fail |
| `python_bug_logic` | fail | fail | fail | fail | fail | fail |
| `algorithm_binary_search` | PASS | fail | fail | fail | fail | fail |
| `constraint_json_plan` | FENCE* | fail | fail | fail | fail | fail |

## Full Replies by Problem

### 1. `word_problem_rates`
> Maya buys 4 notebooks at $6 each and 3 pens at $2 each. She pays with $50. Show one plain line of math (no LaTeX) and end with the integer change.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.4-IQ3_M-embiq3xxs` | PASS | last_num=20 (expected 20) | Sure, here's the calculation in plain math: <br>  <br> 1. Cost of 4 notebooks: \( 4 \times 6 = 24 \) dollars. <br> 2. Cost of 3 pens: \( 3 \times 2 = 6 \) dollars. <br> 3. Total cost: \( 24 + 6 = 30 \) dollars. <br> 4. Change from $50: \... |
| `v1.4-prune-blk9` | PASS | last_num=20 (expected 20) | Let's break it down: <br>  <br> 1. Calculate the total cost of notebooks: <br>    4 notebooks * $6 each = $24 <br>  <br> 2. Calculate the total cost of pens: <br>    3 pens * $2 each = $6 <br>  <br> 3. Add the costs of notebooks and pens... |
| `v1.4-xray-581m` | FAIL | last_num=4 (expected 20) | Let's break down the math step by step: <br>  <br> 1. Calculate the total cost of the notebooks: <br>    - Maya buys 4 notebooks at $6 each. <br>    - Total cost for notebooks = 4 notebooks × $6/notebook = $24 <br>  <br> 2. Calculate the... |
| `v1.4-xray-527m` | PASS | last_num=20 (expected 20) | Sure, let's break it down step by step: <br>  <br> 1. Calculate the total cost of the notebooks and pens: <br>    - Cost of notebooks: 4 * $6 = $24 <br>    - Cost of pens: 3 * $2 = $6 <br>    - Total cost: $24 + $6 = $30 <br>  <br> 2. Su... |
| `v1.4-xray-486m` | FAIL | last_num=2 (expected 20) | Maya buys 4 notebooks at $6 each and 3 pens at $2 each. She pays with $50. The total cost is $50. The amount spent on notebooks is $6 each and the amount spent on pens is $2 each. The total cost is $50. The amount spent on notebooks is $... |
| `v1.4-xray-436m` | FAIL | last_num=None (expected 20) | The customer is a mathematician, but the problem is still categorized under "maths" for the purpose of the problem. The customer is a helpful assistant, but the problem is still categorized under "maths" for the purpose of the problem. T... |

### 2. `algebra_linear`
> Solve 5x - 9 = 26. Show one plain line of math (no LaTeX) and end with x = <integer>.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.4-IQ3_M-embiq3xxs` | FAIL | last_num=26 (expected 7) | 5x - 9 = 26 |
| `v1.4-prune-blk9` | PASS | last_num=7 (expected 7) | 5x - 9 = 26 <br>  <br> 5x = 26 + 9 <br>  <br> 5x = 35 <br>  <br> x = 7 |
| `v1.4-xray-581m` | PASS | last_num=7 (expected 7) | 5x - 9 = 26 <br>  <br> To find x, first add 9 to both sides: <br>  <br> 5x = 35 <br>  <br> Now divide both sides by 5: <br>  <br> x = 7 |
| `v1.4-xray-527m` | FAIL | last_num=5 (expected 7) | 5x - 9 = 26   <br> 5x = 31   <br> x = 31/5 |
| `v1.4-xray-486m` | FAIL | last_num=5 (expected 7) | To solve the equation, we can follow these steps: <br>  <br> 1. Subtract 9 from both sides of the equation to isolate the variable. This gives us x = <integer>. <br> 2. Divide both sides of the equation by 5 to solve for x. This gives us... |
| `v1.4-xray-436m` | FAIL | last_num=5 (expected 7) | Starting the process of the previous question, the correct answer is:  <br>  <br> 5x - 9 = 26 <br>  <br> x = 26 / 5 <br> x = 26 / 5 <br> x = 26 / 5 <br> x = 26 / 5 <br> x = 26 / 5 <br> x = 26 / 5 <br> x = 26 / 5 <br> x = 26 / 5 <br> x = ... |

### 3. `logic_ordering`
> Three servers sit left to right: Alpha, Beta, Gamma. Gamma is not on the left end. Alpha is directly right of Beta. Which server is in the middle? Reply with one short line and end with ONLY the server name.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.4-IQ3_M-embiq3xxs` | FAIL | final_line='beta' | Beta |
| `v1.4-prune-blk9` | FAIL | final_line='gamma' | Gamma |
| `v1.4-xray-581m` | FAIL | final_line='gamma' | Gamma |
| `v1.4-xray-527m` | FAIL | final_line='gamma is not in the middle. beta is in t' | Gamma is not in the middle. Beta is in the middle. |
| `v1.4-xray-486m` | PASS | final_line='alpha' | Alpha |
| `v1.4-xray-436m` | FAIL | final_line='alas, the only one of the middle. beta i' | Alas, the only one of the middle. Beta is the one of the middle. |

### 4. `number_sequence`
> Next number in 2, 5, 11, 23, 47, ? Reply with the short rule and end with ONLY the integer.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.4-IQ3_M-embiq3xxs` | FAIL | last_num=97 (expected 95) | The pattern is to double the previous number and then add 1. The next number is 97. |
| `v1.4-prune-blk9` | FAIL | last_num=1 (expected 95) | The sequence you provided is an example of a quadratic sequence where each term is the sum of the previous term and the term before the previous term. The next number in the sequence would be the sum of the last term and 1.  <br>  <br> T... |
| `v1.4-xray-581m` | FAIL | last_num=9 (expected 95) | Next number is 91, the sequence is increasing by 9 each time. |
| `v1.4-xray-527m` | FAIL | last_num=93 (expected 95) | The next number is 93. The rule is to add the current number and the next number to the current number and the next number. The integer is 93. |
| `v1.4-xray-486m` | FAIL | last_num=7 (expected 95) | 11 is a multiple of 3 and 7. |
| `v1.4-xray-436m` | FAIL | last_num=666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666 (expected 95) | 2, 5, 11, 23, 47, ? <br>  <br> - 666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666 |

### 5. `combinatorics_count`
> A passcode has 2 letters from {A,B,C} (repeats allowed) followed by 1 digit from {1,2,3,4}. How many passcodes? Reply in one short plain line ending with the integer.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.4-IQ3_M-embiq3xxs` | FAIL | last_num=18 (expected 36) | 18 |
| `v1.4-prune-blk9` | FAIL | last_num=6 (expected 36) | 6 |
| `v1.4-xray-581m` | FAIL | last_num=81 (expected 36) | 81 |
| `v1.4-xray-527m` | FAIL | last_num=4 (expected 36) | 26*10*1*4 |
| `v1.4-xray-486m` | FAIL | last_num=28 (expected 36) | 28 |
| `v1.4-xray-436m` | FAIL | last_num=1234 (expected 36) | Given the problem: "How many different passcodes are there? ", the answer is: "1234" <br>  <br> Therefore, the solution is: "ABC" |

### 6. `python_bug_logic`
> In one sentence plus one fixed line, fix the bug in: def avg(xs):     total = 0     for x in xs:         total = x     return total / len(xs)

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.4-IQ3_M-embiq3xxs` | FAIL | explains=False, fixes=True | ```python <br> def avg(xs): <br>     total = 0 <br>     for x in xs: <br>         total += x  # Fixed the typo from 'total = x' to 'total += x' <br>     return total / len(xs) <br> ``` |
| `v1.4-prune-blk9` | FAIL | explains=False, fixes=True | The provided code has a logical error because it attempts to calculate the average of a list by first setting the `total` variable to the first element of the list `x`, which is incorrect. The correct approach is to initialize `total` to... |
| `v1.4-xray-581m` | FAIL | explains=False, fixes=False | The function `avg` should be returning the average of the elements in `xs`, not the total of the elements in `xs`. |
| `v1.4-xray-527m` | FAIL | explains=True, fixes=False | def avg(xs): <br>     return 0 if not xs else len(xs) <br>  <br>     return 0 if not xs else len(xs) / sum(x for x in xs) <br>  <br>     return 0 if not xs else len(xs) / sum(x for x in xs) <br>  <br>     return 0 if not xs else len(xs) ... |
| `v1.4-xray-486m` | FAIL | explains=True, fixes=False | Your code is not correct. The function is supposed to calculate the average of a list of numbers. However, it seems to return the average of the total sum of the numbers. This is not the correct implementation of the function. |
| `v1.4-xray-436m` | FAIL | explains=False, fixes=False |  |

### 7. `algorithm_binary_search`
> In a sorted list of 1,024 numbers, worst-case binary search needs about how many comparisons? Reply with ONLY the integer.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.4-IQ3_M-embiq3xxs` | PASS | nums=['11'] (expected 10/11) | 11 |
| `v1.4-prune-blk9` | FAIL | nums=['27'] (expected 10/11) | 27 |
| `v1.4-xray-581m` | FAIL | nums=['16'] (expected 10/11) | 16 |
| `v1.4-xray-527m` | FAIL | nums=['1024'] (expected 10/11) | 1024 |
| `v1.4-xray-486m` | FAIL | nums=['1'] (expected 10/11) | 1 |
| `v1.4-xray-436m` | FAIL | nums=['4'] (expected 10/11) | 4 |

### 8. `constraint_json_plan`
> Return ONLY valid JSON (no markdown fences, no extra text) with keys total_items (int), fits_budget (bool), leftover (int) for: budget 30, item A costs 12, item B costs 11.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.4-IQ3_M-embiq3xxs` | FAIL | valid JSON ONLY after stripping markdown fences | ```json <br> { <br>   "total_items": 2, <br>   "fits_budget": true, <br>   "leftover": 7 <br> } <br> ``` |
| `v1.4-prune-blk9` | FAIL | invalid JSON or wrong values | ```json <br> { <br>   "total_items": 2, <br>   "fits_budget": false, <br>   "leftover": 8 <br> } <br> ``` |
| `v1.4-xray-581m` | FAIL | invalid JSON or wrong values | ```json <br> { <br>   "total_items": 2, <br>   "fits_budget": true, <br>   "leftover": 1 <br> } <br> ``` |
| `v1.4-xray-527m` | FAIL | invalid JSON or wrong values | ```json <br> { <br>   "total_items": 30, <br>   "fits_budget": true, <br>   "leftover": 10 <br> } <br> ``` |
| `v1.4-xray-486m` | FAIL | invalid JSON or wrong values | The total items are 30, the item A is the only item, and the item B is the only item. For item A, the total is 30, and for item B, the total is 11. |
| `v1.4-xray-436m` | FAIL | invalid JSON or wrong values | Here's the valid JSON: <br>  <br> { <br>   "total_items": 1, <br>   "budget": 30, <br>   "left": 12 <br> } <br>  <br> This is the correct way to represent the JSON with the given data. |
