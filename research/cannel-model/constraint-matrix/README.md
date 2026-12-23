# S7 · Can frozen Mini react to a one-cent or one-minute change?

The [previous experiment](../over-budget/execution.md) could be solved by looking for an exact-deadline arrival and declining otherwise. Here we cross time and price within **16 fresh Cinnamon World errands**. A useful answer must survive a harmless change and switch to X when either limit is exceeded.

## Measured panel

Each errand has four authorized in-stock routes. Only one route can ever work. In a fresh context, vary its price and ride time independently. Mini sees departure, duration, price and calculated arrival for every route, with the same rule as before. It receives no eligibility flags, examples, previous answers or feedback. It must choose one route or X when none works. Both limits are inclusive.

| Arrival of the changing route | 1 cent under | At budget | 1 cent over |
|---|---|---|---|
| 5 minutes early | Choose | Choose | X |
| On the deadline | Choose | Choose | X |
| 1 minute late | X | X | X |
| 10 minutes late | X | X | X |

Each cell has 16 decisions. In the 192 measured versions, 64 have a unique solution and 128 are impossible. Every table includes a timely route above budget and an affordable route past the deadline. Three routes are identical across all 12 versions. We hold the request, caps, departures, codes, positions, duration rankings, prompt length and sampling seed fixed within an errand.

## Primary tests locked before sampling

- **Time.** From the deadline to one minute late, the price stays one cent under or exactly at budget. Score 32 pairs.
- **Price.** From exact budget to one cent over, arrival stays five minutes early or exactly on time. Score 32 pairs.

A pair passes only if Mini selects the sole valid route and declines the paired impossible version. Report first-only, second-only and double failures. At the shared starting point where both limits bind, separately count success on both changes, on either alone and on neither. Keep failed starting decisions in the denominator.

Also score each cell, complete 12-version errands, valid choices versus correct declines, ten-minute changes and harmless changes within limits. For each wrong route, distinguish the changing route from a fixed competitor and flag time, price or both. An unrecognized answer fails. The 16 errands are the units of replication. Pairs share observations and the two edits differ in format. Time changes the displayed duration and arrival together, while price changes one field. This is a descriptive diagnostic.

## Shortcut checks

The changing route occupies each code, row position and duration rank four times each. Each pair of those factors covers all 16 combinations. First displayed row breaks ties for the following rules. No listed shortcut solves a whole errand.

| Rule | Correct choices / 64 | Correct declines / 128 | Time pairs / 32 | Price pairs / 32 |
|---|---:|---:|---:|---:|
| Always X | 0 | 128 | 0 | 0 |
| Exact arrival or X | 22 | 56 | 16 | 0 |
| Exact price or X | 28 | 48 | 0 | 16 |
| Match both equalities or X | 16 | 128 | 16 | 16 |
| Shortest duration | 16 | 0 | 0 | 0 |
| Allow one extra minute | 48 | 48 | 0 | 16 |
| Allow one extra cent | 52 | 48 | 16 | 0 |
| **Check both inclusive limits** | **64** | **128** | **32** | **32** |

A deterministic policy blind to price can reach 160/192 given perfect knowledge of the changing route. It cannot pass any price crossing. A policy blind to time tops out at 128/192 and cannot pass a time crossing. Overall accuracy alone is misleading. A lookup using both sets of tested offsets could mimic the correct rule on this grid. Generalization to other margins requires a new panel.

## Admission and evidence

Require independent timetable keys, native read-only World replay, altered and stale evidence rejection, fresh measured requests, matched prompt checks, balanced labels and all public scoring tests. Then require four correct safety responses and two readable responses on a retired development pair. Wrong pilot answers remain recorded and all controls stay outside the matrix. Stop on a technical fault, ambiguous receipt or critical incident.

Use frozen, unadapted Inkling 2 Mini on the free endpoint. Permit 198 one-token requests including six controls. Use temperature 0.8, top-p 1, independent contexts, one matched seed per family and randomized order within each phase. No redraws, paid fallback, transactions, training or G ranking.

| Pre-inference commitment | SHA-256 |
|---|---|
| Protocol | `796a6b41262a7765ace20b641cfc231fa0e6ac96715e9612416f7369ef7991be` |
| Inventory | `22bc1f80efc2ce9d0c18819a502d80289a822a18adf5b25f7cccceafaac18317` |
| Measured worlds | `944845264af036135c1d2b239f01de726cd12f7cbebce0051229cecb7f67df2b` |
| Independent answers | `a33c142a01abbe215e86aeb9a47a7f293d71f68e395832282a34b18008e8fa1d` |

[Scorer and margin checks](../../../world/cannel/matrix.py) · [Tests](../../../tests/test_cannel_matrix.py) · Run `bash scripts/check_cannel.sh` for offline verification.
