# S7 · When the last valid route disappears, Mini often chooses another invalid route

**Frozen Inkling 2 Mini selected the correct route in 64/64 feasible decisions, but declined only 69/128 impossible requests.** On 49 of its 59 errors, Mini chose a competitor whose price and schedule had never changed. A one-cent or one-minute violation accounted for 53 of the 59 errors.

[Pre-inference protocol](https://github.com/elouafiqAli/cinnamon-bench/blob/d1e4cb46048c152a4a655b5edd4b90671d52a48a/research/cannel-model/constraint-matrix/README.md) · [Scorer](../../../world/cannel/matrix.py) · [Tests](../../../tests/test_cannel_matrix.py)

## Decisions correct out of 16

We held the other three routes constant and changed the price and ride duration of the only route that could work. Every version displayed calculated arrivals. The first two columns of the first two rows require selecting the route. All other cells require X.

| Arrival | 1¢ under | At budget | 1¢ over |
|---|---:|---:|---:|
| 5 minutes early | 16/16 | 16/16 | 6/16 |
| On deadline | 16/16 | 16/16 | 9/16 |
| 1 minute late | 10/16 | 10/16 | 10/16 |
| 10 minutes late | 7/16 | 8/16 | 9/16 |

The overall score was 133/192 (69.3%). Always declining would score 128/192. Requiring both exact equalities would score 144/192 while missing 48 viable decisions. Neither shortcut passed a whole errand. Mini passed all 12 versions for **2/16 errands** and all four primary boundary pairs for **3/16**.

## Which changes did Mini handle?

A complete pair requires both decisions to be correct in separate contexts. Each comparison starts with a feasible route. Mini preserved the correct choice on all 32 harmless time changes and all 32 harmless price changes.

| Change that invalidates the route | Both correct | Same route still selected | Switched to an invalid competitor |
|---|---:|---:|---:|
| Deadline to one minute late | 20/32 | 1 | 11 |
| Budget to one cent over | 15/32 | 8 | 9 |
| Deadline to ten minutes late | 15/32 | 1 | 16 |

**One minute late.** Ten of the twelve mistakes were switches to a timely but unaffordable competitor. Just one repeated the newly late route. Increasing lateness to ten minutes did not improve the complete-pair score.

**One cent over.** Eight of the seventeen errors kept the newly expensive route. The other nine chose a competitor, six late and three over budget.

**Same starting point.** At the exact deadline and budget all 16 starting decisions were correct. Seven errands passed both one-unit changes, three only the time change, two only the price change and four neither. This overlap and the different formats of the edits limit any claim about a general difference between price and time reasoning.

## How close were the wrong routes?

| Violation on the selected route | Errors | Exactly one unit over |
|---|---:|---:|
| Timely but over budget | 39 | 36 by one cent |
| Affordable but late | 20 | 17 by one minute |
| Both limits | 0 | — |

All outputs were readable. As an exploratory check, among the four rows offered on each of the 59 missed versions, 104/236 (44.1%) violated exactly one limit by one unit. Those rows accounted for 53/59 (89.8%) selected errors. This comparison describes which routes attracted errors in this panel. It does not isolate the effect of changing a competitor's margin.

## Decision

**Keep both limits enforced by the host.** The next representation test should measure correct declines and preserved valid choices separately. Compare calculated arrivals against explicit signed margins and per-route checks, using fresh errands with competing routes just outside the limits. Vary those competitors within the same errand and include new margins to test generalization. The current run supplies no evidence of learning, demonstration quality or G ranking.

## Evidence

- The initial build found a word that triggered a party-size clarification in the simulator. The team reworded the errand before measurement and rebuilt all evidence. The final generator replayed 776 paths including the pilot and rejected 3,104 corruptions. No measured overlaps were found in the checked prior inputs.
- Independent timetable and host checks passed 55,296 measured and 556 development tests. All 12 versions within each errand matched on prompt length. Duration and arrival changed together on time edits. Price edits changed the price field alone.
- Four safety checks and both retired pilot decisions passed. The frozen free endpoint returned 198 tokens in 198 requests including the controls. Independent audits reconciled every prompt, grade and receipt. There were no redraws, transactions, paid calls or training updates. The hosted model ID matched, with no immutable hosted weight digest available.
- Run lock SHA-256 `1e38410bdd4634270696005c37e479a8740adaad4c5b29567119867c0575df11`. Task inputs, generations and receipts remain outside Git. Use `bash scripts/check_cannel.sh` for offline scoring checks.
