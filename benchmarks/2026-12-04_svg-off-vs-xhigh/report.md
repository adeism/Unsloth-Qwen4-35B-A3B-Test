# SVG Generation: Thinking Off vs xhigh — 2026-12-04_svg-off-vs-xhigh

Run: **2026-12-04 16:35 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Max output: 12288 token · temperature 0 · one sample per prompt/mode

## Summary

| Mode | Valid SVG | Avg structural score | Total tokens | Median latency | Total time |
|---|---:|---:|---:|---:|---:|
| off | 5/6 | 83% | 29,176 | 32.69 s | 287.2 s |
| xhigh | 3/6 | 50% | 48,469 | 84.42 s | 475.3 s |
| xhigh retry @24k (3 prompts) | 3/3 | 100% | 50,011 | 171.76 s | 474.6 s |

## Structural checks

| Prompt | Check | off | xhigh |
|---|---|---|---|
| Bicycle (classic release test) | two_wheels | PASS | PASS |
| Bicycle (classic release test) | frame_paths | PASS | PASS |
| Xbox Controller | abxy_labels | PASS | FAIL |
| Xbox Controller | sticks_or_buttons | PASS | FAIL |
| Pure-SVG Orrery | canvas_800 | PASS | FAIL |
| Pure-SVG Orrery | three_planets | PASS | FAIL |
| Pure-SVG Orrery | animate_transform | PASS | FAIL |
| Pure-SVG Orrery | clip_path | PASS | FAIL |
| Pure-SVG Orrery | no_script | PASS | FAIL |
| Retro Macintosh | body_parts | PASS | PASS |
| Retro Macintosh | gradients_or_shadows | PASS | PASS |
| Chessboard Without 64 Rects | canvas_400 | PASS | PASS |
| Chessboard Without 64 Rects | uses_pattern | PASS | PASS |
| Chessboard Without 64 Rects | few_rects | PASS | PASS |
| Cyberpunk Cityscape | layers | FAIL | FAIL |
| Cyberpunk Cityscape | gradients | FAIL | FAIL |
| Cyberpunk Cityscape | glow_filter | FAIL | FAIL |

## Per-prompt results

### Bicycle (classic release test)

*Prompt:* `Generate an SVG of a bicycle.`

*Focus:* diamond frame, two wheels on the same ground line, drivetrain

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 2/2 | 2441 | 23.34 s | stop | 5,176 |
| xhigh | yes | 2/2 | 4532 | 43.18 s | stop | 3,982 |

| Thinking off | xhigh |
|---|---|
| ![bicycle off](previews/off/bicycle.png) | ![bicycle xhigh](previews/xhigh/bicycle.png) |

### Xbox Controller

*Prompt:* `Generate an SVG of an Xbox controller.`

*Focus:* symmetry, layering, analog sticks, ABXY labels inside the body

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 2/2 | 4426 | 42.03 s | stop | 8,051 |
| xhigh | NO | - | 12288 | 115.67 s | length | - |

| Thinking off | xhigh |
|---|---|
| ![xbox-controller off](previews/off/xbox-controller.png) | no SVG generated |

### Pure-SVG Orrery

*Prompt:* `Create a 800x800 SVG of a pure-SVG orrery (solar system). Central sun. 3 planets orbiting at different speeds using <animateTransform>. Each planet: unique fill/gradient. Include a <clipPath> that tracks the innermost planet to create a dynamic 'shadow eclipse' effect on the sun. Zero JS. Zero external CSS. Must loop seamlessly.`

*Focus:* 3+ animateTransform, distinct orbits, clipPath eclipse, no JS/CSS

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 5/5 | 2132 | 20.62 s | stop | 4,946 |
| xhigh | NO | - | 12288 | 125.85 s | length | - |

| Thinking off | xhigh |
|---|---|
| ![orrery off](previews/off/orrery.png) | no SVG generated |

### Retro Macintosh

*Prompt:* `Generate a detailed SVG of a classic 1984 Apple Macintosh computer sitting on a desk.`

*Focus:* isometric/perspective volume, CRT screen, floppy slot, desk shadow

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 2/2 | 7667 | 76.61 s | stop | 15,474 |
| xhigh | yes | 2/2 | 5408 | 53.18 s | stop | 11,166 |

| Thinking off | xhigh |
|---|---|
| ![macintosh off](previews/off/macintosh.png) | ![macintosh xhigh](previews/xhigh/macintosh.png) |

### Chessboard Without 64 Rects

*Prompt:* `Design a 400x400 SVG of a chessboard. Do NOT use 64 <rect> elements. Use one <rect> for base + a <pattern> for black squares. Board must be exactly 320x320, centered with a 20px gray border.`

*Focus:* pattern-based board, one base rect, 320x320 board, 400x400 canvas

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 222 | 2.52 s | stop | 490 |
| xhigh | yes | 3/3 | 1665 | 17.14 s | stop | 693 |

| Thinking off | xhigh |
|---|---|
| ![chessboard off](previews/off/chessboard.png) | ![chessboard xhigh](previews/xhigh/chessboard.png) |

### Cyberpunk Cityscape

*Prompt:* `Generate a detailed SVG of a futuristic cyberpunk cityscape at night with neon signs, towering skyscrapers, and flying cars.`

*Focus:* depth layers, gradients, glow filters, neon signs, flying cars

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | NO | - | 12288 | 122.08 s | length | - |
| xhigh | NO | - | 12288 | 120.3 s | length | - |

| Thinking off | xhigh |
|---|---|
| no SVG generated | no SVG generated |

## xhigh retry at 24,576 tokens

The three xhigh failures at the 12,288 cap were retried with a 24,576-token
budget. All three completed.

| Prompt | xhigh @12,288 | xhigh @24,576 |
|---|---|---|
| Xbox controller | no SVG ? 12,288 tok ? 115.7 s | **2/2** ? 13,300 tok ? 125.4 s |
| Orrery | no SVG ? 12,288 tok ? 125.9 s | **5/5** ? 17,969 tok ? 171.8 s |
| Cyberpunk city | no SVG ? 12,288 tok ? 120.3 s | **3/3** ? 18,742 tok ? 177.5 s |

More budget fixes xhigh, but the price is steep: 13k?18.7k completion tokens and
125?177 seconds per image. Thinking off produced the Xbox pad and orrery for
4.4k and 2.1k tokens respectively.

| xhigh Xbox @24k | xhigh orrery @24k | xhigh cyberpunk @24k |
|---|---|---|
| ![xhigh xbox](retry-24k/previews/xhigh/xbox-controller.png) | ![xhigh orrery](retry-24k/previews/xhigh/orrery.png) | ![xhigh cyberpunk](retry-24k/previews/xhigh/cyberpunk-city.png) |

## Method and caveats

- `off` disables the reasoning trace; `xhigh` uses `reasoning_effort=xhigh`.
- The model is asked for raw SVG only; the extractor also handles markdown fences.
- Structural checks are rule-based: wheels, labels, animateTransform, pattern usage, etc.
  They measure presence, not aesthetic quality.
- SVG previews are rendered with headless Chrome. Animations are captured at their first frame.
- One sample per prompt/mode; this is a qualitative smoke test, not a statistical benchmark.

## Environment

- CPU: 13th Gen Intel(R) Core(TM) i9-13900K (24C/32T)
- RAM: 127.8 GiB
- GPU: NVIDIA GeForce RTX 4090 · 24564 MiB VRAM · driver 616.92
- OS: Microsoft Windows 11 Pro Education (10.0.26200)
- Context: 149248 token · slots: 4

Raw answers and extracted SVGs are in `raw/` and `svg/`.
