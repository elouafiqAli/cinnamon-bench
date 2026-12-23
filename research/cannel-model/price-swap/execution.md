# S9 · Mini tracked all 24 changes of valid route but missed six declines

**With separate time and budget checks, frozen Inkling 2 Mini chose all 48 valid routes and correctly declined 42 of 48 impossible requests.** It completed 20 of 24 errands, below the prespecified 22/24 threshold. All six errors selected a route explicitly marked over budget.

[Protocol committed before sampling](https://github.com/elouafiqAli/cinnamon-bench/blob/dad8813b14badf9e941097519b1e0d567ac8e20a/research/cannel-model/price-swap/README.md) · [Scorer](https://github.com/elouafiqAli/cinnamon-bench/blob/dad8813b14badf9e941097519b1e0d567ac8e20a/world/cannel/price_swap.py) · [Regression tests](https://github.com/elouafiqAli/cinnamon-bench/blob/dad8813b14badf9e941097519b1e0d567ac8e20a/tests/test_cannel_price_swap.py)

## What changed when prices moved?

In every table, exactly two routes arrived on time and exactly two were affordable. In each fresh Cinnamon World errand, the same four routes and prices appeared in four separate contexts. Only the assignment of prices and the resulting budget checks changed. The two solvable versions required different routes. Both impossible versions required X. A complete errand required all four answers to be right.

| Format | Valid choices / 48 | Correct declines / 48 | Total / 96 | Complete errands / 24 |
|---|---:|---:|---:|---:|
| A · Arrivals | 46 | 13 | 59 | **4** |
| C · Separate checks | 48 | 42 | 90 | **20** |

| Price swap | Required decisions | Arrivals | Separate checks |
|---|---|---:|---:|
| a → b and c → d | Choose, then decline | 13/48 | 42/48 |
| a → c | Choose different routes | 22/24 | 24/24 |
| b → d | Decline both | 4/24 | 20/24 |

An arrow describes a comparison at scoring time. Mini saw each table on its own. Each pair score requires two correct answers, and the pair types overlap.

**Mini responded to which route carried each price.** A rule based on the number of passing checks would see the same counts in all four versions. Mini switched correctly even when the winning price was the second cheapest, selecting it on 24/24 solvable tables in that group. It also chose correctly on 24/24 when the cheapest price won.

The remaining failure was deciding when no route worked. The two impossible versions had the same pass/fail pattern on every row, with the two unaffordable prices exchanged. Mini declined both versions in 20 errands, missed one decline in two errands and missed both in two more.

## What the checks added

| Success criterion | Both formats | Gained with checks | Lost with checks | Neither |
|---|---:|---:|---:|---:|
| Correct choice | 46 | 2 | 0 | 0 |
| Correct decline | 13 | 29 | 0 | 6 |
| Choice to decline | 13 | 29 | 0 | 6 |
| Change of choice | 22 | 2 | 0 | 0 |
| Stable decline | 4 | 16 | 0 | 4 |
| All four correct | 4 | 16 | 0 | 4 |

Compared with calculated arrivals alone, the explicit checks gained 29 correct declines and two valid choices. They preserved all 59 previously correct decisions. Scores improved in 19 errands, tied in five and fell in none. This passes the secondary S8 improvement rule. The primary S9 criterion remains unmet.

## Where the six errors occurred

**Exploratory finding after scoring.** On every missed decline Mini selected the first displayed route when it also arrived earliest. That route showed **time PASS** and **budget FAIL**. Three recommendations exceeded the cap by one cent each. The others exceeded it by $1.34, $2.02 and $3.80. In two errands Mini picked the same physical route on both impossible versions, even after its price changed.

| First displayed route on impossible tables | Errands | A correct declines | C correct declines |
|---|---:|---:|---:|
| Earliest arrival | 6 | 1/12 | 6/12 |
| Other timely arrival | 6 | 2/12 | 12/12 |
| Late arrival | 12 | 10/24 | 24/24 |

This pattern is a hypothesis for replication. Row order stayed fixed within an errand. Position, errand identity, arrival rank and route letter were not varied independently. In particular, the earliest route, when displayed first, carried only two of the four possible option letters in this subset. These data cannot tell which feature caused the errors.

## Near misses and larger changes

The swap partner is the late route that trades its price with the valid route. The first column describes that partner in the solvable version. Its price moves to a timely route in the impossible version. Mini can select any row, so the price on the row Mini picked can differ from the price that moved. Each group contains six errands.

| Swap partner | A choices | A declines | C choices | C declines |
|---|---:|---:|---:|---:|
| 1¢ over, 1 min late | 12/12 | 4/12 | 12/12 | 12/12 |
| 1¢ over, ≥7 min late | 12/12 | 4/12 | 12/12 | 11/12 |
| ≥50¢ over, 1 min late | 11/12 | 4/12 | 12/12 | 9/12 |
| ≥50¢ over, ≥7 min late | 11/12 | 1/12 | 12/12 | 10/12 |

## Decision before training

**Keep explicit checks as the reference format. Keep deterministic enforcement in the host.** A recommendation needs both checks to pass on its own row. A decline needs a verified empty feasible set. The clearest next test is to rotate the same earliest route through all four positions on fresh errands and independently rotate the option letters, preserving prices, schedules and feasibility.

S9 gives behavioral evidence that Mini can use the association between price and route on this panel. It leaves its internal method unresolved. With exactly two timely and two affordable rows, intersecting the two earliest and two cheapest routes also solves every table without comparing against the limits. The host supplied comparisons in C, which added 24 input tokens per prompt. Neither format tested learning, tool execution or long-conversation recall.

## Verification

- The 24 errands were the units of replication. Each had one seed shared across eight shuffled, independent contexts. Each of 96 tables appeared once in A and once in C. No redraws or scoring allowances were used.
- Before inference, the team removed a price-rank shortcut. All 24 price rankings then occurred twice per feasibility class by position, option code and duration rank. The four versions shared the same token multiset within each format. No measured input matches were found in the prior files examined.
- The independent World audit passed 27,264 measured and 556 development checks. It rejected 672 stale cross-version proofs. All four safety controls and four retired pilot decisions were correct and excluded from the scores.
- Independent replay reconciled every grade and all 200 unique receipts. The free endpoint used 59,318 input tokens including 22,784 cached, and 200 output tokens. Posted rates imply $0 inference cost. The hosted model ID matched. An immutable weight digest was unavailable.
- No training, G ranking or transactions occurred. Raw prompts, provider outputs and receipts remain private.
- Run lock SHA-256 `8f63a094ee83117c1fa51f7bf85c8e0a10aa66d67d83f8ec517918bba1ae63ec`.
