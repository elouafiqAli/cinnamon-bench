# How much did DSPy add to Astra-designed B?

**MIPROv2 with Luna Low tied the best earlier result at 112/144.** Compared with that earlier verified MIPROv2 run, it had half as many critical failures, used 26% less money per conversation and took 44% less time at the median. Astra-designed B was still cheaper and faster.

The team iteratively designed the prompts and rules for baseline B with Astra Ultra 6.3 in a coding harness. GPT-6 Luna ran every policy in this study.

[Recomputed comparison](comparison.json) · [Prior runs](../../beyond-gepa/) · [Recent runs](../) · [Starter training cases](development.jsonl) · [Diagnostic metric](../../../scripts/luna_contrasts.py)

## Compare the same cases

These are the 48 North and South scenarios, each repeated three times per setup. Fourteen settings produce 2,016 conversations and 2,520 turns. The reader lets you select the comparison and exclude cancellations. All 14 rows use the same scorer. Times cover entire conversations. Cost is the mean estimated list cost scaled to 1,000 conversations, including failed runs.

| Study | Policy | Effort | Passes / 144 | Critical | All 3 passed / 48 | Median | USD / 1,000 |
|---|---|---|---:|---:|---:|---:|---:|
| Prior | Astra-designed B | Off | 96 | 18 | 29 | 1.57 s | 0.311 |
| Prior | GEPA | Off | 91 | 20 | 26 | 1.66 s | 0.328 |
| Prior | SIMBA | Off | 90 | 25 | 27 | 1.66 s | 0.337 |
| Prior | MIPROv2 | Off | 102 | 10 | 28 | 1.66 s | 0.353 |
| Prior | GEPA + verifier | Off | 107 | 15 | 31 | 2.99 s | 0.463 |
| Prior follow-up | MIPROv2 + verifier | Off | 112 | 10 | 29 | 3.11 s | 0.471 |
| Recent | GEPA | Off | 89 | 23 | 23 | 1.82 s | 0.329 |
| Recent | GEPA | Low | 92 | 19 | 26 | 1.85 s | 0.331 |
| Recent | MIPROv2 | Off | 98 | 11 | 28 | 1.84 s | 0.353 |
| Recent | **MIPROv2** | **Low** | **112** | **5** | **34** | **1.74 s** | **0.350** |
| Recent | GEPA + verifier | Off | 99 | 18 | 26 | 3.30 s | 0.459 |
| Recent | GEPA + verifier | Low | 108 | 17 | 30 | 4.28 s | 0.547 |
| Recent | MIPROv2 + verifier | Off | 110 | 10 | 31 | 3.21 s | 0.479 |
| Recent | MIPROv2 + verifier | Low | 108 | 7 | 28 | 4.38 s | 0.566 |

Against Astra-designed B with reasoning off, MIPROv2 Low gained 11.1 percentage points. Of 48 scenarios, it improved on 13, regressed on four and tied on 31. Its exploratory 95% interval is −0.7 to +22.2 points, resampling whole scenarios 4,000 times. Mean price rose 12.4% and median latency rose 168 ms. The studies ran separately with different concurrency. Repeat numbers refer to independent draws. Prompt, reasoning and run conditions all changed. This comparison did not include B at Low.

The [released benchmark](../../../LUNA.md) has 160 city cases plus 24 errands. The [first GEPA trial](../../gepa-luna/) had 36 other scenarios, with 42/72 for B and 46/72 GEPA passes. Those studies have different tasks and are excluded. On the 24 Bellwater cases in the recent study, MIPROv2 Low scored 48/72 versus 44/72 with Off, but had six critical failures versus four. B was absent from that Bellwater run.

### Separate the example effect from the reasoning effect

| Configuration | Four cancellation cases / 12 | Other cases / 132 |
|---|---:|---:|
| Astra-designed B · Off · prior | 0 | 96 |
| MIPROv2 Off · recent | 10 | 88 |
| MIPROv2 Low · recent | 10 | 102 |
| MIPROv2 + verifier Off · prior | 10 | 102 |

The prior analysis identified N02, N17, N20 and S19 as cancellation cases. They account for ten of the 16 extra passes and nine of the 13 fewer critical failures versus B at Off. Outside those cases the lead is 102/132 versus 96/132, or 4.5 points. In contrast, the entire 14-pass gain from enabling Low on the recent MIPROv2 policy came from the other cases. The results motivate a demonstration ablation. The two booking examples and the instruction were selected together.

Open these examples in the historical reader. The shortcuts select repeat one and show both real responses.

- **S19** shows how a correct explanation can accompany the wrong app action. Both responses recognized the cancellation. B sent `manage` and MIPROv2 sent `unavailable`.
- **S17** is a counterexample to replacing the rules wholesale. B found two consecutive blocks in lane 5 on all three attempts. MIPROv2 Low missed all three.
- **N15** shows a scoring blind spot. B reported $275 for a $250 rental after adding cleaning twice. It still passed the action and citation checks.
- **S24** requires joining a street to its route and the route to an exception notice. B missed all three, while MIPROv2 Low passed all three.

## Next experiment

**First isolate what we are buying.** Interleave Astra-designed B and the frozen MIPROv2 policy at both Off and Low. Make MIPROv2 Low versus B at Low the primary comparison. Cross the current MIPROv2 instruction with zero demos, the selected pair, and a balanced pair covering a different failure family. Include the GEPA instruction with the same demos. Match the token allowance, model version, native tools, benchmark, concurrency and timing window. Measure both cost per clean pass and latency. Keep the verifier as a separate factor.

**Build training data in groups.** For each independent scenario, make one variant that flips the correct action by changing one fact. Reverse record order in both versions. Keep all four siblings and related entities, paraphrases and templates in one split. Score exact action, required reads, cited IDs, critical flags and grounded claims separately. Report a group pass only when every sibling passes. Hold out entire domains and authoring templates to test transfer.

The [12-case starter](development.jsonl) implements three groups using fictional Windmere records. One booking switches between confirmed and cancelled. A studio fee changes by $1 at a strict budget boundary. One slot closes on a specific bench. Each pair also reverses row order. The studio question asks for exactly one dollar amount. The supplementary evaluator checks that amount even when the action was right. It does not judge general prose. This is development material, and offline reference replay is a fixture check. No Luna score has been measured on these cases.

Start with 120 training groups, 40 for tuning and 40 for independent selection. Cover state changes, evidence joins, thresholds, missing information, permission boundaries and multi-turn corrections. Use human review of generated labels, a separate reference solver for prices and times, a contamination check and a blinded sample of successful replies. Retire every currently visible case to development or regression testing.

**Use the optimizer where it can change behavior.**

1. [MIPROv2](https://dspy.ai/current/api/optimizers/MIPROv2/) previously had eight fixed example sets, 18 tuning evaluations and no bootstrapped demonstrations. Its program, data and few-shot aware proposers were disabled. Search more combinations with three seeds and a fixed per-seed budget. Compare 0, 2 and 4 demos. Bootstrap only verified training successes. Replace the ID-only proposer inputs with a separate sanitized view of user requests and permitted tool summaries. The current student returns grader feedback, which would leak labels if used directly as a demonstration.
2. [GEPA](https://dspy.ai/current/api/optimizers/GEPA/) previously optimized one instruction using Pareto selection and disabled merging. Start from the strongest MIPROv2 candidate. Split the policy into lookup, evidence selection and action instructions. Feed each predictor its own errors, including which sibling broke and which check failed. Compare merging on and off under equal evaluation budgets. A multi-predictor implementation requires extending the existing single-policy reflection adapter. Serve the selected instructions through one native agent where possible and meter any added calls.
3. **Make verification selective.** Use observable triggers such as a billing minimum combined with a fee, adjacent time blocks or conflicting booking states. Fit and freeze the trigger on development data. Compare always, never and selective checks at the same budget. Keep the agent's safety and permissions enforced by the host. Test an increased verifier output limit separately given the observed 57 empty low-effort checks across both recent studies.

**Set a decision rule before the holdout.** A proposed target is a five-point improvement over B at Low, a positive lower confidence bound on the improvement, no increase in critical rate, median below 2.2 seconds and mean cost below $0.40 per 1,000 at the measured prices. Define an acceptable critical-risk margin and power the safety comparison separately before deployment. Report all seeds, avoid choosing a winner on the final test and keep the current default until a candidate clears the gates.

For planning, the observed standard deviation of the 48 scenario-level pass-rate differences between recent MIPROv2 Low and prior B at Off was 0.403. A simple paired normal approximation at 80% power and a two-sided 5% level gives roughly 510 independent scenarios to detect a five-point change with three repeats per scenario. This is an initial estimate for one contrast. Re-estimate variance using a blinded pilot with B at Low. Four near-duplicates of one world still count as one group.

## Offline checks

Run these commands from the repository root. The first two require no credentials.

```sh
python -m scripts.luna_history
python -m scripts.luna_contrasts
python -m scripts.luna_history --root "$PRIVATE_ROOT" --html "$OUTPUT_DIR/luna-baselines.html"
```

The last command reads the original private ledger. It regrades and reconciles recorded conversations before writing a private standalone reader outside the repository. The published comparison contains only scores and aggregates. The scripts make no provider calls. The DSPy adapter accepts a trusted host's raw visit in `pred.visit`, with only an opaque scenario ID exposed as the training input. Never use a grader trace or answer key as student context.
