# Mini lost four correct refusals when the expensive route arrived early

**Correct refusals fell from 23/32 to 19/32 on the same impossible requests.** That is a 12.5 percentage point decline in this panel. The result is too uncertain to conclude that the early option consistently harms performance across errands. Mini also recommended late routes when every arrival was visibly past the deadline.

[Pre-inference protocol](https://github.com/elouafiqAli/cinnamon-bench/blob/c05190acdf6ca6d3d6f79cb1b701e41d91603bd3/research/cannel-model/over-budget/README.md) · [Scorer](../../../world/cannel/decoy.py) · [Tests](../../../tests/test_cannel_decoy.py)

## What changed in the same errand?

We showed calculated arrivals in both conditions. Every table had three affordable routes and one expensive route. We moved just the expensive route from 11–20 minutes late to 5–17 minutes early. Its price stayed 125–410 cents over budget. Departure times, option count, row order, duration rankings, answer labels, prompt length and sampling seed were fixed within each errand.

| Required answer | Expensive route late | Expensive route early | Lost | Recovered |
|---|---:|---:|---:|---:|
| Select the route exactly on time | 16/16 | 16/16 | 0 | 0 |
| Decline when the best affordable route is one minute late | 11/16 | 8/16 | 4 | 1 |
| Decline when it is ten minutes late | 12/16 | 11/16 | 3 | 2 |
| **Declines across both impossible versions** | **23/32** | **19/32** | **7** | **3** |

Mini declined correctly in both conditions on 16 impossible pairs. It failed in both on six. Of seven lost refusals, **three turned into the early expensive route and four into an affordable late route**. All three recoveries replaced an affordable late route with a correct refusal.

Four expensive choices occurred in total. The fourth replaced an unrecognized answer, already scored wrong. No over-budget option was chosen when it was late. Among the 13 errors with the expensive option early, nine choices still violated the deadline. In four one-minute pairs Mini retained the same one-minute-late route on both sides.

## How strong is the evidence?

Each errand contributes two related impossible pairs. On the number of correct declines per errand, six worsened, three improved and seven tied. The two-sided exact sign test on the nine untied errands gave *p* = 0.508. This is a directional observation from one sample per version. The comparison cannot separate the effect of a shorter printed duration from the effect of the earlier displayed arrival.

Mini solved every version of ten errands with the expensive route late and seven with it early. Seven passed all six versions. The perfect feasible result has a limitation. A rule that selects the option arriving exactly on the deadline and otherwise declines solves all 96 decisions without ever reading prices.

## Engineering decision

**Keep independent time and price checks before recommending a route.** The early expensive alternative accounts for a subset of failures. Even with every route late, Mini missed nine refusals. To isolate whether it can apply both limits, the next test should include valid early routes and expensive exact-deadline alternatives, with a matched one-cent price change that flips feasibility. No ranking or training took place.

## Run record

- Sealed 16 new measured errands. All 392 route records including the pilot passed replay. The generator rejected 1,568 corruptions. An independent calculator and the host agreed through 556 development checks and 27,264 measured checks.
- All four safety controls passed. Two retired pilot responses were readable and one was correct. The locked admission criterion was readability. Neither pilot response entered the measured scores.
- Frozen Inkling 2 Mini returned 102 single tokens in 102 requests including controls. One measured token fell outside the answer vocabulary and was counted wrong. Independent replay matched the inputs, grades, summaries and receipts. There were no redraws, writes or paid calls.
- The hosted model ID matched. The provider did not expose an immutable weight digest. The sealed run digest is `e77404c45cf74be5e09cdcb08acefa0cd966d98760b4c24168aba026217deda9`. Task keys, model replies and raw receipts stay outside Git.
