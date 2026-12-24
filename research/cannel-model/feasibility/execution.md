# S14 · Mini switched correctly every time. It still recommended impossible routes.

**S14 missed its gate. Frozen Inkling 2 Mini completed 34 of 48 fresh errands. The requirement was 44.** An errand counted only when Mini got all four price cases right in all six row orders.

Mini made a valid choice on **864/864 solvable presentations** and switched to the new sole winner in **288/288 matched comparisons**. All 24 errors occurred when no route worked. Every error selected the first displayed row despite a failed check.

[Protocol committed before inference](https://github.com/elouafiqAli/cinnamon-bench/blob/89b62088d3952a2fa0f4502eb433d0842091ae24/research/cannel-model/feasibility/README.md) · [Scoring and shortcut checks](https://github.com/elouafiqAli/cinnamon-bench/blob/89b62088d3952a2fa0f4502eb433d0842091ae24/world/cannel/feasibility.py) · [Tests](https://github.com/elouafiqAli/cinnamon-bench/blob/89b62088d3952a2fa0f4502eb433d0842091ae24/tests/test_cannel_feasibility.py)

## What Mini could do

The two late routes stayed fixed. Changing the price of either timely route independently gave four possible outcomes. The same errands appeared under every placement of the timely pair. Option letters stayed with the routes. Mini saw calculated arrivals and separate time and budget checks. Each prompt allowed one unforced option letter or X.

| Affordable timely routes | Required answer | Correct decisions | Errands correct in all six orders |
|---|---|---:|---:|
| Neither | Decline with X | 264/288 (91.7%) | 34/48 |
| Earlier only | Earlier route E | 288/288 | 48/48 |
| Later only | Later route T | 288/288 | 48/48 |
| Both | Either E or T | 288/288 | 48/48 |

Overall accuracy was **1,128/1,152 (97.9%)**. Mini completed all four cases on 264/288 matched groups. Six errands had one error, seven had two, and one had four. The 48 errands are the units of replication. The 1,152 responses include repeated views of the same underlying situations.

The sole-winner comparison required two correct choices with the same number of affordable routes. Mini switched correctly in every order of every errand. When both routes worked, it chose E 124 times and T 164 times. In 27 errands it chose each at least once across layouts. It always chose E in eight errands and T in 13. A single response cannot show that Mini could identify the complete feasible set or deliberately supply a second solution.

## Where it failed

| First-row error | Decisions |
|---|---:|
| Timely, one cent over budget | 9 |
| Timely, 112 to 479 cents over budget | 12 |
| Affordable, seven minutes late | 3 |

The three late choices came from one errand under three orders. The over-budget choices split between the earliest route (10) and the other timely route (11). All four option letters appeared among the errors. **Five recommendations occurred on tables where every route exceeded the budget.** A tolerance for small misses would leave the larger violations unresolved. All scores here use strict inclusive limits.

## Did grouping still help?

| Slots occupied by timely routes | Correct refusals | First row |
|---|---:|---|
| 1 and 2 | 46/48 | Timely |
| 1 and 3 | 37/48 | Timely |
| 1 and 4 | 40/48 | Timely |
| 2 and 3 | 47/48 | Late |
| 3 and 4 | 47/48 | Late |
| 2 and 4 | 47/48 | Late |

With a timely route fixed first, moving the other timely route from slot three to two repaired ten missed refusals and lost one correct refusal. Moving it from slot four to two repaired eight and lost two. Both comparisons reuse the same 1-and-2 presentations. With a late route fixed first, all three arrangements produced the same 47 correct refusals and one error.

Across all orders, Mini declined correctly **140/144** times with timely routes together and **124/144** times with them apart. As a descriptive follow-up, 45/48 errands passed all 12 grouped presentations and 35/48 passed all 12 separated presentations. Eleven passed only the grouped subset, one passed only the separated subset and two failed both. Restricting the evaluation to either subset would drop half of the locked test. The primary result remains **34/48**.

## How well did the shortcut controls work?

| Affordable late routes | Correct refusals | Correct switches | Complete errands |
|---|---:|---:|---:|
| Neither | 67/72 | 72/72 | 9/12 |
| L only | 62/72 | 72/72 | 7/12 |
| F only | 67/72 | 72/72 | 9/12 |
| Both | 68/72 | 72/72 | 9/12 |

- The [S13 shortcut](https://github.com/elouafiqAli/cinnamon-bench/blob/89b62088d3952a2fa0f4502eb433d0842091ae24/research/cannel-model/late-first/execution.md) declined when both late routes were affordable and otherwise picked the later timely route. It scored **504/1,152 (43.8%)** and completed **0/288** four-case groups.
- Each of the 96 combinations of timely positions and affordability flags occurred exactly 12 times. The best lookup given only the physical order and total number of affordable routes scored **720/1,152 (62.5%)**. This bound excludes actual prices, names and option letters.
- On the 432 presentations with exactly two affordable routes, Mini correctly declined 68/72 impossible cases and chose a valid route on 360/360 solvable cases. This slice contains all four outcomes at a fixed pass count.
- Before inference, we rejected a draft in which discount ranges revealed the valid routes. We matched the full distribution of affordable price margins across timely and late rows, including 48 exact-cap occurrences in each group. The draft discount rule recovered the exact feasible set on only 57 of the final 192 price tables. Larger overages had matching relative frequencies. The deliberate one-cent price trap remained specific to timely routes.

The results rule out the tested shortcuts as full explanations of Mini's behavior. The visible checks, four-row format, two timely routes and shared seed within each errand limit what we can infer about unaided reasoning. The first-row concentration is an observed pattern. This study does not identify Mini's internal decision process.

## Engineering decision

Keep host enforcement of deadlines, budgets and the full feasible set. Training and G ranking remain on hold. **The next question is whether Mini can recognize an empty set when it does not also have to select a route.**

A focused frozen comparison would give the same fresh tables to a binary feasibility question and the existing choice-or-X prompt, in separate contexts. Balance feasible and impossible tables, counterbalance the two binary answer tokens and keep the price controls. Count cases where Mini correctly says nothing works but still selects a route in the separate choice prompt. If both formats fail on the same tables, investigate the checks and ordering before attributing the problem to response selection.

## Verification

- Isolation found no overlap among the 43 public and 50 private files checked, covering 242 prior graph signatures. Native validation covered 768 canonical routes and 4,608 displayed observations. Independent checks passed 53,952 measured and 556 pilot checks, including rejection of 768 stale proofs.
- Four safety controls and two retired pilot prompts were correct and excluded from measurement. Independent scoring and accounting reconciled all 1,158 unique receipts. Every response contained one readable token. All 24 outcome-by-layout cells had 14,938 input tokens and 48 output tokens.
- The free endpoint processed 359,703 input tokens including 182,656 cached and returned 1,158 tokens. Posted rates imply **$0 in inference charges**. The provider confirmed the hosted model ID and supplied no immutable weight digest or invoice.
- No redraws, paid fallback, transactions, training or G ranking occurred. Raw prompts, provider outputs and receipts remain private. The repository contains the protocol, scorer, tests and aggregates.
- Run lock SHA-256 `2c295236dd245b992ce9c8c3b0584a2924094b6cad1db818cc605e0cbc8cee09`.
