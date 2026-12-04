# SVG Generation: Thinking Off vs xhigh — 2026-12-04_svg-landscape-off-vs-xhigh

Run: **2026-12-04 17:47 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Max output: 24576 token · temperature 0 · one sample per prompt/mode

## Summary

| Mode | Valid SVG | Avg structural score | Total tokens | Median latency | Total time |
|---|---:|---:|---:|---:|---:|
| off | 5/6 | 83% | 36,604 | 48.79 s | 341.7 s |
| xhigh | 3/6 | 50% | 107,062 | 189.52 s | 1028.9 s |

## Structural checks

| Prompt | Check | off | xhigh |
|---|---|---|---|
| 3-Layer Mountain Landscape | canvas_600_400 | PASS | PASS |
| 3-Layer Mountain Landscape | exactly_three_paths | PASS | PASS |
| 3-Layer Mountain Landscape | no_polygon | PASS | PASS |
| 3-Layer Mountain Landscape | sky_gradient | PASS | PASS |
| Japanese Torii Gate at Sunset | clip_path | PASS | FAIL |
| Japanese Torii Gate at Sunset | gradients | PASS | FAIL |
| Japanese Torii Gate at Sunset | reflection_detail | PASS | FAIL |
| Golden Gate Bridge in Fog | gaussian_blur | PASS | PASS |
| Golden Gate Bridge in Fog | line_detail | PASS | PASS |
| Golden Gate Bridge in Fog | gradients | PASS | PASS |
| Lighthouse on a Rocky Cliff | beam_shape | PASS | PASS |
| Lighthouse on a Rocky Cliff | gradients | PASS | PASS |
| Lighthouse on a Rocky Cliff | stars | PASS | PASS |
| Lo-Fi City Skyline at Night | window_detail | FAIL | FAIL |
| Lo-Fi City Skyline at Night | gradients | FAIL | FAIL |
| Lo-Fi City Skyline at Night | reflection_detail | FAIL | FAIL |
| Monument Valley at Dusk | layers_paths | PASS | FAIL |
| Monument Valley at Dusk | gradients | PASS | FAIL |
| Monument Valley at Dusk | stars | PASS | FAIL |

## Per-prompt results

### 3-Layer Mountain Landscape

*Prompt:* `Create a 600x400 SVG landscape with exactly 3 <path> elements. Layer 1: background mountains (dark blue). Layer 2: midground (teal). Layer 3: foreground (navy). Add a 2-color sky gradient behind them. No <polygon> for mountains.`

*Focus:* exactly 3 path layers, 600x400 canvas, sky gradient, no polygon

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 4/4 | 464 | 5.19 s | stop | 721 |
| xhigh | yes | 4/4 | 1494 | 17.63 s | stop | 730 |

| Thinking off | xhigh |
|---|---|
| ![mountain-3layer off](previews/off/mountain-3layer.png) | ![mountain-3layer xhigh](previews/xhigh/mountain-3layer.png) |

### Japanese Torii Gate at Sunset

*Prompt:* `Generate a detailed SVG landscape of a traditional Japanese Torii gate standing in calm water at sunset. Include distant misty mountains, a glowing orange sun, reflection ripples on the water surface, and subtle clouds.`

*Focus:* torii geometry, sunset gradient, water reflection and ripples

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 5224 | 47.73 s | stop | 10,847 |
| xhigh | NO | - | 24576 | 268.88 s | length | - |

| Thinking off | xhigh |
|---|---|
| ![torii-sunset off](previews/off/torii-sunset.png) | no SVG generated |

### Golden Gate Bridge in Fog

*Prompt:* `Generate an SVG illustration of the Golden Gate Bridge partially shrouded in morning fog, with rolling coastal hills, calm bay water, and soft sunrise light.`

*Focus:* suspension cables, towers, fog blur, depth

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 5248 | 49.85 s | stop | 10,830 |
| xhigh | yes | 3/3 | 16678 | 153.95 s | stop | 10,177 |

| Thinking off | xhigh |
|---|---|
| ![golden-gate-fog off](previews/off/golden-gate-fog.png) | ![golden-gate-fog xhigh](previews/xhigh/golden-gate-fog.png) |

### Lighthouse on a Rocky Cliff

*Prompt:* `Create a dramatic vector SVG landscape of a striped lighthouse perched on a jagged rocky cliff at twilight, casting a glowing beam of light across dark ocean waves under a starry sky.`

*Focus:* light beam, striped tower, cliff geometry, night contrast

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 8621 | 80.76 s | stop | 15,401 |
| xhigh | yes | 3/3 | 15162 | 136.12 s | stop | 12,165 |

| Thinking off | xhigh |
|---|---|
| ![lighthouse-cliff off](previews/off/lighthouse-cliff.png) | ![lighthouse-cliff xhigh](previews/xhigh/lighthouse-cliff.png) |

### Lo-Fi City Skyline at Night

*Prompt:* `Generate a detailed SVG of a sprawling city skyline at night with glowing skyscraper windows, a suspension bridge across a river, reflections in the water, and a crescent moon.`

*Focus:* window lights, skyline depth, bridge, water reflections, moon

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | NO | - | 12288 | 114.21 s | length | - |
| xhigh | NO | - | 24576 | 227.27 s | length | - |

| Thinking off | xhigh |
|---|---|
| no SVG generated | no SVG generated |

### Monument Valley at Dusk

*Prompt:* `Generate a layered minimalist vector SVG landscape of Monument Valley desert buttes at dusk, featuring warm terracotta and deep purple gradients, winding canyon shadows, and a starry twilight sky.`

*Focus:* warm monochromatic gradients, layered buttes, canyon shadows, stars

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 4759 | 43.95 s | stop | 8,711 |
| xhigh | NO | - | 24576 | 225.09 s | length | - |

| Thinking off | xhigh |
|---|---|
| ![monument-valley off](previews/off/monument-valley.png) | no SVG generated |

## Retry at 32,768 tokens

The remaining failures were retried with a larger budget.

| Prompt | xhigh @24,576 | xhigh @32,768 |
|---|---|---|
| Torii at sunset | no SVG ? 0 bytes ? 268.9 s | no SVG ? 0 bytes ? 304.8 s |
| Lo-Fi city night | no SVG ? 24,576 tok ? 227.3 s | **3/3** ? 28,011 tok ? 258.0 s |
| Monument Valley | no SVG ? 24,576 tok ? 225.1 s | **3/3** ? 24,711 tok ? 229.3 s |

Thinking off was also retried for Lo-Fi city at 32,768 tokens: it produced 68,559
characters of SVG but never closed the root element. That prompt keeps appending
buildings; it needs a structural limit or a two-pass strategy, not just more
budget.

The torii xhigh case is different: it produced **0 bytes** of visible output at
both 24k and 32k, meaning the entire budget went to reasoning. Thinking off
solved the torii in 5,224 tokens, so the practical result is already there.

Every prompt now has at least one complete SVG: the landscape batch is 5/6 in
each mode, and the two cross-mode failures (Lo-Fi off, Torii xhigh) are covered
by the other mode.

| Lo-Fi xhigh @32k | Monument Valley xhigh @32k |
|---|---|
| ![lofi retry](retry-32k/previews/xhigh/lofi-city-night.png) | ![monument retry](retry-32k/previews/xhigh/monument-valley.png) |

## Completion retry with a strict prompt

The last two failures were retried with a system prompt that requires a complete
SVG, caps it at 2,500 tokens, and says to close every tag.

| Prompt | Mode | Valid | Score | Tokens | Time |
|---|---|---|---:|---:|---:|
| Lo-Fi city night | off | yes | 3/3 | 12,694 | 111.9 s |
| Torii at sunset | xhigh | yes | 2/3 | 3,087 | 29.2 s |

Lo-Fi off now produces a complete skyline. Torii xhigh is valid and looks good,
but it omits the `clipPath` technique (2/3 structural checks); the prompt itself
does not require a clipPath.

**Every prompt now has a valid SVG in both modes.** The landscape matrix is
6/6 for thinking off and 6/6 for xhigh after the completion retries.

| Lo-Fi off (completion) | Torii xhigh (completion) |
|---|---|
| ![lofi completion](completion/previews/off/lofi-city-night.png) | ![torii completion](completion/previews/xhigh/torii-sunset.png) |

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
