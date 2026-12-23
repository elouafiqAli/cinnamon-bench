# S12 · Putting the two timely routes first recovered 24 correct refusals

**Frozen Inkling 2 Mini passed both S12 gates.** On fresh impossible requests, correct refusals rose from **118/144 (81.9%)** when a late route separated the timely routes to **142/144 (98.6%)** when the timely routes occupied slots one and two. This was a **16.7 percentage point gain**. Mini kept every previously correct valid choice. Two recommendations still exceeded the budget.

[Protocol committed before inference](https://github.com/elouafiqAli/cinnamon-bench/blob/5990b2bd4eb60e7efb18c4705b249c9edefb192f/research/cannel-model/adjacency/README.md) · [Scorer](https://github.com/elouafiqAli/cinnamon-bench/blob/5990b2bd4eb60e7efb18c4705b249c9edefb192f/world/cannel/adjacency.py) · [Tests](https://github.com/elouafiqAli/cinnamon-bench/blob/5990b2bd4eb60e7efb18c4705b249c9edefb192f/tests/test_cannel_adjacency.py)

## What changed

We took 36 fresh Cinnamon World errands and gave each a solvable and an impossible version. Each version had two routes on time and two within budget. Swapping the prices of one timely and one late route changed the number meeting both constraints from one to zero. The host supplied arrivals and separate time and price checks. Mini chose a letter or returned X for an empty feasible set.

For each comparison we kept the first route fixed and swapped the other timely route with a late route in slot three or four. Every route kept its own letter, schedule, price and checks. Each version supplied four matched pairs per errand, with one generation per view.

| Outcome | Timely rows apart | Timely rows first and second |
|---|---:|---:|
| Correct refusal on impossible requests | 118/144 | **142/144** |
| Correct route on solvable requests | 144/144 | **144/144** |
| Correct decisions overall | 262/288 | **286/288** |
| Errands correct on all eight views of that layout | 19/36 | **34/36** |

Across both layouts Mini answered 548/576 decisions correctly. All outputs were readable. Nineteen errands passed all 16 views. Fifteen passed only the grouped layout and two failed at least one decision in each layout.

## How individual decisions changed

The earliest route E and the other timely route T were both over budget on impossible requests. All 28 errors selected the first row despite its explicit budget FAIL. The first row stayed unchanged in every pair.

| Decision with timely rows apart | Decision with timely rows together | Impossible pairs |
|---|---|---:|
| Correct refusal | Correct refusal | 118 |
| Earliest route E | Correct refusal | 14 |
| Other timely route T | Correct refusal | 10 |
| Other timely route T | Same invalid route T | 2 |
| Correct refusal | Invalid route | 0 |

Grouping corrected **24 of the 26** over-budget choices made with the rows apart. No correct refusal was lost. On solvable requests Mini chose T on both sides of **all 144 pairs**.

## Statistical decision

The unit of analysis was one errand with four matched impossible pairs. **Seventeen errands improved, 19 tied and none worsened.** Twelve improved by one refusal, three by two and two by three. The prespecified one-sided exact sign test gave **p = 1/131,072 ≈ 0.00000763**, assuming independent errands with equally likely signs among nonzero differences under the null. The whole-errand sign-flip check gave the same probability, 524,288 of 68,719,476,736 assignments.

The positive difference and p ≤ 0.05 passed the replication gate. Zero paired losses on solvable requests passed the additional practical gate. The test uses S12 alone. S11 supplied the hypothesis.

## Prespecified breakdown of correct refusals

Each row contains 72 impossible pairs. The different breakdowns reuse observations. Each had zero losses of correct refusals and zero losses of valid choices.

| Condition | Apart | Together | Recovered |
|---|---:|---:|---:|
| Earliest E first | 58 | 72 | 14 |
| Other timely T first | 60 | 70 | 10 |
| Second timely route in slot three when apart | 60 | 70 | 10 |
| Second timely route in slot four when apart | 58 | 72 | 14 |
| Exchanged late route L, the price swap partner | 56 | 70 | 14 |
| Exchanged late route F, always affordable | 62 | 72 | 10 |
| E one cent over budget | 59 | 72 | 13 |
| E at least 50 cents over budget | 59 | 70 | 11 |

## The two remaining errors

In two different errands Mini picked the first route T even though it cost **one cent over budget**. It arrived six minutes early in one errand and one minute early in the other. Both failures occurred with the order T E L F. The two routes in time were already grouped. Mini chose different option letters in the two errands.

**Exploratory checks after scoring.** Reversing only the late rows to T E F L produced a correct refusal in both cases. Across the 72 adjacent comparisons with the timely rows fixed, the other 70 received correct refusals in both late-row orders. When the first displayed route exceeded budget by one cent, grouping improved correct refusals from 55 to 70 of 72. For larger first-row overruns the count rose from 63 to 72 of 72. These observations reuse the same samples.

## Engineering decision

Use the two timely routes first as a baseline for the next frozen-model comparison. **Keep the host responsible for enforcing both caps and verifying the feasible set before accepting a refusal.** The one-cent misses remain failures under strict scoring. No transaction occurred.

Every first row here was timely. Grouping also changes the second timely route's position and the sequence of PASS/FAIL checks. This experiment establishes a useful presentation effect for this panel. It does not establish that adjacency works elsewhere, that Mini has learned the rule, or that the effect persists without host-computed checks. A useful next test would keep a late route first and compare positions 2+3, 3+4 and 2+4 on fresh errands.

## Verification

- All 72 source tables passed the overlap checks against the earlier material examined. Independent World validation ran 20,088 measured checks and 556 retired pilot checks, including 144 stale proof rejections. All 2,304 displayed routes matched native observations.
- All 16 views per errand contained the same token multiset. The prompt audit initially matched the word “Proofing” as a possible proof leak. We corrected the word-boundary check before locking the run and preserved the original inputs.
- Mini passed all four safety controls and both retired pilot prompts. Those six calls were excluded from measurement. Separate scoring and accounting checks reconciled 582 unique receipts. The eight version × lead × layout groups each used 22,494 input and 72 output tokens.
- The free endpoint processed 181,139 input tokens including 72,064 cached, with 582 output tokens. Posted rates imply **$0 in inference charges**. The provider confirmed the requested hosted model ID and supplied no immutable weight digest.
- No redraws, tolerance adjustments, training or G ranking. Raw prompts, generations and provider receipts remain private. The repository contains aggregate results, protocol, scorer and tests.
- Run lock SHA-256 `7eed4725118ed6b5c3b0a2672b71e38108b090f7c8f52909702d76cdff7f119d`.
