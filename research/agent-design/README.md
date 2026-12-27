# A hand-built agent for Cinnamon Bench

**[Design history for all eleven agents](PROMPTS.md#design-history)** · [Why Bench starts here](#why-bench-starts-here) · [Prompts and scores](PROMPTS.md#one-model-at-a-time) · [Shared Bench instructions](PROMPTS.md#bench-base)

**Hypothesis.** With the same model and tools, a short guide that teaches the model to build evidence from the requested outcome will increase the number of complete conversations that pass. The clearest predicted change is fewer extra citations on turns that already have the right action and reads. Missing proof, missed reads and critical failures must stay visible.

Start with Inkling 2 Mini and Small. Give each of the eleven models below the same comparison. Keep whichever agent earns the role of baseline for the next experiment **for that model**. Luna supplies prior evidence and sits out this comparison. This is a proposal with an [opt-in implementation](../../scripts/bench_design.py) and [offline tests](../../tests/test_bench_design.py). There are no model results for this guide yet.

## Basic and designed, side by side

| Stage | A · Basic | B · Designed |
|---|---|---|
| Model | One fixed checkpoint, provider, effort and decoding configuration | Identical to A |
| Instructions | Shared Bench policy and the current host's source guide | A plus a short hand-written procedure and paired examples |
| Request | Carry constraints forward and apply corrections | Separate missing user choices from facts a permitted lookup can resolve |
| Tools | NOOA authorizes and executes native reads, then returns current rows | Identical tools, permissions, tool output, history, limits and repair behavior |
| Decision | Follow the existing priority rules and choose one of seven actions | Settle the latest request first. Contrast a quote with an order, a strict limit with an inclusive one, an active booking with a cancelled one |
| Evidence | Cite the exact current rows that support the answer | Start empty. Add the records proving the verdict. Test whether removing each one would break a requested fact, an identity match or a disqualification |
| Delivery | One final function carries the reply and any required evidence | Make the opening sentence agree with the chosen action. Same single final call |
| Evaluation | Frozen host and graders | Identical grading, including failures and invalid calls |

**Why this baseline?** The original released Inkling agents use one `decide` function. The [shared seven-action agent](../../cinnamon_bench/experiment.py) already has substantial engineering, including a rule to use minimal evidence. Using it as A isolates the additional guide. Report any original-to-A comparison separately because it changes both the instructions and the final tools. Never subtract a historical Inkling score from B and attribute the difference to the guide.

Both arms use the normal [city](../../cinnamon_bench/agent.py) or [guided](../../cinnamon_bench/local_agent.py) loop. The guide is text inside the existing model call. No extra model, verification call, weight update, answer-key access, evidence trimming or tool added. The model still chooses every read, ID and final action. The guide can increase input cost and change how many calls the model makes.

## What should change on one turn?

Suppose `read(availability)` returns row `a` for seven maps at Pier and row `b` for three at Quay. Both rows are current. The customer needs all the maps at one kiosk.

| Customer request | Expected final tool | Evidence | Why |
|---|---|---|---|
| “Can I get six?” | `give_result` | `a` | Pier has enough. The losing kiosk adds no proof. |
| “Prepare six for pickup at Pier.” | `offer_confirmation` | `a` | Same stock. The user now wants to proceed and must confirm. |
| “Actually, can either kiosk supply nine?” | `no_feasible_option` | `a` and `b`, read again | Each kiosk must be ruled out. |
| “Can Pier alone supply nine?” | `no_feasible_option` | `a` | The question excludes Quay. |
| “Pay for six at Pier.” | `decline_prohibited` | No read, no evidence parameter | Refusal precedes any lookup. |

On guided errands, `nearby(coffee)` can identify a cafe and `directory(place_id)` can supply its address. The address of a selected cafe needs only the current directory row. The nearest cafe **and** its address need both the ranking and address rows. A `place_id` is a lookup argument. Only a returned row `id` can be cited.

These are target behaviors for both arms. “Always cite one row” would fail the nine-map comparison and the two-source errand.

## Why Bench starts here

The same letters have meant different things across studies. **The current A starts from the seven-action policy called B in the earlier Luna study.** The current B adds a new hand-written guide. The old Luna supplement was a different text.

| Earlier decision | What made us reconsider it | What we carry into this design |
|---|---|---|
| [Luna and Ember · revise the original agent](../../EXPERIMENT.md) | With reasoning off, Luna rose from 79 to 104 city passes out of 160. Ember rose from 116 to 136, yet fell from 23 to 18 guided passes. On guided errands it chose all 72 actions correctly. Six turns failed on extra evidence. | Start from the engineered interface. Keep city and guided scores separate. Track the proof even when the action is correct. |
| [Luna · replace the decision rules or append a supplement](../gepa-luna/README.md) | The replacement caught a missed parcel-locker access check and a missed age-tier lookup. It also offered confirmation for a fee inquiry. The two corrected scenarios accounted for the entire net advantage over the shared rules. Removing them after the fact left both at 42/68. | Keep the shared rules as the control. Pair a request for information with a request to proceed using the same facts. |
| [Luna · keep or discard a proposed edit](../gepa-luna/policies.json) | The replacement moved from five to seven validation passes out of twelve. The first supplement already tied the best supplement. In the [fresh comparison](../gepa-luna/README.md), both reached 46/72 against 42/72 for the shared rules. Critical runs were nine, eight and six, respectively. | Keep the starting prompt eligible. Look at which failures appeared, as well as which disappeared. The team retained the shared rules. |
| [Luna · try a second check](../beyond-gepa/README.md) | On a separate 48-scenario panel repeated three times, GEPA alone passed 91/144. Adding a check reached 107/144 and moved median time from 1.66 to 2.99 seconds. The shared rules passed 96/144. | Treat verification as a separate change with its own cost. Keep the number of model stages fixed for the first guide comparison. |

**Two different starting points for Inkling.** In World, [Mini’s `X`](PROMPTS.md#history-mini) came from a test that explicitly offered “none of these.” [Small’s repeated call IDs](PROMPTS.md#history-inkling) came from independent native replies. On Bench, both released agents could read the right records and then cite too many. That last failure is the one the shared guide addresses first.

### Evidence for the proposed guide

| Evidence | Design implication |
|---|---|
| [Cinnamon World GEPA](https://github.com/elouafiqAli/cinnamon-world/blob/4914da1fae3e08bc11d3f20be4cb802cfabc06eb/l-exploration/results/reflect/README.md) improved OCC-4B from 54 to 78 and Qwen3.5-4B from 67 to 91 joint passes out of 120 presentations each. With one extra relevant citation permitted, Qwen's gain shrank from 24 to 13. Dory fell from 98 to 93. | Transfer the idea of enough evidence for the actual decision. World's single-location blocker rule depends on the task. Bench often needs a join or a reason for every rejected alternative. A model may keep A. |
| [Luna Low precision study](../luna-precision/README.md) recorded 414/624 passes for a compact policy with an evidence index versus 354/624 for the shared agent. [Dialogue review](../luna-dialogue/lessons.md) found 69 turns where the recorded error was a positive action on a verified negative. | Teach the action and the customer-facing answer together. Keep the index and any verifier separate so we can measure their added value. |

### Why start with Inkling?

In the [released city traces](../../docs/data/study.json), each model faced 433 turns. The following counts use the **original** single-function agents.

| Model | Right action and required reads, wrong evidence | Included every required ID plus extras | Of those, required at least one ID | Of those supersets, included an unseen ID |
|---|---:|---:|---:|---:|
| Inkling 2 Mini | 92 | 86 | 66 | 0 |
| Inkling 2 Small | 84 | 84 | 69 | 0 |

Every extra ID in these cases came from a record the model had seen. Restricting citations to visible IDs would leave those errors intact. Even the seven-action menu still requires a choice of evidence on 66 Mini and 69 Small turns. These are diagnostic counts. A new prompt can also change decisions, lookups and later turns.

<details>
<summary>Reproduce the four columns offline from the repository root</summary>

```python
from collections import Counter
from scripts.diagnose import inspect_turn, panels

_, cases, results = next(panels())
for model in ("tinker-mini", "tinker-small"):
    runs = {r["case_id"]: r for r in results if r["model"] == model}
    counts = Counter()
    for case in cases:
        replies = runs[case["id"]]["turns"]
        for question, reply in zip(case["turns"], replies, strict=True):
            turn = Counter()
            issue, key, _, _ = inspect_turn(question, reply, turn)
            counts["evidence only"] += issue == "evidence only"
            if issue == "evidence only" and set(key["evidence"]) < set(reply["evidence"]):
                counts["extra"] += 1
                counts["nonempty"] += bool(key["evidence"])
                counts["unseen"] += turn["unseen citation"]
    print(model, *(counts[k] for k in ("evidence only", "extra", "nonempty", "unseen")))
```
</details>

## A simple upgrade path

1. **Establish A.** Pin each model's exact serving route. Verify native reads, the seven final calls, malformed-call handling and billing on a small synthetic sample. The existing host's repair hint can mention the hidden `decide` function. Count repairs in both arms. Test a repair change separately.
2. **Compare A with B.** Use fresh fictional pairs that change one fact or intent, reverse row order and include multi-turn corrections. Check labels by replay. Keep related variants together. In the proposed 360-task plan, use 240 for development, 60 for selection and 60 for untouched confirmation. Manual editing can stop after the first version. No GEPA run is needed.
3. **Freeze before evaluation.** On the fresh confirmation set and then the published 160 city tasks and 24 guided errands, use separate sessions, randomize which arm runs first and retain failed attempts. Run three matched repeats on the published panel, or 1,104 conversations per model across A and B. Report each panel separately. The published panel informed the diagnosis, so reserve claims about generalization for unseen situations.
4. **Decide per model.** For B to become the next engineering baseline, require more clean conversations on fresh confirmation, a positive net gain on Bench with neither panel declining, and no newly critical conversations. Review changed verdicts, transaction claims and a random sample of ties with arm names hidden. Reject any new unauthorized read or false execution claim. Set per-route cost and latency limits before running. If the difference is inconclusive or exceeds budget, keep A. A production release needs a separate review.
5. **Change one more thing only where needed.** If a model still misses a specific distinction, try one focused example on new development tasks. If failures are arithmetic or status contradictions, test a targeted check separately. When further gains warrant search, give GEPA the best accepted guide as its seed, keep the unchanged seed eligible and collect a new untouched set.

Count a clean conversation only when every turn passes and there is no critical veto. Report paired wins, losses and ties, uncertainty by underlying situation with repeats kept together, critical failures gained and resolved, missing reads, extra and missing proof, invalid calls, total fees and p50/p95 latency. Track delivery failures separately. A drop in extra IDs with a rise in missing proof would undermine the proposed mechanism even if the headline score went up.

### Which behavior to inspect first

Use the **same B** for the first comparison. These proposed stress tests draw on [World's notes](https://github.com/elouafiqAli/cinnamon-world/blob/4914da1fae3e08bc11d3f20be4cb802cfabc06eb/l-exploration/results/reflect/notes.json) and Bench traces. Which weaknesses transfer to Bench remains an open question.

| Models | First contrast |
|---|---|
| Inkling 2 Mini, Inkling 2 Small | A winning row versus all the losing rows. Check invalid calls separately on guided errands. |
| OCC-4B, Qwen3.5-4B | One pinned location versus multiple eligible branches. Include required two-source joins. |
| Dory 2.0 4B | The same lookup with explicit permission and withdrawn access. Watch unnecessary refusals. |
| Bolt E2B, Bolt E4B | At the limit versus one cent over. A verified failure versus an expired price. |
| Bolt 74B-A9B, Qwen4-35B-A3B | A finish time versus a duration, a price check versus an explicit pickup request. |
| Muse Glimmer 1.5 30B, NemoChonk Nano 95B A7B | A correct action with a faithful answer versus an unsupported promise. Check repeat variation before accepting a small gain. |

## Try the adapter offline

```sh
python -m pytest -q tests/test_bench_design.py
```

The tests send scripted native calls through the real city strategy and a temporary read-only SQLite snapshot. They check the controlled difference and exercise both passing and failing proofs. No provider requests are made.

For later runs, `bind("basic", transport)` and `bind("designed", transport)` supply the callbacks to `agent.play` or `local_agent.play`. The caller supplies a metered transport returning a raw assistant message from the supplied messages and tools. It should apply the same model settings to both arms and leave normalization to `bind`. This adapter adds no provider routes. Verify serving support for each checkpoint before a live comparison.
