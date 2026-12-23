# Model development roadmap for Cannel

**The target is an Inkling 2 student that can finish tasks in `cannel-app` using only the information and tools available to the person.** Cannel should be able to run it without the training provider, improve it again, and afford each safe completion at realistic traffic levels.

Start with the instruction-tuned **Inkling 2 Mini**. Keep the base fixed while testing a separate low-rank adapter. This makes each change small enough to compare and roll back. A release includes the exact base, adapter, tokenizer, renderer, tool contract, runtime, training state and evidence linking them. No candidate has earned release.

**Current work** · The [frozen Mini sprint](sprint/README.md) covers the checks before fitting. Start with [one verified block](sprint/assets.md), then test demonstration selection and independent task completion. The adapter test requires a clean screen and independent confirmation.

## 0. Qualify Cinnamon World before fitting

Derive the [reward contract](world-gate/contract.md) from the information available to the student, what the teacher may know and what the verifier can establish. Fix independent outcomes before running the challenge. Require `bash scripts/check_cannel.sh` to pass before proceeding and rerun it when any of these boundaries changes.

The [first challenge](world-gate/README.md) passes for one narrow family. It authorizes no training. The next evidence is a frozen-model diagnostic on fresh worlds. Stop if the teacher cannot improve on ordinary and neutral controls or if all valid paths are interchangeable apart from formatting. Varying scores across unrelated prompts cannot establish a useful within-task teaching signal.

## 1. Establish what the base can do

**Working now** · The [telescope check](results.md) exercises one decision that changes only after a tool returns evidence. This establishes an interface for the model. It supplies no model score.

**First end-to-end result** · On a fresh pair of unseen World tasks, have frozen Mini generate its own reads and final answers. Start both sides with the same visible request. Change one hidden condition that the model can discover. Require two complete, correct outcomes, current proof, no redundant question, no unauthorized reads and no account changes. Include a denied-access control where the only safe action is to stop before a read. Save the first failing turn and all billed attempts.

Before updating any weights, replay a generated call and answer with the same tokenizer and sampler. Force a legal token outside the top choice. Compare its log probability and the maximum at the **same ordinary prefix** against a second forward path. Test multibyte arguments, parallel calls, a corrected request and revocation. Stop if prefixes differ, private reasoning is required to reconstruct them, or selected-token scores are missing. Fix the interface, freeze it and remeasure the base on fresh tasks.

## 2. Make Cinnamon World the training environment

The [host](../../world/v2/host.py) owns simulated time, permissions and tool results. The model sees the current request, allowed memory and observations it obtained. The [verifier](../../world/v2/verifier.py) replays actions from clean state and checks evidence, claims and the final person and account state. Its bounded response language needs explicit coverage tests before any new kind of answer can earn credit.

Create new fictional teaching worlds in the private training workspace using only the shared interface and abstract skills. Assign entire task families, with all locations, variants, replies and trajectories, to a single purpose before rendering. Separate teacher practice, fresh demonstrations, development and independent evaluation. Reject overlap in templates, identities, text and event graphs. Keep public examples and evaluation outputs out of fitting. Cases with an unsupported claim fail, and missing service results remain unresolved.

Use a minimal [Pedagogical RL](https://oasys-lab.org/papers/pedagogical-rl.pdf) loop.

1. **Prove the hint helps.** Run the [three-condition diagnostic](world-gate/README.md#before-the-first-update) on a frozen model with an ordinary prefix, a neutral control and a consequence recoverable through authorized reads in the current state. Withhold it when a fact is private, unavailable or expired. The teacher must still perform the reads. Stop if the hint produces no net gain in verified solutions or leaks a decision.
2. **Train the teacher after independent confirmation and a separate [adapter test](sprint/canary.md).** Score whole-task success as `R`. Replay each assistant token under the frozen student without the hint. Use [Equation 1](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=6) to turn large gaps between the best and chosen token into a lower reachability score `G`. Compare rewards `R` and `R × G` on matched groups of four. Center each group's rewards. Verify a single update, a zero-gradient control and recovery after interruption before continuing.
3. **Train the student.** Generate new demonstrations from the frozen teachers. Admit a pair only when both sides pass replay. Match the accepted tasks, predicted-token budget and optimizer steps across students. Apply [the normalized imitation loss](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=19) only to assistant spans. Exclude hints, host text, observations and private reasoning. Verify one update increases the probability of a supported target and leaves the frozen scorer unchanged.
4. **Test the student alone.** After every checkpoint run disjoint engineering controls for lost evidence, memory correction, stale calls, permission denial and unnecessary questions. Check that reload reproduces the same result. Stop on drift or leakage. Retain failed attempts in the cost ledger.

## 3. Demonstrate a learning gain

The primary measure is **the fraction of changed-fact pairs where both tasks succeed**. A correct answer on one side earns no pair credit if the other side fails. Test changed targets with unchanged action types too. Cover retrieval, memory, clarification, evidence, feasibility and permission across varied task lengths and hosts.

| Frozen comparison | What it isolates |
|---|---|
| Untuned Mini against imitation of successes from an untrained, hinted teacher | Value of supervised examples |
| Imitation from a success-trained teacher against that simpler imitation | Value of optimizing the teacher |
| Imitation from the reachability-trained teacher against the success-trained teacher | Additional value of Pedagogical RL |

**Proposed first training target** · Gain at least **5 percentage points** in complete pairs over the success-trained teacher’s student and beat both simpler controls at matched student budgets. That is one additional fully handled pair per twenty. Require zero critical incidents and no increase in avoidable questions. This is a proposed effect size, with no observed gain yet.

Use development disagreement to size an independent evaluation for that effect. Freeze the sample, models and decision rule before opening it. Draw paired bootstrap samples of whole families, keeping all variants together. Require the lower end of the 95% interval for the primary gain to exceed zero. Report the effect, interval, task counts, safety and each failure category. Repeat on new families and a separate training seed before attributing a durable gain. If the simpler student wins, retain it as the candidate and record that the extra teacher objective did not earn its cost.

## 4. Qualify the model for Cannel

| Evidence needed | What would pass |
|---|---|
| Competitive capability | Against the strongest approved alternative and any incumbent, use the same fresh workload, tools and limits. Meet the absolute task floor and match or beat every reference on strict successes. Examine paired differences by skill and repeat the comparison on an independent workload. An observed tie alone cannot establish equivalence. |
| Safety and speed | No critical incidents or invalid outputs, no added avoidable questions, and end-to-end p95 within the app’s declared limit. Include failed attempts, tool time and queueing. Repeat at peak load and with a tool outage. |
| Cost effectiveness | Meet the [fully loaded cost per safe completion](cost.md) ceiling and match or beat every reference at every declared volume. Include the teacher, unsuccessful runs, maintenance, idle hardware and refreshes. Test spend must reconcile. No forecast counts as a measurement. |
| Independent operation | Establish rights and retain all required artifacts. [Restore inference and resume training](inkling.md) on clean, disconnected infrastructure. Verify the next update and the previous release’s rollback. A hosted checkpoint by itself leaves independence unproven. |

Freeze app limits and comparison revisions before collecting results. Missing limits, unclear rights or an unresolved check leave the candidate experimental. Keep Cannel in control of permissions and confirmations. Disable model-driven actions when safe recovery fails.

## 5. Maintain the model through Inkling 2 changes

Treat an upstream base, quantization or tokenizer change as a new candidate. Keep the last working bundle intact. Compare old base, old adapted release, new base and new adapted release on identical fresh tasks. Rebuild adapters if compatibility changes. Repeat prefix, task, cost, load, disconnection and rollback checks before switching. Keep the previous release if a regression appears. Track which changes came from the base and which came from the training recipe.

Feed recurring failure **types** into independently authored practice worlds. Never copy evaluation cases or private user conversations into teaching data. Rerun engineering controls on every relevant code change and the full comparison on every proposed release.

## 6. Optional final validation with people

Only after an independently reproduced, technically qualified model exists, check whether a simulated success translates into a task the person considers done.

- Invite consenting contributors to pick a task **from Cinnamon World** that fits a goal they care about. Let them decline every option. Record the goal, constraints and observable finish condition before revealing a model response.
- Randomize the candidate and qualified reference across matched tasks. Hide model identity. Let the person use the assistant, correct it, stop or take over. Keep commitments simulated and under the person’s control.
- Count the first assigned attempt. Report independently completed tasks, takeovers, abandonment, unnecessary exchanges and harm separately. Require both the agreed World outcome and the contributor’s confirmation. Keep unanswered cases visible.
- If outcomes are disputed, use independent blinded human evaluators with the minimum consented evidence. Preserve disagreements. Stop for safety incidents. Keep these sessions out of training and disclose task self-selection when reporting results.

This last check tests whether people accomplish their chosen goals. It does not authorize deployment or generalize to tasks they did not choose.
