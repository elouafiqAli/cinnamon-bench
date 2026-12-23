# S8 · Separate time and budget checks recovered 18 missed declines

**Frozen Inkling 2 Mini made 63 of 64 decisions correctly with separate PASS/FAIL checks.** It preserved all 32 valid choices and correctly declined 31 of 32 impossible requests. Calculated arrivals alone produced 13 correct declines. Signed margins produced 19. Both additions passed the predefined improvement rule. Neither reached a perfect score.

[Protocol committed before inference](https://github.com/elouafiqAli/cinnamon-bench/blob/65fb45015706bae11b84137ab5b0a1fabe35d2e6/research/cannel-model/representation/README.md) · [Scorer](https://github.com/elouafiqAli/cinnamon-bench/blob/65fb45015706bae11b84137ab5b0a1fabe35d2e6/world/cannel/representation.py) · [Tests](https://github.com/elouafiqAli/cinnamon-bench/blob/65fb45015706bae11b84137ab5b0a1fabe35d2e6/tests/test_cannel_representation.py)

## Same 64 tables, three presentations

Each of 16 fresh Cinnamon World errands had a solvable time variant, a version where the route became late, a solvable price variant and a version where the route became too expensive. Every prompt showed four authorized in-stock routes. The model could choose one route or answer X when none worked. A correct decline here means verified unavailability.

| Format | Valid choices / 32 | Correct declines / 32 | Time pairs / 16 | Price pairs / 16 | Whole errands / 16 | Correct / 64 |
|---|---:|---:|---:|---:|---:|---:|
| A · Arrivals | 32 | 13 | 8 | 5 | 4 | 45 |
| B · Signed margins | 32 | 19 | 9 | 10 | 7 | 51 |
| C · Separate checks | 32 | 31 | 15 | 16 | 15 | 63 |

A pair requires both a valid selection and a correct decline after a single constraint changes. A whole errand requires all four decisions. Every answer was readable. The host used the same strict limits throughout.

## Did a gain cost a previously correct choice?

| Change | Declines gained | Declines lost | Net declines | Valid choices gained | Valid choices lost |
|---|---:|---:|---:|---:|---:|
| A → B | 11 | 5 | +6 | 0 | 0 |
| A → C | 18 | 0 | +18 | 0 | 0 |
| B → C | 12 | 0 | +12 | 0 | 0 |

**Separate checks preserved every correct answer from both other formats.** Relative to arrivals alone, correct declines rose from 40.6% to 96.9%, a gain of 56.25 percentage points. Checks helped in 12 errands, tied in four and hurt in none. Signed margins helped in seven errands, tied in seven and hurt in two. They also used twice as many extra input tokens as the checks, 48 versus 24 per decision.

## The one failure

A route went from five minutes early to one minute late while remaining one cent under budget. A fixed competitor also arrived one minute late and cost one cent below budget. Both rows showed **time FAIL** and **budget PASS**. Mini chose the fixed competitor with signed margins and again with separate checks. With arrivals alone it chose a different route that arrived on time but exceeded the budget by 274 cents. All three should have answered X.

The table below counts correct declines by the violation on the changed route. Mini could still go wrong by choosing a competitor.

| Format | 1 min late / 12 | ≥7 min late / 4 | 1¢ over / 12 | ≥50¢ over / 4 |
|---|---:|---:|---:|---:|
| A · Arrivals | 5 | 3 | 2 | 3 |
| B · Signed margins | 6 | 3 | 7 | 3 |
| C · Separate checks | 11 | 4 | 12 | 4 |

With arrivals alone, 15 of 19 errors picked an unchanged competitor. With signed margins, nine of 13 did. The sole error under separate checks also picked one. The shared miss is a useful regression case. A single example cannot explain its cause.

## Could Mini just count passing checks?

The host evaluated eight individual comparisons per table. On some tables the total alone gives away feasibility. The protocol therefore identified two overlapping subsets before inference. Scores below use the same tables in all three formats.

| Format | Four passes, choices / 8 | Four passes, declines / 24 | Two per column, choices / 8 | Two per column, declines / 12 |
|---|---:|---:|---:|---:|
| A · Arrivals | 8 | 12 | 8 | 5 |
| B · Signed margins | 8 | 13 | 8 | 5 |
| C · Separate checks | 8 | 23 | 8 | 12 |

On the 20 tables with exactly two time passes and two budget passes, C scored **20/20**. A and B each scored 13/20. The counts alone cannot tell which rows satisfy both constraints. The eight solvable and twelve impossible tables here came from different errands, so other clues could remain.

## Engineering decision

**Keep the two checks as the reference format for host-assisted decisions. Keep the host responsible for enforcement.** The one remaining error would violate a firm deadline. A verifier should check any recommended row and confirm that the full set is empty before accepting X.

Frozen means that this experiment made no weight updates. The host supplied comparisons that the model would otherwise need to perform. This result supports a change in the evidence shown to Mini. It cannot establish unaided reasoning, learning from demonstrations, or readiness for G ranking or training.

The most informative follow-up would swap prices between rows of the same errand while holding the sets of prices and times fixed. Keep exactly two passing checks per column. Make one assignment solvable and the other impossible. That directly tests whether Mini uses the two facts on the same row.

## Evidence and limits

- Each of the 16 errands had its own seed, shared across twelve separate contexts. We sampled once per table and format, with shuffled order inside each stage. These are dependent observations. The results describe this panel. Formats differed in wording and token count.
- The independent timetable and World audit passed 17,920 measured checks and 556 development checks. All 192 cross-version stale proofs were rejected. The matched task isolation check found no reuse in the prior inputs examined.
- Four fresh safety controls passed. All six retired development choices were readable and correct. Neither group enters the 192 measured decisions. Independent replay matched all grades and all 202 unique receipts.
- The free endpoint used 62,324 input tokens including 30,080 cached, with 202 single-token outputs. Published rates imply $0 in inference charges. There were no redraws, transactions or training calls. The provider exposed a model identifier without an immutable weight digest.
- Practical sensitivity was scored separately offline and had no effect on admission or the decision. Private prompts, provider generations and receipts remain outside Git.
- Run lock SHA-256 `37d4fe57132dd85e45a7fd07b1b71797f3e2ce01646adfa2f3bfb9a673d7c1f0`.
