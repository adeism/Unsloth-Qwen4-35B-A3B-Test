# Context Scaling and Needle Recall — 2026-12-04_context-32k

Run: **2026-12-04 15:40 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Total context: 149248 tokens across 4 slots (~37,312 per request)  
Thinking: off · temperature 0 · one probe per size/depth

## Accuracy by context size

| Target | Prompt tokens (median) | Prefill tok/s | Prefill time | Recall |
|---:|---:|---:|---:|---:|
| 4,096 | 4,142 | 2,417 | 1.71 s | 3/3 |
| 8,192 | 8,189 | 2,817 | 2.91 s | 3/3 |
| 16,384 | 16,278 | 3,098 | 5.26 s | 3/3 |
| 32,768 | 32,459 | 3,264 | 9.95 s | 3/3 |

## Accuracy by needle depth

| Target | 10% | 50% | 90% |
|---:|---|---|---|
| 4,096 | PASS | PASS | PASS |
| 8,192 | PASS | PASS | PASS |
| 16,384 | PASS | PASS | PASS |
| 32,768 | PASS | PASS | PASS |

## Per-probe detail

| Target | Depth | Prompt tok | Prefill tok/s | Prefill ms | Answer | Result |
|---:|---:|---:|---:|---:|---|---|
| 4,096 | 10% | 4,143 | 2,406 | 1,722 | `SAMPLE-NZFFE-3002` | **PASS** |
| 4,096 | 50% | 4,142 | 2,417 | 1,714 | `SAMPLE-SWITQ-9455` | **PASS** |
| 4,096 | 90% | 4,141 | 2,510 | 1,650 | `SAMPLE-MMGAF-6425` | **PASS** |
| 8,192 | 10% | 8,189 | 3,045 | 2,689 | `SAMPLE-BLOKE-0215` | **PASS** |
| 8,192 | 50% | 8,190 | 2,312 | 3,543 | `SAMPLE-HIWGL-2837` | **PASS** |
| 8,192 | 90% | 8,185 | 2,817 | 2,905 | `SAMPLE-WNDWE-8088` | **PASS** |
| 16,384 | 10% | 16,279 | 3,237 | 5,029 | `SAMPLE-ZJYGV-0956` | **PASS** |
| 16,384 | 50% | 16,276 | 2,872 | 5,667 | `SAMPLE-MGGWB-2429` | **PASS** |
| 16,384 | 90% | 16,278 | 3,098 | 5,255 | `SAMPLE-NCAJH-9486` | **PASS** |
| 32,768 | 10% | 32,462 | 3,264 | 9,946 | `SAMPLE-SXDFF-6546` | **PASS** |
| 32,768 | 50% | 32,459 | 3,124 | 10,389 | `SAMPLE-XGYAY-8111` | **PASS** |
| 32,768 | 90% | 32,457 | 3,277 | 9,905 | `SAMPLE-GOVBU-8782` | **PASS** |

## GPU

- VRAM peak during probes: **23,714 MiB**

## Method and caveats

- Each probe inserts a random `SAMPLE-XXXXX-0000` label at 10%, 50%, or 90% of the passage.
- A unique probe nonce defeats the server prefix cache, so prefill covers the whole prompt.
- The question asks only for the label; a pass means the exact label appears in the answer.
- Thinking is off, so the score measures retrieval, not reasoning.
- The per-request limit follows from `--parallel 4`; 32k is near the safe ceiling on this setup.
- One probe per cell is a smoke test, not a statistical estimate. Repeat with `--repeats` for confidence.

## Environment

- CPU: 13th Gen Intel(R) Core(TM) i9-13900K (24C/32T)
- RAM: 127.8 GiB
- GPU: NVIDIA GeForce RTX 4090 · 24564 MiB VRAM · driver 616.92
- OS: Microsoft Windows 11 Pro Education (10.0.26200)

Raw per-probe results are in `results.json`.
