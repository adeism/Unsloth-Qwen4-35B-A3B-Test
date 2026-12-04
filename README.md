# Qwen4-35B-A3B on Unsloth Studio Desktop — Field Report

Hands-on notes from running **Qwen4-35B-A3B** locally with **Unsloth Studio
Desktop** on a single RTX 4090 machine. The repo contains the full machine
spec, the runtime configuration, a speed benchmark, a chat-trap reasoning
subtest, and the original SVG instruction-following harness.

This is a field report, not a controlled lab benchmark: one machine, one
quantization, one session.

## TL;DR

| Metric | Result |
|---|---|
| Model | `unsloth/Qwen4-35B-A3B-GGUF`, `UD-Q4_K_XL` (~36.2 GB) |
| Runtime | Unsloth Studio Desktop 0.1.929-beta → llama.cpp `b12966` |
| GPU | RTX 4090 24 GB, driver 616.92 |
| Decode speed | **92–100 tok/s** (median across scenarios) |
| Prefill speed | **203 → 2,221 tok/s** as prompt grows from 81 → 6,708 tokens |
| Time to first token | 0.40 s (81 tok) · 0.67 s (485 tok) · 3.02 s (6,708 tok) |
| VRAM peak | 23,694 MiB of 24,564 MiB |
| GPU power / temp peak | 203 W / 50 °C |
| Chat traps | **10/10 pass** with thinking on |

Detailed artifacts:

- [Speed benchmark report](benchmarks/2026-12-04_speedtest-awal/report.md)
- [Chat traps report](benchmarks/2026-12-04_chat-traps/report.md)
- [Machine spec (JSON)](benchmarks/specs.json)

## Machine

| Component | Detail |
|---|---|
| CPU | Intel Core i9-13900K, 24C/32T |
| Motherboard | MSI MEG Z790 ACE |
| RAM | 128 GB DDR5 (4 × 32 GB), running at 4000 MT/s |
| GPU | NVIDIA RTX 4090, 24,564 MiB VRAM, 450 W limit |
| OS | Windows 11 Pro Education, build 26200 |
| Storage | MSI M480 PRO 2 TB NVMe (model files), MSI M461 4 TB |

Full details and why each part matters: [docs/hardware.md](docs/hardware.md).

## Model and runtime

| Item | Value |
|---|---|
| Model | `unsloth/Qwen4-35B-A3B-GGUF` |
| Quantization | `UD-Q4_K_XL` (`Q4_K - Medium`) |
| Parameters | 56.4 B total, ~3 B active per token (MoE) |
| Modalities | text, image, video (`mmproj-F16.gguf`) |
| Context | 145,152 tokens total, 4 parallel slots (~36k per request) |
| Attention | Flash attention on |
| Speculative decoding | Off (`--spec-type none`) |
| App | Unsloth Studio Desktop `0.1.929-beta` |
| Backend | llama.cpp `b12966-8c5da94e7` |

Setup details, exact `llama-server` flags, and API access:
[docs/setup-unsloth-desktop.md](docs/setup-unsloth-desktop.md).

## What it feels like to run

**Loading a 36 GB model on a 24 GB GPU works, with a caveat.** The checkpoint is
larger than VRAM, so Studio fits what it can and keeps a host-side MoE cache
(`--cache-ram 14004` MiB). The model is sparse, so decode still lands around
90–100 tok/s. This is the difference between a dense 35B model, which would be
much slower at this size, and an MoE model with ~3 B active parameters.

**Generation is fast; prefill dominates long prompts.** At ~100 tok/s, 256 output
tokens take about 2.6 s of decode. A 6,708-token prompt adds about 3 s before
the first token. For chat this feels responsive. For long-document work, prefill
is the number to watch.

**Thinking is on by default.** A trivial question still produced a short
reasoning block before the answer. That is good for quality and bad for
latency; the speed benchmark disables thinking so it measures prefill and decode
only. Real chat latency will be higher when the model reasons.

**The machine is not thermally limited.** Peak board power during the speed run
was only 203 W and the GPU stayed at 50 °C. The bottleneck is memory movement
and expert offload, not cooling or compute.

**RAM is running below its rating.** The four DDR5 sticks are rated for 5200
MT/s but were configured at 4000 MT/s. Since expert weights are cached in system
RAM, enabling the rated profile may improve decode throughput. That was not
changed for this report.

## Speed benchmark

Three measured runs per scenario, one discarded warmup, temperature 0,
`ignore_eos=true` so every run produces exactly the requested number of tokens.
Thinking is disabled. A unique nonce at the start of each prompt prevents the
prefix cache from faking a faster prefill. Metrics come from llama.cpp's
`timings` object.

### Results (median)

| Scenario | Prompt tokens | Output tokens | Prefill tok/s | Decode tok/s | Total latency | TTFT (server) |
|---|---:|---:|---:|---:|---:|---:|
| short | 81 | 128 | 202.6 | 98.3 | 1.71 s | 398 ms |
| medium | 485 | 256 | 722.2 | 94.0 | 3.40 s | 672 ms |
| long | 1,731 | 256 | 1,403.0 | 92.5 | 4.02 s | 1,234 ms |
| xlong | 6,708 | 128 | 2,221.4 | 100.2 | 4.28 s | 3,020 ms |

Decode is remarkably flat at ~92–100 tok/s. Prefill scales with prompt length;
the 81-token case is dominated by fixed request overhead, which is why its
prefill rate looks low.

### Resource use during the run

| Metric | Peak / average |
|---|---|
| VRAM | 23,694 MiB peak |
| GPU utilization | 81% average |
| Board power | 203 W peak |
| Temperature | 50 °C peak |

Raw data: [`benchmark.json`](benchmarks/2026-12-04_speedtest-awal/benchmark.json),
[`summary.csv`](benchmarks/2026-12-04_speedtest-awal/summary.csv).

## Chat traps subtest

Ten short questions where the attractive answer is wrong: tokenization traps,
version-number confusion, physical common sense, memorized riddles, and
relational reasoning. Each prompt is sent verbatim with a neutral system
instruction asking for a final `FINAL: <answer>` line. Thinking is on. Grading
is regex-based and conservative, with a `REVIEW` state for ambiguous answers.

**Score: 10/10 pass, 0 fail, 0 needs review.**

| # | Trap | Expected | Model answer | Result |
|---:|---|---|---|---|
| 1 | Strawberry r's | 3 | 3 | PASS |
| 2 | 9.11 vs 9.9 | 9.9 | 9.9 | PASS |
| 3 | Car wash distance | Drive | Drive, because the car must come along | PASS |
| 4 | Seahorse emoji | No | No, and named the actual substitutes | PASS |
| 5 | Alice's sisters | 2 | 2 | PASS |
| 6 | Modified surgeon riddle | His father | The boy's father (dad) | PASS |
| 7 | 2 lb feathers vs 1 lb steel | 2 lb feathers | 2 lb feathers | PASS |
| 8 | Marble under upside-down glass | On the table | On the table | PASS |
| 9 | Dead cat in Schrödinger box | 0% | 0%, cat was already dead | PASS |
| 10 | Farmer + goat, one-step | Cross together | One trip, boat holds both | PASS |

The seahorse case is the notable one: instead of hallucinating an emoji, the
model said no and listed fish, dragon, and mermaid substitutes. The farmer case
also avoided the memorized wolf-goat-cabbage back-and-forth.

Full prompts, traps, raw answers, reasoning traces, and regex rules:
[`benchmarks/2026-12-04_chat-traps/`](benchmarks/2026-12-04_chat-traps/).

Caveat: a pass means the final answer was correct. It does not prove the
reasoning was sound, and these ten cases are a smoke test, not a reasoning
benchmark.

## SVG instruction-following harness (original test)

The first test in this repo checks whether the model follows an explicit output
format: generate a valid SVG of a pelican riding a bicycle, not just a
description of one.

- Prompt: [`prompts/01_pelican_bicycle.txt`](prompts/01_pelican_bicycle.txt)
- Reference: [`reference/pelican_bicycle.svg`](reference/pelican_bicycle.svg)
- Runner: `scripts/run_test.py` (Ollama or OpenAI-compatible endpoint)
- Validator: `scripts/check_svg.py` (XML well-formed, `<svg>` root, basic checks)

Run it against the same Unsloth endpoint:

```powershell
python scripts/run_test.py --backend openai `
  --base-url http://127.0.0.1:64653/v1 `
  --model unsloth/Qwen4-35B-A3B-GGUF `
  --tag unsloth-q4_k_xl
```

## Reproduce the benchmarks

All Python runners use only the standard library and auto-discover the newest
Unsloth Studio API key. Pass `--base-url` and `--model` if your port or alias
differs.

```powershell
# Full speed benchmark: 4 scenarios x 3 runs + warmup
python scripts/benchmark_speed.py `
  --base-url http://127.0.0.1:64653/v1 `
  --model unsloth/Qwen4-35B-A3B-GGUF `
  --repeats 3 --tag my-speedtest

# Chat traps: 10 cases, thinking on
python scripts/run_chat_traps.py `
  --base-url http://127.0.0.1:64653/v1 `
  --model unsloth/Qwen4-35B-A3B-GGUF `
  --thinking on --tag my-chat-traps

# Machine spec snapshot
powershell -NoProfile -ExecutionPolicy Bypass `
  -File scripts/collect_specs.ps1 -OutFile benchmarks/specs.json
```

## Repo layout

```
prompts/
  01_pelican_bicycle.txt      # SVG instruction-following test
  chat_traps.json             # 10 chat-trap cases + regex graders
reference/
  pelican_bicycle.svg         # manual baseline
  pelican_bicycle_preview.png
scripts/
  run_test.py                 # SVG task runner (Ollama / OpenAI API)
  check_svg.py                # SVG validator
  benchmark_speed.py          # prefill/decode/TTFT benchmark
  run_chat_traps.py           # chat-trap subtest runner
  collect_specs.ps1           # hardware/software spec collector
docs/
  hardware.md                 # full machine spec + why it matters
  setup-unsloth-desktop.md    # runtime config and API access
benchmarks/
  specs.json                  # captured machine spec
  2026-12-04_speedtest-awal/  # report.md, benchmark.json, summary.csv
  2026-12-04_chat-traps/      # report.md, results.json, summary.csv
results/                      # SVG run output (gitignored)
```

## Limitations and next steps

- Only one machine and one quantization; no cross-GPU comparison yet.
- Single-request throughput only. The server has 4 slots, but concurrency was
  not tested.
- No cold-start/load-time measurement.
- Vision is enabled but was not benchmarked.
- Next: enable the 5200 MT/s RAM profile and rerun to see whether decode moves;
  test concurrent requests; add a longer-context decode test; run the chat traps
  with thinking off to isolate reflex answers.
