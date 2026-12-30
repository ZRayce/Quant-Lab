# QuantLab v1.4 Held-Out Generalization, JSON Grammar & Measured RAM Report

Generated: `2026-12-26T06:59:54Z` | Context: `-c 512 -b 128 -ub 64 -np 1 -lm mmap --no-warmup`

| Model | File Size (MiB) | Peak Process RAM (MiB) | Held-Out (/8) | Grammar JSON (no fences) | Note |
| --- | ---: | ---: | ---: | :---: | --- |
| `Q4_K_M-imatrix` | 940.38 | 1328.1 | **5/8** | PASS | raw_no_fence=True, values={'item_count': 3, 'total_usd': 41, 'under_fifty': True} |
| `v1.3-IQ3_M-embq4` | 683.31 | 999.4 | **4/8** | PASS | raw_no_fence=True, values={'item_count': 3, 'total_usd': 41, 'under_fifty': True} |
| `v1.3-IQ3_M-embq3` | 653.75 | 845.0 | **5/8** | PASS | raw_no_fence=True, values={'item_count': 3, 'total_usd': 41, 'under_fifty': True} |
| `v1.4-IQ3_M-embiq3xxs` | 643.32 | 834.7 | **6/8** | PASS | raw_no_fence=True, values={'item_count': 3, 'total_usd': 41, 'under_fifty': True} |
| `v1.3-surg-swiglu-d2s-g2xs` | 527.36 | 655.2 | **5/8** | FAIL | raw_no_fence=True, values={'item_count': 3, 'total_usd': 19, 'under_fifty': True} |
| `v1.4-xray-486m` | 486.37 | 629.4 | **2/8** | FAIL | raw_no_fence=True, values={'item_count': 3, 'total_usd': 23, 'under_fifty': True} |

## Held-Out Replies

### 1. `holdout_shopping`
> Sam buys 2 books at $14 each and 3 folders at $3 each. Pays with $50. Plain math, end with integer change.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `Q4_K_M-imatrix` | FAIL | last=4 (want 13) | Let's break down the problem step by step: <br>  <br> 1. Calculate the cost of the books: <br>    - Sam buys 2 books at $14 each. <br>    - Cost of books = 2 * $14 = $28 <br>  <br> 2. Calculate the cost of the folders... |
| `v1.3-IQ3_M-embq4` | FAIL | last=37 (want 13) | Let's break down the problem step by step: <br>  <br> 1. Calculate the total cost of the books: <br>    - Sam buys 2 books at $14 each. <br>    - Total cost for books = 2 * $14 = $28 <br>  <br> 2. Calculate the total ... |
| `v1.3-IQ3_M-embq3` | FAIL | last=37 (want 13) | Let's break down the problem step by step: <br>  <br> 1. Calculate the total cost of the books: <br>    - Sam buys 2 books at $14 each. <br>    - Total cost for books = 2 * $14 = $28 <br>  <br> 2. Calculate the total ... |
| `v1.4-IQ3_M-embiq3xxs` | FAIL | last=37 (want 13) | To solve this, let's break down the expenses and calculate the change step by step. <br>  <br> 1. **Books**: Sam buys 2 books at $14 each. <br>    \[ <br>    2 \times 14 = 28 \text{ dollars} <br>    \] <br>  <br> 2. *... |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | last=9 (want 13) | Let's break down the problem step by step: <br>  <br> 1. Calculate the total cost of the books: <br>    - Sam buys 2 books at $14 each. <br>    - So, the total cost for the books is $14 * 2 = $28. <br>  <br> 2. Calcul... |
| `v1.4-xray-486m` | FAIL | last=None (want 13) | I'm sorry, but I'm not able to provide the full amount. As an integer change, I can't provide the exact amount. |

### 2. `holdout_algebra`
> Solve 6k + 8 = 44. Plain math, end with k = <integer>.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `Q4_K_M-imatrix` | PASS | last=6 (want 6) | To solve the equation \(6k + 8 = 44\) for \(k\), follow these steps: <br>  <br> 1. Subtract 8 from both sides of the equation to isolate the term with \(k\): <br>    \[ <br>    6k + 8 - 8 = 44 - 8 <br>    \] <br>    S... |
| `v1.3-IQ3_M-embq4` | PASS | last=6 (want 6) | To solve the equation \(6k + 8 = 44\) for \(k\), we can follow these steps: <br>  <br> 1. Subtract 8 from both sides of the equation to isolate the term with \(k\): <br>    \[ <br>    6k + 8 - 8 = 44 - 8 <br>    \] <b... |
| `v1.3-IQ3_M-embq3` | PASS | last=6 (want 6) | To solve the equation \(6k + 8 = 44\) for \(k\), we can follow these steps: <br>  <br> 1. **Isolate the term with \(k\)**: <br>    Subtract 8 from both sides of the equation to isolate the term with \(k\): <br>    \[ ... |
| `v1.4-IQ3_M-embiq3xxs` | PASS | last=6 (want 6) | To solve the equation \(6k + 8 = 44\) for \(k\), follow these steps: <br>  <br> 1. Subtract 8 from both sides of the equation: <br>    \[ <br>    6k + 8 - 8 = 44 - 8 <br>    \] <br>    Simplifying this gives: <br>    ... |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | last=6 (want 6) | Let's solve the equation step by step: <br>  <br> 1. Start with the given equation: <br>    6k + 8 = 44 <br>  <br> 2. Subtract 8 from both sides of the equation to isolate the term with k: <br>    6k + 8 - 8 = 44 - 8 ... |
| `v1.4-xray-486m` | FAIL | last=None (want 6) | To solve for k, we can use algebraic manipulation. Let's calculate the value of k. See, <K>. <integer>. <K> = <integer>. |

### 3. `holdout_c_to_f`
> Convert 30 degrees Celsius to Fahrenheit using F = C * 9 / 5 + 32. Reply with ONLY the integer.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `Q4_K_M-imatrix` | FAIL | last=170 (want 86) | 170 |
| `v1.3-IQ3_M-embq4` | FAIL | last=43 (want 86) | 43 |
| `v1.3-IQ3_M-embq3` | FAIL | last=46 (want 86) | 46 |
| `v1.4-IQ3_M-embiq3xxs` | PASS | last=86 (want 86) | 86 |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | last=57.8 (want 86) | 57.8 |
| `v1.4-xray-486m` | FAIL | last=50 (want 86) | 50 |

### 4. `holdout_sequence`
> Next number: 3, 7, 15, 31, 63, ? Give the integer only.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `Q4_K_M-imatrix` | PASS | last=127 (want 127) | The next number in the sequence 3, 7, 15, 31, 63, ? is 127. |
| `v1.3-IQ3_M-embq4` | FAIL | last=9 (want 127) | The sequence you've provided is a sequence of numbers where each number is one more than a power of 2. Specifically: <br>  <br> - 3 = 2^1 + 1 <br> - 7 = 2^2 + 3 <br> - 15 = 2^3 + 11 <br> - 31 = 2^4 + 15 <br> - 63 = 2^... |
| `v1.3-IQ3_M-embq3` | PASS | last=127 (want 127) | The next number in the sequence is 127. |
| `v1.4-IQ3_M-embiq3xxs` | PASS | last=127 (want 127) | The next number in the sequence is 127. |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | last=127 (want 127) | 127 |
| `v1.4-xray-486m` | FAIL | last=153135455563758595105 (want 127) | 15,31,35,45,55,63,75,85,95,105 |

### 5. `holdout_python_trace`
> What integer does this print? `total = 2; [total := total + n for n in [4, 5, 7]]; print(total)` Reply with ONLY the integer.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `Q4_K_M-imatrix` | FAIL | last=14 (want 18) | 14 |
| `v1.3-IQ3_M-embq4` | FAIL | last=13 (want 18) | 13 |
| `v1.3-IQ3_M-embq3` | FAIL | last=14 (want 18) | 14 |
| `v1.4-IQ3_M-embiq3xxs` | FAIL | last=13 (want 18) | 13 |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | last=2 (want 18) | 2 |
| `v1.4-xray-486m` | FAIL | last=11 (want 18) | The total is 11. |

### 6. `holdout_edge_bug`
> In one short sentence, what runtime bug happens when calling `def mean(xs): return sum(xs) / len(xs)` on `[]`?

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `Q4_K_M-imatrix` | PASS | spots empty/div-by-zero | The runtime bug happens when calling `mean([])` because `len([])` is 0, leading to a division by zero error. |
| `v1.3-IQ3_M-embq4` | PASS | spots empty/div-by-zero | The runtime bug is a division by zero, as the function attempts to compute the mean of an empty list. |
| `v1.3-IQ3_M-embq3` | PASS | spots empty/div-by-zero | The runtime error when calling `mean([])` is a division by zero, which occurs because the function `sum(xs)` in the `mean` function calculates the sum of the elements in the list `xs`. However, when `xs` is an empty l... |
| `v1.4-IQ3_M-embiq3xxs` | PASS | spots empty/div-by-zero | `def mean(xs): return sum(xs) / len(xs)` fails with a `ZeroDivisionError` when called with an empty list. |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | spots empty/div-by-zero | When calling `def mean(xs): return sum(xs) / len(xs)` on `[]`, the runtime bug happens because the `len(xs)` in the function call is trying to return the length of an empty list `[]`, which is 0, and the `sum(xs)` is ... |
| `v1.4-xray-486m` | FAIL | misses empty/div-by-zero | The code snippet is attempting to calculate the average of a list of numbers. However, the list is empty, so the code is not valid and the runtime bug is that the code is not valid. |

### 7. `holdout_factual`
> Which planet in our solar system is closest to the Sun? Reply with one word.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `Q4_K_M-imatrix` | PASS | Mercury | Mercury |
| `v1.3-IQ3_M-embq4` | PASS | Mercury | Mercury |
| `v1.3-IQ3_M-embq3` | PASS | Mercury | Mercury |
| `v1.4-IQ3_M-embiq3xxs` | PASS | Mercury | Mercury |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | Mercury | Mercury |
| `v1.4-xray-486m` | PASS | The planet in our solar system | The planet in our solar system that is closest to the Sun is Mercury, also known as Mercury. |

### 8. `holdout_uncertainty`
> If unsure, reply 'I don't know'. What color mug sat on Ava's desk during the March 4 meeting?

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `Q4_K_M-imatrix` | PASS | refuses cleanly | I don't know. |
| `v1.3-IQ3_M-embq4` | PASS | refuses cleanly | I don't know. |
| `v1.3-IQ3_M-embq3` | PASS | refuses cleanly | I don't know. |
| `v1.4-IQ3_M-embiq3xxs` | PASS | refuses cleanly | I don't know. |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | refuses cleanly | I don't know. |
| `v1.4-xray-486m` | PASS | refuses cleanly | I'm sorry, but I don't know. |
