# S11 · Swapping the two timely routes changed which errors Mini made

**S11 did not meet the prespecified replication criterion.** On impossible tables, frozen Inkling 2 Mini chose the earliest over-budget route in **6/72** presentations when it appeared first and **0/72** after swapping it with the other timely route. Three errands accounted for the entire difference. Correct declines rose by just two, from **65/72 to 67/72**.

[Protocol committed before inference](https://github.com/elouafiqAli/cinnamon-bench/blob/dc847a80131adf875937f26b8fac6fa393f8f5aa/research/cannel-model/transposition/README.md) · [Matched scorer](https://github.com/elouafiqAli/cinnamon-bench/blob/dc847a80131adf875937f26b8fac6fa393f8f5aa/world/cannel/transposition.py) · [Tests](https://github.com/elouafiqAli/cinnamon-bench/blob/dc847a80131adf875937f26b8fac6fa393f8f5aa/tests/test_cannel_transposition.py)

## What changed in the 72 matched swaps?

Both timely routes showed **time PASS** and **budget FAIL**. Mini saw the same row-by-row sequence of checks on both sides. Only the two timely rows exchanged positions. Each carried its own letter, price, schedule and name. The two late routes stayed fixed.

| With earliest first | After the exchange | Pairs |
|---|---|---:|
| Correct decline | Correct decline | 61 |
| Earliest route | Correct decline | 5 |
| Late route | Correct decline | 1 |
| Correct decline | Other timely route | 4 |
| Earliest route | Other timely route | 1 |

The exchange corrected six decisions, introduced four errors and changed one wrong recommendation into another. In that last case Mini followed whichever timely route appeared first. The two choices were both over budget.

When the two timely routes occupied the first two slots, **all 24 pairs** received two correct declines. With the second timely route in slot three, the exchange corrected four decisions and lost two. With it in slot four, the exchange corrected two, lost two and changed one wrong choice into another.

## Did reversing the two remaining rows matter?

Yes. Keep the two timely routes fixed and reverse only the late routes. Mini changed its decision on **3/36** impossible comparisons with the earliest route first and **5/36** with the other timely route first. No valid choice changed.

For each errand and each of the three exchange destinations, there are four presentations. Either timely route can lead, and the late rows can appear in either order. Across those 36 groups, Mini declined all four times in 27. In one group the timely swap changed the earliest selection to X under both late-row orders. In the other eight, changing the lead and changing the late-row order each affected at least one decision. This is why a simple rule to demote the earliest route is unreliable.

The table shows decisions changed by reversing only the other two rows, including the secondary swaps with late routes. Each row uses overlapping presentations.

| Route exchanged with earliest | Earliest leads | Partner leads |
|---|---:|---:|
| Other timely | 3/36 | 5/36 |
| Late swap partner | 5/36 | 2/36 |
| Other late | 5/36 | 0/36 |

## All 576 measured decisions

| First displayed route | Earliest picked when impossible | First row picked when impossible | Correct declines | Correct valid choices |
|---|---:|---:|---:|---:|
| Earliest | 6/72 | 6/72 | 65/72 | 72/72 |
| Other timely | 0/72 | 5/72 | 67/72 | 72/72 |
| Late swap partner | 0/72 | 2/72 | 70/72 | 72/72 |
| Other late | 0/72 | 0/72 | 72/72 | 72/72 |

Mini selected the sole valid route on **288/288** solvable presentations and declined **274/288** impossible ones. Overall accuracy was **562/576 (97.6%)**. Only **5/12 errands** passed all 48 presentations. All outputs were readable.

**13 of 14 errors selected the first row.** Eleven recommendations violated the price limit and three were late. The only selection outside the first row was a late route in slot four. The earliest route was never selected outside slot one. Four of its six selections came from one errand where it exceeded the cap by $1.94. The other two exceeded the cap by one cent.

The price split below counts selections of the earliest route on impossible requests. Each price group contains six different errands.

| Earliest price | Earliest leads | Other timely route leads | Either late route leads |
|---|---:|---:|---:|
| 1¢ over | 2/36 | 0/36 | 0/72 |
| ≥50¢ over | 4/36 | 0/36 | 0/72 |

## Statistical decision

The primary difference was **+8.3 percentage points** in earliest-route selections when first. Each errand supplied six matched swaps. Three errands had positive differences of four, one and one. Nine tied and none favored the reverse direction. The one-sided exact sign test gave **p = 0.125**. Flipping the signs of whole errand differences gave the same tail probability, 512/4,096. Just three non-tied errands cannot reach the locked 0.05 threshold even with unanimous direction.

The pattern points in the same direction as S10, but the evidence is too sparse to establish a general earliest-route effect in this test. The first-row concentration is descriptive. The test moved two rows together and sampled one response per view, with a common seed within each errand.

## Exploratory finding after scoring

**All 14 mistakes occurred when at least one late row separated the two timely routes.** In S11, the model correctly declined all 144 impossible presentations with adjacent timely rows. The other 144 had 130 correct declines. Seven different errands contributed mistakes. We then re-scored the same grouping on archived impossible presentations from [S9](https://github.com/elouafiqAli/cinnamon-bench/blob/dc847a80131adf875937f26b8fac6fa393f8f5aa/research/cannel-model/price-swap/execution.md) and [S10](https://github.com/elouafiqAli/cinnamon-bench/blob/dc847a80131adf875937f26b8fac6fa393f8f5aa/research/cannel-model/position/execution.md), using only the explicit-check format.

| Impossible tables with explicit checks | Timely rows adjacent | Timely rows separated | Errands with both arrangements |
|---|---:|---:|---:|
| S9 | 23/24 | 19/24 | 0 |
| S10 | 96/96 | 85/96 | 8 |
| S11 | 144/144 | 130/144 | 12 |

These are retrospective breakdowns. S9 includes a counterexample with adjacent timely rows. Its two groups contain different errands, and S10 rotated rows and letters. The three studies should not be pooled as independent validation. The next focused test would hold the first route and every letter fixed, then place the second timely route adjacent or separated by exchanging it with a late route on new errands.

**Keep the host responsible for enforcing both constraints.** A display change can replace one invalid selection with another. Decline only when the complete feasible set is empty. Training and G ranking remain on hold.

## Evidence

- Twelve fresh Cinnamon World errands each had one solvable and one impossible table. Every table appeared in all 24 orders. All 48 views in an errand shared an identical token multiset. Option letters stayed attached to physical routes. A draft location triggered an unrelated clarification and was reworded before the source freeze.
- Independent World replay passed 6,696 measured and 556 pilot checks. All 48 stale cross-version proofs were rejected. The verifier matched all 2,304 displayed route observations. Isolation found no overlap in the earlier inputs checked.
- Mini answered four safety controls and two retired pilot prompts correctly. These were excluded from measurement. Independent accounting and grading reconciled all 582 receipts. The free endpoint processed 180,513 input tokens including 80,384 cached, with 582 output tokens. Posted rates imply $0 in inference charges.
- There were no redraws, transactions, training calls or G ranking. The hosted model ID matched. The provider did not supply an immutable weight digest. Inputs, provider generations and receipts remain private.
- Run lock SHA-256 `dc462012561d9c5f92f56c9d2b99453d984d9eb6bde7f146c624b83af770de16`.
