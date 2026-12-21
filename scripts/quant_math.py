import math
import random


def generate_weights(count: int = 16, seed: int = 42) -> list[float]:
    rng = random.Random(seed)
    return [round(rng.uniform(-1.5, 1.5), 4) for _ in range(count)]


def quantize_symmetric(weights: list[float], bits: int) -> tuple[list[int], float]:
    qmax = (2 ** (bits - 1)) - 1
    max_abs = max((abs(w) for w in weights), default=0.0)
    if max_abs == 0.0:
        return [0] * len(weights), 1.0

    scale = max_abs / qmax
    quantized = [max(-qmax, min(qmax, round(w / scale))) for w in weights]
    return quantized, scale


def dequantize_symmetric(quantized: list[int], scale: float) -> list[float]:
    return [q * scale for q in quantized]


def compute_errors(original: list[float], restored: list[float]) -> tuple[float, float]:
    diffs = [a - b for a, b in zip(original, restored)]
    mse = sum(d * d for d in diffs) / len(diffs)
    max_err = max(abs(d) for d in diffs)
    return mse, max_err


def run_demo() -> None:
    weights = generate_weights()
    fp32_bits = len(weights) * 32

    print("Original FP32 weights:")
    print(weights)
    print()

    for bits in (8, 4):
        q_vals, scale = quantize_symmetric(weights, bits)
        restored = dequantize_symmetric(q_vals, scale)
        mse, max_err = compute_errors(weights, restored)
        q_bits = len(weights) * bits
        ratio = fp32_bits / q_bits

        print(f"=== INT{bits} Symmetric Quantization ===")
        print(f"Scale:             {scale:.6f}")
        print(f"Quantized values:  {q_vals}")
        print(f"Compression ratio: {ratio:.1f}x (payload only, excluding scale scalar)")
        print(f"MSE:               {mse:.6f}")
        print(f"Max Abs Error:     {max_err:.6f}")
        print()


if __name__ == "__main__":
    run_demo()