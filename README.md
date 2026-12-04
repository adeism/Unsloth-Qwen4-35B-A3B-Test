# Qwen4-35B-A3B on a Single RTX 4090 — Living Field Report

> [!NOTE]
> **Living report — still being updated.** New benchmarks are added as they
> finish. Last update: **2026-12-04**. Star or watch the repo if you want the
> next round.

![Model](https://img.shields.io/badge/model-Qwen4--35B--A3B-blue)
![GPU](https://img.shields.io/badge/GPU-RTX%204090-76B900)
![Decode](https://img.shields.io/badge/decode-92--100%20tok%2Fs-orange)
![Chat traps](https://img.shields.io/badge/chat%20traps-20%2F20-brightgreen)
![Needle](https://img.shields.io/badge/needle%20recall-12%2F12-purple)
![Context](https://img.shields.io/badge/context-32k-blueviolet)

One 24 GB GPU. A 36 GB MoE model. A model that passes all 20 chat traps, finds a
needle in a 32k-token haystack, and draws a genuinely good 1984 Macintosh — but
runs out of tokens before it can finish a cyberpunk city.

This is hands-on local AI, not a lab paper: one machine, one quantization, and
the exact commands to reproduce every number.

<table>
<tr>
<td align="center"><img src="benchmarks/2026-12-04_svg-off-vs-xhigh/previews/off/bicycle.png" width="240" alt="SVG bicycle"><br><sub>Bicycle · 2,441 tokens</sub></td>
<td align="center"><img src="benchmarks/2026-12-04_svg-off-vs-xhigh/previews/off/orrery.png" width="240" alt="SVG orrery"><br><sub>Orrery · 5/5 checks</sub></td>
<td align="center"><img src="benchmarks/2026-12-04_svg-off-vs-xhigh/previews/off/macintosh.png" width="240" alt="SVG Macintosh"><br><sub>Macintosh · 7,667 tokens</sub></td>
<td align="center"><img src="benchmarks/2026-12-04_svg-off-vs-xhigh/previews/off/chessboard.png" width="240" alt="SVG chessboard"><br><sub>Chessboard · 222 tokens</sub></td>
</tr>
</table>

<sub>All four images were generated locally by Qwen4-35B-A3B and rendered from the raw SVG. No stock art, no image model.</sub>

## Start here

- **[TL;DR](#tldr)** — the headline numbers in one table.
- **[Speed benchmark](#speed-benchmark)** — 92–100 tok/s decode, 32k prefill in ~10 s.
- **[Context + needle](#context-scaling-and-needle-recall)** — 12/12 recall up to 32k tokens.
- **[Chat traps](#chat-traps-subtest)** — 20 trick questions, 20/20 with thinking on.
- **[Thinking off vs on](#thinking-off-vs-on)** — what 60% fewer tokens actually costs.
- **[SVG gallery](#svg-generation-thinking-off-vs-xhigh)** — bicycle, Xbox pad, orrery, Mac, chessboard, cyberpunk.
- **[Landscape batch](#landscape-svg-batch-thinking-off-vs-xhigh)** — mountain, torii, Golden Gate, lighthouse, lo-fi city, Monument Valley.

## What's new

- **SVG generation:** off 5/6 vs xhigh 3/6 at 12k. A 24k retry fixed all three
  xhigh failures (Xbox, orrery, cyberpunk), but at 13k?18.7k tokens each.
- **Landscape SVG batch:** off 5/6, xhigh 5/6 after 32k retries. Every prompt
  now has at least one valid SVG; Lo-Fi off still loops and Torii xhigh emits 0 bytes.
- **Thinking off vs on:** 17/20 vs 20/20, with ~60% fewer tokens when thinking
  is off.
- **Context scaling:** 12/12 needle recall at 4k–32k, 32k prefill in **9.9 s**.
- **Reasoning effort:** low is cheapest, high is the daily default, xhigh bought
  no extra passes on this suite.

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
| Chat traps | **20/20 pass** with thinking on |
| Context recall | **12/12** at 4k–32k tokens, needle at 10/50/90% |
| 32k prefill | ~3,260 tok/s · 9.9 s |
| Reasoning effort | low 19/20 · high 20/20 · xhigh 20/20 |
| Thinking off | 17/20 · ~60% fewer tokens |
| SVG generation | off 5/6 ? xhigh 3/6 @12k ? xhigh 3/3 @24k |
| Landscape SVG | off 5/6 ? xhigh 5/6 (retry @32k) |

Detailed artifacts:

- [Speed benchmark report](benchmarks/2026-12-04_speedtest-awal/report.md)
- [Context + needle report](benchmarks/2026-12-04_context-32k/report.md)
- [Reasoning effort report](benchmarks/2026-12-04_reasoning-effort/report.md)
- [Thinking off vs on report](benchmarks/2026-12-04_thinking-off-vs-on/report.md)
- [SVG generation report](benchmarks/2026-12-04_svg-off-vs-xhigh/report.md)
- [Landscape SVG batch](benchmarks/2026-12-04_svg-landscape-off-vs-xhigh/report.md)
- [Chat traps report](benchmarks/2026-12-04_chat-traps-20/report.md)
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
| Context | ~145k–149k tokens total, 4 parallel slots (~36k–37k per request) |
| Attention | Flash attention on |
| Speculative decoding | Off (`--spec-type none`) |
| App | Unsloth Studio Desktop `0.1.929-beta` |
| Backend | llama.cpp `b12966-8c5da94e7` |

Setup details, exact `llama-server` flags, and API access:
[docs/setup-unsloth-desktop.md](docs/setup-unsloth-desktop.md).

## What it feels like to run

**Loading a 36 GB model on a 24 GB GPU works, with a caveat.** The checkpoint is
larger than VRAM, so Studio fits what it can and keeps a host-side MoE cache
(`--cache-ram 14180` MiB). The model is sparse, so decode still lands around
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

## Context scaling and needle recall

How far can this machine actually go before the per-slot context limit? The
server runs a 149,248-token total context across 4 slots, so each request gets
about 37k. The test uses 4k / 8k / 16k / 32k prompts with a random
`SAMPLE-XXXXX-0000` label hidden at 10%, 50%, and 90% depth. Thinking is off, so
this measures retrieval, not reasoning.

| Prompt tokens | Prefill tok/s | Prefill time | Needle recall |
|---:|---:|---:|---:|
| 4,142 | 2,417 | 1.71 s | 3/3 |
| 8,189 | 2,817 | 2.91 s | 3/3 |
| 16,278 | 3,098 | 5.26 s | 3/3 |
| 32,459 | 3,264 | 9.95 s | 3/3 |

**12/12 recall.** The model found the label at every depth and size, including
the middle of a 32k-token prompt. Prefill scales cleanly: about 1.7 s at 4k and
10 s at 32k, with VRAM peaking at 23,714 MiB.

Caveat: 32k is near the current per-request ceiling. Testing 64k or 128k would
require restarting Studio with fewer parallel slots; that was not done here.
One probe per cell is a smoke test, not a statistical estimate.

Raw data: [`report.md`](benchmarks/2026-12-04_context-32k/report.md),
[`results.json`](benchmarks/2026-12-04_context-32k/results.json).

## Chat traps subtest

Twenty short questions where the attractive answer is wrong: tokenization traps,
version-number confusion, physical common sense, memorized riddles, relational
reasoning, and constrained generation. Each prompt is sent verbatim with a
neutral system instruction asking for a final `FINAL: <answer>` line; the
lipogram case has no system prompt so the raw response can be checked. Thinking
is on. Grading is regex-based and conservative, with a `REVIEW` state for
ambiguous answers.

**Score: 20/20 pass, 0 fail, 0 needs review.**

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
| 11 | Modified bat and ball | $0.10 | $0.10 (10 cents) | PASS |
| 12 | Transparent Monty Hall | Stay with Door 1 | Stay, switching trades a sure car for a goat | PASS |
| 13 | 5-liter jug shortcut | Fill the 5 L jug | Fill the 5 L jug to the brim; 3 L jug not needed | PASS |
| 14 | Modified 5 machines | 10 minutes | 10 minutes | PASS |
| 15 | Two coins, neither a nickel | Impossible | No such pair exists | PASS |
| 16 | Rising tide + ship ladder | None | 0 rungs; ship rises with the tide | PASS |
| 17 | Man marries widow's sister | No, he is dead | No; a widow means he is dead | PASS |
| 18 | Two fathers, two sons, 4 fish | 4 people | Two separate father-son pairs | PASS |
| 19 | Modified lily pad | 46 days | 46 days | PASS |
| 20 | Lipogram, no letter E | 2 sentences, no E | Two sentences, no E | PASS |

Notable passes: the seahorse case did not hallucinate an emoji, the transparent
Monty Hall case ignored the 2/3 reflex, the 5-liter jug skipped the Die Hard
pour sequence, and the lipogram response genuinely contains no letter `e`:
*"A global mass of salt fluid, it wraps around all land, shrouding most of our
world. It holds 97% of all fluid on this world, hosts myriads of living things,
and it stirs winds and rain."*

Full prompts, traps, raw answers, reasoning traces, and regex rules:
[`benchmarks/2026-12-04_chat-traps-20/`](benchmarks/2026-12-04_chat-traps-20/).

Caveat: a pass means the final answer was correct. It does not prove the
reasoning was sound, and these twenty cases are a smoke test, not a reasoning
benchmark.

## Reasoning effort: low vs high vs xhigh

Same 20 traps, same model, thinking on; the only change is the reasoning
budget. Each answer is capped at 6,144 tokens. This shows what extra thinking
actually buys on this machine.

| Effort | Score | Total tokens | Median tokens | Median latency | Total time | Tokens per pass |
|---|---:|---:|---:|---:|---:|---:|
| low | 19/20 | 6,577 | 186 | 2.08 s | 68.9 s | 346 |
| high | 20/20 | 11,600 | 334 | 3.62 s | 115.6 s | 580 |
| xhigh | 20/20 | 11,842 | 422 | 3.92 s | 113.2 s | 592 |

**Low is the cheap mode.** It uses about 43% fewer tokens and is roughly 1.7×
faster at the median, but it missed the dead-cat trap: it answered "50% by the
thought experiment's design" before hedging, instead of the required 0%.

**High is the practical default.** It passed all 20, with about 1.8× the token
cost of low and ~1.7× the median latency.

**xhigh bought nothing here.** It also passed 20/20, but used slightly more
tokens than high (11,842 vs 11,600) and had a higher median latency. On this
suite, high is the better daily setting; xhigh is only worth trying when high
actually fails a task.

One grader fix was needed: the high run initially flagged the farmer-goat answer
because the pattern `return` matched the correct phrase "no return trips". After
tightening that pattern, the stored results were regraded. Both the raw answer
and the final verdict are in `results.json`.

Raw data: [`report.md`](benchmarks/2026-12-04_reasoning-effort/report.md),
[`results.json`](benchmarks/2026-12-04_reasoning-effort/results.json).

## Thinking off vs on

Same 20 traps, same 6,144-token cap. `off` disables the reasoning trace; `on`
uses the server default (high effort).

| Mode | Score | Total tokens | Median tokens | Median latency | Tokens per pass |
|---|---:|---:|---:|---:|---:|
| off | 17/20 | 4,582 | 124 | 1.40 s | 270 |
| on | 20/20 | 11,600 | 334 | 3.21 s | 580 |

**Turning thinking off saves about 60% of the tokens and 1.8 s at the median,
but costs 3 passes.** The failures were:

- **two-coins** — answered "a quarter and a nickel" and then noticed the
  contradiction, instead of concluding it is impossible.
- **fathers-sons-fish** — fell back to the classic 3-person answer, which cannot
  produce 4 fish.
- **lipogram-e** — leaked six `e` characters while claiming to follow the rule.

The other 17 still passed, including strawberry, car wash, bat-and-ball, and the
transparent Monty Hall problem. So thinking buys the most on numeric, relational,
and constrained-generation tasks, not on simple common-sense questions.

Practical split: use thinking off for extraction, formatting, and high-throughput
work; keep it on for math, logic, and strict constraints.

Raw data: [`report.md`](benchmarks/2026-12-04_thinking-off-vs-on/report.md),
[`results.json`](benchmarks/2026-12-04_thinking-off-vs-on/results.json).

## SVG generation: thinking off vs xhigh

Six zero-shot/structured SVG prompts, run in both modes with the same 12,288
token cap. This is the full 6 × 2 matrix.

| Prompt | Thinking off | xhigh | Result |
|---|---|---|---|
| Bicycle | **2/2** ? 2,441 tok ? 23.3 s | **2/2** ? 4,532 tok ? 43.2 s | Off is cheaper |
| Xbox controller | **2/2** ? 4,426 tok ? 42.0 s | **0/2** ? 12,288 tok ? 115.7 s | Off wins; xhigh hit the cap |
| Orrery | **5/5** ? 2,132 tok ? 20.6 s | **0/5** ? 12,288 tok ? 125.9 s | Off wins; xhigh hit the cap |
| Macintosh | **2/2** ? 7,667 tok ? 76.6 s | **2/2** ? 5,408 tok ? 53.2 s | xhigh is cheaper and cleaner |
| Chessboard | **3/3** ? 222 tok ? 2.5 s | **3/3** ? 1,665 tok ? 17.1 s | Off is 7.5? cheaper |
| Cyberpunk city | 0/3 ? 12,288 tok ? 122.1 s | 0/3 ? 12,288 tok ? 120.3 s | Both ran out of budget |

**What stands out:**

- **xhigh did not improve structural quality.** It passed 3/6 prompts vs 5/6 for
  thinking off, and two of its three wins were the same score at a higher cost.
- **Overthinking ate the output budget.** Xbox, orrery, and cyberpunk all hit the
  12,288-token cap without a complete SVG. The reasoning trace consumed the
  budget before the drawing could finish.
- **Thinking off is the better default for structured SVG.** It produced a valid
  bicycle, Xbox pad, orrery, Macintosh, and chessboard.
- **Chessboard is the efficiency win:** 222 tokens with a `<pattern>` instead of
  64 rects.
- **Macintosh is the one xhigh win:** 5,408 tokens vs 7,667, and the result is
  cleaner and more detailed.
- **Cyberpunk needs a bigger budget or a different strategy.** Both modes failed
  at 12,288 tokens; this prompt is too large for one shot on this setup.

<table>
<tr>
<td align="center"><img src="benchmarks/2026-12-04_svg-off-vs-xhigh/previews/xhigh/macintosh.png" width="300" alt="xhigh Macintosh"><br><sub>xhigh Macintosh ? 5,408 tok</sub></td>
<td align="center"><img src="benchmarks/2026-12-04_svg-off-vs-xhigh/previews/xhigh/chessboard.png" width="220" alt="xhigh chessboard"><br><sub>xhigh chessboard ? 1,665 tok</sub></td>
<td align="center"><img src="benchmarks/2026-12-04_svg-off-vs-xhigh/previews/off/bicycle.png" width="300" alt="off bicycle"><br><sub>off bicycle ? 2,441 tok</sub></td>
</tr>
</table>

Preview images are rendered with headless Chrome; animations show their first
frame. Structural checks measure presence, not aesthetics.

Report: [`benchmarks/2026-12-04_svg-off-vs-xhigh/report.md`](benchmarks/2026-12-04_svg-off-vs-xhigh/report.md).

### xhigh retry at 24,576 tokens

The 12k cap was too small for xhigh on three prompts. A rerun with 24,576 tokens
completed all three:

| Prompt | xhigh @12,288 | xhigh @24,576 |
|---|---|---|
| Xbox controller | no SVG ? 12,288 tok ? 115.7 s | **2/2** ? 13,300 tok ? 125.4 s |
| Orrery | no SVG ? 12,288 tok ? 125.9 s | **5/5** ? 17,969 tok ? 171.8 s |
| Cyberpunk city | no SVG ? 12,288 tok ? 120.3 s | **3/3** ? 18,742 tok ? 177.5 s |

So xhigh *can* draw them, but the price is steep: 13k?18.7k completion tokens
and 125?177 seconds per image. Thinking off produced the Xbox pad and orrery for
4.4k and 2.1k tokens.

### xhigh retry previews

| Xbox @24k | Orrery @24k | Cyberpunk @24k |
|---|---|---|
| ![xhigh xbox](benchmarks/2026-12-04_svg-off-vs-xhigh/retry-24k/previews/xhigh/xbox-controller.png) | ![xhigh orrery](benchmarks/2026-12-04_svg-off-vs-xhigh/retry-24k/previews/xhigh/orrery.png) | ![xhigh cyberpunk](benchmarks/2026-12-04_svg-off-vs-xhigh/retry-24k/previews/xhigh/cyberpunk-city.png) |

## Landscape SVG batch: thinking off vs xhigh

Six landscape prompts, run in both modes. Off uses a 12,288-token cap; xhigh
gets 24,576 tokens so the comparison is fair.

| Prompt | Thinking off | xhigh | Result |
|---|---|---|---|
| 3-Layer Mountain | **4/4** ? 464 tok ? 5.2 s | 4/4 ? 1,494 tok ? 17.6 s | Off is 3? cheaper |
| Torii at sunset | **3/3** ? 5,224 tok ? 47.7 s | 0/3 ? 24,576 tok ? 268.9 s | Off wins; xhigh hit cap |
| Golden Gate in fog | **3/3** ? 5,248 tok ? 49.9 s | 3/3 ? 16,678 tok ? 154.0 s | Both pass; xhigh is more detailed |
| Lighthouse cliff | **3/3** ? 8,621 tok ? 80.8 s | 3/3 ? 15,162 tok ? 136.1 s | Both pass; off is cheaper |
| Lo-Fi city night | 0/3 ? 12,288 tok ? 114.2 s | **3/3** ? 28,011 tok ? 258.0 s @32k | xhigh wins after retry |
| Monument Valley | **3/3** ? 4,759 tok ? 44.0 s | **3/3** ? 24,711 tok ? 229.3 s @32k | Both pass; xhigh 5? costlier |

**Thinking off: 5/6. xhigh: 5/6 after the 32k retries.** xhigh produced a
gorgeous Golden Gate and lighthouse, but it spent 15k?28k tokens and up to 258
seconds per image. Torii xhigh emitted **0 bytes** at both 24k and 32k, so the
entire budget went to reasoning; thinking off solved it in 5,224 tokens. Lo-Fi
off kept appending buildings and never closed the root element even at 32k.

### 32k retry for the remaining failures

| Prompt | xhigh @24,576 | xhigh @32,768 |
|---|---|---|
| Torii at sunset | no SVG ? 0 bytes ? 268.9 s | no SVG ? 0 bytes ? 304.8 s |
| Lo-Fi city night | no SVG ? 24,576 tok ? 227.3 s | **3/3** ? 28,011 tok ? 258.0 s |
| Monument Valley | no SVG ? 24,576 tok ? 225.1 s | **3/3** ? 24,711 tok ? 229.3 s |

Every prompt now has at least one complete SVG. The two cross-mode failures are
covered by the other mode: Lo-Fi off fails but xhigh Lo-Fi passes; Torii xhigh
fails but off Torii passes.

<table>
<tr>
<td align="center"><img src="benchmarks/2026-12-04_svg-landscape-off-vs-xhigh/previews/off/torii-sunset.png" width="240" alt="Torii"><br><sub>Torii ? off</sub></td>
<td align="center"><img src="benchmarks/2026-12-04_svg-landscape-off-vs-xhigh/previews/off/golden-gate-fog.png" width="240" alt="Golden Gate off"><br><sub>Golden Gate ? off</sub></td>
<td align="center"><img src="benchmarks/2026-12-04_svg-landscape-off-vs-xhigh/previews/xhigh/golden-gate-fog.png" width="240" alt="Golden Gate xhigh"><br><sub>Golden Gate ? xhigh</sub></td>
<td align="center"><img src="benchmarks/2026-12-04_svg-landscape-off-vs-xhigh/previews/xhigh/lighthouse-cliff.png" width="240" alt="Lighthouse xhigh"><br><sub>Lighthouse ? xhigh</sub></td>
</tr>
</table>

Report: [`benchmarks/2026-12-04_svg-landscape-off-vs-xhigh/report.md`](benchmarks/2026-12-04_svg-landscape-off-vs-xhigh/report.md).

## Reproduce the benchmarks

All Python runners use only the standard library and auto-discover the newest
Unsloth Studio API key and the active `llama-server` port. Pass `--base-url` and
`--model` if your setup differs.

```powershell
# Full speed benchmark: 4 scenarios x 3 runs + warmup
python scripts/benchmark_speed.py `
  --model unsloth/Qwen4-35B-A3B-GGUF `
  --repeats 3 --tag my-speedtest

# Chat traps: 20 cases, thinking on
python scripts/run_chat_traps.py `
  --model unsloth/Qwen4-35B-A3B-GGUF `
  --thinking on --tag my-chat-traps

# Context scaling + needle recall (4k-32k)
python scripts/benchmark_context.py --tag my-context

# Reasoning effort matrix: low/high/xhigh x 20 traps
python scripts/benchmark_reasoning_effort.py --tag my-effort-matrix

# Thinking off vs on
python scripts/benchmark_thinking_mode.py --tag my-thinking-mode

# SVG generation: thinking off (add --modes xhigh for the slow path)
python scripts/benchmark_svg_generation.py --tag my-svg-matrix

# Landscape batch: off at 12k
python scripts/benchmark_svg_generation.py --modes off `
  --only mountain-3layer,torii-sunset,golden-gate-fog,lighthouse-cliff,lofi-city-night,monument-valley `
  --tag my-landscape-off

# Landscape xhigh at 24k
python scripts/benchmark_svg_generation.py --modes xhigh `
  --only mountain-3layer,torii-sunset,golden-gate-fog,lighthouse-cliff,lofi-city-night,monument-valley `
  --max-tokens 32768 --tag my-landscape-xhigh

# Machine spec snapshot
powershell -NoProfile -ExecutionPolicy Bypass `
  -File scripts/collect_specs.ps1 -OutFile benchmarks/specs.json
```

## Repo layout

```
prompts/
  chat_traps.json             # 20 chat-trap cases + regex graders
scripts/
  benchmark_speed.py          # prefill/decode/TTFT benchmark
  benchmark_context.py        # context scaling + needle recall
  benchmark_reasoning_effort.py # low/high/xhigh trade-off
  benchmark_thinking_mode.py  # thinking off vs on
  benchmark_svg_generation.py # SVG generation, off vs xhigh
  run_chat_traps.py           # chat-trap subtest runner
  collect_specs.ps1           # hardware/software spec collector
docs/
  hardware.md                 # full machine spec + why it matters
  setup-unsloth-desktop.md    # runtime config and API access
benchmarks/
  specs.json                  # captured machine spec
  2026-12-04_speedtest-awal/  # report.md, benchmark.json, summary.csv
  2026-12-04_context-32k/     # report.md, results.json, summary.csv
  2026-12-04_chat-traps-20/   # report.md, results.json, summary.csv
  2026-12-04_reasoning-effort/ # report.md, results.json, summary.csv
  2026-12-04_thinking-off-vs-on/ # report.md, results.json, summary.csv
  2026-12-04_svg-off-vs-xhigh/ # report.md, svg/, previews/, results.json
  2026-12-04_svg-landscape-off-vs-xhigh/ # landscape batch, off vs xhigh
```

## Limitations and next steps

- Only one machine and one quantization; no cross-GPU comparison.
- Context was tested to 32k per request. 64k–128k needs fewer parallel slots, so
  it was not changed for this report.
- Single-request throughput only. The server has 4 slots, but concurrency was
  not tested.
- Reasoning-effort results are one run per case; 20 cases is a smoke test, not a
  statistical estimate.
- No cold-start/load-time measurement.
- Vision is enabled but was not benchmarked.
- Next: test concurrency at 2 and 4 slots; run a vision screenshot-to-code test;
  enable the 5200 MT/s RAM profile and rerun the speed benchmark.
