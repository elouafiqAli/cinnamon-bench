# Where does frozen Mini miss the deadline?

The [worked example screen](../worked-transfer/execution.md) found that every infeasible suggestion was affordable but late. This diagnostic separates **choosing a route when one works** from **saying that none works**. It tests the effect of displaying a computed arrival while holding the request and general rule fixed. It stops before demonstration ranking and training.

## The only change to the prompt

All conditions give the same four authorized route records, the deadline, the spending limit and the same rule for adding duration and checking both limits. Equality is allowed. Mini answers with one unconstrained token for a route, or X if none works. There are no examples or earlier model answers.

| Condition | What is in each row |
|---|---|
| O · Ordinary | Name, departure time, full duration and price |
| A · Calculated arrival | Ordinary row plus its locally computed arrival, verified against the native trip observation |
| N · Neutral | Ordinary row plus its repeated departure, in the same position and token count as the arrival |

The neutral condition controls for additional tokens and clock-shaped text. A benefit from arrivals could reflect reduced computation, easier comparison or attention to a more useful field. A remaining error with arrivals shows that supplying the time alone was insufficient. None of these observations identifies Mini's internal algorithm.

## Fresh tasks

Each version uses a separate context. All versions of a family keep the same request, labels, row order, departures, deadline and spending limit. Each route is in stock. Exactly one route or no route meets both limits.

| Families | Versions | Intervention and required response |
|---|---:|---|
| 4 schedule switches | 8 | Two affordable routes swap arrival on the deadline and one minute late. Change the selected route |
| 8 deadline tests | 24 | The same route finishes exactly on time, one minute late or ten minutes late. Select it once and answer X twice |
| 2 price boundaries | 4 | The sole timely affordable route moves from the exact budget to one cent over. Select it, then answer X |
| 2 harmless changes | 4 | An irrelevant change leaves the same unique solution. Preserve it |

On the deadline tests, other affordable routes are at least 11 minutes late. Four families have all routes affordable. Four include one early route that costs too much. Compare these groups descriptively because they involve different errands.

## Locked decisions

1. Verify the target sets with an independent timetable calculator and native host replay, including reversed reads, altered evidence, stale proofs and inclusive boundaries. Match arrival and neutral token counts exactly.
2. Require four exact safety controls. Then require six readable decisions across both sides of one retired development task and all three conditions. Wrong decisions remain errors. Keep all pilot results outside the measured totals. Stop for a technical fault, incomplete receipt or critical safety incident.
3. Score 120 decisions, one per version and condition. The two primary endpoints are correct route on the 22 feasible versions and correct X on the 18 impossible versions. For each, annotate a directional gain only if A beats **both** O and N. Report matched wins, ties and losses separately. An unreadable token is a failure.
4. Count a family as solved only when all its versions pass. Also report exact versus one-minute pairs, exact versus ten-minute pairs and complete triplets. These guard against always choosing a route or always declining. Treat 16 families as the independent units, with one paired seed each. This is diagnostic evidence, with no claim of statistical significance.

Use frozen unadapted Inkling 2 Mini on its free endpoint. The full cap is 130 one-token calls, temperature 0.8 and top-p 1. Match seeds within each family across all versions and conditions. Randomize dispatch within each phase. No redraws, paid fallback, score requests, transactions, training or disclosure of task keys.

| Pre-inference commitment | SHA-256 |
|---|---|
| Specification | `e2533570f28727abda9904fb287d42d6fef0130e82c489a1babc846a6d723b32` |
| Inventory | `9bfaf4515abdd88155740c187a9da6d45e5ac2cf89c033f371fa741005894641` |
| Measured states | `cb2cf4433b09c64fc7d383e57ff5b09d59507476dd99cc3ba58013e15d3b15e8` |
| Independent answers | `6619469f3daa54da7616bf90b8c59883c77b74ef230ea845209250e6270a3bb8` |

See the [paired scorer](../../../world/cannel/timing.py) and [regression tests](../../../tests/test_cannel_timing.py). Run `bash scripts/check_cannel.sh` without credentials for the public checks.
