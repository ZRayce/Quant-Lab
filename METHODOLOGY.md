### 3. `METHODOLOGY.md`
This is what makes senior engineers stop scrolling and read your repo.

```markdown
# Methodology

## 1. Symmetric Linear Quantization
For a float32 weight vector `W` and target bit-width `b` (signed):
- `qmax = 2^(b - 1) - 1` (`127` for INT8, `7` for INT4)
- `scale = max(|W|) / qmax`
- `Q = clamp(round(W / scale), -qmax, qmax)`
- `W_hat = Q * scale`

Error metrics:
- **MSE**: mean squared difference between `W` and `W_hat`
- **Max Abs Error**: worst single-weight distortion `max(|W - W_hat|)`

## 2. Local Inference Constraints
To keep tests repeatable and prevent memory thrashing on 8 GB RAM:
- Thread count fixed to physical cores (`-t 4`)
- Context window capped (`-c 2048`)
- Close heavy background tabs before each measurement run

## 3. Evaluation Metrics
Each quantized variant is evaluated on:
- **File size (MB)** on disk
- **Peak RAM usage (MB)** during generation
- **Generation speed (tokens/sec)** reported by `llama.cpp`
- **Objective pass rate (x/10)** across deterministic prompts (JSON formatting, basic C/Python bug fixes, short instruction following)