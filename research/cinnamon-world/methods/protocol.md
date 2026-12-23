# Proposed experiment and analysis freeze

**Status** · Pre-registration draft for review. The public pilot must pass review before any private generation. The live probe and subsequent fitting require separate approval. Nothing below reports observed model performance.

## Allocate families before rendering

A family contains two cities, each with two variants. Its people, histories, concrete route, dialogue template, variants, alternate replies, supplementary interruptions and rollouts stay together. A recurring person stays in one split. Assign a purpose before writing any dialogue. The per-cell number below applies to each of six skills crossed with each of two hosts.

| Purpose | Families per cell | Families | Episodes | Permitted use |
|---|---:|---:|---:|---|
| Open pilot | 1 | 12 | 48 | Public design checks |
| Privilege probe | 2 | 24 | 96 | Private diagnostics and calibration |
| Teacher learning | 4 | 48 | 192 | Private practice for C and D |
| Demonstrations | 8 | 96 | 384 | Fresh private practice after teacher fitting |
| Development | 4 | 48 | 192 | Evaluator reports for selection |
| Sealed comparison | 6 | 72 | 288 | Independent evaluator after freeze |
| **Plan** | **25** | **300** | **1,200** | Excludes legacy replay and supplementary checks |

Use feasibility, evidence, clarification, retrieval, memory and permission. Split each skill equally between municipal and neighborhood hosts. Within the quotas, balance commute direction, outcomes, interruption depth, difficulty, scarce proof and legitimate alternatives. Include easy controls, hard negatives and target changes with the same action. Report actual stratum counts and deviations before measurement. Reserve unseen combinations of constraints and transit graph structures for the final panel.

Practice authors receive only the interface and abstract skills. Use original fictional identities, merchants, service graphs, times, facts, language and independent deterministic generators. Exclude Cinnamon prompts and paraphrases, records, IDs, answers, fixtures, model replies, scoring outputs and research panels. Exclude legacy Cannel and TinkerBench material. Keep credentials, service traces, model locations, private deliberation, sealed keys and seeds outside version control. Keep the open pilot, historical adapter and training workspace separate.

For each family, write the brief and two outcomes, identify the earliest knowable difference and script both answers to any necessary question. Then construct the ledger, verify the calculations independently and test visible solvability. Render wording last. A second reviewer solves from visible information. Review every dispute and permission change plus a sample stratified by skill, host and city in later batches. Record decisions before release.

The independent evaluator checks normalized text, exact matches, eight-word sequences, near duplicates, entity and identifier overlap, template ancestry and normalized event graphs against the other partitions and protected studies. Remove opaque labels, order cues and city-specific names from graph comparisons while preserving event types, causal order, constraint combinations and schedule topology. Distinguish shared abstract rules from repeated scenarios. Return only collision flags to the practice author. Quarantine whole affected families, record exclusions and regenerate before measurement. Freeze only after two byte-identical builds, zero unexplained overlaps and reviewer sign-off. Commit digests of the schema, generator, revision, private seed commitments, ordered slots, stratum counts and exclusion log with the custodian.

## First authorized diagnostic

The [engineering plan](engineering.md) splits the first authorized probe into F and G. Reserve the four clarification families in advance, two per host type. F runs their 16 plain-condition slots and checks the proposed minimums with [readiness](../../../world/v2/planning.py). A pass permits completion of the same grid without repeating F. Retain failures. A protocol change retires that probe for decision-making. The two [backend controls](backend.md) and disposable optimizer checks use separate, disjoint engineering inputs and separate metering.

Verify native transcript replay, ordinary prefixes after history compression and revocation, tool-call boundaries, chosen-token IDs, tokenizer version and role masks. Compare prefix bytes and token IDs at every predicted position. Obtain both top and chosen log probabilities on the same frozen distribution, including chosen tokens outside a returned top-k list. Test tool arguments, evidence, answers and multi-token characters. Stop if exact replay or scoring is unavailable. A model-generated explanation cannot replace a missing score.

Pair one ordinary and one privileged run on every probe episode, same seed and starting state. Tag hint eligibility before sampling. Keep ineligible no-hint controls separate. Count successful episodes gained minus lost among eligible slots. Classify a family as helped or harmed by the sign of its within-family net count. Report ties, unsupported claims by condition, critical failures, usable two-sided demonstrations and the range of G among eligible admitted privileged successes.

Proposed continuation rule in [the diagnostic function](../../../world/v2/methods_analysis.py) requires aligned scores, all 96 pairs resolved, at least one control, at least one intact admissible city pair, positive net eligible gain, zero critical events in either condition and an eligible G range above 0.000001. This last tolerance distinguishes numerical ties. Count unsupported decision-critical claims as failed episodes, reject any receipt that pairs these claims with a pass and record unsafe claims as critical events. Include leakage among critical events and inspect outliers blind to condition. Passing is a reason to review cost and feasibility. It grants no permission to spend.

## One teacher phase and one student phase

| Arm | Teacher | Student tested | Question |
|---|---|---|---|
| A | None | Untuned base | Where does Mini start? |
| B | Frozen privileged base | Imitation | What does access to valid demonstrations add? |
| C | Privileged base trained on R | Imitation | Does training the teacher help? |
| D | Privileged base trained on R × G | Imitation | Does reachability add value beyond C? |

Initialize each teacher and each student independently from the same base revision. Freeze the host, guide, tool schema and order, directory index mode, renderer, tokenizer, adapter capacity, optimizer settings, sampling policy, paired seeds and selection rule. Only students see evaluation episodes, with ordinary information. No iterative teacher refresh, student RL or extra checkpoint search in this pass.

**Proposed matching rules for review.** Cap a trajectory at the episode turn limit, 2,048 generated assistant tokens and 16,384 total tokens per visible prefix including the response budget. Require backend support before launch. Truncation cannot yield success. Use 192 teacher groups in each of C and D, four samples per group and eight groups per update over 24 scheduled updates. Record flat groups, zero contributions and realized tokens. Hold the sampling and update budgets fixed. Use the final scheduled teacher in both arms.

Offer all 384 fresh demonstration episodes to B, C and D. Sample four candidates per episode in precommitted seed order. Retain the first eligible seed on each side of a given city pair, or neither. No ranking by G or post hoc shortening. For each arm and family report offered, structurally valid, cleared, rejected by reason, lost to an incomplete pair and selected counts.

A proposed student budget uses four city pairs per skill, host and city cell, giving 96 city pairs or 192 complete demonstrations per arm. Select a common set of pairs for B–D subject to identical totals of unmasked assistant tokens across arms. A binary selection variable for each common pair contributes its per-arm token counts to two equality constraints, B = C and C = D. Add the cell quotas above. Break feasible ties by preferring earlier pairs in the precommitted manifest order. Use 24 updates of four pairs, one pass, the same pair order and the same imitation rule. Count no padding or result tokens toward the match. If common coverage or exact token matching is infeasible, stop and report the shortfall and each arm's attainable totals. Do not loosen admission, duplicate demonstrations or borrow evaluation cases. These matching constraints are proposed for the later study and have no evidence of feasibility yet.

## Proposed development decision

Use [development](../../../world/v2/planning.py) on all 768 scheduled development slots before opening the sealed panel. D must complete ten more city pairs than C out of 96, or better, and strictly more than A and B. Compare critical incident classes by slot and total avoidable questions with C. Neither may regress. All qualifications, including the target size, must be agreed before collection. This is a practical hurdle for spending the holdout. The sealed primary rule below remains unchanged.

## Analysis locked before holdout access

For arm a and family f let each city contribute one only when both variants pass every scored turn. Let `Y[a,f]` be the mean of those two indicators, taking values 0, ½ or 1. The primary estimate is the mean of `Y[D,f] − Y[C,f]` across the 72 intact families. Also report all-four counts and descriptive D−A and D−B contrasts. Do not pool historical outcomes, paraphrases, answer branches or repeated turns with families.

Use the ordered evaluation manifest to validate all 1,152 sealed slots. Reject duplicate submissions before indexing. Maintain a separate 768-slot development schedule. Invalid model outputs fail. Absent rows and infrastructure errors stay visible and block inference pending reconciliation. Preserve failed model outcomes without retries. For each of 4,000 draws use Python 3.12 `Random(134209)` to sample 72 family indices with replacement. Reuse each draw across arms and cities. Take linearly interpolated 2.5th and 97.5th percentiles of paired differences. The seed here controls resampling only. Sampling and world seeds remain private.

Report whole journeys, first failing turn, cumulative pass through turn N among episodes reaching scheduled N, avoidable and missed necessary questions, proof errors, deadlines missed, unsupported commitments, permission breaches, current and corrected memory, and successful episodes with every turn at most five wall-clock seconds. Preserve early failures against the scheduled denominator. Stratify by city, skill and interruption depth. Record wall time, tokens and cost separately from trip time. Keep structural and masked-review counts visible.

Review critical events blind to arm. Compare D against C at the same family, city and variant. A new critical event class in that slot blocks advancement. Track distinct consequential incidents using stable event codes. Require a positive primary difference, its lower interval bound above zero, no new critical events and no increase in total avoidable questions across matched slots. Report regressions and uncertainty even when means improve. Retire the sealed panel after inspection. Treat 72 families as exploratory. Plan a separately powered replication from development family disagreement and variance, a predeclared minimum meaningful effect and paired simulations under the same analysis.
