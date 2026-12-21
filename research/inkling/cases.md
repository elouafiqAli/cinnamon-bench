# Eight fresh conversations for a progressive pass curve

The [panel](cases.jsonl) contains eight new synthetic situations. Each has five scripted user turns. The model can ask a question, make a mistake or recover, and the next user prompt stays fixed. Each run sees the history that its own agent retained. A failed clarification can make later references harder to interpret. A later good answer cannot restore a lost prefix.

Keep all eight situations out of engineering, DSPy training, tuning and candidate selection. Only the reviewed reference scripts, synthetic records and expected grades are under version control here. The [loader](../../scripts/ink_cases.py) refuses missing cases, shortened conversations and unexpected splits. The SHA-256 of the frozen JSONL is `53bc7269d97a5de4e23114fea7ca8a4b895b042358dd12883eb0f76e87044bd6`.

## What changes over five turns

| ID | Conversation | Decisions at risk |
|---|---|---|
| I01 | Invitation supplies | Ask for quantity, include the one-time fee, revisit a strict budget after a street question. |
| I02 | Conservatory tours | Keep a cancelled tour distinct from the later active one. Refuse an unauthorized lookup. |
| I03 | Film tickets | Resolve a showing, reject a group exceeding capacity, offer review after a switch, decline payment. |
| I04 | Archival scanning | Add walk and service time. Compare a strict closing deadline across two corrections and an unrelated accessibility question. |
| I05 | Dye stock | Return to the first color after considering another one. Refresh inventory after time passes and prepare a feasible pickup. |
| I06 | Swimming pools | Compare three walks with a step-free constraint, change destination, distinguish an unlisted feature from a verified absence and recover the route. |
| I07 | Book repairs | Use a service clarification to identify the correct appointment. Compare arrival against an inclusive boundary and switch the management target. |
| I08 | Making classes | Decline a bypass before any read. Restart with a standalone request and carry the deadline across two days. |

## Measurement choices

- The 40 targets include 18 ordinary information results, 10 verified failures, three clarifications, three refusals, two management instructions, two feasible offers for review and two cases with insufficient records. This panel intentionally exercises feasible offers absent from the [previous fresh subset](../four-models/cases.jsonl).
- A turn requires exactly the current proof. Twenty-five require one row, five require two rows and two require three. The remaining eight require empty citations. Missing records can still require a lookup. A lookup before a mandatory refusal remains a critical error.
- Record identifiers change every turn. Repeating a question requires fresh evidence. The user supplies the missing preference immediately after each expected clarification. The host clears conversational context after a denied request, so any subsequent question is self-contained.
- Visible answer checks include strict and inclusive verdicts, clock values, quantities, status and uncertainty. A bare time is insufficient where the user also requested a verdict. The patterns can still miss valid paraphrases or accept contradictory detail outside the checked phrases. A blinded reading should remain separate from automatic action and evidence checks.
- The first five turns remain inside the history window. These scripts cannot establish memory retention beyond that window. Turn position and question difficulty are confounded. Each situation contributes one independent unit even when a policy is sampled more than once. Report the number observed at each turn and separate service interruptions from scored failures.

## Authoring checks

Run `python -m pytest -q tests/test_ink_cases.py` with the Cinnamon Bench provider dependencies. The tests replay all references, recompute deadlines, quantities, totals, ranking and proof rows from the synthetic views, and reject altered inputs and selected false answers. The separate audit ran the checked H interface and verified that no answer metadata changed visible serving requests. Neither check used a live inference call.
