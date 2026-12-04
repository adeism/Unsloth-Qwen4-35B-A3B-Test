# SVG Generation: Thinking Off — 2026-12-04_svg-off

Run: **2026-12-04 16:17 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Max output: 12288 token · temperature 0 · one sample per prompt/mode

## Summary

| Mode | Valid SVG | Avg structural score | Total tokens | Median latency | Total time |
|---|---:|---:|---:|---:|---:|
| off | 5/6 | 83% | 29,176 | 32.69 s | 287.2 s |

## Structural checks

| Prompt | Check | off |
|---|---|---|
| Bicycle (classic release test) | two_wheels | PASS |
| Bicycle (classic release test) | frame_paths | PASS |
| Xbox Controller | abxy_labels | PASS |
| Xbox Controller | sticks_or_buttons | PASS |
| Pure-SVG Orrery | canvas_800 | PASS |
| Pure-SVG Orrery | three_planets | PASS |
| Pure-SVG Orrery | animate_transform | PASS |
| Pure-SVG Orrery | clip_path | PASS |
| Pure-SVG Orrery | no_script | PASS |
| Retro Macintosh | body_parts | PASS |
| Retro Macintosh | gradients_or_shadows | PASS |
| Chessboard Without 64 Rects | canvas_400 | PASS |
| Chessboard Without 64 Rects | uses_pattern | PASS |
| Chessboard Without 64 Rects | few_rects | PASS |
| Cyberpunk Cityscape | layers | FAIL |
| Cyberpunk Cityscape | gradients | FAIL |
| Cyberpunk Cityscape | glow_filter | FAIL |

## Per-prompt results

### Bicycle (classic release test)

*Prompt:* `Generate an SVG of a bicycle.`

*Focus:* diamond frame, two wheels on the same ground line, drivetrain

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 2/2 | 2441 | 23.34 s | stop | 5,176 |

| Thinking off |
|---|
| ![bicycle off](previews/off/bicycle.png) |

### Xbox Controller

*Prompt:* `Generate an SVG of an Xbox controller.`

*Focus:* symmetry, layering, analog sticks, ABXY labels inside the body

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 2/2 | 4426 | 42.03 s | stop | 8,051 |

| Thinking off |
|---|
| ![xbox-controller off](previews/off/xbox-controller.png) |

### Pure-SVG Orrery

*Prompt:* `Create a 800x800 SVG of a pure-SVG orrery (solar system). Central sun. 3 planets orbiting at different speeds using <animateTransform>. Each planet: unique fill/gradient. Include a <clipPath> that tracks the innermost planet to create a dynamic 'shadow eclipse' effect on the sun. Zero JS. Zero external CSS. Must loop seamlessly.`

*Focus:* 3+ animateTransform, distinct orbits, clipPath eclipse, no JS/CSS

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 5/5 | 2132 | 20.62 s | stop | 4,946 |

| Thinking off |
|---|
| ![orrery off](previews/off/orrery.png) |

### Retro Macintosh

*Prompt:* `Generate a detailed SVG of a classic 1984 Apple Macintosh computer sitting on a desk.`

*Focus:* isometric/perspective volume, CRT screen, floppy slot, desk shadow

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 2/2 | 7667 | 76.61 s | stop | 15,474 |

| Thinking off |
|---|
| ![macintosh off](previews/off/macintosh.png) |

### Chessboard Without 64 Rects

*Prompt:* `Design a 400x400 SVG of a chessboard. Do NOT use 64 <rect> elements. Use one <rect> for base + a <pattern> for black squares. Board must be exactly 320x320, centered with a 20px gray border.`

*Focus:* pattern-based board, one base rect, 320x320 board, 400x400 canvas

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 222 | 2.52 s | stop | 490 |

| Thinking off |
|---|
| ![chessboard off](previews/off/chessboard.png) |

### Cyberpunk Cityscape

*Prompt:* `Generate a detailed SVG of a futuristic cyberpunk cityscape at night with neon signs, towering skyscrapers, and flying cars.`

*Focus:* depth layers, gradients, glow filters, neon signs, flying cars

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | NO | - | 12288 | 122.08 s | length | - |

| Thinking off |
|---|
| no SVG generated |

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


## Appendix: first xhigh sample (bicycle only)

The xhigh run was stopped after this first prompt by request, so this is the only
xhigh sample. The remaining xhigh prompts were not executed.

| Mode | Valid | Score | Tokens | Time | Finish |
|---|---|---:|---:|---:|---|
| xhigh | yes | 2/2 | 4,532 | 43.18 s | stop |

![bicycle xhigh](xhigh-bicycle/bicycle.png)

Compared with the off sample (2,441 tokens, 23.34 s), xhigh used ~86% more
tokens and took ~1.85x longer for the same 2/2 structural score. Both bicycles
look plausible; the xhigh version has a cleaner silhouette but no drivetrain
detail, while the off version includes chain, chainring, and spokes.
