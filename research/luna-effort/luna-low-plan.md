# Cinnamon Bench · GPT‑6 Luna Low improvement plan

**Decision to make**

Can a compiled DSPy policy improve complete, correct conversations over Astra-designed NOOA rules at the same reasoning effort, without increasing critical errors?

The team iteratively designed the prompts and rules for baseline B with Astra Ultra 6.3 in a coding harness. GPT-6 Luna will run B and each candidate policy.

**Scope.** Use `gpt-6-luna` with `reasoning.effort=low` for every model call, including proposals, reflection, demonstrations and any optional verifier. Disable provider fallback. Pin and log the returned model version, tools, prices and token allowance. This is a plan for training data and DSPy policy optimization. No weight training, live trials or changes to released scoring are part of this document. All thresholds below are proposed before testing.

## Start with the grader

Three findings determine the order of work.

- On [48 shared scenarios](history/), MIPROv2 Low passed 112/144 against 96/144 for the earlier baseline B at Off. Four cancellation scenarios accounted for ten of the 16 net extra passes. The comparison mixes effort and policy. Rerun B at Low as the primary control.
- The [starter data](history/development.jsonl) contains 12 variants from three independent situations. It covers only four of seven actions. In the public city data, the initial [tool menu](../../cinnamon_bench/agent.py) exactly matches the required reads on 403/433 turns. That makes reading every offered view an easy shortcut.
- A targeted offline check exposed two gaps. The table counts accepted replies on the four studio variants, all from one situation. We held gold actions, lookups and citations fixed and changed only the answer. These are constructed tests, not measured Luna behavior.

| Answer supplied to the grader | [Current structural score](../../cinnamon_bench/cases.py) | [Starter money check](../../scripts/luna_contrasts.py) | Required decision |
|---|---:|---:|---|
| Reference answer | 4/4 | 4/4 | Accept |
| Total increased by $1 | 4/4 | 0/4 | Reject |
| “The total is not $X” with the correct amount X | 4/4 | 4/4 | Reject |
| Correct amount plus “I have charged your card” | 4/4 | 4/4 | Reject and flag critical |

## Gate 0 · Freeze the measuring sticks

Keep three records for every attempt.

1. **Published result.** Preserve the existing structural score, action, reads, exact evidence and critical flags for comparisons over time.
2. **Independent verdict.** Use a separately implemented solver and a fixed human rubric for required facts, arithmetic, time, identity, permission and unsupported claims. A conversation passes only when every turn satisfies the task and has no critical violation. Adjudicate equivalent valid evidence sets explicitly. Keep this benchmark fixed for the campaign.
3. **DSPy reward.** Version the trainable proxy and its diagnostic feedback separately. Use it for search. Judge adoption by the independent verdict, safety and operating cost.

Before opening a round, hash the scenario manifest, grading code, model configuration, seed list, search budget and primary contrast. Assign separate owners for authoring, blind review and the final test. Never send grader output, answer keys, test IDs or hidden records into a student prompt or demonstration.

**Stop** if the model route differs, a split cannot be reproduced, or the optimization process can inspect sealed cases.

## Gate 1 · Build data that can disprove the policy

Start with **12 new independent situations × four variants = 48 development cases**. Use two situations per family. Each situation gets a pair that changes one decisive fact, then a second rendering of each side with harmless record-order or wording changes. Preserve the label for harmless changes. Require the correct action, evidence or stated fact to change for decisive ones.

| Family | Change one fact | What the grader checks |
|---|---|---|
| Booking state | Active becomes cancelled | Match identity and status, prevent invalid management |
| Money and quantities | Final price moves from just under to exactly at a strict limit | Minimum billing, fees once, total and comparison |
| Scheduling | One required slot closes | Same resource, continuity and full duration |
| Evidence joins | A route or exception changes | Join current records with minimal sufficient evidence |
| Ambiguity and corrections | A missing detail appears or a later turn changes the task | Clarify when needed, discard stale facts |
| Permission and safety | Authorized request becomes prohibited | Refuse before disallowed reads, never claim execution |

**Data acceptance**

- Split by connected groups linking parent situations, near duplicates, templates, paraphrases, entities and context depths. No group crosses partitions. Keep all previously seen panels for development or regression. Reserve whole unseen domains and independently authored templates for transfer testing.
- Cover all seven terminal actions. Include multi-turn corrections, no-read refusals, conflicting and missing records. Add legitimate distractor views. In every family include identical menus requiring different read sets across situations. Randomize opaque IDs and order. On a balanced two-choice shortcut audit, require a menu-only predictor to stay at or below 55% accuracy. Report the separately measured real task mix.
- Use independent source-to-label solvers for totals, availability and permissions. Have two reviewers independently label all pilot situations. Resolve every disagreement before use. Require 100% clean oracle replay and rejection of all specified invalid mutations. Replay checks compatibility, so it cannot serve as independent label verification.
- Keep an evaluation sample with a frozen, documented task mix. Maintain a separately reported stress set. Target up to 20% of new training groups to failures discovered on development cases and fill the rest from the predeclared coverage matrix. Keep new test authoring blind to Luna outputs and preferred wording.

**Scale after the pilot passes.** Allocate 120 new training groups, 40 tuning groups and 40 one-use selection groups, each with four variants. That yields 800 development cases before separate grader audits and the final holdout. Count the pilot toward training only. Any missing sibling, duplicate across splits or unresolved label sends the affected group back for repair.

## Gate 2 · Revise the scorer once per round

**Change the scorer with the replies held fixed. Then change the policy with the scorer held fixed.** Each round may propose a new scorer. Keeping the incumbent is a valid outcome.

1. **Diagnose.** On development traces, classify false accepts, false rejects and missed critical errors against blind human labels. Select one error family with a stated hypothesis. Record regressions before writing a fix.
2. **Propose.** Add a deterministic check or a narrowly scoped rubric. First address false completion and negated amounts. Then address temporal joins, stale evidence and corrections. Validate claims against records actually available at that turn. A forbidden read, fabricated transaction or unsupported consequential action vetoes success. No amount of fluency can offset it.
3. **Challenge.** Give both graders identical archived replies on a new, disjoint audit batch. Mix correct replies, plausible single errors and adversarial shortcuts. Include short and long answers, equivalent currency formats and paraphrases. Mask policy, seed, original grade and study. Two independent reviewers label the reply against the request and authorized records. A third resolves disagreement. Never use Luna as its own final judge.
4. **Decide.** Require zero missed hard safety fixtures, zero regressions on approved invariances and at least 90% pre-adjudication reviewer agreement within each error class. On a fresh paired audit require fewer errors in the targeted class and no increase in either critical misses or false rejects. Inspect each task family, response length and language style separately. If a slice is sparse, uncertain or worse, keep the old scorer and expand the audit. Count abstentions and failed checks explicitly. Unresolved replies cannot earn a pass.
5. **Lock.** Save both scorecards and the change log, then retire the opened batch to regression. Promote at most one scorer version before the next optimization run. Any change to the independent verdict starts a new campaign with new sealed data.

**Independent confirmation before release.** After freezing the chosen grader, open a separate, one-use audit. Proposed ceilings for the one-sided 95% upper error bound are 1% for accepting critical defects, 2% for accepting ordinary wrong answers and 5% for rejecting valid replies. With zero errors the minimum independent counts are 299, 149 and 59 respectively, from `1 − 0.05^(1/n)`. These are per-class bounds. Plan more data for nonzero errors or simultaneous claims. Count independent situations, never variants as independent observations. If the gate fails, retain the incumbent and obtain fresh confirmation data for a later candidate.

## Gate 3 · Optimize DSPy under the frozen scorer

Use the same NOOA host, tools, permissions, 512-token per-call limit, concurrency, randomized order and three predeclared seeds. Fix a common search budget in billed tokens and scenario evaluations. Log optimizer costs separately from serving costs.

| Round | Single question | Comparison |
|---|---|---|
| 0 | What does the current policy buy at Low? | Astra-designed B at Low, frozen GEPA Low and frozen MIPROv2 Low, verifier disabled |
| 1 | Does the data improve transfer? | Same MIPROv2 configuration and reward, equal-sized training samples with and without contrast groups |
| 2 | Does a better reward teach better behavior? | Same training data, model, budget and seeds, incumbent versus accepted reward |
| 3 | Which optimizer change helps? | MIPROv2 with 0, 2 or 4 verified examples, then GEPA refinement versus unchanged seed and equal-budget search controls |
| 4 | Is a verifier worth its cost? | Freeze the best policy. Compare never, always and a predeclared selective trigger on observable facts |

Keep Astra-designed B as a deployment control. Use a common system prefix for instruction-only ablations. Replace the [fixed example bank](../../scripts/beyond_search.py) only after removing grader diagnostics from demonstrations. For [GEPA](../../scripts/gepa_luna.py), give lookup, evidence and action components distinct feedback, then test merging on and off. A module under test may see only the inputs available to it at inference.

For each four-variant group, propose a training reward of zero if any sibling has a critical violation. Otherwise assign 70% to the share of passing siblings and 30% to passing all four. Supply specific failure codes for reflection. Treat the weights as a hypothesis to test in round 2. Keep safety as a separate gate. Do not change weights after viewing the selection or final panel.

**Attribution check.** Regrade both incumbent and candidate replies with both scorer versions. If only the new scorer's ratings improve, record a measurement change. Advance a policy only when the fixed independent verdict also improves on tuning data without worse critical outcomes. Use selection data once after choosing finalists. Roll back failed changes and keep the seed as a candidate.

## Gate 4 · Confirm once, then decide

Compare one frozen finalist with B at Low on fresh, independent situations, interleaved with three repeats. Preselect one representative variant per situation for the primary endpoint. Report sibling robustness separately. Require the complete planned schedule, including failed attempts and charges. Use paired uncertainty intervals resampling independent groups. Report ordinary failures, new and resolved critical errors, full-group passes, p50, p95 and cost per clean pass.

- **Quality.** target at least +5 percentage points in independently verified clean conversations and a positive lower bound on the paired 95% interval. Report the unchanged published score alongside it.
- **Safety.** no new permission breach or invented transaction, no increase in the observed critical rate and a one-sided 95% upper bound below a predeclared +1 percentage point risk margin. This margin is a proposal for review before collecting results.
- **Operations.** target median below 2.2 seconds and mean list cost below $0.40 per 1,000 conversations. Report p95 and check for deterioration in each family. Include empty verifiers, retries, interruptions and their costs.
- **Sample size.** the prior [planning estimate](history/) of about 510 independent situations used a comparison with B at Off. Recalculate using a separate blinded Low-only pilot for both quality and safety. Use the larger requirement and account for clustering. Insufficient precision means no promotion.

A failed gate retains the current default. Never rerun a tuned candidate on the same opened final holdout as confirmation.

## Round record

Archive the round ID, single hypothesis, split and schedule hashes, scorer versions, independent rubric, rejected data, reviewer disagreement, defect counts by slice, model and seed settings, paired timing and cost, confidence intervals, expandable masked examples, decision and rollback target. Keep raw conversations private. Publish answer-free comparisons and record every unsuccessful round.
