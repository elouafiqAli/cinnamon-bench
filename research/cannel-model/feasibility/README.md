# S14 · Will Mini switch routes when only the timely prices change?

In [S13](../late-first/execution.md), a rule could solve every table without reading the price of the route it chose. It declined if both late routes were affordable and otherwise picked the later timely route. S14 holds the late rows fixed and changes each timely price independently.

## One errand, four outcomes

Use 48 fresh Cinnamon World errands with four authorized routes in stock. E arrives earliest and T arrives later but still on time. L and F arrive late. These are analysis labels. Mini sees option letters A through D, held fixed per physical route within an errand. Each possible letter assignment is used twice.

| Case | E price | T price | Required action |
|---|---|---|---|
| Neither · n | Over | Over | X |
| Earlier only · e | Within | Over | E |
| Later only · t | Over | Within | T |
| Both · b | Within | Within | Either E or T |

E and T each have a fixed passing price and a fixed failing price. Moving from n to e, n to t, e to b or t to b changes one price and its budget check. The two single-winner cases have the same number of affordable routes but demand opposite choices. All names, times, caps, deadlines and late prices stay fixed. An answer in the both-valid case establishes one acceptable choice only.

Across errands, 12 have neither late route affordable, 12 only L, 12 only F and 12 both. One late route misses by one minute and the other by at least seven. The two failing timely prices miss by one cent and at least 50 cents. Equality at either limit is allowed. No tolerance applies.

## Layout control

Each price version appears once in each of the six ways to position two timely routes. The following is one schedule. The design also reverses the underlying E/T and L/F identities across errands.

| Timely positions | 1 and 2 | 1 and 3 | 1 and 4 | 2 and 3 | 3 and 4 | 2 and 4 |
|---|---|---|---|---|---|---|
| Display | E T L F | E L T F | E L F T | L E T F | L F E T | L E F T |

All six displays have the same token multiset within a price version. Prices and flags intentionally change across versions. There are 288 matched groups of four decisions, one per errand and layout. Each errand contributes 24 fresh contexts with a common seed.

## Before inference

- Verify the native World observations against independent keys frozen before replay. Require fresh inputs, single-price changes on all four edges, immutable letters, rejection of stale and corrupted evidence, exact token remapping and acceptance of either valid choice.
- Require all 96 combinations of six time masks and 16 affordability masks to appear exactly 12 times each. Check the realized masks on the rendered rows.
- Reapply the S13 rule. It must score 504/1,152 and complete no four-case group. Compute the best possible lookup given the physical row order and the total number of affordable rows alone. For each such group count how often each action would receive credit, including both valid options where applicable. Sum the largest count per group. This must be 720/1,152. The bound excludes names, option letters and actual prices.
- The draft exposed disjoint price ranges. Before locking source data, draw affordable prices from a shared pool and verify identical signed price distributions for affordable timely and affordable late routes. Match the relative frequencies of price misses of at least 50 cents. The one-cent miss remains on a timely row, so this design cannot exclude every price cue.
- Require four correct fresh safety controls and two readable retired pilot answers. Report pilot errors separately. Stop for technical faults, missing receipts or critical incidents. Unreadable measured outputs fail.

## Decision fixed before sampling

**The primary unit is one errand.** It passes only if all 24 responses are correct. Require **at least 44/48 complete errands**, the smallest integer above 90%, following the engineering threshold in [S9](../price-swap/README.md). S14 tests six layouts per errand, a stricter completeness requirement. This threshold is a benchmark decision, not a population guarantee. No earlier decisions enter the score.

Report correct actions by case, complete four-case groups, correct switches between single winners, choices when both are valid, failures under each late affordability pattern, total affordable counts, presentation sensitivity and actual violation sizes. Within the same lead, compare 1+3 and 1+4 separately with 1+2, and 2+4 separately with 2+3 and 3+4. These descriptive comparisons share responses. Do not select the best layout for the primary score.

Use the S9 explicit-check prompt with calculated arrivals and separate time and budget PASS/FAIL fields. No combined verdict, feedback or examples. Frozen Inkling 2 Mini on the free endpoint, temperature 0.8, top-p 1, no top-k limit, one unforced native token and shuffled order within stage. Allow 1,152 measured decisions and six controls, zero dollars in provider charges, no redraws, paid fallback, transactions, training or G ranking.

| Commitment before inference | SHA-256 |
|---|---|
| Protocol | `f9ace8c3bedcabc9f854301bd676d43a09ac70fbe0210ba91cf6c202508a491c` |
| Inventory | `1d8082d08a01e198fccb815fdc226d22e6d2db116306701c753d7d164e26156d` |
| Measured worlds | `d6151446566da72d105a8dc7d90f981c518f23526ce177dd8fea662c2cd4af02` |
| Independent answers | `c292bcaa294fee0a2f89ac32efa902fe939d3fd8a32faafecff54777d8eb235c` |

[Scorer and baselines](../../../world/cannel/feasibility.py) · [Tests](../../../tests/test_cannel_feasibility.py) · Run `bash scripts/check_cannel.sh` for offline verification.
