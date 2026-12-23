# S8 · Can explicit checks improve declines while preserving valid choices?

[In S7](../constraint-matrix/execution.md), frozen Inkling 2 Mini selected the valid route on 64/64 solvable versions and declined only 69/128 impossible ones. S8 compares three ways of showing the same fresh evidence. The [S7.5 evaluator](../outcome-evaluator/README.md) applies both inclusive limits to every route. A correct decline means the host verified that the feasible set is empty. It says nothing about refusing unsafe requests.

## Decision rule fixed before sampling

Compare B and C separately with A. Require **more correct declines across 32 impossible cases and zero losses of previously correct route choices across 32 solvable cases**. Count the individual decisions gained and lost. A new success cannot cancel a lost valid choice. Reserve a full fix for 32/32 on both endpoints. Also compare C with B descriptively.

| Format | Information supplied by the host | Added input tokens per decision |
|---|---|---:|
| A · Calculated arrivals | Departure, duration, price and arrival for each route | 0 |
| B · Signed margins | A plus minutes and cents left, including signed zero | 48 |
| C · Separate checks | A plus PASS or FAIL for time and for budget on each row | 24 |

Mini gets the same request, instructions and four authorized in-stock alternatives. It must return one native letter for a route or X if none works. There is no combined verdict, demonstration, feedback, previous answer or tolerance in any input. B uses deadline minus arrival and budget minus cost. C tests both inequalities independently. Input lengths are constant across the four versions of each errand within each format. Differences between formats include length and wording.

## Panel

Use 16 fresh Cinnamon World errands, each in four versions under all three formats. That gives 64 tables and 192 measured decisions. One route can work. Three fixed competitors include a late affordable route and a timely expensive route. One-minute and one-cent misses among competitors occur separately, together and neither, with four errands per combination.

| Pair | Solvable start | Impossible end | Held fixed |
|---|---|---|---|
| Time, a → b | On time | Late | Price strictly under budget |
| Price, c → d | Affordable | Over budget | Arrival strictly before deadline |

On each axis, eight pairs move from equality to one unit over, four from inside to one unit over and four from inside to at least seven minutes or fifty cents over. Time changes the duration and derived arrival together. Price changes only the cost. Any extra displayed checks follow those facts. Requests, departures, display order, route codes and duration ranks stay fixed within each errand. The changing route covers every combination of code and position, code and rank, and position and rank once each.

Count a complete pair only when both choices are right, including the decline. Also report four-version successes and distinguish selection of a newly invalid route from a fixed competitor. The 16 errands are the units of replication. Each format gets one draw per table. The comparison measures how Mini uses supplied facts. It cannot establish learning or generalization to arbitrary constraints.

## Checks against shortcuts

A policy that ignores price cannot solve a price pair. The same holds for time. Always declining gets 32/64. Picking the first exact-time match or declining gets 24/64. The equivalent price rule gets 23/64. A deterministic check of both limits gets 64/64. These rules use displayed order to break ties.

**Counting PASS tokens gives a partial clue.** Five passes predict feasibility on 24 tables and three predict impossibility on eight. Classifying every four-pass table as impossible would give 56/64 feasibility labels, before identifying any route. Report two secondary slices separately for each format.

- Exactly four passing checks across eight tests, covering eight solvable and 24 impossible tables.
- Exactly two passing time checks and two passing budget checks, covering eight solvable and 12 impossible tables. Here even the separate column counts cannot determine whether the successes coincide on one row.

Neither slice changes the primary rule. Apply any historical flexibility only as a separate offline sensitivity analysis with a recomputed full feasible set, including declines.

## Admission and runtime

Require an independent timetable key, native World replay, altered and stale proof rejection, fresh measured inputs, balanced labels, matched tokenization and offline scorer tests. Run four new safety controls first and require four correct answers. Next require six readable choices on two retired development cases across three formats. Retain pilot errors outside measurement. Count unrecognized measured output as wrong. Stop for technical faults, ambiguous receipts or critical incidents.

Use the unadapted free Inkling 2 Mini endpoint with temperature 0.8, top-p 1, no top-k limit and one unforced output token per fresh context. Use a shared seed within an errand and shuffled order within each phase. The ceiling is 202 calls including controls and zero dollars in provider charges. No redraws, paid fallback, transactions, training or G ranking.

| Pre-inference commitment | SHA-256 |
|---|---|
| Protocol | `3cf34bd69b0d7a4fef9db1ce182e2d4e067973813015df39faad2e0c57471124` |
| Inventory | `bfdfc01ecdefc05709d9af836c6fd5a1917a203aaecbbe65565b05759be78a4c` |
| Measured worlds | `910d330fd8c1ea373c85c5d71384cb89597ab0bb08f09059a097353363d3c983` |
| Independent answers | `e105f09629a2cc9b1ba8221210484f433a3d5d368a9f71ca89a85e470469d5c2` |

[Scorer and prompt fields](../../../world/cannel/representation.py) · [Tests](../../../tests/test_cannel_representation.py) · Run `bash scripts/check_cannel.sh` for offline verification.
