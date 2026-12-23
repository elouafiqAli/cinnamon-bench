# Reproduce and interpret the results

The [world module](../../../world/v2) runs directly in Cinnamon Bench. The original [700-file manifest](../source.sha256) is relative to the repository root at [e17f030](https://github.com/elouafiqAli/cinnamon-bench/tree/e17f03056bbbdd699bddb1138666618763c85b19). The branch adds files without changing those 700 inputs. The original evaluation hosts, app actions, score thresholds, reader, website and archives retain their original bytes.

## Which checks to run

| When | Command from the repository root | Evidence |
|---|---|---|
| Every edit | `bash scripts/check_world.sh --fast` | Reconciles archived Mini responses, runs world tests and compares regenerated pilot, numerical fixtures and PERT schedule |
| Before integration | `uv run --locked --offline --extra providers bash scripts/check_world.sh --full` | Also validates v2 records, compares original and projected tool callbacks, checks the effort panel, reader and lint |
| Rechecking the original snapshot | `sha256sum --quiet -c research/cinnamon-world/source.sha256` | Confirms every original tracked file at the pinned revision. Use that revision if main later changes |
| After a native interface change | [Two backend challenges](../methods/backend.md) | Future, separately authorized. Verify exact native token positions on disjoint engineering examples |
| Before opening the holdout | [Development decision](../methods/engineering.md) | Future. Require complete slot accounting and predeclared gains before independent evaluation |

The full command assumes [locked dependencies](../../../CONTRIBUTING.md). The [original release receipts](upstream.md) document the earlier baseline run, including its optional dependency rerun. Dollar amounts printed by the old effort verifier refer to the historical study. No new model charges were incurred here.

## Integrated evidence

| Check | Observed result | Limit |
|---|---|---|
| Historical parity | Both original hosts agreed with projected replay on 505 turns of 184 conversations. Both paths rejected 29 deliberate faults | Structured grades do not independently validate arbitrary prose |
| Source inventory | 6,591 municipal rows and 30 Chicago and 33 Philadelphia storefront records kept separate. All 1,232 historical returned-row occurrences have a lineage entry | 474 occurrences are simulated scenario data. A city listing cannot verify today's operations |
| Pilot | 48 scripted successes, 28 additional branch checks, 40 planted faults rejected. The 48 blinded first-turn solutions agreed on actions and applicable critical fields | A separate agent reviewed visible transcripts after reference calls. Independent human adjudication remains pending |
| Invariance | All 48 alternate call orders and all 48 renamed or reordered records produced the same supported decisions | The test does not prove that an arbitrary model ignores surface cues |
| Recorded Mini check | Reconstructed 48 published slots and all 16 failed missing-detail paths. Five runs produced identical aggregates | This locates failures. It cannot isolate the causal role of native serialization, the model or the guide |
| Integrated full check | 67 world tests passed. The schema accepted 918 records. The historical effort verifier confirmed 912 slots. The reader verified 19 configurations, 3,496 conversations and 9,595 turns | No live provider was tested |
| Upstream release | Archive and comparison checks, city replay, guided and common-field local replay, lint and the original source hashes passed | No site or Pages deployment was requested |

The measured pilot and historical JSONL files match the pre-integration exports byte for byte. The standalone study originally reproduced its measurements in two clean worktrees. In this repository the replay reads the original files in place. [The 18-file lock](../../../world/v2/historical.sha256) runs before the adapter imports upstream code. The [pilot manifest](../pilot/counts.json) fixes the split digest and shuffle seed. Review order is seeded at 3827, synthetic bootstrap checks at 134209.

## Corrected before handoff

- The reviewer flagged a truncated Chicago address and an ambiguous Philadelphia park identity. The pilot uses Dinah Washington and returns the Philadelphia parent park. All four corrected episodes were rechecked. The historical source is unchanged.
- The reviewer and reference assistant now reconstruct deadline, budget, group size and destination from actual user statements. Removing prefilled constraints preserved all 48 first decisions.
- The development review exposed two ways a probe could pass without usable evidence. Regression tests now reject an unsupported decision-critical claim on a passed attempt and require an intact admissible contrast.
- Every later private population has a separate preparation and audit prerequisite in the [schedule](../methods/schedule.md). No private population was created. All durations are assumptions.

No open family was excluded. The [text screen](../pilot/text-screen.jsonl) flags no eight-word or 0.80-similarity collisions with historical requests. Checking future practice, protected and sealed sets is the independent evaluator's responsibility. No claim of cross-population clearance is made.

## Recheck the integrated suite

The clean integration checkout passed **1,986 tests and 154 subtests** with no skipped tests. The only warnings were 29 Optuna experimental-feature notices. This total includes the world tests above. The separate full offline command also passed. Reproduce the full test run with the existing project's optional compiler dependencies.

```sh
uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 python -m pytest -q -rs tests research/assistant-effort
```
