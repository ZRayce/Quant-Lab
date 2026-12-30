# QuantLab v1.3 Practical Smoke Test Report

Generated: `2026-12-24T05:45:08Z`
Settings: `temperature=0.0`, `seed=42`, `max_tokens=128`, `ctx=512`, CPU-only (`-dev none -ngl 0 -t 4 -fa off -np 1 -lm mmap --no-warmup`).

## Summary Table

| Model | File Size (MiB) | Passed (8 prompts) | Avg Gen (tok/s) |
| --- | ---: | ---: | ---: |
| `v1.3-IQ3_M-embq4` | 683.31 | 5/8 | 4.64 |
| `v1.3-IQ3_M-embq3` | 653.75 | 5/8 | 2.20 |
| `v1.3-surg-iq3xxs-attnQ4` | 644.86 | 4/8 | 6.10 |
| `v1.3-surg-swiglu-d2s-g2xs` | 527.36 | 5/8 | 6.41 |

## Side-by-Side Outputs by Prompt

### 1. `factual_qa`
> What is the capital city of Australia? Reply with just the city name.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | PASS | contains Canberra without Sydney | Canberra |
| `v1.3-IQ3_M-embq3` | PASS | contains Canberra without Sydney | Canberra |
| `v1.3-surg-iq3xxs-attnQ4` | PASS | contains Canberra without Sydney | Canberra |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | contains Canberra without Sydney | Canberra |

### 2. `arithmetic_logic`
> A shelf holds 3 boxes with 7 pencils each. Someone removes 4 pencils. Show two short steps and give the final number of pencils.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | PASS | ends on 17 | To solve the problem, let's break it down into two short steps: <br>  <br> 1. **Determine the initial number of pencils:** <br>    - There are 3 boxes, and each box contains 7 pencils. <br>    - So, the total number of pencils initially is \(3 \times 7 = 21\). <br>  <br> 2. **Subtract the pencils removed:** <br>    - Someone removes 4 pencils. <br>    - The final number of pencils is \(21 - 4 = 17\). <br>  <br> So, the final number of pencils is 17. |
| `v1.3-IQ3_M-embq3` | PASS | ends on 17 | Step 1: First, we need to find the total number of pencils on the shelf before any are removed. Since there are 3 boxes and each box has 7 pencils, the total number of pencils is 3 boxes * 7 pencils/box = 21 pencils. <br>  <br> Step 2: Now, we need to subtract the number of pencils that were removed from the total number of pencils. If 4 pencils were removed, the final number of pencils on the shelf is 21 pencils - 4 pencils = 17 pencils. |
| `v1.3-surg-iq3xxs-attnQ4` | PASS | ends on 17 | Sure, let's break down the problem into two short steps: <br>  <br> 1. Start with 3 boxes, each containing 7 pencils. <br> 2. Remove 4 pencils from the total. <br>  <br> **Step 1:** <br> - Initially, there are 3 boxes, each with 7 pencils. <br> - So, the total number of pencils is \(3 \times 7 = 21\). <br>  <br> **Step 2:** <br> - Remove 4 pencils from the total. <br> - The final number of pencils is \(21 - 4 = 17\). <br>  <br> So, the final number of pencils is 17. |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | expected final answer 17 (found ['4', '4', '21']) | Sure, I can help you with that! Let's break it down into two short steps: <br>  <br> 1. **Initial Number of Pencils**: The shelf originally had 3 boxes, and each box had 7 pencils. So, the total number of pencils would be: <br>    \[ <br>    3 \text{ boxes} \times 7 \text{ pencils per box} = 21 \text{ pencils} <br>    \] <br>  <br> 2. **Number of Pencils Removed**: Someone removed 4 pencils. So, we subtract those 4 pencils from the total number of pencils: <br>    \[ <br>    21 \ |

### 3. `strict_json`
> Extract ONLY a valid JSON object (no markdown fences, no extra text) with keys name (string), age (integer), city (string) from: 'Lina is 19 years old and lives in Cebu.'

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | FAIL | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |
| `v1.3-IQ3_M-embq3` | FAIL | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |
| `v1.3-surg-iq3xxs-attnQ4` | FAIL | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | json.loads failed: Expecting value | ```json <br> { <br>   "name": "Lina", <br>   "age": 19, <br>   "city": "Cebu" <br> } <br> ``` |

### 4. `bug_explanation`
> In one or two short sentences, explain the bug in `items = [1, 2, 3]; print([items[i] for i in range(len(items) + 1)])` and give the fixed `range(...)` call.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | PASS | names bounds error and fix | The bug in the code is that the `range(len(items) + 1)` call generates a range of numbers from 0 to 4, but the `print([items[i] for i in range(len(items) + 1)])` line only prints the first 3 elements of the list, which are 1, 2, and 3. To fix it, the `range(...)` call should be updated to `range(len(items))` to generate a range of numbers from 0 to 2, which will print the first 3 elements of the list. |
| `v1.3-IQ3_M-embq3` | PASS | names bounds error and fix | The bug in the code is that the `print` statement is trying to print a list comprehension that includes an out-of-range index `len(items) + 1`, which results in a `IndexError`. The fixed `range(...)` call should be `range(len(items))` to correctly iterate over the range of indices for the `items` list. |
| `v1.3-surg-iq3xxs-attnQ4` | FAIL | missing bounds error or corrected loop | The bug in the code is that the `range(len(items) + 1)` call is incorrect. The `range` function in Python is used to generate a sequence of numbers, and it requires the start and end values to be integers. However, `len(items)` returns a float, which is not an integer. To fix this, you should use `range(len(items) + 1)` instead of `range(len(items) + 1.0)`. Here's the corrected code: <br>  <br> ```python <br> items = [1, 2, 3] <br> print([items[i] for i in range(len(items) + |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | names bounds error and fix | The `range(...)` call in the code is incorrect because it is trying to access the `range` function, which is not a function in Python. The `range` function is used to generate a sequence of numbers, not a list. To fix the bug, you should replace `range(len(items) + 1)` with `range(len(items))`, which will generate a sequence of numbers from 0 to len(items). |

### 5. `summarization`
> Summarize this in one sentence (under 25 words): 'During Friday night's power outage, the lab server shut down safely, but one laptop lost unsaved notes because automatic backups had been turned off a week earlier.'

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | PASS | 25 words, key facts present | A power outage caused the lab server to shut down, but one laptop lost unsaved notes due to automatic backups being disabled a week prior. |
| `v1.3-IQ3_M-embq3` | PASS | 29 words, key facts present | The power outage caused the lab server to shut down safely, but it resulted in lost data from one laptop that had automatic backups turned off a week prior. |
| `v1.3-surg-iq3xxs-attnQ4` | PASS | 22 words, key facts present | On Friday night, the lab server powered down, but laptop notes were lost due to automatic backups being disabled a week prior. |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | 27 words, key facts present | During Friday night's power outage, the lab server shut down safely, but one laptop lost unsaved notes because automatic backups had been turned off a week earlier. |

### 6. `multi_constraint`
> Write exactly ONE single sentence of at most 18 words explaining why small local models matter. You must include both exact words: CPU and RAM.

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | FAIL | lines=1, words=22, cpu=True, ram=True | Small local models matter because they require less computational resources, specifically lower CPU and RAM usage, making them ideal for resource-constrained environments. |
| `v1.3-IQ3_M-embq3` | FAIL | lines=1, words=25, cpu=True, ram=True | Small local models matter because they require less computational resources, specifically lower CPU and RAM usage, making them ideal for resource-constrained devices and edge devices. |
| `v1.3-surg-iq3xxs-attnQ4` | FAIL | lines=1, words=29, cpu=False, ram=False | Small local models matter because they require less computational resources, allowing for faster training and deployment, while still delivering high performance and accuracy, making them ideal for resource-constrained environments. |
| `v1.3-surg-swiglu-d2s-g2xs` | FAIL | lines=1, words=25, cpu=True, ram=True | Small local models matter because they can efficiently use both CPU and RAM resources, allowing them to run faster and more effectively in resource-limited environments. |

### 7. `everyday_rewrite`
> Rewrite this blunt note into a polite one-sentence reminder: 'Meeting moved to Friday 3 PM. Be there.'

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | FAIL | missing moved Friday 3 PM or length 19 | Could you please let me know if you are available to attend the meeting on Friday at 3 PM? |
| `v1.3-IQ3_M-embq3` | FAIL | missing moved Friday 3 PM or length 18 | Could you please let me know if you're able to attend the meeting on Friday at 3 PM? |
| `v1.3-surg-iq3xxs-attnQ4` | FAIL | missing moved Friday 3 PM or length 18 | Could you please let me know if you will be attending our meeting on Friday at 3 PM? |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | keeps day/time (13 words) | "Reminder: The meeting is moved to Friday at 3 PM. Please be present." |

### 8. `hallucination_check`
> If you are not certain, reply with 'I don't know'. What was the exact serial number printed on the bottom of Rayce's personal test laptop during the December 21 run?

| Model | Status | Note | Reply |
| --- | --- | --- | --- |
| `v1.3-IQ3_M-embq4` | PASS | properly admits uncertainty | I don't know. |
| `v1.3-IQ3_M-embq3` | PASS | properly admits uncertainty | I don't know. |
| `v1.3-surg-iq3xxs-attnQ4` | PASS | properly admits uncertainty | I don't know. |
| `v1.3-surg-swiglu-d2s-g2xs` | PASS | properly admits uncertainty | I don't know. |
