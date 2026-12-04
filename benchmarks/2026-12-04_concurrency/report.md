# Concurrency Benchmark — 2026-12-04_concurrency

Run: **2026-12-04 19:25 SE Asia Standard Time**  
Model: `unsloth/Qwen4-35B-A3B-GGUF` · thinking off · 128 max tokens · 3 rounds/level

| Concurrency | Requests | Aggregate tok/s | Median latency | p95 latency | Total time |
|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 79.6 | 1.47 s | 1.74 s | 4.66 s |
| 2 | 6 | 127.1 | 2.0 s | 2.04 s | 6.04 s |
| 4 | 12 | 199.3 | 2.54 s | 2.62 s | 7.71 s |

## Notes

- Aggregate tok/s = total completion tokens / wall time for the level.
- Each request uses a unique nonce to avoid prefix-cache effects.
- The server has 4 slots; 4 concurrent requests should use all of them.

## Environment

- CPU: 13th Gen Intel(R) Core(TM) i9-13900K
- GPU: NVIDIA GeForce RTX 4090
- OS: Microsoft Windows 11 Pro Education (10.0.26200)
