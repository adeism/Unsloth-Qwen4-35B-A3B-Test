# Strict Prompt vs Normal SVG

Question: does a strict system prompt improve SVG completion when the normal prompt loops or overthinks?

Strict prompt used:

> Return only a complete, valid SVG. Keep the entire SVG under 2500 tokens. Close every tag. Do not add extra detail beyond the prompt.

## Results

| Failure | Normal prompt | Strict prompt |
|---|---|---|
| Lo-Fi city — thinking off | No SVG at 12,288 or 32,768 tokens; kept appending buildings | **3/3** · 12,694 tokens · 111.9 s |
| Torii at sunset — xhigh | 0 bytes at 24,576 or 32,768 tokens; all budget went to reasoning | **2/3** · 3,087 tokens · 29.2 s |

## What changed

- **Lo-Fi off** was a generation loop, not a reasoning problem. The strict length cap and "close every tag" instruction stopped the model from adding endless buildings.
- **Torii xhigh** was an overthinking problem: the visible answer was empty at both budgets. The strict prompt reduced the output to a complete SVG in 3,087 tokens.
- The strict prompt can reduce detail. Torii still omits the `clipPath` technique (2/3 structural checks), and the prompt itself does not require one.

## Takeaway

Use the normal prompt when the budget is sufficient and detail matters. Use the strict prompt as a completion fallback when a run loops or emits 0 bytes. With the strict fallback, the landscape matrix reaches **6/6 valid in both modes**.

Full landscape data: [`../2026-12-04_svg-landscape-off-vs-xhigh/report.md`](../2026-12-04_svg-landscape-off-vs-xhigh/report.md).