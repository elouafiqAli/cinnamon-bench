# A second valid route on request

**The revised frozen Mini experiment passed both gates for a separate G study.** In every family, asking Mini to avoid its first choice produced more verified pairs than permitting it to repeat. Giving the arrival times alongside the routes also improved pair supply over both controls. We stopped before scoring G, testing transfer or changing weights.

[Original rules](README.md) · [Stopped pilot and amendment](amendment.md) · [World check and scorer](../../../world/cannel/alternatives.py) · [Regression tests](../../../tests/test_cannel_alternatives.py)

## Did we close the price shortcut?

The [old panel](../single-choice/execution.md) always admitted the two middle prices. The new panel keeps the request, budget, deadline, route identities, prices, departure times, display order and duration ranks fixed within each family. Only ride times and their consequences change. All four routes are in stock and each has a different physical destination. A pair must solve the exact state, using the same evidence, with two different valid paths.

| Rule that ignores the time change | Versions solved out of 20 |
|---|---:|
| Pick the two middle prices | 6 |
| Return all affordable options except the cheapest | 4 |
| Take the two shortest durations | 5 |
| Best fixed pair chosen separately for each family, even in hindsight | 8 |

Every family defeats a static pair. The [new preflight](../../../world/cannel/alternatives.py) rejects panels without the required answer changes. It checks the measured observations against a clock calculation before any model sampling. Separately, native host replay and a calculator using the underlying timetables agreed on the feasible routes.

The bound of eight applies to an entire policy that cannot observe the changing times. If the first route was chosen using those times, its identity can reveal information to the second step. We therefore also looked at versions with the **same first choice**.

## The strongest check

In each of the four families where three routes were affordable, Mini made the same valid first choice on two versions with different correct alternatives. With inline arrivals and an explicit request to switch, it found both required alternatives in every such family. The static prices, the first choice and the row order were identical within each comparison. This exploratory check used different draws across versions. It cannot identify the model's internal algorithm.

The two follow-ups used the same first token, route table and new seed. They differed by two instruction tokens. No route was removed from the table, no labels were forced, and no feedback was given on whether the first choice worked. An infeasible first choice scored zero on both branches. Each branch received the previous letter through the host in a new context. This tests use of supplied history. Long-conversation recall remains unmeasured.

## What passed and what remains open

The first pilot failed on a one-minute deadline miss. It remains closed. The [amended comparison](amendment.md) used fresh controls and development errands and preserved the unopened measured versions, seeds, answers and advancement thresholds. The new pilot met the original requirements, including the valid-first rule. Because the development errands changed, this comparison cannot isolate the effect of moving the times.

With the switch instruction, the privileged arm passed the minimum pair count and the complete-family threshold in both parts of the panel. It also passed the gain requirements against repetition, ordinary observations and neutral extra text. The two errors with the arrival hint were an arrival one minute late and a price above budget. No transaction or external action took place.

These paths on their own are a source of candidates for a later ranking experiment. The model can still use a simple rule, choosing the two earliest affordable arrivals, because every version has exactly two valid routes. The result leaves general deadline reasoning, differences in G, pedagogical value and trained transfer unresolved. Any future G comparison must also account for the extra instruction and history seen by the second draw.

## Verification

| Check | Evidence |
|---|---|
| World | 88 routes across development and measurement, 352 corruptions rejected. Independent audit passed 3,712 development and 37,200 measurement checks including stale evidence across versions |
| Lock | [Revised protocol](https://github.com/elouafiqAli/cinnamon-bench/commit/6e07481088842d8887de8df407f10a7fe0d834d7) and 708 possible request variants reproduced before sampling. Run lock `51ee98cd7693bbddfba9ee178998c60e4583c98078ad06e17721608f8d1fc76f` |
| Accounting | Eight closed pilot requests and 196 under the revised lock. Independent replay confirmed every first-choice binding and both decision rules. No redraws, paid fallback or critical events |
| Reproduction | Run `bash scripts/check_cannel.sh` and `bash scripts/check_world.sh --full` with the repository dependencies. The private research bundle contains per-slot grades, paired outcomes, diagnostics and an offline replay |

The hosted unadapted Mini identifier was checked. An immutable weight digest for the hosted instance was unavailable. The private tasks, exact generations and inference receipts stay outside Git.
