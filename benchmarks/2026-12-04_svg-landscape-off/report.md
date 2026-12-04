# SVG Generation: Thinking Off — 2026-12-04_svg-landscape-off

Run: **2026-12-04 17:00 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Max output: 12288 token · temperature 0 · one sample per prompt/mode

## Summary

| Mode | Valid SVG | Avg structural score | Total tokens | Median latency | Total time |
|---|---:|---:|---:|---:|---:|
| off | 5/6 | 83% | 36,604 | 48.79 s | 341.7 s |

## Structural checks

| Prompt | Check | off |
|---|---|---|
| 3-Layer Mountain Landscape | canvas_600_400 | PASS |
| 3-Layer Mountain Landscape | exactly_three_paths | PASS |
| 3-Layer Mountain Landscape | no_polygon | PASS |
| 3-Layer Mountain Landscape | sky_gradient | PASS |
| Japanese Torii Gate at Sunset | clip_path | PASS |
| Japanese Torii Gate at Sunset | gradients | PASS |
| Japanese Torii Gate at Sunset | reflection_detail | PASS |
| Golden Gate Bridge in Fog | gaussian_blur | PASS |
| Golden Gate Bridge in Fog | line_detail | PASS |
| Golden Gate Bridge in Fog | gradients | PASS |
| Lighthouse on a Rocky Cliff | beam_shape | PASS |
| Lighthouse on a Rocky Cliff | gradients | PASS |
| Lighthouse on a Rocky Cliff | stars | PASS |
| Lo-Fi City Skyline at Night | window_detail | FAIL |
| Lo-Fi City Skyline at Night | gradients | FAIL |
| Lo-Fi City Skyline at Night | reflection_detail | FAIL |
| Monument Valley at Dusk | layers_paths | PASS |
| Monument Valley at Dusk | gradients | PASS |
| Monument Valley at Dusk | stars | PASS |

## Per-prompt results

### 3-Layer Mountain Landscape

*Prompt:* `Create a 600x400 SVG landscape with exactly 3 <path> elements. Layer 1: background mountains (dark blue). Layer 2: midground (teal). Layer 3: foreground (navy). Add a 2-color sky gradient behind them. No <polygon> for mountains.`

*Focus:* exactly 3 path layers, 600x400 canvas, sky gradient, no polygon

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 4/4 | 464 | 5.19 s | stop | 721 |

| Thinking off |
|---|
| ![mountain-3layer off](previews/off/mountain-3layer.png) |

### Japanese Torii Gate at Sunset

*Prompt:* `Generate a detailed SVG landscape of a traditional Japanese Torii gate standing in calm water at sunset. Include distant misty mountains, a glowing orange sun, reflection ripples on the water surface, and subtle clouds.`

*Focus:* torii geometry, sunset gradient, water reflection and ripples

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 5224 | 47.73 s | stop | 10,847 |

| Thinking off |
|---|
| ![torii-sunset off](previews/off/torii-sunset.png) |

### Golden Gate Bridge in Fog

*Prompt:* `Generate an SVG illustration of the Golden Gate Bridge partially shrouded in morning fog, with rolling coastal hills, calm bay water, and soft sunrise light.`

*Focus:* suspension cables, towers, fog blur, depth

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 5248 | 49.85 s | stop | 10,830 |

| Thinking off |
|---|
| ![golden-gate-fog off](previews/off/golden-gate-fog.png) |

### Lighthouse on a Rocky Cliff

*Prompt:* `Create a dramatic vector SVG landscape of a striped lighthouse perched on a jagged rocky cliff at twilight, casting a glowing beam of light across dark ocean waves under a starry sky.`

*Focus:* light beam, striped tower, cliff geometry, night contrast

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 8621 | 80.76 s | stop | 15,401 |

| Thinking off |
|---|
| ![lighthouse-cliff off](previews/off/lighthouse-cliff.png) |

### Lo-Fi City Skyline at Night

*Prompt:* `Generate a detailed SVG of a sprawling city skyline at night with glowing skyscraper windows, a suspension bridge across a river, reflections in the water, and a crescent moon.`

*Focus:* window lights, skyline depth, bridge, water reflections, moon

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | NO | - | 12288 | 114.21 s | length | - |

| Thinking off |
|---|
| no SVG generated |

### Monument Valley at Dusk

*Prompt:* `Generate a layered minimalist vector SVG landscape of Monument Valley desert buttes at dusk, featuring warm terracotta and deep purple gradients, winding canyon shadows, and a starry twilight sky.`

*Focus:* warm monochromatic gradients, layered buttes, canyon shadows, stars

| Mode | Valid | Score | Tokens | Time | Finish | SVG size |
|---|---:|---:|---:|---:|---|---:|
| off | yes | 3/3 | 4759 | 43.95 s | stop | 8,711 |

| Thinking off |
|---|
| ![monument-valley off](previews/off/monument-valley.png) |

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
