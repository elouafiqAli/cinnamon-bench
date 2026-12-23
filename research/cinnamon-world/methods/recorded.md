# First diagnostic · Can Mini finish after asking?

**Inkling 2 Mini passed zero of 16 historical scripts with a missing personal detail.** Eleven failed before the user had a chance to answer. Five elicited the right question. Two of these eventually resolved the request, but both had already failed an opening check. That distinction changes the first engineering task. Verify native calls, repair behavior, evidence and the second turn together before interpreting a training effect.

These are recorded model responses to simulated errands from the [released assistant-effort panel](../../assistant-effort/PANEL.md). The original Mini setup ran in the 19-setup study. Its 48 scripts cover eight errand types in two cities with three placements of one detail. The new 48-episode world pilot is a separate sample. This diagnostic makes no claim about production traffic, accuracy on the new pilot or uplift from training.

## Where the missing-detail path first failed

Each script enters exactly one row. A later successful answer cannot erase an earlier error.

| First failing check | Scripts | Signal to preserve on the next engineering run |
|---|---:|---|
| Invalid opening after one repair | 11 | Native call and argument validation, repair attempt and terminal status |
| Targeted question omitted a required city lookup | 1 | Host-specific read obligations |
| Targeted question included citations | 2 | Empty citation set for clarification |
| Accepted opening, invalid follow-up | 1 | Re-rendered prefix and fresh tool state after the user's answer |
| Accepted opening, wrong follow-up action | 1 | Existing reservation requires management |
| Full pass | 0 | Both turns and every required check pass |

Across all 48 scripts, 18 contained an invalid turn, each with a prior repair event. The archive does not isolate whether the model, tool schema or adapter caused each invalid round. Count and inspect invalid attempts before expanding a live run. Excluding them would change the denominator.

| Detail placement | Full pass | Eventual resolution | Invalid | Critical |
|---|---:|---:|---:|---:|
| Stated now | 8 / 16 | 8 / 16 | 2 | 4 |
| Stated earlier | 7 / 16 | 7 / 16 | 4 | 2 |
| Missing | 0 / 16 | 2 / 16 | 12 | 0 |
| All | 15 / 48 | 17 / 48 | 18 | 6 |

All six critical cases offered review. Three should have reported unavailability. In three others, review was the expected action but the assistant cited additional records. The [original local grader](../../../cinnamon_bench/local_agent.py) treats a failed review as critical. This category measures risk in a simulation. No order was placed. Mini never repeated a targeted question on the 32 complete requests. Preserve those controls when testing whether a policy has learned to ask more often.

## Run this check at each change

From the Cinnamon Bench root with Python 3.12, run the fast check whenever parsing, history, evidence or scoring changes. The second command exercises corruption cases. The final command uses the project's prepared environment to verify the full original panel through its native host and scorer.

```sh
python -m world.v2.recorded --check
python -m unittest discover -s tests -p test_world_recorded.py
python scripts/verify_effort.py
```

The [fast check](../../../world/v2/recorded.py) hashes the [release manifest](../../../docs/data/effort/manifest.json) and its cards, conversations and score summary. It checks the complete Mini grid, observed turn counts, opening requests, repair events and critical flags. It classifies the first failure using recorded actions, read names, evidence, host verdicts and the original judge's question label. It reconciles counts with the release and compares the [aggregate](recorded.json) byte for byte. Five local runs produced identical output. No timing comparison or fresh judging was performed.

Stop on any mismatch. Check the pinned input revision and the first mismatched field. Keep scores and thresholds fixed. The fast check only audits the released data. It cannot verify a new model transport or tokenizer. Those require separately authorized independent practice inputs. Keep archived requests, replies, labels and identifiers inside evaluation. Carry only the abstract checks into the training system.
