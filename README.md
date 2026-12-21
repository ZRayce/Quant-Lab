# QuantLab

Hands-on study of LLM weight quantization and low-RAM local inference.

## Target Hardware
- OS: Windows 11
- CPU: Intel Core i5-1135G7 (4 physical cores / 8 logical threads)
- RAM: 8 GB (CPU-only, integrated graphics)

## Goal
Find the practical sweet spot where quantized model size drops, inference stays responsive, and output quality holds up on an 8 GB RAM machine without lag.

## Repository Layout
- `METHODOLOGY.md`: Formulas, test prompts, and measurement rules.
- `scripts/quant_math.py`: From-scratch symmetric INT8 and INT4 quantizer in pure Python.
- `scripts/benchmark.py`: Automated runner for `llama.cpp` inference tests.
- `results/benchmarks.csv`: Raw benchmark output logs.
- `models/`: Local-only directory for `.gguf` files (gitignored).

## Quickstart
1. Run the math demo (no extra installs needed):
   ```powershell
   python scripts/quant_math.py
   ```