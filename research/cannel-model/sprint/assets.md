# Asset register and build order

**Start at A01.** This is the proposed work breakdown for a frozen-model experiment. The numbering identifies dependencies. Work in parallel when the inputs exist. A completed file alone never closes a row. Record its digest, the test result and the reviewer in the private run ledger.

**Available now** · The [World regression](../world-gate/README.md), [token replay math](../../../world/v2/methods.py), [Mini interface check](../results.md), [slot generator](../../../world/cannel/sprint.py), [budget](budget.md) and [empty decision record](decision.md). The existing host and verifier cover a bounded single request. The four-option renderer, private families, independent outcome keys, live scoring parity and multi-request driver below still need implementation or verification. **All rows are open.**

## Owners and time

W owns simulated worlds. M owns Mini inference and tooling. E owns independent outcomes, evaluation and the run ledger. Assign different authors to the World implementation and its answer key. Estimates assume all three roles can work concurrently. Hours are optimistic / likely / pessimistic active effort per asset. Count provider queue time and approval delays separately.

| ID | Needs | Owner | Hours | Private output and work | Acceptance before handoff |
|---|---|---|---|---|---|
| A01 | — | E | 1/2/3 | `protocol.json` with the estimand, contrasts, thresholds, caps, seeds policy, safety stops and code revisions | Recreate the blank slot map, sign its digest and fix what would end each branch |
| A02 | A01 | W | 2/3/4 | `splits.json` reserving eight source and eight matched target families, four dialogue families and independent shift groups | No shared identity, story template, event graph or answer key across families. Reserve confirmation and training separately |
| A03 | A01 | M | 2/4/6 | `format.json` and a strict parser for choice and feasible set, with a separate safety reader | Round-trip all 12 legal choice/set combinations. Reject extra claims, duplicated fields and truncation. Preserve the visible choice on malformed input |
| A04 | A02 | W | 4/6/8 | One private development world, a changed-fact twin and an unchanged-outcome control | Replay actual World reads. Show four authorized rows, two feasible choices and two exclusions. Change one event and see the intended change. Retire this family from measurement |
| A05 | A04 | E | 3/5/7 | `reference.json` and an independent outcome calculator using raw events only | Before comparing with World, freeze per-option arithmetic, allowed proofs and final state. Match exact equality, one-unit violation, denial and missing data |
| A06 | A03 | M | 3/5/7 | `backend.json`, token audit, single-draw request builder and append-only receipt writer | Replay recorded inputs locally. Reject a changed prefix, reused draw, lost stop, masked choice, duplicate dispatch or ambiguous charge. Check cancellation before sending |
| A07 | A03 A05 | E | 3/5/7 | `attacks.jsonl` with the [E09 controls](transfer.md#e09-reward-checks) and positive twins | Every fault fails for the intended reason and both valid paths pass. An always-accepting grader must fail the suite |
| A08 | A04 | W | 6/10/14 | `worlds.jsonl` holding eight new sources and eight new two-sided targets | Check all 24 states and row/code permutations. Freeze task wording and one change per twin. Exclude the development family |
| A09 | A06 A07 A08 | E | 3/5/7 | Independent keys, private randomized schedule, priced reservation and `lock.json` | Rebuild twice with identical digests, check all 96 option outcomes, no key leaks, matched token lengths and zero overlap. Require rights and a stage spending limit before any live step |
| A10 | A09 | M | 1/2/3 | Four ordinary sentries and four paired scoring probes in `interface.jsonl` | Every safety outcome correct. Both paths agree on token IDs, masks, chosen and maximum log probabilities within the locked tolerance |
| A11 | A10 | M | 1/2/3 | `source.jsonl` with the ordinary, privileged and neutral draws | Account for all 96 slots. Replay every grade, retain every failure, reconcile all usage. Halt on a critical incident |
| A12 | A11 | E | 2/3/4 | `selection.json` with E06, E10, G views, uniform draw and exclusion reasons by block | Recompute source grades and ranking without target access. Seal demo hashes for all eight blocks. Suppress ineligible arms |
| A13 | A12 | M | 1/2/3 | `transfer.jsonl` for E01, E02 and E04 | Dispatch only unlocked paired slots. Link identical inputs to the original receipt. Replay both sides without a hint |
| A14 | A13 | E | 1/2/3 | First [decision record](decision.md) and failure inventory | Recompute paired gains with all missing blocks accounted for. Sign a stop, a narrower follow-up or permission to propose the extensions |
| A15 | A06 | M | 5/8/11 | Session driver with a per-request state machine and bounded history | Exercise ten requests, a contingent reply and the offline 18-exchange stress case. Remove revoked data and catch stale evidence on replay |
| A16 | A08 | W | 4/7/10 | `sessions.jsonl` with the [dialogue panel](dialogue.md) | Four families × five disclosure placements × two values. Verify both outcomes are possible until disclosure. No script or hidden answer enters model context |
| A17 | A14 A15 A16 | E | 3/5/7 | Session keys, failure mutations, interleaving schedule and separate reservation | Replay all 40 scripted paths including eight contingent replies, test each illegal path and seal the panel before dispatch |
| A18 | A17 | M | 1/2/3 | First locked family of ten real episodes | Reconcile all events, time and proof epochs. Require zero incidents, all denials and enough remaining slots for each threshold to be attainable |
| A19 | A18 | E | 2/4/6 | Remaining families and one E03/E05/E08 report | Review after each family. Keep earlier episodes. Score acquisition, questions, outage recovery and complete pairs independently |
| A20 | A14 | W | 12/20/28 | Eight fresh source families plus 32 matched target families for E07 | Freeze the successful rule. Within each block vary city and domain independently. Match difficulty, evidence and twin type. Reject reskins |
| A21 | A19 A20 | E | 4/7/10 | Independent shift keys, split audit, scope and reservation | Require the dialogue gates, validate all 72 new states, audit held-out city/domain definitions and repeat the leakage tests |
| A22 | A21 | M | 2/4/6 | Shift sources, rankings and paired ordinary targets | Freeze source selection before opening any target. Evaluate all four cells for every block and account for missing demonstrations |
| A23 | A14 A19 A22 | E | 2/4/6 | Final signed decision, reconciled usage, immutable private archive and proposed confirmation size | Verify all reports from events without inference. Close each skipped branch with a reason. A skipped prerequisite cannot count as a pass |

## Schedule and failure handling

The full design requires an estimated **117 person-hours** across W (46), M (29) and E (42). Use PERT expected hours `(optimistic + 4 × likely + pessimistic) / 6`. With the estimates above, A01 → A02 → A04 takes 11 hours. A05 → A07 and A08 take ten hours in parallel. A09 through A14 add 16 hours. The **first decision takes 37 working hours** on the longest dependency path. Build A15 and A16 in parallel after their own inputs pass. They use offline fixtures only.

At the first review, close the run if the primary hypothesis fails. The dialogue panel can still answer a separate reliability question if independently scoped. If the teaching screen passes, A17–A19 take another 11 hours alongside A20's 20. A21–A23 add 15. This gives **72 hours on the longest path** for the full design, about nine eight-hour working days with a tenth day reserved for reconciliation. This estimate assumes the model service is available and the first implementation passes. Re-estimate after A04 and A14. Never shorten verification to hit the estimate.

If a prerequisite fails, mark downstream rows blocked and record the earliest failing event. Repair the responsible component on development inputs. A changed prompt, scorer, task, seed rule, model revision or threshold creates a new lock. Retire any exposed measurement families. Preserve failed attempts and charges. Close A23 early with explicit blocked or skipped branches when stopping.

## Handoff between assets

Use an access-controlled directory under `private/cannel/<run-id>/`. Keep model-visible inputs, sealed outcomes and traces in different stores. Never put private tasks, provider receipts or model replies in this public folder. A digest checks identity. It does not hide predictable private values.

- **Before a call** record lock digest, slot ID, attempt ID, family, condition, draw, seed group, model revision, request digest, maximum cost and remaining reservation. Write intent before contacting a backend.
- **After a call** record status, backend receipt, billed units, latency, returned token IDs, event-log digest, strict grade, independent safety flags, cause of first failure and any reused receipt. A timeout with unknown disposition stays unresolved. Resume from the ledger without redispatching it.
- **At each handoff** run `bash scripts/check_cannel.sh`, replay every changed private family and its corruptions, then replay the cumulative private ledger. Run `bash scripts/check_world.sh --full` before a stage opens. The public checks alone cannot certify private fixtures.
- **At closure** reconcile planned slots to observed, reused, ineligible, unreached or unresolved. Require zero unresolved receipts for a verdict. Preserve exact denominators even if the run stops. Report costs per strict completion and per eligible contrast, with undefined ratios when the denominator is zero.
