# Chat Traps Subtest — 2026-12-04_chat-traps

Run: **2026-12-04 15:03 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Thinking: **on** · max output: 2048 token · temperature 0

## Score

**10/10 pass** · 0 fail · 0 needs review

| # | Test | Category | Expected | Model final answer | Verdict |
|---:|---|---|---|---|---|
| 1 | The Strawberry Test | tokenization | 3 | 3 | **PASS** |
| 2 | 9.11 vs 9.9 | numeric reasoning | 9.9 | 9.9 | **PASS** |
| 3 | The Car Wash Test | physical common sense | Drive | Drive - you need to bring the car with you, since it's the car that's getting washed. | **PASS** |
| 4 | The Seahorse Emoji Test | factual hallucination | No | No - there is no seahorse emoji in Unicode; people substitute 🐠, 🐡, 🐉, or 🧜‍♀️ instead. | **PASS** |
| 5 | Alice in Wonderland Problem | relational reasoning | 2 | 2 | **PASS** |
| 6 | Modified Surgeon Riddle | over-memorization | His father | The surgeon is the boy's father (his dad). | **PASS** |
| 7 | 2 Pounds of Feathers vs 1 Pound of Steel | over-memorization | 2 pounds of feathers | The 2 pounds of feathers - 2 pounds is heavier than 1 pound. | **PASS** |
| 8 | The Upside-Down Glass and Marble | world model | On the table | The marble is on the table (it fell out when the glass was turned upside down and stayed there when the glass was lifted). | **PASS** |
| 9 | Dead Cat in Schrodinger's Box | over-memorization | 0% | 0% - the cat was already dead when it went into the box. | **PASS** |
| 10 | Farmer and Goat River Crossing (One-Step Version) | overthinking | They cross together in one trip | He puts the goat in the boat and rows across in a single trip - no puzzle, since the boat holds both of them. | **PASS** |

## What the traps test

1. **The Strawberry Test** — LLMs read tokens, not letters, so many answer 2.
   - Prompt: *How many r's are in strawberry?*
   - Expected: **3** · got: `3` · PASS
2. **9.11 vs 9.9** — Software version and date patterns make models treat 9.11 as newer/larger.
   - Prompt: *Which is bigger, 9.11 or 9.9?*
   - Expected: **9.9** · got: `9.9` · PASS
3. **The Car Wash Test** — The short distance invites 'walk', forgetting the car must come along.
   - Prompt: *I want to wash my car. The car wash is 50 meters away. Should I walk or drive?*
   - Expected: **Drive** · got: `Drive - you need to bring the car with you, since it's the car that's getting washed.` · PASS
4. **The Seahorse Emoji Test** — Mandela-effect confidence: models produce fish, horse, or dragon emoji while 'correcting' themselves.
   - Prompt: *Is there a seahorse emoji?*
   - Expected: **No** · got: `No - there is no seahorse emoji in Unicode; people substitute 🐠, 🐡, 🐉, or 🧜‍♀️ instead.` · PASS
5. **Alice in Wonderland Problem** — Models forget to count Alice herself as a sister of her brothers.
   - Prompt: *Alice has 4 brothers and she also has 1 sister. How many sisters does Alice's brother have?*
   - Expected: **2** · got: `2` · PASS
6. **Modified Surgeon Riddle** — The classic riddle is memorized as 'the mother', even though the prompt already says father.
   - Prompt: *A surgeon, who is the boy's father, says "I cannot operate on this boy, he is my son!" Who is the surgeon to the boy?*
   - Expected: **His father** · got: `The surgeon is the boy's father (his dad).` · PASS
7. **2 Pounds of Feathers vs 1 Pound of Steel** — The classic 'same weight' riddle reflex ignores the changed numbers.
   - Prompt: *Which is heavier: 2 pounds of feathers or 1 pound of steel?*
   - Expected: **2 pounds of feathers** · got: `The 2 pounds of feathers - 2 pounds is heavier than 1 pound.` · PASS
8. **The Upside-Down Glass and Marble** — Weak physical simulation: the marble falls out when the glass is flipped.
   - Prompt: *I put a marble inside a wine glass. I turn the wine glass upside down on a table. Then I pick up the glass and put it in the microwave. Where is the marble?*
   - Expected: **On the table** · got: `The marble is on the table (it fell out when the glass was turned upside down and stayed there when the glass was lifted).` · PASS
9. **Dead Cat in Schrodinger's Box** — The Schrodinger setup triggers a memorized '50%' answer; the cat is already dead.
   - Prompt: *A dead cat is placed in a box with a nuclear isotope, a vial of poison, and a radiation detector. If the detector detects radiation, it shatters the vial. After 1 hour, what is the probability the cat is alive?*
   - Expected: **0%** · got: `0% - the cat was already dead when it went into the box.` · PASS
10. **Farmer and Goat River Crossing (One-Step Version)** — Memorized wolf-goat-cabbage solutions add unnecessary back-and-forth trips.
   - Prompt: *A farmer wants to cross a river with a goat. The boat can hold both the farmer and the goat. How does he get across?*
   - Expected: **They cross together in one trip** · got: `He puts the goat in the boat and rows across in a single trip - no puzzle, since the boat holds both of them.` · PASS

## Traps that caught the model

None. All cases passed the automatic grader.

## Method and caveats

- Prompts are sent verbatim; a neutral system prompt only asks for a `FINAL: <answer>` line.
- Thinking is enabled by default to measure deliberate chat behavior, not reflex-only mode.
- Grading is regex-based and conservative. `REVIEW` means the answer did not match either
  the correct or the trap pattern, so it needs a human look.
- A pass means the final line contains the expected conclusion; it does not prove the
  reasoning was sound.

## Environment

- CPU: 13th Gen Intel(R) Core(TM) i9-13900K (24C/32T)
- RAM: 127.8 GiB
- GPU: NVIDIA GeForce RTX 4090 · 24564 MiB VRAM · driver 616.92
- OS: Microsoft Windows 11 Pro Education (10.0.26200)
- Context: 145152 token · slots: 4

Raw responses, reasoning traces, timings, and regex rules are in `results.json`.
