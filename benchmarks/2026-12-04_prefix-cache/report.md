# Prefix Cache Probe — 2026-12-04_prefix-cache

Run: **2026-12-04 19:20 SE Asia Standard Time**  
Model: `unsloth/Qwen4-35B-A3B-GGUF` · thinking off · same prompt twice

| Run | Prompt tok | Cached tok | Prefill ms | Prefill tok/s | Wall s | Answer |
|---|---:|---:|---:|---:|---:|---|
| cold | 1163 | 0 | 927.5 | 1253.9 | 1.002 | `Paris` |
| warm | 4 | 1159 | 55.4 | 72.1 | 0.076 | `Paris` |

**Prefill speedup: 16.74x** (cold 927.5 ms → warm 55.4 ms).

## Environment
- CPU: 13th Gen Intel(R) Core(TM) i9-13900K
- GPU: NVIDIA GeForce RTX 4090
- OS: Microsoft Windows 11 Pro Education (10.0.26200)
