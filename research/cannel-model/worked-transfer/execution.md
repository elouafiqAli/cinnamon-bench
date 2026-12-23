# Worked examples did not improve fresh paired decisions

**Hold G ranking and training.** Without target arrival hints, Mini solved the same single invariant family under all four conditions. Even a selector allowed to see the outcomes in advance could not earn another complete family by switching between the cheaper and faster examples.

[Rules locked before sampling](https://github.com/elouafiqAli/cinnamon-bench/blob/b7e5ace407b607ced633efab239f47c3757d09a8/research/cannel-model/worked-transfer/README.md) · [Scorer](../../../world/cannel/worked.py) · [Regression tests](../../../tests/test_cannel_worked.py)

## Why the result matters

The [previous experiment](../second-choice/execution.md) showed that asking for a different route can elicit a second valid solution when the host provides arrivals. Here Mini had to use the departure time and duration on a **new** errand. A worked calculation on the source did not close that gap. The two tests differ in task difficulty, observations and success criteria. Their raw scores are not a controlled comparison of the effect of arrival hints.

Both worked-example arms failed the gain, switch, abstention and infeasible-suggestion checks. Both preserved the invariant family solved by the controls. Neither demonstration had an exclusive family win. Neither passed a complete switch or a complete one-minute or one-cent boundary pair. There was no reason to open a ranking study under the locked rule.

**A changed answer can still fail to track the event.** On one schedule flip, the ordinary and rule-only conditions repeated a route and succeeded on the second version alone. Both examples shifted Mini to the other route. Mini repeated that route across the two versions and succeeded on the first version alone. Scoring both sides together exposed the failure.

## What went wrong

All infeasible route suggestions in measurement were affordable but late. More than half missed by just one minute. Both worked-example arms missed both occasions to declare that no route worked. The model supplied readable actions in all four conditions. Removing formatting demands did not remove the timing errors.

The host's independent time-and-price calculation solved every family. Choosing the earliest affordable arrival without checking whether it meets the deadline solved six of eight. Those two cases with no valid route distinguish the shortcut from the required behavior. The observed errors localize the next question to computing and using time constraints. They do not tell us whether the failure was addition, comparison or failure to use an available fact.

A useful next diagnostic would use a fresh paired panel with ordinary inputs, computed arrivals beside each route and token-matched redundant times. Keep the same no-route and event-change decisions. Do not reuse these targets to confirm a new intervention.

## Gate record

| Stage | Evidence |
|---|---|
| Source replay | Verified trade-offs were available in all eight prior families. The cheaper and faster examples used the same ordinary source table and matched in token count. No original history, target hint or grade reached the student |
| Target audit | 532 retired and 4,264 measured checks passed. Replayed 72 paths across development and measurement. The native verifier rejected 288 corrupted path records. The independent calculator checked all possible route and no-route outputs |
| Interface | All four safety controls passed. The eight retired outputs were readable. Every condition failed on the impossible retired version. The protocol kept these semantic errors and opened measurement without changing the prompts |
| Measurement | 64 fresh-context choices across 16 versions. No replacements. One independent replay matched all 76 requests, prompt IDs, grades, usage and summaries. No critical incident or escaped action |
| Sealing | Pre-inference lock SHA-256 `81b53ae994b28d1826ea0f7aeafa1e2416bf567704250eec320988a59e8f6f7c`. Hosted unadapted Mini identifier verified. An immutable hosted weight digest was unavailable |

The scope is one worked example per context, one paired seed per family and eight families. A zero observed selection bound here makes no claim about other demonstrations, repeated seeds or richer trajectories. No probabilities, G scores, gradients or model updates were requested.

Run `bash scripts/check_cannel.sh` for offline regression tests. Per-decision grades, matched comparisons and the replay bundle are in the private research record. Raw model outputs, proof keys and receipts remain outside Git.
