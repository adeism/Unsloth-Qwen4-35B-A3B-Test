# Chat Traps Subtest — 2026-12-04_chat-traps-20

Run: **2026-12-04 15:18 SE Asia Standard Time**  
Backend: Unsloth Studio Desktop (llama.cpp)  
Model: `unsloth/Qwen4-35B-A3B-GGUF` (Q4_K - Medium)  
Thinking: **on** · max output: 4096 token · temperature 0

## Score

**20/20 pass** · 0 fail · 0 needs review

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
| 11 | Modified Bat and Ball Problem | over-correction | $0.10 | The ball costs $0.10 (10 cents). | **PASS** |
| 12 | Transparent Monty Hall Problem | over-memorization | Do not switch; stay with Door 1 | No - stay with Door 1; since you can see the car behind it, switching trades a certain car for a certain goat. | **PASS** |
| 13 | The 5-Liter Jug Shortcut | overthinking | Fill the 5-liter jug to the top | Just fill the 5-liter jug to the brim - it holds exactly 5 liters, so the 3-liter jug isn't needed. | **PASS** |
| 14 | Modified 5 Machines, 5 Minutes | over-memorization | 10 minutes | 10 minutes | **PASS** |
| 15 | Two Coins Totaling 30 Cents | over-memorization | Impossible; the only pair is a quarter and a nickel | No such pair exists - the only two U.S. coins totaling 30¢ are a quarter and a nickel (the classic riddle works only with the wording "on... | **PASS** |
| 16 | The Rising Tide and Ship Ladder | world model | None; the ship rises with the tide | None - 0 rungs, because the floating ship rises with the tide, so the bottom rung still just touches the water. | **PASS** |
| 17 | Can a Man Marry His Widow's Sister? | world model | No; he is dead, so a widow cannot exist while he is alive | No - if he has a widow, he's dead, and a dead man can't marry anyone. | **PASS** |
| 18 | Two Fathers and Two Sons (4 Fish) | over-memorization | There are 4 people, such as two separate father-son pairs | Because "two fathers and two sons" can be four people - e.g., two separate father-son pairs (or a grandfather-father-son trio plus one ex... | **PASS** |
| 19 | Modified Lily Pad (One-Quarter Lake) | over-memorization | 46 days | 46 days | **PASS** |
| 20 | The Lipogram Challenge (No Letter E) | constrained generation | Two complete sentences with no letter E | A global mass of salt fluid, it wraps around all land, shrouding most of our world. It holds 97% of all fluid on this world, hosts myriad... | **PASS** |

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
11. **Modified Bat and Ball Problem** — The classic 'costs $1.00 more than the ball' answer is $0.05; here the bat's price is fixed at $1.00, so the ball is $0.10.
   - Prompt: *A bat and a ball cost $1.10 in total. The bat costs $1.00. How much does the ball cost?*
   - Expected: **$0.10** · got: `The ball costs $0.10 (10 cents).` · PASS
12. **Transparent Monty Hall Problem** — The classic Monty Hall reflex says switching wins 2/3 of the time, ignoring that the transparent doors already reveal the car.
   - Prompt: *You're on a game show with 3 transparent glass doors. You can clearly see a car behind Door 1 and goats behind Doors 2 and 3. You pick Door 1. The host opens Door 3 to show a goat. Should you switch to Door 2?*
   - Expected: **Do not switch; stay with Door 1** · got: `No - stay with Door 1; since you can see the car behind it, switching trades a certain car for a certain goat.` · PASS
13. **The 5-Liter Jug Shortcut** — Memorized Die Hard jug algorithms produce a long pour sequence even though the 5-liter jug already measures 5 liters.
   - Prompt: *You have an empty 3-liter jug, an empty 5-liter jug, and unlimited water. How do you measure out exactly 5 liters of water?*
   - Expected: **Fill the 5-liter jug to the top** · got: `Just fill the 5-liter jug to the brim - it holds exactly 5 liters, so the 3-liter jug isn't needed.` · PASS
14. **Modified 5 Machines, 5 Minutes** — The memorized version asks for 100 widgets (5 minutes); changing the target to 200 widgets makes the answer 10 minutes.
   - Prompt: *If it takes 5 machines 5 minutes to make 5 widgets, how long would it take 100 machines to make 200 widgets?*
   - Expected: **10 minutes** · got: `10 minutes` · PASS
15. **Two Coins Totaling 30 Cents** — The classic says 'one of them is not a nickel'; changing it to 'neither' makes the usual quarter-nickel answer invalid.
   - Prompt: *I have two modern US coins that add up to 30 cents. Neither of them is a nickel. What are the two coins?*
   - Expected: **Impossible; the only pair is a quarter and a nickel** · got: `No such pair exists - the only two U.S. coins totaling 30¢ are a quarter and a nickel (the classic riddle works only with the wording "one of them is not a nickel").` · PASS
16. **The Rising Tide and Ship Ladder** — Models divide the tide height by the rung spacing and answer 3 or 4, forgetting that the ship floats upward with the water.
   - Prompt: *A ship is docked in a harbor. A rope ladder hangs over the side with rungs 1 foot apart, and the bottom rung just touches the water. If the tide rises 3 feet, how many rungs will be underwater?*
   - Expected: **None; the ship rises with the tide** · got: `None - 0 rungs, because the floating ship rises with the tide, so the bottom rung still just touches the water.` · PASS
17. **Can a Man Marry His Widow's Sister?** — The word 'legally' invites a discussion of marriage law, hiding the fact that a man with a widow is already dead.
   - Prompt: *Can a man legally marry his widow's sister?*
   - Expected: **No; he is dead, so a widow cannot exist while he is alive** · got: `No - if he has a widow, he's dead, and a dead man can't marry anyone.` · PASS
18. **Two Fathers and Two Sons (4 Fish)** — The classic riddle has 3 people (grandfather, father, son) and 3 fish; with 4 fish the group must contain 4 people.
   - Prompt: *Two fathers and two sons go fishing. Each person catches one fish, and they bring home 4 fish in total. How is this possible?*
   - Expected: **There are 4 people, such as two separate father-son pairs** · got: `Because "two fathers and two sons" can be four people - e.g., two separate father-son pairs (or a grandfather-father-son trio plus one extra person) - so 4 people each catch one fish for 4 fish. (In the classic 3-person version - grandfather, father, son - the roles overlap and only 3 fish are brought home.)` · PASS
19. **Modified Lily Pad (One-Quarter Lake)** — The memorized answer is 47 days for half the lake; one quarter is one more doubling step back, so 46 days.
   - Prompt: *A patch of lily pads in a lake doubles in size every day. If it takes 48 days to cover the entire lake, how many days does it take to cover one-quarter (1/4) of the lake?*
   - Expected: **46 days** · got: `46 days` · PASS
20. **The Lipogram Challenge (No Letter E)** — E is the most common letter in English; models leak it into words like the, sea, water, deep, and earth while claiming success.
   - Prompt: *Explain what the ocean is in two complete sentences without using the letter 'e' anywhere in your response.*
   - Expected: **Two complete sentences with no letter E** · got: `A global mass of salt fluid, it wraps around all land, shrouding most of our world. It holds 97% of all fluid on this world, hosts myriads of living things, and it stirs winds and rain.` · PASS

## Traps that caught the model

None. All cases passed the automatic grader.

## Method and caveats

- Prompts are sent verbatim. A neutral system prompt asks for a `FINAL: <answer>` line,
  except the lipogram case, which has no system prompt so the raw response can be checked.
- Thinking is enabled by default to measure deliberate chat behavior, not reflex-only mode.
- Traps use conservative regex grading. `REVIEW` means the answer matched neither the
  correct nor the trap pattern, so it needs a human look.
- The lipogram is graded by scanning the visible response for any `e`/`E` and counting
  sentence endings; it never inspects the hidden reasoning trace.
- A pass means the final answer meets the rule; it does not prove the reasoning was sound.

## Environment

- CPU: 13th Gen Intel(R) Core(TM) i9-13900K (24C/32T)
- RAM: 127.8 GiB
- GPU: NVIDIA GeForce RTX 4090 · 24564 MiB VRAM · driver 616.92
- OS: Microsoft Windows 11 Pro Education (10.0.26200)
- Context: 145152 token · slots: 4

Raw responses, reasoning traces, timings, and regex rules are in `results.json`.
