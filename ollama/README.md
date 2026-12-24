# Optional Ollama Templates

Ollama is optional (not installed on the baseline test laptop). Every template here points directly to `../models_archive/<filename>.gguf` and uses CPU-safe defaults (`num_gpu 0`). The 3-bit templates cap `num_ctx` at `512` and `num_batch` at `128` to keep RAM usage low; raise `num_ctx` to `2048` if you have extra memory.

## Register and Run a Model

```powershell
# Recommended daily driver (4-8 GB RAM laptops)
ollama create quantlab-q5-imatrix -f ollama/Modelfile.Q5_K_M-imatrix
ollama run quantlab-q5-imatrix

# Balanced under 1 GiB
ollama create quantlab-q4-imatrix -f ollama/Modelfile.Q4_K_M-imatrix
ollama run quantlab-q4-imatrix

# Low-RAM 3-bit imatrix variants
ollama create quantlab-q3-imatrix -f ollama/Modelfile.Q3_K_M-imatrix
ollama create quantlab-iq3-imatrix -f ollama/Modelfile.IQ3_M-imatrix

# Sub-700 MiB champions (v1.2)
ollama create quantlab-iq3-embq4 -f ollama/Modelfile.IQ3_M-embq4-imatrix
ollama create quantlab-iq3-xs -f ollama/Modelfile.IQ3_XS-imatrix
```

Note: If you downloaded a single `.gguf` from Hugging Face into a different folder, edit the `FROM` line in the matching Modelfile to point to that file path. Do not create an Ollama model from `qwen-1.5b-imatrix.gguf` (it is calibration data, not a language model).
