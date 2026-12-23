# S9 · Does frozen Mini use both constraints on the same route?

In [S8](../representation/execution.md), explicit checks gave Mini 20/20 on tables with two time passes and two budget passes. Solvable and impossible tables in that subset came from different errands. S9 keeps those counts fixed **within each errand** and changes only which route owns which price.

## The test

Use 24 fresh Cinnamon World errands with four authorized, in-stock routes each. Two arrive by the deadline. Two prices fit the budget. Limits are inclusive. Mini sees each version in a separate context and must choose one valid route or X if none works.

The following illustration uses a budget of 1,000 cents. Row order and route codes vary across errands. Mini never sees side labels or any of the other versions.

| Fixed schedule | a | b | c | d |
|---|---:|---:|---:|---:|
| First timely route | **900** | 1,001 | 1,150 | 1,150 |
| Second timely route | 1,150 | 1,150 | **900** | 1,001 |
| Late route that trades prices | 1,001 | 900 | 1,001 | 900 |
| Other late route | 990 | 990 | 990 | 990 |
| Required response | First timely route | X | Second timely route | X |

Every column contains the same four prices. Each comparison exchanges exactly two prices.

- **Choice to decline, 48 pairs.** In a → b and c → d, the only valid price on a timely row moves to a late row. Require the right route and X.
- **Change of choice, 24 pairs.** In a → c, the timely routes trade prices. Require both different correct selections.
- **Stable decline, 24 pairs.** In b → d, the two timely routes trade unaffordable prices. Require X both times.

The arrows describe comparisons during scoring. Contexts are separate and order is shuffled. Each observation participates in two comparisons.

## Locked decision rule

**Primary endpoint · complete errands with explicit checks.** Count a success only for all four correct responses. Define strong performance on this panel as at least 22/24 complete errands, the smallest whole count above 90%. Reserve perfect performance for 24/24. This is an engineering criterion. The 24 errands are the units of replication. Report descriptive outcomes and all failed pairs without dropping failed starts.

Use the same two S8 presentations, the same instructions and one sampled letter per table. A shows departure, duration, price and calculated arrival. C adds separate time and budget PASS/FAIL fields on each row. It gives no combined verdict. C uses 24 additional native input tokens per table. We omit the signed-margin format to spend the 192 measured decisions on more matched errands.

Compare C against A on the same 96 tables. Report gains and losses for valid choices, correct declines, all three pair types and complete errands. The separate S8 improvement rule requires a net increase in correct declines and zero losses of previously correct valid choices. No tolerance enters the inputs or scoring.

## What the design controls

- Each format uses identical token counts **and the same multiset of token IDs** across the four versions of an errand. The request, schedule, prices as a set, row identities, order, codes and duration ranks stay fixed. Only price ownership and the corresponding budget checks can change.
- All 24 role permutations occur once each by display position, option letter and duration rank. Each of the 24 price orderings occurs twice among feasible and twice among impossible tables for each of those three orderings. The winning price is cheapest in half the errands and second cheapest in half.
- Every errand includes one price exactly one cent over budget and one arrival exactly one minute late. The other miss is at least 50 cents or seven minutes over its limit. For the two routes that trade the viable price, cross the size of the price miss, size of the timing miss and winning price rank, three errands per combination. Report errors against the actual selected row.
- A pilot design let the third-cheapest route's lateness predict feasibility perfectly. We varied which high price moves before inference. That rule now classifies 72/96 feasibility labels and cannot choose a route by itself. Always declining scores 48/96 decisions and zero complete errands. Ignoring equality scores 75/96 decisions and nine complete errands. The deterministic inclusive check scores 96/96.
- With exactly two passes in each column, a row failing both tests implies that another row passes both. Relative ranks can also substitute for arithmetic. Strong performance shows sensitivity to which facts go together under these conditions. It cannot identify Mini's internal algorithm or establish unaided arithmetic or learning.

## Admission gates

Require fresh measured inputs, independent timetable answers sealed before native replay, rejection of corrupted and stale evidence, verified swaps, tokenization checks, balanced assignments and offline scorer tests. Require four correct new safety controls, then four readable choices on a separate retired development pair under A and C. Keep all pilot errors outside measurement. An unrecognized measured letter fails. Stop on a technical fault, incomplete receipt or critical incident.

Use frozen Inkling 2 Mini on the free endpoint with temperature 0.8, top-p 1, no top-k limit, one unforced native token and a shared seed for all eight contexts of each errand. Lock 200 requests including controls with zero provider charge allowed. No retries, examples, feedback, paid fallback, transactions, training or G ranking.

| Commitment before sampling | SHA-256 |
|---|---|
| Protocol | `e68e81c7d1f861f37c473d9d447040485f14288d2f355f606c472c12be42d587` |
| Inventory | `2a1a1e834116009609a3c2f09268e7cd5c9bac59fa7e8fb776277fd96ec5db37` |
| Measured worlds | `e0389932a3f4f9b2dafcb47af89f6b29037d2d709658df6616e324fe100cab4b` |
| Independent answers | `51e9035c0674918e1ee1379ef7f231dd09b123a4fae4b2708a7d7146451c35db` |

[Scorer and swap checks](../../../world/cannel/price_swap.py) · [Tests](../../../tests/test_cannel_price_swap.py) · Run `bash scripts/check_cannel.sh` for offline verification.
