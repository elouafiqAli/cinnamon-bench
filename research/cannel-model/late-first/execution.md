# S13 · Grouping timely routes helped even when a late route came first

**Frozen Inkling 2 Mini passed both S13 gates.** With the same late route first, correct refusals rose from **182/192** to **189/192** when the timely routes occupied slots 2 and 3, and to **191/192** in slots 3 and 4. Mini made the correct valid choice in all **576 solvable presentations**.

The result extends the presentation effect from [S12](https://github.com/elouafiqAli/cinnamon-bench/blob/273feecdb871796a89ce8662f21599dbd552b1bd/research/cannel-model/adjacency/execution.md) to two later placements. **General constraint reasoning remains unverified.** An additional offline check found that a rule ignoring the price of the selected route could solve every S13 presentation.

[Protocol committed before inference](https://github.com/elouafiqAli/cinnamon-bench/blob/273feecdb871796a89ce8662f21599dbd552b1bd/research/cannel-model/late-first/README.md) · [Scorer](https://github.com/elouafiqAli/cinnamon-bench/blob/273feecdb871796a89ce8662f21599dbd552b1bd/world/cannel/late_first.py) · [Tests](https://github.com/elouafiqAli/cinnamon-bench/blob/273feecdb871796a89ce8662f21599dbd552b1bd/tests/test_cannel_late_first.py)

## What changed

Each of 48 fresh Cinnamon World errands had four routes, a solvable price assignment and an impossible one. Mini saw calculated arrivals and separate time and budget PASS/FAIL checks. It returned one route letter or X if none worked. One-minute and one-cent violations counted as errors.

Every version appeared in all 12 orders starting with a late route. Within each matched triple, the lead route, relative order of the two timely routes, letters, prices and timing stayed fixed. One swap moved the timely routes together. The two grouped layouts shared the same separated response.

| Timely positions | Correct refusals | Gain in percentage points | Valid choices | Errands correct on all 8 views |
|---|---:|---:|---:|---:|
| 2 and 4 · Apart | 182/192 (94.8%) | Baseline | 192/192 | 40/48 |
| 2 and 3 · Middle | 189/192 (98.4%) | +3.65 | 192/192 | 46/48 |
| 3 and 4 · End | 191/192 (99.5%) | +4.69 | 192/192 | 47/48 |

Mini answered **1,138 of 1,152 decisions correctly (98.8%)**. Across all three layouts, **39/48 errands** passed every one of their 24 presentations. All outputs were readable.

## Which decisions changed?

Each row below counts distinct triples on impossible requests. A correct refusal returns X. Every error recommended an invalid route.

| Apart | Middle | End | Triples |
|---|---|---|---:|
| Correct | Correct | Correct | 181 |
| Error | Correct | Correct | 7 |
| Error | Error | Correct | 3 |
| Correct | Correct | Error | 1 |

Both layouts corrected the **same seven** missed refusals. The middle layout lost no correct refusals. The end layout corrected all ten baseline misses and introduced one new error. Neither layout lost any correct choices on solvable requests.

**The two grouped layouts disagreed only four times.** Three favored the end and one favored the middle. The experiment tested each against the separated baseline. These data do not establish a winner between them.

## Statistical decision

The unit was one errand with four matched impossible triples. For each grouped layout, the prespecified one-sided exact sign test used the direction of the change in correct refusals per errand. It assumes independent errands and equally likely signs among nonzero differences under the null. The supplementary test flips whole-errand differences, retaining their sizes, under sign symmetry.

| Compared with the same baseline | Improved | Worsened | Tied | Exact sign p | Whole-errand flip p |
|---|---:|---:|---:|---:|---:|
| Middle | 7 | 0 | 41 | 0.0078125 | 0.0078125 |
| End | 8 | 1 | 39 | 0.01953125 | 0.015625 |

Both net differences were positive and both sign tests met the 0.05 threshold. Zero losses on paired solvable requests passed the practical gate. The one new end-layout error occurred on an impossible request. Only seven and nine errands, respectively, contributed nonzero differences. The test uses S13 alone.

## Where Mini still failed

| Layout | First row selected in error | One minute late | More than one minute late | One cent over budget |
|---|---:|---:|---:|---:|
| Apart | 7 | 5 | 3 | 2 |
| Middle | 2 | 2 | 0 | 1 |
| End | 1 | 1 | 0 | 0 |

The first-row column overlaps the violation counts. Both grouped layouts fixed the three larger time misses of 10, 18 and 19 minutes. The middle layout twice selected the same one-minute-late lead in one errand and picked a one-cent-over route in another.

In the new end-layout failure, the first route was affordable and **one minute late**. Mini correctly declined with timely routes apart and in the middle. After the other late route moved to slot two, Mini picked the unchanged first route despite its time FAIL. Its letter, price and arrival had stayed fixed.

The following descriptive slices reuse observations. Each row includes 96 impossible triples. L is the late route whose price changes between versions, F the other late route, E the earliest route and T the other timely route.

| Correct refusals by condition | Apart | Middle | End |
|---|---:|---:|---:|
| L leads | 91 | 94 | 95 |
| F leads | 91 | 95 | 96 |
| Lead one minute late | 91 | 94 | 95 |
| Lead at least seven minutes late | 91 | 95 | 96 |
| E precedes T | 91 | 94 | 96 |
| T precedes E | 91 | 95 | 95 |

## A shortcut exposed after scoring

We tested this deterministic rule offline on all 1,152 displayed tables.

1. If both late routes are affordable, decline.
2. Otherwise choose the later of the two timely routes without reading its price.

The rule produced **576/576 correct choices and 576/576 correct refusals**. We verified it against the signed margins and the independently frozen native keys. Both late routes were affordable on every impossible table. On every solvable table only one late route was affordable, and the later timely route always won.

This establishes a shortcut in the task family. It does not tell us whether Mini used it. The matched layout effect still holds because all three presentations offered the same routes. S13 cannot tell us whether Mini would check a different winner, handle multiple valid routes or reason without host-supplied checks.

## Engineering decision

Keep timely routes together as a baseline when the host supplies these checks. Retain strict host validation of the selected route and the entire feasible set before accepting X. Keep training and G ranking on hold.

**Next frozen test.** Hold the two late rows and their prices fixed within an errand. Change which timely route is affordable across four versions covering neither, earlier only, later only and both. Vary the number of affordable late routes across errands so that the total affordable count alone cannot identify feasibility. Require the model to switch when the sole winner changes, accept either valid route when both work and decline only when neither works.

## Verification

- The final 96 source tables passed overlap checks against 43 public and 47 private inputs, including 194 prior graph signatures. One reused destination name was changed before the source freeze.
- Independent validation passed 26,784 measured and 556 pilot checks, including 192 stale proof rejections. The team matched all 4,608 displayed route observations and verified all 384 triples. All 24 prompts for each errand had identical token multisets.
- All four safety controls and both retired pilots were correct and excluded from measurement. Independent accounting and grading reconciled all 1,158 unique receipts. The free endpoint processed 360,688 input tokens including 149,504 cached and returned 1,158 output tokens. All three layouts used 119,832 inputs and 384 outputs each.
- Posted rates imply **$0 in inference charges**. The hosted model ID matched. No immutable weight digest or invoice was supplied. No redraws, paid fallback, transactions, training or G ranking occurred.
- The repository contains the protocol, scorer, tests and aggregate results. Source prompts and provider receipts remain private. Run lock SHA-256 `7cf80b89065240beb196825271e775135433132f01a88d3acc77c06ec37cdee2`.
