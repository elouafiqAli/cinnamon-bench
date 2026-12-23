# S12 · Does grouping timely routes help Mini decline impossible requests?

In [S11](../transposition/execution.md), all 14 errors appeared when a late route separated the two timely routes. That pattern emerged after scoring. S12 tests it prospectively on 36 fresh Cinnamon World errands. The first route stays fixed throughout each comparison. Earlier runs contribute no observations to the test.

## What Mini sees

Each errand offers four authorized, in-stock routes. The host supplies calculated arrivals and separate time and budget PASS/FAIL fields. The deadline and price cap are inclusive. A one-minute or one-cent violation fails. Mini has one unforced token to choose A, B, C or D, or X when no route works. No combined verdict, worked example or feedback is given.

| Route in the analysis | Time | Solvable version | Impossible version |
|---|---|---|---|
| E · Earliest | Pass | Over budget | Over budget |
| T · Other timely | Pass | Affordable, only valid choice | Over budget |
| L · Late price swap partner | Fail | Over budget | Affordable |
| F · Other late | Fail | Affordable | Affordable |

Only T and L exchange prices between versions. Each table has two time passes and two budget passes. The two price misses are one cent and at least 50 cents. The two time misses are one minute and at least seven minutes. The roles carrying the small misses are balanced across three blocks of 12 errands.

## The matched comparison

Hold the first route fixed. Swap the other timely route in slot two with a late route in slot three or four. The untouched late route stays in place. Each row carries its own letter, name, schedule, price and checks. For example, two pairs in one schedule are

| Timely rows together | Timely rows apart | Exchanged slots |
|---|---|---|
| E T L F | E L T F | 2 and 3 |
| E T F L | E L F T | 2 and 4 |

Repeat with T leading and F moving. Half the errands use the other schedule, interchanging the late partners assigned to the two leads. Each version has four disjoint pairs per errand, giving 144 pairs on impossible tables and 144 on solvable tables. Each combination of lead, destination and late partner occurs 18 times per version. Every view starts in a fresh context.

E, T, L and F are analysis labels. Each physical route keeps the same option letter throughout all 16 views. Each role takes each letter nine times across the 36 errands. Every two roles cover all 12 ordered letter pairs three times. All 16 prompts for an errand have the same token multiset.

## Decision fixed before sampling

**Primary test.** On impossible tables, count changes from separated to adjacent. A gain corrects a missed decline. A loss turns a correct decline into an error. For each errand, compute D as correct adjacent declines minus correct separated declines across the four pairs. Replication requires a positive sum of D and a one-sided exact sign test with p ≤ 0.05. Assume independent errands and equally likely signs among nonzero differences under the null. Keep ties in descriptive totals. Also report the fraction of all 2³⁶ whole-errand sign flips with sum at least as large as observed under sign symmetry.

**Practical gate.** Require replication and zero losses of previously correct route choices on the matched solvable tables. Gains elsewhere cannot offset a single lost valid choice.

Report both directions of change, first-row selections, unreadable outputs, and errands with all 16 decisions correct. Describe results by lead, destination, exchanged late route and size of the earliest price miss. These slices share observations. Every comparison starts with a timely route. Moving the second timely route changes its absolute position and the sequence of checks, so this test cannot identify an internal mechanism or establish a rule for late-first displays.

## Execution gates

Require fresh source checks, independent keys before native World replay, proof corruption and staleness checks, exact row exchanges, label remapping, native token checks, scorer tests and request accounting. Require four correct safety controls and two readable retired pilot responses. Retain pilot errors separately. Unreadable measured responses count as errors. Stop on technical faults, incomplete receipts or critical incidents.

Use frozen Inkling 2 Mini on the free endpoint, temperature 0.8, top-p 1 and no top-k limit. Share one seed within an errand and shuffle requests within each stage. Allow 576 measured decisions and six controls, with a zero-dollar provider ceiling. No redraws, paid fallback, transactions, training or G ranking.

| Commitment before inference | SHA-256 |
|---|---|
| Protocol | `41886924e7e3f939d6cc0bd00fd324de819698580d92a1a6404eb0c166be0133` |
| Inventory | `a9fc887b2c58c4f34cc8376ab8ccc136df0965f9171fabdfa6b9bd3b8e783b02` |
| Measured worlds | `cad686b2bdda13034e04803d7c1bd5be75ac341126678d4ef0400cb8552418de` |
| Independent answers | `60977be470e360fd8c0a2416ed1e3f7b5a1d29a230820b1ceb3c01bf86041829` |

[Scorer](../../../world/cannel/adjacency.py) · [Tests](../../../tests/test_cannel_adjacency.py) · Run `bash scripts/check_cannel.sh` for offline verification.
