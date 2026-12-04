# Speedtest — 2026-12-04_speedtest-awal

Dijalankan: **2026-12-04 15:00 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Context: 145152 token · slot paralel: 4  
Build: `b12966-8c5da94e7`  

## Spesifikasi mesin

- CPU: 13th Gen Intel(R) Core(TM) i9-13900K (24C/32T)
- RAM: 127.8 GiB
- Motherboard: Micro-Star International Co., Ltd. MEG Z790 ACE (MS-7D86)
- GPU: NVIDIA GeForce RTX 4090 — 24564 MiB VRAM, driver 616.92
- OS: Microsoft Windows 11 Pro Education (10.0.26200)

## Metodologi

- 3 run terukur per skenario, 1 warmup dibuang.
- `temperature=0`, `ignore_eos=true` (output tepat sepanjang `max_tokens`).
- Thinking dimatikan (`enable_thinking=false`) agar murni mengukur prefill + decode.
- Nonce unik di awal prompt mencegah prefix cache memalsukan hasil prefill.
- Metrik diambil dari `timings` llama.cpp (`prompt_per_second`, `predicted_per_second`).

## Ringkasan (median)

| Skenario | Prompt tok | Output tok | Prefill tok/s | Decode tok/s | Latency (s) | TTFT (ms) |
|---|---:|---:|---:|---:|---:|---:|
| short | 81 | 128 | 202.6 | 98.3 | 1.71 | 397.9 |
| medium | 485 | 256 | 722.2 | 94.0 | 3.4 | 671.6 |
| long | 1731 | 256 | 1403.0 | 92.5 | 4.02 | 1233.8 |
| xlong | 6708 | 128 | 2221.4 | 100.2 | 4.28 | 3019.7 |

## Semua run

| # | Skenario | Prompt tok | Output tok | Prefill tok/s | Decode tok/s | Latency (s) |
|---:|---|---:|---:|---:|---:|---:|
| 1 | short | 82 | 128 | 202.6 | 89.9 | 1.834 |
| 2 | short | 81 | 128 | 203.8 | 98.3 | 1.707 |
| 3 | short | 80 | 128 | 201.1 | 101.9 | 1.687 |
| 4 | medium | 483 | 256 | 681.0 | 90.8 | 3.536 |
| 5 | medium | 485 | 256 | 727.5 | 94.0 | 3.397 |
| 6 | medium | 485 | 256 | 722.2 | 98.8 | 3.271 |
| 7 | long | 1731 | 256 | 1403.0 | 83.4 | 4.316 |
| 8 | long | 1731 | 256 | 1398.1 | 92.9 | 4.022 |
| 9 | long | 1729 | 256 | 1678.9 | 92.5 | 3.812 |
| 10 | xlong | 6708 | 128 | 2221.4 | 104.7 | 4.282 |
| 11 | xlong | 6708 | 128 | 2157.5 | 90.5 | 4.778 |
| 12 | xlong | 6709 | 128 | 2424.1 | 100.2 | 4.108 |

## GPU selama benchmark

- VRAM puncak: **23694 MiB**
- Power puncak: **203 W**
- Suhu puncak: **50 °C**
- Utilisasi rata-rata: **81%**

---

File mentah: `benchmark.json` (semua run + spec) dan `summary.csv` (ringkasan).
