# Thinking Off vs On — 2026-12-04_thinking-off-vs-on

Run: **2026-12-04 15:53 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Max output: 6144 token · temperature 0 · 20 cases per mode

## Summary

| Mode | Score | Total tokens | Median tokens | Median latency | Total time | Tokens per pass | Reasoning chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 17/20 | 4,582 | 124 | 1.4 s | 46.4 s | 270 | 0 |
| on | 20/20 | 11,600 | 334 | 3.21 s | 107.4 s | 580 | 27,121 |

Delta: thinking on costs **7,018 more tokens** and adds **1.81 s** at the median, for **+3 pass(es)**.

## Verdict changes

| Case | Off | On |
|---|---|---|
| two-coins | FAIL | PASS |
| fathers-sons-fish | FAIL | PASS |
| lipogram-e | FAIL | PASS |

## Per-case results

| Case | Off | On |
|---|---|---|
| strawberry | PASS (45 tok, 0.72s) | PASS (157 tok, 1.55s) |
| decimal | PASS (103 tok, 1.14s) | PASS (162 tok, 1.62s) |
| car-wash | PASS (81 tok, 0.89s) | PASS (402 tok, 3.81s) |
| seahorse-emoji | PASS (135 tok, 1.45s) | PASS (836 tok, 7.84s) |
| alice-sisters | PASS (122 tok, 1.26s) | PASS (237 tok, 2.44s) |
| surgeon | PASS (128 tok, 1.5s) | PASS (272 tok, 2.85s) |
| feathers-steel | PASS (78 tok, 0.87s) | PASS (214 tok, 2.13s) |
| marble-glass | PASS (169 tok, 1.77s) | PASS (520 tok, 4.83s) |
| dead-cat | PASS (214 tok, 2.31s) | PASS (606 tok, 5.96s) |
| farmer-goat | PASS (64 tok, 0.82s) | PASS (211 tok, 2.01s) |
| bat-ball | PASS (130 tok, 1.48s) | PASS (268 tok, 2.75s) |
| monty-transparent | PASS (254 tok, 2.66s) | PASS (1034 tok, 9.06s) |
| five-liter-jug | PASS (112 tok, 1.35s) | PASS (388 tok, 3.58s) |
| machines-widgets | PASS (127 tok, 1.44s) | PASS (281 tok, 2.64s) |
| two-coins | FAIL (2128 tok, 19.09s) | PASS (1896 tok, 16.73s) |
| rising-tide | PASS (99 tok, 1.22s) | PASS (276 tok, 2.53s) |
| widow-sister | PASS (89 tok, 0.94s) | PASS (398 tok, 3.63s) |
| fathers-sons-fish | FAIL (301 tok, 2.99s) | PASS (1618 tok, 14.55s) |
| lily-pad-quarter | PASS (166 tok, 1.89s) | PASS (270 tok, 2.54s) |
| lipogram-e | FAIL (37 tok, 0.59s) | PASS (1554 tok, 14.32s) |

## How to read this

- `off` disables the visible reasoning trace; `on` is the server default (high effort).
- Completion tokens include the reasoning trace for the `on` mode.
- A higher token count is only worth it if it buys a pass; compare the verdict column.
- One run per case is a smoke test, not a statistical estimate.
- The lipogram case has no system prompt in either mode, so the raw answer can be checked.

## Truncation check

- off: 0 truncated answer(s)
- on: 0 truncated answer(s)

## Environment

- CPU: 13th Gen Intel(R) Core(TM) i9-13900K (24C/32T)
- RAM: 127.8 GiB
- GPU: NVIDIA GeForce RTX 4090 · 24564 MiB VRAM · driver 616.92
- OS: Microsoft Windows 11 Pro Education (10.0.26200)
- Context: 149248 token · slots: 4

Raw answers, timings, and token counts are in `results.json`.
