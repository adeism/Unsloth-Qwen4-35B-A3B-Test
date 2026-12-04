# Reasoning Effort Trade-off — 2026-12-04_reasoning-effort

Run: **2026-12-04 15:45 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Thinking: on · max output: 6144 token · temperature 0  
Efforts: low, high, xhigh · cases per effort: 20

## Summary

| Effort | Pass | Pass rate | Total tokens | Median tokens | Median latency | Total time | Tokens per pass |
|---|---:|---:|---:|---:|---:|---:|---:|
| low | 19/20 | 95.0% | 6,577 | 186 | 2.08 s | 68.9 s | 346 |
| high | 20/20 | 100.0% | 11,600 | 334 | 3.62 s | 115.6 s | 580 |
| xhigh | 20/20 | 100.0% | 11,842 | 422 | 3.92 s | 113.2 s | 592 |

## Per-case results

| Case | low | high | xhigh |
|---|---|---|---|
| strawberry | PASS (128 tok, 2.12s) | PASS (157 tok, 1.86s) | PASS (179 tok, 1.93s) |
| decimal | PASS (131 tok, 1.44s) | PASS (162 tok, 1.69s) | PASS (286 tok, 2.71s) |
| car-wash | PASS (157 tok, 1.74s) | PASS (402 tok, 4.04s) | PASS (379 tok, 3.45s) |
| seahorse-emoji | PASS (313 tok, 3.2s) | PASS (836 tok, 8.12s) | PASS (1228 tok, 11.1s) |
| alice-sisters | PASS (181 tok, 1.92s) | PASS (237 tok, 2.67s) | PASS (221 tok, 2.18s) |
| surgeon | PASS (215 tok, 2.3s) | PASS (272 tok, 2.86s) | PASS (654 tok, 5.79s) |
| feathers-steel | PASS (101 tok, 1.17s) | PASS (214 tok, 2.27s) | PASS (195 tok, 1.89s) |
| marble-glass | PASS (129 tok, 1.52s) | PASS (520 tok, 5.41s) | PASS (428 tok, 3.81s) |
| dead-cat | FAIL (759 tok, 7.69s) | PASS (606 tok, 6.23s) | PASS (992 tok, 8.81s) |
| farmer-goat | PASS (97 tok, 1.31s) | PASS (211 tok, 2.3s) | PASS (172 tok, 1.69s) |
| bat-ball | PASS (306 tok, 3.22s) | PASS (268 tok, 3.28s) | PASS (365 tok, 3.53s) |
| monty-transparent | PASS (368 tok, 3.86s) | PASS (1034 tok, 10.3s) | PASS (987 tok, 8.77s) |
| five-liter-jug | PASS (238 tok, 2.66s) | PASS (388 tok, 4.06s) | PASS (525 tok, 5.1s) |
| machines-widgets | PASS (159 tok, 1.91s) | PASS (281 tok, 3.37s) | PASS (417 tok, 4.02s) |
| two-coins | PASS (950 tok, 9.19s) | PASS (1896 tok, 18.68s) | PASS (1072 tok, 10.6s) |
| rising-tide | PASS (125 tok, 1.62s) | PASS (276 tok, 2.97s) | PASS (270 tok, 2.89s) |
| widow-sister | PASS (190 tok, 2.05s) | PASS (398 tok, 3.88s) | PASS (583 tok, 6.19s) |
| fathers-sons-fish | PASS (1127 tok, 10.71s) | PASS (1618 tok, 15.15s) | PASS (1334 tok, 12.92s) |
| lily-pad-quarter | PASS (105 tok, 1.36s) | PASS (270 tok, 2.75s) | PASS (263 tok, 3.08s) |
| lipogram-e | PASS (798 tok, 7.87s) | PASS (1554 tok, 13.71s) | PASS (1292 tok, 12.7s) |

## How to read this

- **Tokens per pass** is the key cost metric: total completion tokens divided by
  passed cases. A higher effort that buys no extra passes is pure cost.
- Completion tokens include the hidden reasoning trace, so this is the real budget
  the server spends per answer.
- Latency is wall-clock per request on a single slot. Concurrent requests share the
  same GPU and will be slower per request.
- `truncated` counts answers that hit the max output cap; any truncation makes that
  row less trustworthy.

## Truncation check

- low: 0 truncated answer(s)
- high: 0 truncated answer(s)
- xhigh: 0 truncated answer(s)

## Environment

- CPU: 13th Gen Intel(R) Core(TM) i9-13900K (24C/32T)
- RAM: 127.8 GiB
- GPU: NVIDIA GeForce RTX 4090 · 24564 MiB VRAM · driver 616.92
- OS: Microsoft Windows 11 Pro Education (10.0.26200)
- Context: 149248 token · slots: 4

Raw per-case answers, reasoning traces, timings, and token counts are in `results.json`.
