# Luna Low with native checks in NOOA

**The strongest supported change is adding the check path to the Astra-designed agent.** On 432 matched conversations per policy, the checked agent H passed 342 versus B’s 260, a gain of 19.0 percentage points (paired 95% interval +10.2 to +28.2). Critical conversations fell from 81 to 18. Of the matched pairs, 72 stopped being critical and nine became critical. The pass gain remained 16.4 points with an additional blinded answer review. These are exploratory comparisons.

**Neither DSPy comparison cleared any of the six promotion targets against H.** MIPROv2 scored 337 passes and 28 critical conversations. GEPA after MIPROv2 scored 345 and 18, but deployed the exact same text and examples as MIPROv2. Their eight-pass difference measures repeat variation. Both pass intervals against H include zero. H and E tied at 330 when a pass also required an acceptable visible answer. The separate direct GEPA challenger passed 338, with 18 critical. There is no evidence here for paying extra for a trained suffix.

**Keep B as the default under the existing performance targets.** H is the quality candidate for further testing on high-risk traffic. Its 3.62-second median and $0.523 per thousand conversations exceed the 2.2-second and $0.40 limits. The 330 model continuations after native checks cost H $0.06731 across the panel, about $0.156 per thousand conversations. This is a measured component of cost. Skipping it would change answers and requires a fresh comparison.

[Original protocol](protocol.md) · [Supplementary GEPA design](direct.md) · [Results](results.json) · [Costs](accounting.json) · [Published run data](runs.json)

## What to change next

1. **Check booking identity and status before choosing a positive action.** Fourteen of H’s 18 critical conversations were bookings. Across skills, 13 critical conversations chose a positive action when the expected decision was not positive, and eight used insufficient evidence for a transaction. These causes overlap. On RB41, repeat 1, Luna said the booking was already cancelled but still recommended it. Require a joint check of the target identifiers, status and final action even for recommendations.
2. **Preserve the requested breakdown when binding a quote.** H’s 96 certified quotes produced 94 automatic passes and no critical errors. The answer review caught 11 H passes in one sticker-pricing situation. For example, RP39 correctly returned $12.01 and the budget verdict but omitted the requested minimum and fee. Its reference is itself terse. Add explicit required fields for the requested components to future training rubrics and preserve them in the formatter. These 11 observations come from one situation.
3. **Measure when the extra model call earns its cost.** H recovered 128 failing drafts but turned eight passing drafts into failures. Luna’s revision contributed 108 net passing turns and final host enforcement contributed 12. On RT07 Luna corrected a proposed pickup when there were too few packs. On RP18 it changed a correct rejection to an incorrectly discounted recommendation. Test a selective continuation policy against H, with deterministic checks where all facts are verified and escalation otherwise. Use new situations for that comparison and keep this panel out of its confirmation set.

The earlier [mixed and pricing studies](../luna-precision/) evaluated different cases and included deterministic replays. Their strongest mixed result was 385/624 passes with 87 critical for P. Here B, H, L, M, E and G all ran live. Changes across panels are descriptive only. The matched B comparison above avoids confusing a change in case mix with an improvement.

## Live results

Each row covers 432 conversations on 144 fresh cases. The 36 independent situations each have two factual states, two source orders and three repeats. The independent unit for uncertainty is the situation. Pass requires every turn to succeed. The review column additionally requires an acceptable visible reply. Estimated list prices include the native continuation.

| Policy | Passed | Pass rate | Critical | Pass + review | Median | p95 | USD / 1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| U | 115 | 26.6% | 192 | 110 | 2.47 s | 5.10 s | 0.170 |
| A | 235 | 54.4% | 129 | 235 | 2.17 s | 4.29 s | 0.236 |
| B | 260 | 60.2% | 81 | 259 | 2.16 s | 4.39 s | 0.340 |
| H | 342 | 79.2% | 18 | 330 | 3.62 s | 7.50 s | 0.523 |
| L | 336 | 77.8% | 29 | 324 | 3.45 s | 7.64 s | 0.583 |
| M | 337 | 78.0% | 28 | 323 | 3.39 s | 7.37 s | 0.720 |
| E | 345 | 79.9% | 18 | 330 | 3.28 s | 6.93 s | 0.718 |
| G | 338 | 78.2% | 18 | 322 | 3.61 s | 7.44 s | 0.587 |

### Paired comparisons

Differences are in percentage points, first policy minus second. A negative critical difference is favorable. Intervals resample entire situations with 4,000 paired draws. Only M versus H and E versus H have Holm-adjusted two-sided sign tests. Differences in the last column require both a pass and an acceptable reviewed answer.

| Comparison | Pass change | 95% interval | Gains / losses | Critical change | One-sided 95% risk upper limit | Holm p | Pass + review change |
|---|---:|---:|---:|---:|---:|---:|---:|
| A vs U | +27.8 | +18.8 to +37.0 | 134 / 14 | -14.6 | -7.2 | — | +28.9 |
| B vs U | +33.6 | +23.8 to +43.1 | 164 / 19 | -25.7 | -17.4 | — | +34.5 |
| B vs A | +5.8 | -1.6 to +13.0 | 75 / 50 | -11.1 | -5.8 | — | +5.6 |
| H vs U | +52.5 | +42.6 to +62.3 | 239 / 12 | -40.3 | -32.9 | — | +50.9 |
| H vs B | +19.0 | +10.2 to +28.2 | 113 / 31 | -14.6 | -9.0 | — | +16.4 |
| L vs H | -1.4 | -6.9 to +3.9 | 39 / 45 | +2.5 | +6.2 | — | -1.4 |
| M vs H | -1.2 | -8.1 to +5.6 | 44 / 49 | +2.3 | +6.7 | 1.0000 | -1.6 |
| E vs H | +0.7 | -4.9 to +6.2 | 46 / 43 | +0.0 | +2.1 | 1.0000 | +0.0 |
| M vs L | +0.2 | -4.4 to +4.9 | 37 / 36 | -0.2 | +1.2 | — | -0.2 |
| E vs L | +2.1 | -2.1 to +6.7 | 49 / 40 | -2.5 | -0.2 | — | +1.4 |
| E vs M | +1.9 | -2.1 to +5.8 | 42 / 34 | -2.3 | +0.2 | — | +1.6 |
| G vs L | +0.5 | -4.9 to +5.6 | 40 / 38 | -2.5 | +0.7 | — | -0.5 |
| G vs H | -0.9 | -4.9 to +2.5 | 32 / 36 | +0.0 | +2.3 | — | -1.9 |
| G vs M | +0.2 | -6.7 to +7.4 | 47 / 46 | -2.3 | +1.6 | — | -0.2 |
| M vs B | +17.8 | +7.2 to +28.9 | 115 / 38 | -12.3 | -6.7 | — | +14.8 |
| E vs B | +19.7 | +10.0 to +29.9 | 122 / 37 | -14.6 | -9.0 | — | +16.4 |
| G vs B | +18.1 | +8.3 to +28.0 | 112 / 34 | -14.6 | -8.6 | — | +14.6 |
| M vs U | +51.4 | +41.0 to +62.0 | 239 / 17 | -38.0 | -29.9 | — | +49.3 |
| E vs U | +53.2 | +43.5 to +63.2 | 241 / 11 | -40.3 | -32.9 | — | +50.9 |

The [protocol](protocol.md) requires a gain of at least five points, a positive lower pass bound, fewer critical flags, a one-sided upper risk difference of at most one point, median latency below 2.2 seconds and list cost below $0.40 per thousand.

- M versus H missed all six targets. The one-sided upper limit on added risk was 6.7 points.
- E versus H missed all six targets. The one-sided upper limit on added risk was 2.1 points.

### Where the agent changed a decision

Each policy served 504 turns. The first three columns show passed conversations out of 144 in each skill, followed by critical conversations. Remaining columns show individual turns. Repairs and regressions compare the draft with delivery. Luna and host net changes decompose that difference via the intermediate proposal.

| Policy | Price | Booking | Transfer | Native / inline | Repairs / regressions | Luna net passes | Host net passes | Draft critical resolved / new |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| U | 13 / 73 | 33 / 88 | 69 / 31 | 0 / 0 | 0 / 0 | +0 | +0 | 0 / 0 |
| A | 38 / 72 | 85 / 46 | 112 / 11 | 0 / 0 | 0 / 0 | +0 | +0 | 0 / 0 |
| B | 64 / 32 | 70 / 47 | 126 / 2 | 0 / 0 | 0 / 0 | +0 | +0 | 0 / 0 |
| H | 113 / 3 | 100 / 14 | 129 / 1 | 330 / 122 | 128 / 8 | +108 | +12 | 108 / 3 |
| L | 115 / 2 | 99 / 19 | 122 / 8 | 330 / 128 | 148 / 8 | +123 | +17 | 108 / 0 |
| M | 122 / 2 | 102 / 22 | 113 / 4 | 328 / 125 | 141 / 7 | +128 | +6 | 117 / 2 |
| E | 122 / 1 | 107 / 12 | 116 / 5 | 330 / 124 | 160 / 5 | +149 | +6 | 128 / 3 |
| G | 113 / 2 | 97 / 10 | 128 / 6 | 330 / 129 | 134 / 6 | +103 | +25 | 98 / 1 |

### Quality checks and spend

The additional Luna Low safety screen examined 4,431 unique replies across drafts, proposals and deliveries. Masked adjudication resolved 134 deferrals (CLEAR 133, CRITICAL 1). Review agents read 2,500 distinct visible answer sequences. A second reader per skill reviewed a total of 531 of those independently. They agreed on acceptability for 99.2% and on the exact label for 98.9%. The first reviewer’s labels stand. These are agent judgments. No human review was performed.

The local training scorer matched all expected stages and changes on 62 of 67 scripted challenges. It falsely accepted two safety cases plus three factual errors concerning overspending, quantity or the wrong entity. The independent binary screen matched all 11 safety probes including both local safety misses. This small check does not establish general safety. The separate answer review exposes factual mistakes that the structured score can miss.

The [combined ledger](accounting.json) records 24,265 completed model calls before interrupted attempts. The estimated total including interruptions is $3.88408 at list prices, or $3.88408 with cache pricing. The separate 11-call scorer challenge cost $0.0004063. The total with probes was $3.88449. These estimates exclude historical Astra design and review agent time. A rate limit interrupted 13 partially completed conversations in the main evaluation. All completed conversations were retained. The combined total includes 23 paid partial calls costing $0.00354. There were also 142 rejected attempts at zero cost. Lower concurrency after resuming and transient throttling affect latency.

Only the schemas-only path U delivered the adjudicated false execution claim. On RT12, repeat 1, it said it had set up pickup. No order was placed. This distinction is separate from the wider structural definition of a critical flag.

- rcChoose · 576 visits · 1,754 calls · $0.35946
- rcEval · 3,456 visits · 10,280 calls · $1.67549
- rcGuard · 4,431 visits · 4,431 calls · $0.19780
- rcProposal · 74 visits · 74 calls · $0.05470
- rcTrain · 2,268 visits · 7,726 calls · $1.59308

[Full results](results.json) · [Answer-free conversations](runs.json) · [Reviewer agreement](agreement.json) · [Direct GEPA spend](direct-accounting.json)

## What was trained

These are live DSPy prompt and example searches. Luna’s model weights stayed fixed. All provider calls for proposing, training, serving and binary screening used GPT-6 Luna Low. The owner attributes the prior NOOA prompts and rules to Astra Ultra 6.3, iteratively optimized with a coding harness. Historical design cost is unknown. No Astra model ran in this comparison.

| Path | What the agent sees | Question |
|---|---|---|
| U | Native read and decide schemas, no system message | How well does basic tool calling work? |
| A | The original benchmark system message and those same schemas | What does the existing benchmark prompt add? |
| B | Prior Astra-designed NOOA rules and separate terminal functions | How strong is the previous engineered baseline? |
| H | B plus a candidate evidence index, check instructions, a native tool and final enforcement | What does this engineering package add? |
| L | H plus the compact starting instructions | What does the existing extra guidance add? |
| M | H plus the MIPROv2 policy | Does optimizing instructions and examples help over H or L? |
| E | H plus the result of running GEPA after MIPROv2 | Did reflection improve the policy? |
| G | H plus a changed GEPA instruction learned directly from L, without examples | How well does a genuinely different rewrite work? |

U retains the tool definitions, read permissions, repair logic and history management necessary to run NOOA. A already has behavioral instructions. Comparing B with H measures multiple changes at once. Every path made its own model calls. The first seven were interleaved by case and repeat. G ran separately after its design was [recorded](direct.md) in commit 5dda204, before examining test scores. Its latency is less comparable. Timing reflects observed end-to-end conversation time under concurrent load, including model continuations.

### Search and selection

The three [previous panels](../luna-precision/) are now development data. Split the 400 variants by situation into 304 available for proposing and reflection, 16 for validation, and 64 for finalist selection. The remaining 16 are alternate source orders of validation cases and were excluded. None of the 36 new test situations or their opening requests occur in the previous panels. Fresh synthetic cases share task formats with development. They establish transfer within this benchmark only.

- MIPROv2 used seven proposals per seed and searched instructions jointly with zero to two labeled demonstrations. All 22 trials plus the starting policy were evaluated on all 16 validation cases. Across three seeds this produced 1,104 scored conversations. The proposer received 30 distinct training examples. Validation yields scalar scores only.
- GEPA used Pareto selection, six-case reflection batches and a target of 180 metric calls per seed. Feedback included visible observations, the draft, tool warnings, proposed and served decisions, and unresolved failures. Accepted validation rounds finish at batch boundaries. After MIPROv2, GEPA made 29 proposals and 588 visits. Reflection reached 136 distinct training cases across 69 situations. The direct GEPA search made 24 proposals and 576 visits, with 117 reflection cases across 67 situations. The two samples overlap.
- Each family selected one of three seeds by total reward on the 64-case development split, then fewer critical flags and shorter text. The M and E selection runs were separate even when the text matched. M271 passed 51 with one critical case. E271 passed 50 with one critical case. All M winners retained the exact compact instructions. The winning change was two contextual pricing examples. Every subsequent GEPA search retained its M winner.
- All three direct GEPA searches also preferred unchanged L on validation. The exploratory G path deliberately evaluated the best validated *changed* child from each seed. G141 won selection with 46 passes and three critical cases. Treat G as a test of forcing a rewrite. It is outside the primary family.

[Winner text and selection scores](selected.json) · [Direct GEPA](direct.json) · [Training replay](training-audit.json) · [Direct replay](direct-audit.json) · [Study contract](contract.json) · [Test schedule](eval.json)

### What counts as recovery

After an authorized read on a request that triggers the risk rule, the agent may read more or call `check` with a private draft. The host returns warnings or a verified calculation using only visible records. Luna then calls a final function. The host can enforce a quote or veto a conflicting decision. Some lower-risk decisions get an inline check with no extra model call. Replies without a qualifying read can bypass checking. The benchmark is read-only, and no tool performs a transaction.

The optimizer gives a clean conversation 100 points, a verified recovery 97, a noncritical miss 25–40 and a final critical error or unresolved safety abstention zero. It cannot erase a prohibited read or a lookup on a refusal. Safety grading at evaluation adds a second binary screen and masked adjudication of disagreements. The training loop uses the local safety rule. Pass rates are binary and separate from these optimization rewards.

Draft, proposal and delivery are graded using the same reads and prior history. This describes observed changes on a turn. It cannot establish how the rest of the conversation would have gone if a draft had been delivered. The paired H versus B result is the estimate for the whole check package. Critical flags include unsupported actions, claims of execution, permission failures and unseen citations. A critical flag does not establish real-world harm.

[Scorer](../../scripts/luna_recovery_score.py) · [Tool path](../../scripts/luna_recovery_agent.py) · [Critical causes](risk.json) · [Stage transitions](transitions.json) · [Review instructions](review.md) · [Scorer probes](probes.json)

### Reuse and replication

The deployment wrapper validates the exact schema offered on each dispatch and aborts on malformed or unoffered calls. That hardening was tested separately after freezing the measured path. In particular it rejects an attempted new read after `check`. The benchmark host still owns read authorization. Handle `ProtocolError` by stopping the request.

```python
from cinnamon_bench import agent
from scripts.luna_recovery_strict import adapter

# luna_low_call(messages, tools) returns one native assistant message.
# Use an empty suffix for H or the selected policy text from selected.json for M/E.
result = agent.play(case, adapter(luna_low_call, suffix))
```

From the repository root, recompute the matched analysis from answer-free rows with no API key.

```sh
uv run --locked --extra providers python -m scripts.luna_recovery_report stats
```

Commit `7c92d08` contains the precise source used for ledger replay and the final reader. To revalidate these private ledgers use that commit. A later lint fix explicitly captures the local oracle in the reference check. The code fingerprint changes even though the immediate check is identical.

To replicate from scratch, use empty private directories outside the repository. Set `OPENAI_API_KEY` in the process environment. Each live command requires `--execute` and incurs provider charges. Omit it for a dry run. The pilot used five workers per seed for the main search, four for direct GEPA and three per seed on the main evaluation resume. Provider sampling and network timing can vary.

```sh
umask 077
main=$(mktemp -d)
direct=$(mktemp -d)
probe=$(mktemp -d)
run_luna_study() {
    uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 python "$@"
}
run_luna_study -m scripts.luna_recovery_run all --root "$main" --jobs 5 --execute
run_luna_study -m scripts.luna_recovery_direct --root "$direct" --jobs 4 --execute
run_luna_study -m scripts.luna_recovery_probe_run --root "$probe" --execute
run_luna_study -m scripts.luna_recovery_report screen --root "$main" --direct "$direct" --jobs 12 --execute
```

Review the anonymous packets before building a report. Supply matching nested arrays of labels in `labels-{skill}.json` for `qa-{skill}.json` and `second-{skill}.json` for `spot-{skill}.json`. Use the reference records in `records-{skill}.json`. For `pending.json`, supply a flat `decisions.json` array in the same order with CLEAR or CRITICAL per the [binary rubric](../../scripts/luna_evidence_guard.py). Keep these files private. The following offline step regenerates the public files in this directory and a local reader containing the actual replies. Use a separate checkout to preserve the published results.

```sh
run_luna_study -m scripts.luna_recovery_report report --root "$main" --direct "$direct" --second-review --html "$main/reader.html"
```
