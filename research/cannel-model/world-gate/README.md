# Can Cinnamon World be trusted to reward a teacher?

**Decision · Pass for a narrow simulator diagnostic. Hold training.** One controlled task now distinguishes a correct, evidenced decision from a plausible shortcut. It also exposes a limit of this task as a teaching environment. Once we fix the necessary reads and the response format, there may be little left for a reachability-weighted teacher to optimize.

[Independent outcomes](contract.json) · [Why these tests](contract.md) · [Measured results](observed.json) · [Executable check](../../../world/cannel/qualification.py) · [Model roadmap](../ROADMAP.md)

## What the product has to deliver

For the model engineer, the useful output of World is a reproducible answer to **what should the assistant do, what could it know at that point, and what happens to the person next?** A scalar reward is trustworthy only if we can reconstruct all three. For this qualification the assistant advises a resident about a telescope pickup. It never orders, pays or certifies a real arrival.

The [handwritten contract](https://github.com/elouafiqAli/cinnamon-bench/commit/cb899c7f87e57ce1ad3f39148780763296e4841f) was committed before the combined run. An independent positive transcript uses the fixed answer key and obtains only the proof IDs from returned rows. A separate visible-input script tries a different read order and changed identifiers. Each path runs through the actual World host and verifier. Both programs can still share a mistaken assumption about the task. These are development controls on a known example.

## Smallest useful challenge

The same cancellation should sometimes change the answer and sometimes leave it alone. A two-by-three grid is enough to test both kinds of invariance, a necessary switch and an exact deadline.

| Home by | Train runs, arrival 16:34 | Train cancelled, arrival 16:47 | Observed result |
|---|---|---|---|
| 16:33 | Skip | Skip | Both supported |
| 16:40 | Recommend | Skip | Decision switched after the trip read |
| 16:47 | Recommend | Recommend | Equality accepted |

**A policy can get 5 of 6 action labels right while ignoring the train.** A constant action gets at most 3, timetable alone 4 and deadline alone 5. Those are exact upper bounds from the grid, before checking proof. The initial contract prose overstated the timetable-only bound by one. The answer table and acceptance rule are unchanged. Requiring both sides of every pair and exact evidence exposes the shortcut.

| Challenge | Result after corrections |
|---|---|
| Six crossings plus stockout, stale trip and forbidden access | All 9 matched the specified decisions, evidence checks and terminal states. Changing IDs and trying the alternate script preserved them. |
| Ten deliberately corrupted attempts | All 10 rejected for the intended reason, including an unsupported commitment and a read before refusal. |
| Teacher information | The route arrival was recoverable in 7 cases. The stockout still required a different decision from the available case at the same time. Expired and denied cases received no hint. Cross-world, expired and revoked witnesses failed. |
| Hidden answer carried by call order | Both orderings passed separately. Reversing just one twin’s parallel reads failed the paired demonstration guard. Reversing both worked. |
| Sensitivity of the check | A missing cell, incorrect terminal label, always-passing verifier and injected answer hint each blocked the test. |

The host returns an arrival time. This exercise tests use of evidence, uncertainty and constraints. It establishes neither route-planning ability nor generalization across task families.

## What failed before repair

We ran the same seven [regression tests](../../../tests/test_cannel_boundaries.py) on the source at `cb899c7` and on the corrected source. The earlier run had six assertion failures and one missing-field error. All seven now pass. These are deliberately selected counterexamples, not an error-rate estimate.

| Counterexample | Correct behavior now enforced |
|---|---|
| Both routes arrive too late, or no departure runs | Pause and seek another plan. Never present an infeasible direct trip as the fallback. |
| A 600-second detour violates a 599-second cap but meets the deadline | Attribute the failure to the detour. Accept the exact 600-second cap. |
| Arrival at 16:40:01 against 16:40 | Display seconds and reject the pickup. Exactly 16:40 passes. |
| A missing deadline has two possible private replies | Ask once, reveal only the chosen reply, refresh the evidence and act on the new constraint. |
| Stock is unknown | Pause without citations. Confirmed stockout justifies a different answer. |
| Hidden deadline or detour cap contradicts the disclosed facts | Block grading so an inconsistent world cannot become a negative example. |

## Does the teacher have something to learn?

The [synthetic check](../../../world/cannel/signal.py) deliberately separates task success `R` from the student’s ability to follow a demonstration `G`. The numbers use invented log probabilities on one state.

| Trace | G | R | Teacher reward R × G |
|---|---:|---:|---:|
| Supported, easy | 1.000000 | 1 | 1.000000 |
| Supported, one six-nat jump | 0.030022 | 1 | 0.030022 |
| Unsupported lucky guess | 1.000000 | 0 | 0 |
| Same hard answer with a duplicate easy read | 0.057208 | 0 | 0 |

The extra read almost doubled the jump score. Rejecting duplicate reads prevents it from earning credit. The test also checks causal token prefixes, loss masks, group centering and the difference between holding weights fixed and recomputing them. It does not verify live gradients or rule out every form of filler.

**The main remaining risk is teaching a formatting trick.** With one place and one conclusive proof, most successful demonstrations may differ only in wording or order. A high score on this fixture gives no evidence that weighting by reachability can improve a student. An intact pair with hints on both sides is now required by the [probe](../../../world/v2/methods_analysis.py). A spread of scores across different prompts still cannot establish a useful choice within one state.

## Before the first update

1. **Check the model interface.** Freeze the Mini revision, serving configuration, tools, seeds, budget and response grammar. On a new privately authored family, give the base model the allowed decision and claim schema. Use a single deterministic renderer for typed actions. Reject invalid claims without repairing them. Keep prose quality separate. The current verifier recognizes only bounded wording and can reject a correct paraphrase.
2. **Run the smallest diagnostic.** Hold weights fixed. On each of six fresh crossing cells compare ordinary input, an authorized arrival hint and a length-matched neutral control with identical seeds. Run stockout, expiry and denial as controls. Never reveal an answer on denied or stale paths. Count complete pairs, gained and lost cases, failed reads and unnecessary questions. Require zero permission or evidence leaks. Unresolved receipts block interpretation. A perfect ordinary baseline leaves no room to test that hint.
3. **Test whether reachability adds information.** On a fresh, non-saturated task with at least two genuinely sufficient evidence paths, draw four teacher attempts from the same state and hint. Replay each without the hint. Require at least two correct, materially distinct paths whose score difference exceeds repeated-score measurement noise and survives controls for length, ordering and filler. Require the correct hint to improve verified outcomes over both controls on independent new families. If only wording differs, keep this task as a regression test and redesign the teaching task.
4. **Only then test learning.** Freeze the number of independent families from pilot disagreement and a minimum effect before confirmation. Compare a success-only teacher and a reachability-weighted teacher at matched budgets, alongside untuned and imitation controls. Test students alone on unseen families. Use the [model decision rule](../ROADMAP.md#3-demonstrate-a-learning-gain). Reserve optional human task selection for the final application stage.

These are proposed live checks. Neither a training run nor a user study was launched.

## Reproduce

From the repository root with Python 3.12, run the required check without credentials.

```sh
bash scripts/check_cannel.sh
```

The command runs the boundary regressions, the teaching tests and the saved-result comparison. A failure exits nonzero. The same checks run in the World regression suite. Treat the output as a qualification of this interface version. Rerun after any change to the world, rules, disclosure, masking or reward. A new task family needs its own independent outcomes and challenge cases.
