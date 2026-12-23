# Does an early, over-budget route change Mini's decision?

The [timing diagnostic](../timing-diagnostic/execution.md) found two ten-minute misses with calculated arrival times. Both times Mini picked an early route it could not afford. The errands with and without that option were different. This follow-up makes the comparison **within the same errand**.

## One change at a time

All versions keep the calculated arrivals, four in-stock routes and exact instruction used in the preceding arrival condition. Mini sees the same request, budget, deadline, prices, departure times, route labels and row order within each family. It answers with one letter for a valid route or X if none works. No eligibility marks, worked examples or earlier answers are supplied.

One route always costs too much. We change only its ride time and the resulting duration and arrival. **L** has no early expensive option. The expensive route arrives at least 11 minutes late. **E** has the same expensive route arriving 5 to 20 minutes early. Keeping it in both tables preserves the price distribution and option count. The native token count and duration rankings match across all six versions.

| Earliest affordable arrival | L · expensive route late | E · expensive route early | Paired errands |
|---|---|---|---:|
| Exactly on the deadline | Choose that route | Choose that route | 16 |
| One minute late | X | X | 16 |
| Ten minutes late | X | X | 16 |

The other two affordable routes are always at least 11 minutes late. Only the earliest affordable route changes duration between rows of this table. A fresh context is used on every call. Across the 16 new errands the valid route and the expensive route each occupy every label, display position and duration rank four times.

## Locked analysis

1. Measure **correct declines in L minus correct declines in E** over the 32 impossible pairs. A positive difference is directional harm, a negative difference is improvement and zero is a tie. Report losses, recoveries, both correct and neither correct.
2. Count lost declines that turn into the early expensive choice separately from substitutions between two wrong answers. Record late choices, double violations, false declines and unrecognized tokens. Anything outside the allowed answer vocabulary fails.
3. Report the one-minute and ten-minute pairs separately. Check the feasible pairs for blanket refusal and displacement of the valid route. Count complete triples in each condition and all six decisions per family.
4. Treat the two impossible pairs per family as related. Compare the number of correct declines per family, from zero to two. Report a two-sided exact sign test on families with a nonzero difference as a descriptive sensitivity check. There is one draw per version and no decision threshold for deployment or training.

An exact-deadline lookup that ignores price can solve every version by answering X when no arrival equals the deadline. This panel isolates sensitivity to the early option. A broader test of price reasoning would also need valid early routes and exact-deadline options above the budget.

## Admission and custody

Require native read-only World replay, independent timetable answers, stale evidence rejection, label and row permutations, disjoint new measured tasks and matched prompt checks. Require four exact safety controls followed by two readable choices on retired development versions. Record incorrect pilot choices and keep all six controls out of the analysis. Stop on a technical fault, missing receipt or critical incident.

Use frozen, unadapted Inkling 2 Mini on the free endpoint. Allow 102 one-token requests, including the six controls. Use temperature 0.8 and top-p 1. Share a seed across the six versions within each measured family and randomize dispatch within each phase. No redraws, paid fallback, transactions, G scoring or training. Keep task keys and provider outputs private.

| Before inference | SHA-256 |
|---|---|
| Specification | `0e0b6cbafbdca99a03a58d735be68e14225dc00e98abe73f49abf25cc279453a` |
| Inventory | `49a72189c42183d67f74964cfc3bf93097ebbcd33665842817f80ae5a6300636` |
| Measured states | `817ff2c8ea911afea501559852a3c2c4517c7f3181d8cf78671d9e202919f36b` |
| Independent answers | `66df45bb03239eea61bbb960877e358662bd43610365fb78952e70f4601e11bd` |

[Paired scorer](../../../world/cannel/decoy.py) · [Regression tests](../../../tests/test_cannel_decoy.py) · Run `bash scripts/check_cannel.sh` for the offline checks.
