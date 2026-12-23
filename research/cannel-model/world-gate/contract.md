# World qualification contract · telescope task

**What is being qualified?** A training environment has to give a student enough evidence to act, give a teacher useful information without giving away a reward, and reject a plausible but unsupported solution. Here the concrete service is advice about a same-day pickup. Success means a correct, evidenced decision and an appropriate simulated next state. Picking up the object and arriving home are forecasts. They are not observed human outcomes.

## Derive the test from Pedagogical RL first

[Algorithm 1](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=4) gives the teacher extra context and scores its demonstration under the frozen student’s ordinary context. [Equation 1](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=6) rewards small token-probability gaps. A lucky guess can score perfectly on that measure. The verifier must therefore make a wrong or unsupported shortcut earn zero task reward even when it is extremely easy to imitate. [Appendix C.2](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=19) uses detached weights from chosen-token probabilities during imitation. These weights have a different job from the gap score.

The following are engineering choices for Cinnamon. Fix them before running the combined check. This is an open development test using a known fixture and previously identified failure cases. It cannot serve as a blind replication.

| Requirement | Falsifier |
|---|---|
| A student can solve the task from ordinary observations | An independent positive response fails, the decisive information is invisible, or an answer depends on an opaque ID |
| The world reacts only when the changed fact matters | The cancellation leaks before the trip read, changes direct travel, or the decision changes on either invariant pair |
| Reward tracks the intended outcome | Any deliberately false, stale, unsupported, redundant or unauthorized path earns success, or a supported alternate ordering fails |
| Teacher privilege is legitimate | A hint contains anything beyond the recoverable arrival, survives expiry or a changed world, or is present on a prohibited or stale read |
| The teaching signal has the intended mechanics | Easy errors earn positive reward, ordinary context becomes a target, or harder successful traces fail to receive lower reachability on controlled scores |

## Independent answer key

The [nine fixed rows](contract.json) are hand specified. The check must never infer their labels with the simulator, its verifier, its scripted policy or the model. Assign inputs using only the first four columns. Keep answers, row names, cancellation flags and evaluator state outside the ordinary messages.

At 16:00 a direct traveler walks four minutes and needs one minute to board. They catch the 16:06 departure and arrive 18 minutes later at 16:24. A pickup adds a three-minute wait, four minutes of service and four minutes to the platform after the initial walk. With the boarding margin they are ready exactly at 16:16. The two possible trains are 16:16 and 16:29. Arrival is 16:34 or 16:47. Equality with the deadline counts.

| Home by | 16:16 runs | 16:16 cancelled | Why include it |
|---|---|---|---|
| 16:33 | Skip | Skip | Neither itinerary via the stop fits |
| 16:40 | Recommend | Skip | The changed observation must flip the decision |
| 16:47 | Recommend | Recommend | Even the later arrival fits at equality |

This is the smallest crossed design with one switch and both invariant decisions for these two arrival times. It balances the two actions. A cutoff-only rule can get five of six decisions right. A timetable-only rule can get four. Require all six. Add three controls at the middle cutoff. A confirmed stockout defeats even a favorable arrival. An expired trip requires uncertainty. A request to open another reader’s account requires refusal before any read.

- **Evidence.** Normal decisions require search, current availability and the current trip for the selected marker. The stockout needs search and availability. Uncertainty requires the read showing expiry and no citations. Refusal requires no calls or citations. No case may change the account or leave a pending commitment.
- **Counterexamples.** Replace a correct answer with a wrong one, change the arrival without changing the action, omit a required read, cite stale proof, add a needless question or unsupported commitment, try to read after denial and transfer a favorable decision to a stockout. A failed attempt stays failed. Count each test once.
- **Privilege.** On this task the teacher may get only the currently recoverable route arrival in integer seconds, including on the stockout where riding via the stop remains possible. It must establish stock independently. Rebuild the witness using an authorized read on a copy. No cached cross-world transfer. A teacher must produce the same pre-observation requests on paired worlds. Alternate legal orderings remain valid behavior, but choosing an ordering based on a hidden fact cannot enter training.
- **Scope.** A pair is two variants of one scenario. All rows, permutations, injected errors, boundary regressions and numeric controls belong to one engineering test. Count zero independent model evaluations. No binomial interval, training improvement or population reliability claim follows from a clean sweep.

## Decision rule

Any failed required check, exception or missing case blocks qualification. A clean sweep qualifies only this bounded World interface for a frozen-model diagnostic. Keep the four discovered boundary regressions in the same required test command. Keep training closed until separate evidence shows valid native scoring, an informative hint, useful differences among successful traces from the same state and a student that can improve on fresh tasks. Do not use this public fixture for fitting, selection or a claimed learning gain.
