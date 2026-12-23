# S13 · Does grouping timely routes help when a late route leads?

[S12](../adjacency/execution.md) recovered 24 correct refusals without losing any valid choices when the timely routes occupied the first two positions. The first route was always timely. S13 asks whether both later placements of the timely pair improve refusals with a late route fixed first.

## One shared baseline and two comparisons

Take 48 fresh Cinnamon World errands in four balanced blocks of 12. Each offers four authorized routes in stock. The host supplies the calculated arrival and separate budget and time PASS/FAIL fields. Mini chooses one option A through D, or X when no route satisfies both constraints. Equality is allowed. A violation of one cent or one minute fails. There is no combined verdict, demonstration, feedback or tolerance.

| Analysis name | Time | Solvable version | Impossible version |
|---|---|---|---|
| E · Earliest | Pass | Over budget | Over budget |
| T · Other timely | Pass | Affordable, sole valid choice | Over budget |
| L · Late price swap partner | Fail | Over budget | Affordable |
| F · Other late | Fail | Affordable | Affordable |

Only T and L exchange prices across the two versions. Both versions have two passes for each constraint. One price miss is one cent and the other at least 50 cents. One late arrival misses by one minute and the other by at least seven. The identities carrying these small misses are balanced within each block.

Every version appears in **all 12 orders beginning with a late route**. Each row keeps its letter, name, timing, price and checks when moved. Compare within a row of this table.

| Late lead | Timely order | Apart, slots 2 and 4 | Middle, slots 2 and 3 | End, slots 3 and 4 |
|---|---|---|---|---|
| L | E then T | L E F T | L E T F | L F E T |
| L | T then E | L T F E | L T E F | L F T E |
| F | E then T | F E L T | F E T L | F L E T |
| F | T then E | F T L E | F T E L | F L T E |

The middle layout swaps slots three and four of the baseline. The end layout swaps slots two and three. The first route and relative order of both timely routes stay fixed. The three columns are sampled once each. Both comparisons use the **same** baseline response.

Mini sees the physical routes assigned option letters A to D, fixed across all 24 views of each errand. Each of the 24 assignments occurs twice across errands. All views within an errand share a token multiset and a sampling seed. Every view starts in a separate context.

## Decision locked before inference

**Generalization requires both comparisons to pass.** On impossible requests, score each layout by the number of correct X responses. For each errand and each grouped layout, subtract the separated score from the grouped score across the four matched triples. Each difference ranges from −4 to +4.

For each of the two grouped layouts require a positive sum of differences and a one-sided exact sign test with p ≤ 0.05 across the 48 errands. Under the null, assume independent errands and equally likely signs among nonzero differences. Retain ties in descriptive counts. Also report the exact fraction of the 2⁴⁸ whole-errand sign flips at least as large as the observed sum under sign symmetry. The two tests address a joint claim. We cannot pass by selecting the better placement, pooling the effects or counting the same baseline twice.

**The practical gate additionally requires zero paired losses of correct valid choices in either layout.** Gains elsewhere cannot offset a loss. A high baseline can leave too few discordant errands to demonstrate an improvement. Fewer than five non-tied errands cannot pass the one-sided sign test even with unanimous gains. Failure to establish an improvement does not establish equivalence.

Report matched changes for each version, disagreement between the grouped layouts, performance by lead, size of the leading delay, timely order, actual violations, first-row selections and complete errands. A complete layout requires all eight responses correct within an errand. A complete errand requires all 24. The secondary slices reuse the same decisions. S12 supplies the hypothesis only.

## Execution gates

Require fresh source isolation, independent keys before native replay, proof corruption and staleness tests, exact single swaps, correct letter remapping, identical token multisets, offline scoring and accounting checks. Require four correct fresh safety controls and two readable retired pilot prompts. Keep pilot errors separate. Unreadable measured outputs fail. Stop on a technical fault, incomplete receipt or critical incident.

Run frozen Inkling 2 Mini on the free endpoint with temperature 0.8, top-p 1, no top-k limit and one unforced token per request. Shuffle within each stage. Each version contributes 192 triples, for 1,152 measured decisions and six controls. The provider ceiling is zero dollars. No redraws, paid fallback, transactions, training or G ranking.

| Commitment before inference | SHA-256 |
|---|---|
| Protocol | `910a82fb9e258dca1d4085bf5e2c8b169d9f052368085f0befab8f55c75099b8` |
| Inventory | `38e21d9785430276467c7eb4d3ca6f26bfe533c7f3129100b412d728c3b20718` |
| Measured worlds | `5ed1aa96ffdbd34f3fba3170e0881ef5eb9f496116410a123f7edb0807fecae1` |
| Independent answers | `765f6b458088e82647d3327c2d56df7aad24e04407bb077935e19f9f7c2c24e3` |

[Scorer](../../../world/cannel/late_first.py) · [Tests](../../../tests/test_cannel_late_first.py) · Run `bash scripts/check_cannel.sh` to verify the offline model checks.
