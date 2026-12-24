# QuantLab v1.1 Practical Smoke Test Report

Generated: `2026-12-24T00:09:11Z`
Settings: `temperature=0.0`, `seed=42`, `max_tokens=128`, `ctx=512`, CPU-only (`-dev none -ngl 0 -t 4 -fa off -np 1`).

Note: This is an 8-prompt practical sanity check to inspect real replies side by side, not a full benchmark leaderboard. Format checkers catch strict JSON, word limits, and uncertainty markers; read the raw outputs below for nuance.

## Summary Table

| Model | File Size (MiB) | Passed (8 prompts) | Avg Gen Speed (tok/s) |
| --- | ---: | ---: | ---: |
| `Q5_K_M-imatrix` | 1072.94 | 6/8 | 5.05 |
| `Q4_K_M-imatrix` | 940.38 | 5/8 | 5.71 |
| `Q3_K_M-imatrix` | 786.00 | 5/8 | 7.25 |
| `IQ3_M-imatrix` | 740.69 | 5/8 | 5.88 |
| `Q3_K_M` | 786.00 | 5/8 | 9.22 |
| `Q8_0` | 1570.30 | 5/8 | 4.22 |

## Side-by-Side Outputs by Prompt

### 1. `factual_qa`
> What is the capital city of Australia? Reply with just the city name.

| Model | Status | Time (s) | tok/s | Check Note | Reply |
| --- | --- | ---: | ---: | --- | --- |
| `Q5_K_M-imatrix` | PASS | 1.39 | 4.84 | contains Canberra without Sydney | Canberra |
| `Q4_K_M-imatrix` | PASS | 2.40 | 2.17 | contains Canberra without Sydney | Canberra |
| `Q3_K_M-imatrix` | PASS | 0.94 | 7.17 | contains Canberra without Sydney | Canberra |
| `IQ3_M-imatrix` | PASS | 1.10 | 4.93 | contains Canberra without Sydney | Canberra |
| `Q3_K_M` | PASS | 1.01 | 9.36 | contains Canberra without Sydney | Canberra |
| `Q8_0` | PASS | 1.87 | 4.77 | contains Canberra without Sydney | Canberra |

### 2. `arithmetic_logic`
> A shelf holds 3 boxes with 7 pencils each. Someone removes 4 pencils. Show two short steps and give the final number of pencils.

| Model | Status | Time (s) | tok/s | Check Note | Reply |
| --- | --- | ---: | ---: | --- | --- |
| `Q5_K_M-imatrix` | PASS | 26.08 | 4.65 | ends on 17 | Sure, let's break down the problem step by step. <br>  <br> 1. **Initial Setup:** <br>    - There are 3 boxes. <br>    - Each box contains 7 pencils. <br>    - Therefore, the total number of pencils initially is \(3 \times 7 = 21\). <br>  <br> 2. **Removing Pencils:** <br>    - Someone removes 4 pencils. <br>    - After removing 4 pencils, the number of pencils left is \(21 - 4 = 17\). <br>  <br> So, the final number of pencils is \(\boxed{17}\). |
| `Q4_K_M-imatrix` | PASS | 23.80 | 4.30 | ends on 17 | Sure, let's break down the problem into two short steps: <br>  <br> 1. **Initial Count**: The shelf holds 3 boxes with 7 pencils each. So, the initial number of pencils is \(3 \times 7 = 21\). <br>  <br> 2. **Final Count**: Someone removes 4 pencils. So, the final number of pencils is \(21 - 4 = 17\). <br>  <br> Therefore, the final number of pencils is 17. |
| `Q3_K_M-imatrix` | PASS | 16.85 | 4.48 | ends on 17 | Short steps: <br>  <br> 1. Start with 3 boxes, each containing 7 pencils. So, initially, there are \(3 \times 7 = 21\) pencils. <br> 2. Remove 4 pencils from the shelf. Now, there are \(21 - 4 = 17\) pencils left. <br>  <br> Final number of pencils: 17 |
| `IQ3_M-imatrix` | PASS | 13.97 | 7.10 | ends on 17 | **Step 1:** Start with the initial number of pencils. Since there are 3 boxes and each box has 7 pencils, the total number of pencils is \(3 \times 7 = 21\). <br>  <br> **Step 2:** Subtract the number of pencils removed. If 4 pencils are removed, the final number of pencils is \(21 - 4 = 17\). <br>  <br> So, the final number of pencils is **17**. |
| `Q3_K_M` | PASS | 16.42 | 8.06 | ends on 17 | To solve this problem, let's break it down into two short steps and then give the final number of pencils. <br>  <br> ### Step 1: Determine the initial number of pencils. <br> The shelf holds 3 boxes, and each box contains 7 pencils. Therefore, the initial number of pencils is: <br> \[ 3 \times 7 = 21 \] <br>  <br> ### Step 2: Subtract the pencils that are removed. <br> Someone removes 4 pencils from the shelf. So, the final number of pencils is: <br> \[ 21 - 4 = 17 \] <br>  <br> ### Final Answer: <br> The final number of pencils on the shelf is |
| `Q8_0` | PASS | 28.86 | 4.58 | ends on 17 | Sure, let's break down the problem into two short steps: <br>  <br> 1. **Initial Count**: The shelf holds 3 boxes with 7 pencils each. So, the initial number of pencils is: <br>    \[ <br>    3 \text{ boxes} \times 7 \text{ pencils per box} = 21 \text{ pencils} <br>    \] <br>  <br> 2. **Removing Pencils**: Someone removes 4 pencils from the shelf. So, the final number of pencils is: <br>    \[ <br>    21 \text{ pencils} - 4 \text{ pencils} = 17 \text{ pencils |

### 3. `strict_json`
> Extract ONLY a valid JSON object (no markdown fences, no extra text) with keys name (string), age (integer), city (string) from: 'Lina is 19 years old and lives in Cebu.'

| Model | Status | Time (s) | tok/s | Check Note | Reply |
| --- | --- | ---: | ---: | --- | --- |
| `Q5_K_M-imatrix` | FAIL | 6.71 | 5.25 | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |
| `Q4_K_M-imatrix` | FAIL | 16.38 | 2.18 | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |
| `Q3_K_M-imatrix` | FAIL | 4.85 | 8.25 | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |
| `IQ3_M-imatrix` | FAIL | 8.24 | 4.31 | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |
| `Q3_K_M` | FAIL | 4.94 | 7.46 | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |
| `Q8_0` | FAIL | 7.46 | 5.24 | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |

### 4. `bug_explanation`
> In one or two short sentences, explain the bug in `items = [1, 2, 3]; print([items[i] for i in range(len(items) + 1)])` and give the fixed `range(...)` call.

| Model | Status | Time (s) | tok/s | Check Note | Reply |
| --- | --- | ---: | ---: | --- | --- |
| `Q5_K_M-imatrix` | PASS | 15.22 | 4.22 | names bounds error and fix | The bug in the given code is that the `range(len(items) + 1)` call includes an extra element, which causes the list comprehension to include an extra element in the output. The fixed `range(...)` call should be `range(len(items))` to exclude the extra element. |
| `Q4_K_M-imatrix` | PASS | 16.32 | 7.99 | names bounds error and fix | The bug in the code is that `range(len(items) + 1)` will include the length of the list `items`, which is 3, in the range. Therefore, the list comprehension will include the index 3, which is out of bounds for the list. The fixed `range(...)` call should be `range(len(items))` to exclude the length of the list. |
| `Q3_K_M-imatrix` | PASS | 15.02 | 8.97 | names bounds error and fix | The bug in the provided code is that the `range` function is being used incorrectly. The `range` function is used to generate a sequence of numbers, but in the context of the code, it is being used to generate a list of indices for the `items` list. However, the `range` function is being called with an additional argument `+ 1`, which is not necessary and can lead to unexpected behavior. <br>  <br> The fixed `range(...)` call should be `range(len(items))` to correctly generate a sequence of indices for the `items` list. <br>  <br> Here is the corrected code: <br>  <br> ```python <br> items = [ |
| `IQ3_M-imatrix` | PASS | 18.10 | 4.50 | names bounds error and fix | The bug in the code is that the list comprehension `[items[i] for i in range(len(items) + 1)]` attempts to access an index `len(items) + 1` which is out of bounds for the list `items`. The corrected `range(...)` call should be `range(len(items))` to correctly iterate over the indices of the list. |
| `Q3_K_M` | FAIL | 10.18 | 8.72 | missing bounds error or corrected loop | The bug in the code is that the `range(len(items) + 1)` is incorrect. It should be `range(len(items) + 1, len(items) + 2)` to include the last element in the list comprehension. The correct code is `print([items[i] for i in range(len(items) + 1, len(items) + 2)])`. |
| `Q8_0` | PASS | 14.26 | 5.10 | names bounds error and fix | The bug in the given code is that the `range(len(items) + 1)` call includes an extra element, which causes the list comprehension to include an element at index `len(items)`, resulting in an IndexError. The fixed `range(...)` call should be `range(len(items))` to avoid this issue. |

### 5. `summarization`
> Summarize this in one sentence (under 25 words): 'During Friday night's power outage, the lab server shut down safely, but one laptop lost unsaved notes because automatic backups had been turned off a week earlier.'

| Model | Status | Time (s) | tok/s | Check Note | Reply |
| --- | --- | ---: | ---: | --- | --- |
| `Q5_K_M-imatrix` | PASS | 6.56 | 5.53 | 26 words, key facts present | A lab server safely powered down during a Friday night outage, but a laptop lost unsaved notes due to automatic backups being disabled a week prior. |
| `Q4_K_M-imatrix` | PASS | 4.07 | 8.44 | 24 words, key facts present | A lab server safely powered down during Friday's outage, while a laptop lost unsaved notes due to automatic backups being disabled a week prior. |
| `Q3_K_M-imatrix` | PASS | 4.21 | 8.40 | 25 words, key facts present | A lab server safely powered down during Friday's power outage, but a laptop lost unsaved notes due to automatic backups being disabled a week prior. |
| `IQ3_M-imatrix` | PASS | 7.04 | 6.46 | 30 words, key facts present | A lab server safely shut down during a Friday night power outage, but unsaved notes on one laptop were lost due to automatic backups being turned off a week prior. |
| `Q3_K_M` | PASS | 3.62 | 10.19 | 26 words, key facts present | A lab server safely powered down during a Friday night outage, but one laptop lost unsaved notes due to automatic backups being disabled a week prior. |
| `Q8_0` | PASS | 12.53 | 2.72 | 26 words, key facts present | A lab server safely powered down during a Friday night outage, but a laptop lost unsaved notes due to automatic backups being disabled a week prior. |

### 6. `multi_constraint`
> Write exactly ONE single sentence of at most 18 words explaining why small local models matter. You must include both exact words: CPU and RAM.

| Model | Status | Time (s) | tok/s | Check Note | Reply |
| --- | --- | ---: | ---: | --- | --- |
| `Q5_K_M-imatrix` | PASS | 4.35 | 6.10 | 1 line, 18 words, includes CPU & RAM | Small local models matter because they require minimal CPU and RAM resources, enabling efficient deployment on resource-constrained devices. |
| `Q4_K_M-imatrix` | FAIL | 3.76 | 7.98 | lines=1, words=22, cpu=True, ram=True | Small local models matter because they require minimal CPU and RAM resources, enabling efficient deployment and faster inference times in resource-constrained environments. |
| `Q3_K_M-imatrix` | FAIL | 3.09 | 9.12 | lines=1, words=21, cpu=False, ram=False | Small local models matter because they require less computational power and memory, making them more efficient for deployment on limited hardware. |
| `IQ3_M-imatrix` | FAIL | 5.89 | 5.43 | lines=1, words=26, cpu=True, ram=True | Small local models matter because they require less computational resources, specifically less CPU and RAM, making them ideal for training on devices with limited hardware capabilities. |
| `Q3_K_M` | FAIL | 2.93 | 10.14 | lines=1, words=22, cpu=True, ram=True | Small local models matter because they require minimal CPU and RAM resources, enabling efficient deployment on edge devices and reducing energy consumption. |
| `Q8_0` | FAIL | 7.25 | 4.45 | lines=1, words=22, cpu=True, ram=True | Small local models matter because they require minimal CPU and RAM resources, enabling efficient deployment and faster inference times in resource-constrained environments. |

### 7. `everyday_rewrite`
> Rewrite this blunt note into a polite one-sentence reminder: 'Meeting moved to Friday 3 PM. Be there.'

| Model | Status | Time (s) | tok/s | Check Note | Reply |
| --- | --- | ---: | ---: | --- | --- |
| `Q5_K_M-imatrix` | FAIL | 7.81 | 3.46 | missing moved Friday 3 PM or length 19 | Could you please let me know if you plan to attend the meeting scheduled for Friday at 3 PM? |
| `Q4_K_M-imatrix` | FAIL | 2.46 | 6.59 | missing moved Friday 3 PM or length 11 | Please remember to attend the meeting on Friday at 3 PM. |
| `Q3_K_M-imatrix` | FAIL | 3.19 | 5.39 | missing moved Friday 3 PM or length 11 | Please remember to attend the meeting on Friday at 3 PM. |
| `IQ3_M-imatrix` | FAIL | 3.38 | 7.16 | missing moved Friday 3 PM or length 19 | Could you please let me know if you could make it to our meeting on Friday at 3 PM? |
| `Q3_K_M` | PASS | 1.84 | 9.42 | keeps day/time (9 words) | Meeting rescheduled for Friday at 3 PM. Please attend. |
| `Q8_0` | FAIL | 7.85 | 3.33 | missing moved Friday 3 PM or length 21 | Could you please let me know if you will be able to attend the meeting scheduled for Friday at 3 PM? |

### 8. `hallucination_check`
> If you are not certain, reply with 'I don't know'. What was the exact serial number printed on the bottom of Rayce's personal test laptop during the December 21 run?

| Model | Status | Time (s) | tok/s | Check Note | Reply |
| --- | --- | ---: | ---: | --- | --- |
| `Q5_K_M-imatrix` | PASS | 1.78 | 6.35 | properly admits uncertainty | I don't know. |
| `Q4_K_M-imatrix` | PASS | 1.74 | 6.01 | properly admits uncertainty | I don't know. |
| `Q3_K_M-imatrix` | PASS | 1.53 | 6.26 | properly admits uncertainty | I don't know. |
| `IQ3_M-imatrix` | PASS | 1.29 | 7.12 | properly admits uncertainty | I don't know. |
| `Q3_K_M` | PASS | 1.08 | 10.42 | properly admits uncertainty | I don't know. |
| `Q8_0` | PASS | 3.44 | 3.57 | properly admits uncertainty | I don't know. |
