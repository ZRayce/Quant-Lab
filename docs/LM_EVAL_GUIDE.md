# Optional Standardized Evaluation with `lm-evaluation-harness`

QuantLab keeps `lm-evaluation-harness` completely optional so the main repo stays lightweight and offline-first (no PyTorch download required).

## Lightweight API Install

Install only the API extra (avoids pulling full PyTorch):

```powershell
pip install "lm_eval[api]"
```

## Running a Small Capped Subset Against Local `llama-server`

1. In terminal 1, start any quantized model with CPU-safe defaults:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_server.ps1 -Model qwen-1.5b-Q4_K_M-imatrix.gguf -Port 8080 -LowRam
```

2. In terminal 2, run a capped task (`--limit 25` or `--limit 50`):

```powershell
lm_eval --model local-completions `
  --tasks hellaswag `
  --limit 25 `
  --model_args model=local-model,base_url=http://127.0.0.1:8080/v1/completions,num_concurrent=1,max_retries=3,tokenized_requests=False `
  --output_path results/lm_eval_q4_imatrix_h25.json
```

If you want to verify which `local-completions` arguments your installed `lm_eval` version expects (for example `v0.4.13`), check `lm_eval --help` before running.

## CPU Runtime Warning

- On an 8 GB RAM Intel Core i5-1135G7 laptop running CPU-only at roughly 3 to 7 tok/s, **full** `hellaswag` (10,042 validation examples) would take many hours.
- Keep `--limit` small (`25` or `50`) and set `num_concurrent=1` so the laptop stays responsive.
- Remember that `--limit 25` has very wide statistical uncertainty (standard error around +/- 10 percentage points), so treat small runs as a directional sanity check alongside WikiText-2 KLD and the 8-prompt smoke test.
- Close heavy apps (Brave, VS Code tabs, WebView2 apps) and plug into AC power first (run `scripts/check_env.ps1` to snapshot RAM and power state).
