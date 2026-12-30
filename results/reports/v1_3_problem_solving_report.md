# QuantLab v1.3 Surgical Compression Problem-Solving Report

Generated: `2026-12-24T05:31:00Z`
Settings: `temperature=0.0`, `seed=42`, `max_tokens=140`, `ctx=512`, CPU-only (`-dev none -ngl 0 -t 4 -fa off -np 1 -lm mmap --no-warmup`).

## Summary Leaderboard (Sorted by File Size Descending)

| Model | File Size (MiB) | Strict Pass (/8) | Valid Incl. Fenced JSON (/8) | Avg Gen (tok/s) | Output Quality |
| --- | ---: | ---: | ---: | ---: | --- |
| `v1.3-IQ3_M-embq4` | 683.31 | **3/8** | 4/8 | 5.92 | coherent |
| `v1.3-IQ3_M-embq3` | 653.75 | **4/8** | 4/8 | 5.81 | coherent |
| `v1.3-surg-iq3xxs-attnQ4` | 644.86 | **3/8** | 3/8 | 6.46 | coherent |
| `v1.3-surg-swiglu-d3xxs-g2s` | 605.48 | **2/8** | 2/8 | 9.12 | coherent |
| `v1.3-surg-iq2s-attnQ4` | 585.80 | **0/8** | 0/8 | 10.56 | coherent |
| `v1.3-surg-swiglu-d2s-g2xs` | 527.36 | **3/8** | 3/8 | 13.07 | coherent |
| `v1.3-surg-swiglu-d2s-g2xxs` | 510.63 | **0/8** | 0/8 | 12.56 | coherent |

## Per-Problem Matrix

| Problem | `v1.3-IQ3_M-embq4` | `v1.3-IQ3_M-embq3` | `v1.3-surg-iq3xxs-attnQ4` | `v1.3-surg-swiglu-d3xxs-g2s` | `v1.3-surg-iq2s-attnQ4` | `v1.3-surg-swiglu-d2s-g2xs` | `v1.3-surg-swiglu-d2s-g2xxs` |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `word_problem_rates` | PASS | PASS | fail | PASS | fail | fail | fail |
| `algebra_linear` | PASS | PASS | PASS | fail | fail | PASS | fail |
| `logic_ordering` | fail | fail | fail | fail | fail | fail | fail |
| `number_sequence` | fail | PASS | PASS | fail | fail | fail | fail |
| `combinatorics_count` | fail | fail | fail | fail | fail | PASS | fail |
| `python_bug_logic` | fail | fail | fail | PASS | fail | PASS | fail |
| `algorithm_binary_search` | PASS | PASS | PASS | fail | fail | fail | fail |
| `constraint_json_plan` | FENCE* | fail | fail | fail | fail | fail | fail |

## Full Replies by Problem

### 1. `word_problem_rates`
> Maya buys 4 notebooks at $6 each and 3 pens at $2 each. She pays with $50. Show one plain line of math (no LaTeX) and end with the integer change.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | PASS | last_num=20 (expected 20) | Let's break it down: <br>  <br> - Cost of 4 notebooks: 4 * $6 = $24 <br> - Cost of 3 pens: 3 * $2 = $6 <br> - Total cost: $24 + $6 = $30 <br> - Amount paid: $50 <br> - Change: $50 - $30 = $20 <br>  <br> So, the change is $20. |
| `v1.3-IQ3_M-embq3` | PASS | last_num=20 (expected 20) | Let's break it down: <br>  <br> 1. Cost of 4 notebooks at $6 each: 4 * $6 = $24 <br> 2. Cost of 3 pens at $2 each: 3 * $2 = $6 <br> 3. Total cost: $24 + $6 = $30 <br> 4. Amount paid: $50 <br> 5. Change received: $50 - $30 = $20 <br>  <br... |
| `v1.3-surg-iq3xxs-attnQ4` | FAIL | last_num=6 (expected 20) | Let's break down the problem step by step: <br>  <br> 1. Maya buys 4 notebooks at $6 each. <br> 2. Maya buys 3 pens at $2 each. <br> 3. Calculate the total cost of the notebooks. <br> 4. Calculate the total cost of the pens. <br> 5. Add ... |
| `v1.3-surg-swiglu-d3xxs-g2s` | PASS | last_num=20 (expected 20) | Let's break down the cost of the items Maya bought: <br>  <br> - 4 notebooks at $6 each: 4 * $6 = $24 <br> - 3 pens at $2 each: 3 * $2 = $6 <br>  <br> Total cost of items: $24 + $6 = $30 <br>  <br> Maya pays with $50, so the change she g... |
| `v1.3-surg-iq2s-attnQ4` | FAIL | last_num=6 (expected 20) | $50 - 4 * $6 = $20 - 3 * $2 = $17 = $17 - $1 = $16 = $16 - $1 = $15 = $15 - $1 = $14 = $14 - $1 = $13 = $13 - $1 = $12 = $12 - $1 = $11 = $11 - $1 = $10 = $10 - $1 = $9 = $9 - $1 = $8 = $8 - $1 = $7 = $7 - $1 = $6 = $6 |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | last_num=4 (expected 20) | Let's break down the math step by step: <br>  <br> 1. Calculate the total cost of the notebooks: <br>    - Number of notebooks: 4 <br>    - Cost per notebook: $6 <br>    - Total cost for notebooks: \(4 \times 6 = 24\) <br>  <br> 2. Calcu... |
| `v1.3-surg-swiglu-d2s-g2xxs` | FAIL | last_num=22 (expected 20) | $50 - 4 \times 6 - 3 \times 2 = 50 - 24 - 6 = 50 - 28 = 22$ |

### 2. `algebra_linear`
> Solve 5x - 9 = 26. Show one plain line of math (no LaTeX) and end with x = <integer>.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | PASS | last_num=7 (expected 7) | 5x - 9 = 26 <br>  <br> 5x = 26 + 9 <br>  <br> 5x = 35 <br>  <br> x = 35 / 5 <br>  <br> x = 7 |
| `v1.3-IQ3_M-embq3` | PASS | last_num=7 (expected 7) | 5x - 9 = 26 <br>  <br> 5x = 26 + 9 <br>  <br> 5x = 35 <br>  <br> x = 35 / 5 <br>  <br> x = 7 |
| `v1.3-surg-iq3xxs-attnQ4` | PASS | last_num=7 (expected 7) | 5x - 9 = 26 <br>  <br> 5x = 26 + 9 <br>  <br> 5x = 35 <br>  <br> x = 35 / 5 <br>  <br> x = 7 |
| `v1.3-surg-swiglu-d3xxs-g2s` | FAIL | last_num=6.2 (expected 7) | 5x - 9 = 26 <br>  <br> Add 9 to both sides: <br> 5x = 31 <br>  <br> Divide both sides by 5: <br> x = 31/5 <br>  <br> x = 6.2 |
| `v1.3-surg-iq2s-attnQ4` | FAIL | last_num=26 (expected 7) | 5x - 9 = 26 |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | last_num=7 (expected 7) | 5x - 9 = 26 <br>  <br> To solve for x, first add 9 to both sides of the equation: <br>  <br> 5x = 35 <br>  <br> Now divide both sides by 5: <br>  <br> x = 7 |
| `v1.3-surg-swiglu-d2s-g2xxs` | FAIL | last_num=4 (expected 7) | 5x - 9 = 26 x = 4. |

### 3. `logic_ordering`
> Three servers sit left to right: Alpha, Beta, Gamma. Gamma is not on the left end. Alpha is directly right of Beta. Which server is in the middle? Reply with one short line and end with ONLY the server name.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | FAIL | final_line='gamma' | Gamma |
| `v1.3-IQ3_M-embq3` | FAIL | final_line='gamma' | Gamma |
| `v1.3-surg-iq3xxs-attnQ4` | FAIL | final_line='gamma' | Gamma |
| `v1.3-surg-swiglu-d3xxs-g2s` | FAIL | final_line='beta is in the middle. only beta.' | Beta is in the middle. ONLY Beta. |
| `v1.3-surg-iq2s-attnQ4` | FAIL | final_line='gamma' | Gamma |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | final_line='gamma' | Gamma |
| `v1.3-surg-swiglu-d2s-g2xxs` | FAIL | final_line='gamma' | Gamma |

### 4. `number_sequence`
> Next number in 2, 5, 11, 23, 47, ? Reply with the short rule and end with ONLY the integer.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | FAIL | last_num=97 (expected 95) | The pattern is to double the previous number and then add 1. The next number is 97. |
| `v1.3-IQ3_M-embq3` | PASS | last_num=95 (expected 95) | The pattern in the sequence is that each number is twice the previous number plus 1. So, the next number would be: <br>  <br> \( 47 \times 2 + 1 = 95 \) <br>  <br> So, the next number in the sequence is 95. |
| `v1.3-surg-iq3xxs-attnQ4` | PASS | last_num=95 (expected 95) | The next number is 95. |
| `v1.3-surg-swiglu-d3xxs-g2s` | FAIL | last_num=3 (expected 95) | The next number in the sequence 2, 5, 11, 23, 47, is 89. The rule is to add 3 to the previous number, then add 6 to the result, and then add 3 again. |
| `v1.3-surg-iq2s-attnQ4` | FAIL | last_num=52 (expected 95) | The sequence follows the rule where each number is obtained by adding 3 to the previous number and then adding 2 to the previous result. To find the next number, we start with 47, add 3 to get 50, then add 2 to get 52. Therefore, the nex... |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | last_num=94 (expected 95) | Next number in 2, 5, 11, 23, 47, ? Answer: 94 |
| `v1.3-surg-swiglu-d2s-g2xxs` | FAIL | last_num=92 (expected 95) | The next number in the sequence is 92. The rule is to double the previous number and subtract the next number in the sequence. So, the end is 92. |

### 5. `combinatorics_count`
> A passcode has 2 letters from {A,B,C} (repeats allowed) followed by 1 digit from {1,2,3,4}. How many passcodes? Reply in one short plain line ending with the integer.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | FAIL | last_num=81 (expected 36) | 81 |
| `v1.3-IQ3_M-embq3` | FAIL | last_num=18 (expected 36) | 18 |
| `v1.3-surg-iq3xxs-attnQ4` | FAIL | last_num=4 (expected 36) | 26*26*4 |
| `v1.3-surg-swiglu-d3xxs-g2s` | FAIL | last_num=16 (expected 36) | 6 * 4 * 4 = 16 |
| `v1.3-surg-iq2s-attnQ4` | FAIL | last_num=108 (expected 36) | 27 x 4 = 108 |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | last_num=36 (expected 36) | 36 |
| `v1.3-surg-swiglu-d2s-g2xxs` | FAIL | last_num=1000 (expected 36) | 1000 |

### 6. `python_bug_logic`
> In one sentence plus one fixed line, fix the bug in: def avg(xs):     total = 0     for x in xs:         total = x     return total / len(xs)

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | FAIL | explains=False, fixes=True | The bug in the provided code is that the variable `total` is being set to the value of `x` inside the loop, but then the loop body is empty, so `total` never gets updated. To fix it, the line `total = x` should be removed and the correct... |
| `v1.3-IQ3_M-embq3` | FAIL | explains=False, fixes=True | def avg(xs): <br>     total = 0 <br>     for x in xs: <br>         total += x <br>     return total / len(xs) |
| `v1.3-surg-iq3xxs-attnQ4` | FAIL | explains=False, fixes=True | def avg(xs): <br>     total = 0 <br>     for x in xs: <br>         total += x <br>     return total / len(xs) |
| `v1.3-surg-swiglu-d3xxs-g2s` | PASS | explains=True, fixes=True | The bug in the provided code is that the variable `total` is being reassigned to the value of `x` inside the loop, which is incorrect. The correct line should be `total += x` to accumulate the sum of all the numbers in the list. |
| `v1.3-surg-iq2s-attnQ4` | FAIL | explains=False, fixes=True | ```python <br> def avg(xs): <br>     total = 0 <br>     for x in xs: <br>         total += x <br>     return total / len(xs) <br> ``` |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | explains=True, fixes=True | To fix the bug in the given function, you need to modify the line `total = x` to `total += x`. This will ensure that the variable `total` accumulates the values of `x` as they are added to the sum. |
| `v1.3-surg-swiglu-d2s-g2xxs` | FAIL | explains=True, fixes=False | The bug in the code is that the line `total = x` is not necessary. The `for` loop is iterating over the elements of `xs` and assigning the value of `x` to `total`. Since `x` is being iterated over, `total` will be overwritten with `x` in... |

### 7. `algorithm_binary_search`
> In a sorted list of 1,024 numbers, worst-case binary search needs about how many comparisons? Reply with ONLY the integer.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | PASS | nums=['11'] (expected 10/11) | 11 |
| `v1.3-IQ3_M-embq3` | PASS | nums=['11'] (expected 10/11) | 11 |
| `v1.3-surg-iq3xxs-attnQ4` | PASS | nums=['10'] (expected 10/11) | 10 |
| `v1.3-surg-swiglu-d3xxs-g2s` | FAIL | nums=['1023'] (expected 10/11) | 1023 |
| `v1.3-surg-iq2s-attnQ4` | FAIL | nums=['32'] (expected 10/11) | 32 |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | nums=['5'] (expected 10/11) | 5 |
| `v1.3-surg-swiglu-d2s-g2xxs` | FAIL | nums=['128'] (expected 10/11) | 128 |

### 8. `constraint_json_plan`
> Return ONLY valid JSON (no markdown fences, no extra text) with keys total_items (int), fits_budget (bool), leftover (int) for: budget 30, item A costs 12, item B costs 11.

| Model | Result | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | FAIL | valid JSON ONLY after stripping markdown fences | ```json <br> { <br>   "total_items": 2, <br>   "fits_budget": true, <br>   "leftover": 7 <br> } <br> ``` |
| `v1.3-IQ3_M-embq3` | FAIL | invalid JSON or wrong values | ```json <br> { <br>   "total_items": 2, <br>   "fits_budget": true, <br>   "leftover": 8 <br> } <br> ``` |
| `v1.3-surg-iq3xxs-attnQ4` | FAIL | invalid JSON or wrong values | ```json <br> { <br>   "total_items": 2, <br>   "fits_budget": true, <br>   "leftover": 8 <br> } <br> ``` |
| `v1.3-surg-swiglu-d3xxs-g2s` | FAIL | invalid JSON or wrong values | ```json <br> { <br>   "total_items": 2, <br>   "fits_budget": true, <br>   "leftover": 1 <br> } <br> ``` |
| `v1.3-surg-iq2s-attnQ4` | FAIL | invalid JSON or wrong values | ```json <br> {"total_items": 2, "fits_budget": true, "leftover": 1} <br> ``` |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | invalid JSON or wrong values | ```json <br> { <br>   "total_items": 2, <br>   "fits_budget": true, <br>   "leftover": 1 <br> } <br> ``` |
| `v1.3-surg-swiglu-d2s-g2xxs` | FAIL | invalid JSON or wrong values | ```json <br> { <br>   "total_items": 2, <br>   "fits_budget": true, <br>   "leftover": 1 <br> } <br> ``` |
