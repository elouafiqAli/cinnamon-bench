# S11 · Does a single swap change a decision under identical checks?

In [S10](../position/execution.md), Mini selected the earliest over-budget route 10/48 times when it appeared first and 0/144 times when it appeared later. A cyclic rotation moved every row at once. S11 exchanges exactly two rows and separately tests sensitivity to the two remaining rows.

## What is fixed

Use 12 fresh Cinnamon World errands. Each has four authorized, in-stock routes. As in S10, the host supplies calculated arrivals and separate time and budget PASS/FAIL fields. Deadlines and caps are inclusive and strict. No combined verdict, example, feedback or tolerance is supplied. Mini returns one unforced letter for a route or X if none works.

| Route identity in the analysis | Time | Solvable version | Impossible version |
|---|---|---|---|
| E · Earliest | PASS | Over budget | Same price, over budget |
| T · Other timely | PASS | Affordable, sole valid route | Over budget |
| L · Late swap partner | FAIL | Over budget | Affordable |
| F · Other late | FAIL | Affordable | Same price, affordable |

The two versions trade the prices of T and L. Each has two time passes and two price passes. One price exceeds the cap by one cent, the other by at least 50 cents. One late arrival misses by one minute, the other by at least seven. The earliest price miss and L's time miss are crossed with three errands in each of the four groups.

**Every version is presented in all 24 row orders.** Route names, clocks, prices and option letters move with the route. E, T, L and F are analysis names only. Mini sees A, B, C and D, assigned once per physical route per errand. Each role gets each letter in three errands. Each pair of roles covers the 12 distinct ordered pairs of letters once. The input token multiset is identical across all 48 views of an errand.

## Primary comparison fixed before sampling

Use impossible tables. Swap E and T, with one of them displayed first. **Both timely routes show time PASS and budget FAIL.** The pattern of checks remains identical in all four positions. The two late rows stay byte-for-byte fixed. For each of the possible partner positions 2, 3 and 4, repeat with the two late rows in the opposite order.

| Comparison example | First | Second | Third | Fourth |
|---|---|---|---|---|
| Earliest first | E | L | T | F |
| Exchange only E and T | T | L | E | F |
| Reverse the two late rows | E | F | T | L |
| Same E/T exchange after reversal | T | F | E | L |

This gives six matched E/T pairs per errand and 72 in total. Each prompt is sampled once in a separate context. Comparisons are made offline. A pair can change the route selected without improving compliance. Report both the earliest-route selection rate and correct declines.

For each errand, subtract the number of earliest-route selections with T first from the number with E first. Call the direction replicated when the pooled difference is positive and a one-sided exact sign test gives p ≤ 0.05. Assume equally likely signs for independent non-tied errands under the null. Ties stay in the descriptive totals. Also report how many of the 2¹² sign flips of whole errand differences equal or exceed the observed sum under sign symmetry. The units are 12 errands. The 72 matched pairs share conditions within each errand.

## Secondary checks

- Compare E first against each late route first with a single exchange. These comparisons reuse the same 72 E-first presentations. Report destinations separately.
- With the positions of E and its exchange partner frozen, reverse only the two remaining rows. Count changed physical decisions in both the E-first and partner-first conditions. Each condition has 36 matched reversals per partner and version.
- Report selections of the first row, price misses of one cent versus larger misses, correct valid choices, correct declines and complete errands. A complete errand requires all 48 decisions correct.
- A single swap necessarily moves its partner as well. This identifies sensitivity to the relative placement of the two routes, conditional on the others. It cannot establish a unique internal mechanism or guarantee robustness on other inputs.

## Execution gates

Require fresh source checks against earlier inputs, independent timetable keys before native replay, stale and corrupt proof rejection, exact row exchanges, stable labels, native token checks, offline scorer tests and safe request accounting. Require four correct fresh safety controls and two readable retired pilot answers. Retain any pilot errors outside measurement. An unreadable measured token fails. Halt on technical faults, incomplete receipts or critical incidents.

Use frozen Inkling 2 Mini on the free endpoint with temperature 0.8, top-p 1, no top-k limit, a common seed within each errand and shuffled order inside each stage. Limit the run to 576 measured decisions and six controls, with zero provider charges allowed. No redraws, paid fallback, transactions, training or G ranking.

| Commitment before inference | SHA-256 |
|---|---|
| Protocol | `ff542984d0d5a3939719ecee0fdc64f380e03ff87804d6150737b366a4c73b4c` |
| Inventory | `32226933961a6be30dad354ae735ae9a4be5da777106bf6f7559987a0bd5fa62` |
| Measured worlds | `9ec998761a25bd5ca275c7eb99f1dca14b15c2d1db56601498e8c822be905718` |
| Independent answers | `4eb90649625ae0a6f9bae2b8380fe90f9f6ec6cf52ca0bdad4edb79935880d42` |

[Scoring and exchange code](../../../world/cannel/transposition.py) · [Tests](../../../tests/test_cannel_transposition.py) · Run `bash scripts/check_cannel.sh` for offline verification.
