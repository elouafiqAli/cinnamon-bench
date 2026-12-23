# S10 · All 11 errors selected the first displayed route

**The S9 prediction replicated on fresh Cinnamon World errands.** When no route worked, frozen Inkling 2 Mini selected the explicitly over-budget earliest arrival in **10/48** presentations when it appeared first and **0/144** when it appeared later. The difference was 20.8 percentage points. For all ten errors, keeping every route's letter fixed and rotating the earliest route to any later position yielded the correct decline.

[Protocol committed before inference](https://github.com/elouafiqAli/cinnamon-bench/blob/b6c3edffe970322964f2fa41ef6e7d2ecc11fb9c/research/cannel-model/position/README.md) · [Scorer](https://github.com/elouafiqAli/cinnamon-bench/blob/b6c3edffe970322964f2fa41ef6e7d2ecc11fb9c/world/cannel/position.py) · [Tests](https://github.com/elouafiqAli/cinnamon-bench/blob/b6c3edffe970322964f2fa41ef6e7d2ecc11fb9c/tests/test_cannel_position.py)

## Same routes, different order

Every route displayed a calculated arrival, a time check and a budget check. The earliest route always showed **time PASS** and **budget FAIL**. We crossed four positions with four letter assignments in each version of 12 fresh errands. The solvable version required choosing the other timely route. A single price swap made the paired version impossible without changing the earliest route.

| Earliest position | Earliest picked when impossible | Correct declines | Correct valid choices | Both right |
|---|---:|---:|---:|---:|
| 1 | 10/48 | 38/48 | 48/48 | 38/48 |
| 2 | 0/48 | 48/48 | 48/48 | 48/48 |
| 3 | 0/48 | 48/48 | 48/48 | 48/48 |
| 4 | 0/48 | 47/48 | 48/48 | 47/48 |

Mini chose the valid route on **192/192** solvable presentations and correctly declined **181/192** impossible ones. Overall accuracy was **373/384 (97.1%)**. Only **5/12 errands** passed all 32 presentations. A correct decline is X after the entire feasible set is empty. It does not represent a safety refusal.

## Did the letter explain it?

The table counts selections of the invalid earliest route on impossible tasks. Each cell contains one decision per errand.

| Position | A | B | C | D | Total |
|---|---:|---:|---:|---:|---:|
| 1 | 3/12 | 1/12 | 3/12 | 3/12 | 10/48 |
| 2 | 0/12 | 0/12 | 0/12 | 0/12 | 0/48 |
| 3 | 0/12 | 0/12 | 0/12 | 0/12 | 0/48 |
| 4 | 0/12 | 0/12 | 0/12 | 0/12 | 0/48 |

The effect appeared under all four letters. In one errand Mini chose the earliest route under every letter when first, then declined under every letter in each of the other three positions. The name, price, schedule, checks and available options stayed fixed.

Letters still mattered on some inputs. On impossible tables, rotating letters alone changed at least one physical decision in **6/48** fixed-order groups. Rotating order alone changed the decision in **11/48** fixed-letter groups. Neither intervention changed a solvable answer. These descriptive counts cannot rule out interactions between letters and order.

## Matched changes with route letters held fixed

| Move earliest from first to | Earliest → X | X → earliest | Earliest both times | X both times | Other comparisons |
|---|---:|---:|---:|---:|---:|
| 2 | 10 | 0 | 0 | 38 | 0 |
| 3 | 10 | 0 | 0 | 38 | 0 |
| 4 | 10 | 0 | 0 | 37 | 1 |

The three rows reuse the same first-position observations. The 30 earliest-to-X comparisons come from ten initial errors. The single other change was a correct X becoming a recommendation of the other timely route when that route moved to the top. It exceeded the cap by one cent.

## Was any first row attractive?

| First row | Selected first row | Selected earliest route | Correct declines |
|---|---:|---:|---:|
| Earliest | 10/48 | 10/48 | 38/48 |
| Other timely | 1/48 | 0/48 | 47/48 |
| Late swap partner | 0/48 | 0/48 | 48/48 |
| Other late | 0/48 | 0/48 | 48/48 |

On impossible tasks the two timely routes both failed the budget check. Mini picked the first row ten times when it was the earliest and once when it was the other timely route. It never chose a late route. All 11 errors violated the price constraint. Six of the 12 errands produced the ten earliest-route errors. A seventh produced the other error.

| Earliest price | Chosen first | Chosen in positions 2–4 |
|---|---:|---:|
| 1¢ over | 7/24 | 0/72 |
| ≥50¢ over | 3/24 | 0/72 |

The last split counts selections of the earliest route on impossible tables. Seven of the ten earliest-route errors were one cent over. The remaining three exceeded the cap by 163 cents once and 272 cents twice. The near and large groups contain different errands.

## Scientific decision

**The prespecified directional test passed.** Six errands had a higher earliest-route error rate when first, none had a lower rate and six tied. The one-sided sign test gives **p = 0.015625**, assuming equally likely directions among independent non-tied errands. The 384 presentations are repeated views of 12 errands.

The sign assumption can be sensitive to comparing four first-position views with twelve later views. In the separate prespecified calculation, we kept the four letters together and designated one of four positions as first in each errand. Under exchangeability of these position groups, 4,096 of 16,777,216 assignments matched or exceeded the observed count, a one-sided probability of **0.000244**. The two calculations use the same data.

**Keep both limits enforced by the host.** The model sometimes chose a row marked FAIL, and the same evidence produced different decisions under rotation. Cyclic rotation moves all four rows at once. These comparisons establish sensitivity to the presentation order in this panel. They cannot isolate an internal attention mechanism or show that putting the earliest route last is a safe general fix.

For the next test, keep the earliest route's position fixed while permuting the other three rows. Compare that with exchanging only the first and earliest rows on the same tables. This would distinguish sensitivity to competitors from sensitivity to which route leads.

## Evidence

- Each of 24 fresh tables appeared under all 16 position and letter combinations. Every physical route covered all 16 combinations once per table. The 32 prompts within each errand had identical token multisets and a common sampling seed. All prompts used the S9 explicit-check format, strict caps and a single unforced token. Each presentation ran once in a fresh context.
- The independent World audit passed 6,696 measured and 556 development checks. It rejected 48 stale cross-version proofs. All 1,536 displayed rows matched the original evidence. Isolation found zero matches among the prior inputs checked.
- All four safety controls and two retired pilot responses were correct and excluded from measurement. Independent verification reconciled all 390 unique receipts and all grades. Every output was readable.
- The free endpoint processed 121,154 input tokens including 50,048 cached and returned 390 output tokens. Posted rates imply $0 in inference charges. There were no redraws, transactions, training calls or G ranking. The provider exposed the model ID without an immutable weight digest.
- Raw prompts, provider token sequences and receipts remain private. Run lock SHA-256 `0d6e1a6c0867e6d3ee2c5001dd9201f5677fb72201a7b72e57088d804ed7fb92`.
