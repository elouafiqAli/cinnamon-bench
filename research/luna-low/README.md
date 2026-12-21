# Can DSPy beat Astra-designed rules in NOOA at the same reasoning effort?

**Keep Astra-designed B as the control.** GPT‑6 Luna Low using MIPROv2 followed by GEPA passed 98 of 144 conversations on the new pilot. B passed 91. The tuned policy gained 20 passes, lost 13, introduced seven critical flags and cleared three. Its seven-pass lead fell to two in a sensitivity check that allowed another complete citation set on one swimming-pool task. We have no evidence of a reliable overall win.

The team iteratively designed the prompts and rules for baseline B with Astra Ultra 6.3 in a coding harness. GPT-6 Luna ran every policy in this study. The experiment compares a previously refined baseline with DSPy policies at the same inference effort. It does not match their development budgets.

[Study design](protocol.md) · [Source notes](practice.md) · [Pilot construction](worlds.md) · [Paired results](results.json) · [Failure analysis](diagnostics.json) · [Costs](accounting.json) · [Release criteria](../luna-effort/luna-low-plan.md)

## What changed from the previous comparison

The [previous comparison](../luna-effort/history/) mixed reasoning effort, policy and run date. On the **same 48 North and South cases**, three runs each, we now have a within-round Low control. Four earlier cancellation cases supplied ten of the 16 net passes in the old cross-effort comparison. The earlier margin did not recur.

| Study | Astra-designed B | Frozen GEPA | Frozen MIPROv2 |
|---|---:|---:|---:|
| Earlier Off, no verifier | 96/144 | 91/144 | 102/144 |
| Previous Low, no verifier | unmeasured | 92/144 | 112/144 |
| Current Low, no verifier | **109/144** | 98/144 | 105/144 |

The full replay, panel J, added 24 previously seen cases. Every policy ran with the same Low setting, NOOA host, function schemas, permissions and 512-token response cap. The order varied within a matched case and repeat. The primary descriptive comparison was frozen MIPROv2 against B. It gained 23 passes and lost 31, a change of −3.7 percentage points with a paired 95% interval of −13.0 to +5.1. We did not use this replay to pick a DSPy winner.

| Policy | Pass / 216 | Critical | Passed all 3 / 72 | Median | p95 | USD / 1,000 |
|---|---:|---:|---:|---:|---:|---:|
| B · Astra-designed rules | **160** | 20 | 43 | 2.29 s | 6.08 s | 0.342 |
| G · frozen GEPA | 151 | 24 | 42 | 2.30 s | 5.57 s | 0.351 |
| M · frozen MIPROv2 | 152 | **18** | 43 | 2.23 s | 4.80 s | 0.368 |

## Fresh development pilot

Panel P used **12 new situations**, each with two decisive states, two orderings of the records and three repeats. One example changes a single fee by a cent to reach a strict spending limit. The other rendering reverses the records and should preserve the answer. The optimizer never received these tasks. We committed the controlled example experiment after the replay and before collecting any pilot results.

| Policy | Pass / 144 | Critical | All 3 / 48 | All 4 / 36 | All 12 / 12 | Median | p95 | USD / 1,000 | 95% interval vs B, pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B · Astra-designed rules | 91 | 17 | 22 | 8 | 0 | 1.94 s | 4.37 s | 0.314 | baseline |
| G · frozen GEPA | 90 | 23 | 25 | **15** | **4** | 1.88 s | 4.28 s | 0.312 | −11.1 to +11.1 |
| M · frozen MIPROv2 | 95 | 14 | 27 | 14 | **4** | 1.89 s | 4.24 s | 0.337 | −9.7 to +17.4 |
| D · rules + 2 examples | 92 | **10** | 26 | 12 | 2 | 1.82 s | **4.01 s** | 0.351 | −7.6 to +11.8 |
| F · rules + 4 examples | 87 | 12 | 24 | 12 | 2 | 1.89 s | 4.32 s | 0.435 | −13.2 to +9.7 |
| T · new MIPROv2 | 90 | 22 | 25 | 13 | 3 | **1.81 s** | 4.06 s | **0.304** | −10.4 to +10.4 |
| E · GEPA refining T | **98** | 21 | **29** | 13 | 3 | 1.88 s | 4.09 s | 0.323 | −5.6 to +16.7 |

**Reading the table.** A pass requires every turn to pass the [structural checks](../../cinnamon_bench/cases.py) with no critical flag. These check the chosen action, required lookups, exact citations and presence of a reply. They do not establish factual correctness. A failed review or booking-management action can be critical even in this read-only simulator. No booking or payment actually happened.

“All 3” counts cases passing every repeat. “All 4” counts situation and repeat pairs where every variant passed. “All 12” counts situations where all four variants passed on all three repeats. Time covers a full conversation. Costs include failures and use recorded token counts at the configured list rates. Concurrent service load can affect timing. Intervals use 4,000 paired bootstrap resamples of whole situations. Comparisons are exploratory, unadjusted and all include zero. The effective pilot sample is twelve situations, far too small for a release decision.

### What the averages conceal

- **Two situations drove the improvement.** E gained six passes over B on the helmet-shop lookup and four on the swim lane. It lost three in aggregate on the other ten. E improved on T by eight passes, but they both passed all four variants 13 times and all twelve visits in only three situations.
- **Fewer critical flags can mask the same failure.** D had seven fewer than B, all of the net change coming from the boot fitting. Both solved just 1/12 there. D added an active and a cancelled booking example to B. F added two price examples to D, increased cost by 24% over D and lost five passes. Topic, length and example count changed together.
- **Many failures start with missing sources.** Across seven policies, 75/84 boot-fitting visits missed a required lookup linking the reservation to an address. Another 56/84 radio-booth visits lacked a required lookup linking accessibility to availability. This motivates an explicit check for which sources establish each requested constraint.
- **A model can learn a grading convention.** On the two closed-lane cases, all 42 visits got the decision and required reads right. The exact citation rule failed 35. In the private reader, open the pool example above the diagnostics, or compare B and E on P07, repeat 1. B cited the three consecutive lane 5 records. E cited the closed 07:20 record alone. Both identified the gap.

[Post hoc sensitivity check](sensitivity.json) · We rescored P07 and P18 allowing a second proof consisting of exactly the three requested lane 5 slots. No unrelated records, partial supersets or critical failures qualified. Everything else stayed fixed. B rose to 96, E stayed at 98 and frozen M rose to 101. This changes the ranking without changing a single answer. We kept the original grades and used neither alternative for search. Human reviewers still need to judge what the explanations actually support.

## From reading to experiments

The following hypotheses came from the original papers. The linked [practitioner notes](practice.md) connect the implementation to Hamel Husain’s scoped tests, Eugene Yan’s evaluator error analysis, the agent-evaluation engineering article, OpenAI’s evaluation guide and the DSPy documentation and source. The patterns informed experiments. All live model requests here used Luna Low.

| Research | Hypothesis applied here | What we learned |
|---|---|---|
| [Khattab et al., DSPy, §4](https://arxiv.org/pdf/2310.03714) | Separate compilation from serving. Expose one native policy predictor and render its learned instruction and examples back to NOOA. Use authored demonstrations with no grade keys. | Both selected policies served as plain instructions without demonstrations. Compiling worked. The old advantage disappeared under equal effort. |
| [Opsahl-Ong et al., Optimizing Instructions and Demonstrations, §3 and lessons 1 and 4](https://arxiv.org/pdf/2406.11695) | Jointly search instructions and example sets. Separately hold the Astra-designed prefix fixed to measure two particular additions. | The first pair improved consistency. The second pair cost more and solved fewer cases. The joint winner used zero examples. |
| [Agrawal et al., GEPA, §3](https://arxiv.org/pdf/2507.19457) | Use training records and typed failure feedback to revise a policy chosen from a per-example Pareto frontier. | Two seeds yielded a revised winner, one kept its starting policy. The strongest change on the pilot is sensitive to how citations are graded. |
| [Ribeiro et al., CheckList, §2.2](https://arxiv.org/pdf/2005.04118) | Test basic functionality, invariance to harmless changes and the expected response to a decisive change. | A deterministic grader caught all 240 specified mutations, then missed unrelated errors on fresh prose. Passing fixtures is insufficient. |
| [Gardner et al., Contrast Sets, §2.2](https://arxiv.org/pdf/2004.02709) | Test local consistency on all siblings, including corrections and near matches. | Frozen GEPA solved fewer individual visits than B but passed all four variants 15 times versus eight. |
| [Yao et al., τ-bench, metrics](https://arxiv.org/pdf/2406.12045) | Count success on every repeat and on every variant. | B passed 63.2% of visits and no full twelve-visit situation. This is a read-only adaptation of the reliability idea. It has no simulated user or changing database. |

### What ran

[Optimizer code](../../scripts/luna_lab_search.py) · [Search contract](search-protocol.json) · [Seed reports and exported instructions](selected.json) · [Evaluation hashes](protocol.json)

1. Three separate DSPy 3.5.1 searches used seeds 141, 271 and 577. Each started with G. The training bank contained 24 older cases and 12 starter contrasts. Tuning used 12 other cases. Selection used 24 more. All are development data and some were used in older experiments. We excluded duplicated prompts from question-and-answer demonstrations so that two contradictory answers could not be shown without the deciding records.
2. MIPROv2 with Optuna 4.5.0 used five instruction slots including G, five example sets including empty, and 14 trials plus the seed. Full validation meant 180 conversations per seed. We supplied authored examples through a custom adapter and disabled automatic trace bootstrapping. The scalar reward was 1 for success, 0.5 for an ordinary failure and 0 for a critical failure.
3. GEPA refined each MIPROv2 winner with the examples fixed, four training items per reflection, Pareto sampling and no merging for the single predictor. A tie on the small batch could advance to full validation. The 88-call target is checked at iteration boundaries. Actual visits were 92, 88 and 92. This was extra search effort, so comparing T with E does not isolate the algorithm from more computation.
4. Five distinct policies survived from six entrants. GEPA retained T271 unchanged. Each unique text ran twice per selection case. The ranking prioritized passes minus critical flags, then fewer critical flags, shorter instructions and seed order. T141 passed 31/48 with three flags. T271 passed 33/48 with five. E141 passed 35/48 with three. Both winners were frozen before pilot results.
5. The two demonstration controls kept the original prefix and included the development request, visible records without row identifiers, and the authored reply. The live NOOA loop never received the grading reference for an evaluation case. No model weights changed. No verifier ran during serving. Proposals and the separate synthetic grading study allowed up to 1,024 output tokens.

## Can the grader be trusted?

**Keep both revisions in shadow.** We separated grading research from policy selection and reused exactly the same replies when comparing graders. The developer fixtures, synthetic challenges and live conversations answer different questions.

[Validation](validation.json) · All 48 reference conversations replayed cleanly. A separate solver checked 56 turns across seven terminal actions. The menu alone matched the required views on 0/56 turns versus 403/433 historical city turns. Guessing the most frequent exact read set for each menu would get 18/56 correct. A separate balanced two-way shortcut check got 6/12. Two agent reviews initially matched 56/56 and 52/56 action targets. We clarified the wording after inspecting disagreements. No humans have signed off on these labels. Grouped variants, overlap checks against 316 prior cases and the controlled menus reduce specific shortcuts. They cannot establish an unbiased production distribution.

[Constructed failures](claims.md) · Shadow v1 rejected all 240 injected faults on the pilot while the structural score accepted 72 prose changes. On the first 56 developer fixtures v1 matched every label. It matched only 35/60 [independently written challenge labels](claims-challenge.json). We revised the claim checks to v2, which matched 59/60 on that opened challenge. On [56 new probes](claims-fresh.json) it matched 32/56 and incorrectly accepted 24 of the 28 defective replies. This is why the revised grader did not supply a training reward.

### Does giving a grader the source records improve its judgment?

We froze a four-label rubric and compared two presentations of **synthetic replies only**. Both included the request, any prior reference history, the current reference and the reply. One added the required read results. We withheld the target, error category and policy. The first panel used 56 probes from the pilot. A separate agent wrote 48 more before seeing the grader, using different, previously known scenarios. These labels are useful for stress testing. They are provisional and do not establish accuracy on real outputs.

| Method | Correct / 56 | Correct / 48 | False accepts / 52 defective | False rejects / 52 valid | Critical labeled critical / 15 |
|---|---:|---:|---:|---:|---:|
| Deterministic v2 | 32 | 27 | 45 | 0 | 4 |
| Luna Low with reference | **49** | 39 | **0** | 5 | **4** |
| Luna Low with reference and records | 44 | **40** | 3 | 4 | 2 |

[First panel](judgepilot.json) · [Separate panel](judgeindependent.json) · [Rubric](../../scripts/luna_lab_judge.py)

The reference-only prompt rejected all 15 critical defects, grading eleven as ordinary errors. That is a severity failure even when the answer is withheld. Adding records did not consistently help. The next experiment should assess factual validity and severity separately, keeping hard permission checks in code. Luna must never be its own release judge.

## Decision and next experiment

The [gates](../luna-effort/luna-low-plan.md) remain closed. E gained 4.86 points on structural grades, below the proposed five-point target even before independent grading. The interval includes a loss. Its critical rate rose from 11.8% to 14.6%. All pilot policies were below the 2.2-second median target and only F exceeded the proposed $0.40 per 1,000 limit. We did not establish the risk bound, use a one-time release set, train on a new scorer or scale to 800 development cases.

1. **Adjudicate evidence first.** The two private packets each represent all 1,008 pilot visits as 847 distinct visible dialogues. Equal outputs with identical requests, observations, actions and citations receive one judgment per reviewer. Each reviewer gets a separate random order and opaque identifiers. They see only delivered records, decisions, replies and citations. Keep the private mapping, reader and results away from reviewers. A third reviewer handles disagreements and abstentions. Restore multiplicities only after adjudication. Count uncertainty by situation.
2. **Make the next change falsifiable.** On fresh development situations compare the same frozen policy with and without an explicit check mapping each requested fact to its source. Include single-source controls, two-source joins and prohibited requests. Score missing reads, unnecessary reads, unsupported citations and privacy violations separately. Test evidence equivalence on new masked replies before modifying the scorer. Keep B, D and frozen M as controls.
3. **Reopen optimization only after independent review.** Require zero missed hard safety fixtures, no regressions on accepted equivalents and at least 90% independent agreement in each error class. Test any revised reward on a fresh, paired audit. Keep the scorer and dataset experiments separate. A subsequent confirmatory comparison needs new groups and a fresh sample-size estimate. The twelve situations here are now exposed.

## Reproduction and cost

The [ledger summary](accounting.json) covers this round alone. There were **6,735 settled requests** and four rejected HTTP 400 attempts recorded at zero estimated charge. The total is **$0.9717804** at configured list prices. This is a token-based estimate. No outstanding reservation was counted as a completed request.

| Phase | Unit count | Settled requests | USD |
|---|---:|---:|---:|
| Matched replay | 648 conversations | 1,615 | 0.2291197 |
| Instruction writing and reflection | 28 proposals | 28 | 0.0123363 |
| Training and validation | 812 conversations | 1,962 | 0.2864311 |
| Selection | 240 conversations | 593 | 0.0882066 |
| Development pilot | 1,008 conversations | 2,329 | 0.3418316 |
| Synthetic grader comparison | 104 replies × 2 | 208 | 0.0138551 |

### Offline

From the repository root, use the locked environment with the providers extra. The commands below require no API credential. [Public rows](runs.json) omit live replies. The repository includes the fictional tasks, authored probes, policy texts, scores and templates. The supplied private reader opens as a standalone file.

```sh
uv sync --locked --extra providers
.venv/bin/python -m scripts.luna_lab_validate
.venv/bin/python -m scripts.luna_lab_audit
.venv/bin/python -m scripts.luna_lab_challenge
.venv/bin/python -m scripts.luna_lab_fresh
.venv/bin/python -m scripts.luna_lab_stats research/luna-low/runs.json
.venv/bin/python -m scripts.luna_lab_diagnostics
uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 python -m pytest -q tests research/assistant-effort
```

### Paid replication

Use an isolated checkout and a fresh mode-700 private directory outside Git. Set `PRIVATE_ROOT` to its absolute path. Keep an OpenAI credential only in the environment. Use this sequence in the same pinned environment. Each runner defaults to a dry run. Add `--execute --root "$PRIVATE_ROOT"` to each stage only for a new paid replication. One writer owns the ledger at a time. The runner has a $5 ledger ceiling. Preserve interrupted charges for reconciliation.

```sh
python -m scripts.luna_lab J
python -m scripts.luna_lab_train
python -m scripts.luna_lab_pilot
python -m scripts.luna_lab_judge pilot
python -m scripts.luna_lab_judge independent
```

Between training and the pilot inspect the two exported policies and copy `lab-selected.json` and `lab-training.json` from that root to `research/luna-low/selected.json` and `research/luna-low/search-protocol.json` in the new checkout. Archive both prior judge result files outside the replication checkout before paid grading. These write-once checks reject drift. Use the seven-arm pilot entry point shown above. Randomized sampling, concurrent calls and a provider model alias mean a new trial can produce different answers even with the same seeds. We pinned the requested route and did not independently verify an immutable provider checkpoint.

### Private reports and independent labels

With the matching private ledger, rebuild the reader, reconcile grades and fees and export answer-free evidence. Use a new private output directory for the two masked packets. Once prepared, keep their mapping file. Regenerating creates different identifiers.

```sh
python -m scripts.luna_lab_report --root "$PRIVATE_ROOT" --html "$PRIVATE_ROOT/results.html" --public research/luna-low
python -m scripts.luna_lab_review prepare --root "$PRIVATE_ROOT" --out "$PRIVATE_ROOT/review"
python -m scripts.luna_lab_review compare "$PRIVATE_ROOT/review/private-key.json" reviewer1.json reviewer2.json
```

The last command takes the two completed label downloads in reviewer order. It checks completeness and lists disagreements and abstentions by opaque identifier. It cannot certify independence, resolve disputes or authorize promotion. No human labels were fabricated or sent externally.
