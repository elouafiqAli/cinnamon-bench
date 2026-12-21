# What survives the fifth turn?

A good first reply can hide a missed correction, a stale citation or a failure to act on a clarification. This protocol compares checked NOOA agents using the same pre-trained Mini checkpoint and the same scripted requests. The [eight synthetic situations](cases.md) provide a separate evaluation panel. The repository contains methods, authoring checks and code. Keep fitted instructions, provider responses, measurements, review decisions and checkpoint identifiers outside Git.

## Read a curve

**pass@Nt** is the fraction of all complete conversations that pass every turn from 1 through N. The denominator stays fixed. A later correct reply counts in the individual turn view. If a conversation first fails on turn three and then recovers, it contributes to pass@1t and pass@2t only. A critical failure still counts even when an earlier miss has already ended the passing sequence. An interrupted service request is missing data. Stop and reconcile it before scoring.

The [offline reader](../../scripts/ink_reader.py) compares two policies at a time. Switch from cumulative passes to individual turns, first misses or cumulative critical events. Expand each turn to compare the visible answer, action, tool sequence and citations. Visible tool paths describe host events. The provider may perform more than one operation per request.

<details>
<summary>Phone layout using an invented library example</summary>

![Two fictional replies to a library hours question, with the read and decide tools shown under each.](mobile-example.png)

This image uses a synthetic interface fixture. No model was called.
</details>

## Separate the interventions

| Setup | What it tests |
|---|---|
| U and H | Run the original Astra-designed checked control with the base Mini and with the supplied trained adapter on the same native route. Only the adapter changes. |
| A and D | Keep the adapter fixed. A offers seven named terminal actions. D maps a single decision function to the same actions. Both preserve the request after malformed calls and restrict evidence to the current lookup. |
| G and M | Keep the better development interface and use GEPA or MIPROv2 to edit its operating guide. |
| GM | Start a second MIPROv2 compile from a reviewed GEPA proposal. Count the extra proposal budget. |

The [agent](../../scripts/ink_agent.py) leaves read authorization, check routing and final execution with the host. It never infers a missing terminal answer. The [native sampler](../../scripts/ink_native.py) uses TML v0 with a 65,536-token context, temperature zero, effort 0.2 and a 1,024-token output limit. The supplied sampler writes and runs its own guide. The Astra-designed control is loaded from local source. The procedure performs no weight updates. A generic chat endpoint and a trained native sampler are different interventions.

### Decide before opening the panel

1. Use Q01–Q03 from the [four-route suite](../four-models/) for development. Compare A with D on critical conversations, complete passes, total consecutive passes from turn one and dense credit, in that order. Lower critical counts win. A wins exact ties.
2. Run the [instruction searches](search.md) with training-only feedback. The structured writer sees at most four errors, ordered by critical and first failures. Keep each native optimizer choice. Independently rank every distinct proposal on Q04–Q06, including skipped proposals. A child that lost to its parent is exploratory.
3. Inspect the highest ranked distinct GEPA proposal before composition. Check generality, consent, proof, actual tools and contradictions. Stop if no distinct GEPA parent is available. If the composition produces no new guide, allow one retry that can add only one short rule. Consume the same parent and training feedback. Retain the original attempt. Repeated guides reuse the same observations.
4. Review all candidates before the Q07–Q08 screen. Compare the chosen interface seed and the strongest distinct child per method. Break exact ties in order of seed, G, M, GM. Freeze one primary comparison with H before opening I01–I08. Evaluate all seven setups once per situation. Label other comparisons exploratory.
5. Require **both** more complete conversations and fewer critical conversations. Also require no loss of passing turns or successful clarification pairs and no new permission incident. A small screening panel can motivate replication. It cannot establish general superiority or measure memory beyond five turns. Do not tune on inspected evaluation scripts.

## Run locally

Offline tests need Python 3.12, NOOA and the optional DSPy packages.

```sh
uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 \
  python -m pytest -q tests/test_ink_*.py
```

For a live run provide an authorized compatible sampler URI in `INKLING_SAMPLER_PATH` and a `THINKER_API_KEY` through your environment. Review provider [publication terms](../../PROVIDERS.md#publication), checkpoint lifetime and prices first. Requests can incur charges. The cost column uses explicit token rates in the native sampler. Latency sums request time per conversation and excludes queue setup. Store any console logs privately.

The live environment additionally needs Tinker 0.43.0, Tinker Cookbook 0.8.2, tml-renderers 0.5.2 and compatible PyTorch. A CPU build suffices. One way to install in a dedicated environment is

```sh
umask 077
ROOT=$(mktemp -d)
uv venv --python 3.12 "$ROOT/env"
uv pip install --python "$ROOT/env/bin/python" '.[providers]' dspy==3.5.1 optuna==4.5.0 \
  tinker==0.43.0 tinker-cookbook==0.8.2 tml-renderers==0.5.2 torch==2.11.0
run_study() { "$ROOT/env/bin/python" -m scripts.ink_study "$ROOT" "$@" ; }
run_study pilot
run_study verify
run_study G
run_study M
run_study review-g
```

Inspect `edit-G.json` under the private root. Supply the printed digest only after reviewing the candidate at `best_child`. The approval binds that exact record.

```sh
run_study review-g --approve "$REVIEWED_GEPA_DIGEST"
run_study GM
# Only when edit-GM.json has a null best_child
# run_study compose
run_study review
```

Inspect the remaining proposals and the proposed comparison. The digest from `review` binds the screen to the data, code and candidate records. Use a new private directory for a new protocol.

```sh
run_study review --approve "$REVIEWED_PANEL_DIGEST"
run_study select
# Inspect selection.json before spending the evaluation budget.
run_study fresh
run_study replay
"$ROOT/env/bin/python" -m scripts.ink_reader "$ROOT" "$ROOT/comparison.html"
```

The replay stage verifies the pilot, selection and evaluation from local request checkpoints. The reader requires a new output path and rejects Git directories. Never publish the output by default. A pending receipt stops resumption to avoid silently repeating a possibly billed request. Keep partial runs available for reconciliation.

## Isolate a comparison tool from conversation planning

The [transfer panel](transfer.jsonl) contains six additional five-turn situations, J01–J06. Reserve them for a separately locked test. The [review step](../../scripts/ink_boundary.py) operates only on proposed informational positives with a current proof set, a visible clock time or dollar amount and a possible upper bound. It sees the user requests, cited current records and provisional answer. It has no read or transaction capability.

Mini proposes a result, limit and strict or inclusive relation. The host checks that the operands occur in the visible inputs, share units and agree with the latest explicit upper limit it recognizes. It compares minutes or decimal amounts. On a failed comparison, the assistant can revise its own reply. A revision must specify the negative outcome, retain exactly the same evidence set, start with a negative answer and include the compared result. Other actions stay with the original agent. The existing checks and authorization rules still apply.

The model can pick the wrong numbers or misunderstand which issue is decisive. A matching visible number is insufficient to establish its meaning. The method covers same-day clock times and dollar ceilings. It does not recompute a route or bill. Record how often the reviewer runs, how often it computes a relation and how often a revision reaches the host. Additional calls carry their own latency and cost.

Compare H with CG, which uses the previously selected guide **only during review**. C performs the same checks without the guide. C is diagnostic. Use the same advancement criteria and report the new six-case panel separately. The executable requires a completed first study in the same checkout and the same sampler.

```sh
NEXT=$(mktemp -d)
run_transfer() { "$ROOT/env/bin/python" -m scripts.ink_transfer "$ROOT" "$NEXT" "$@" ; }
run_transfer lock
run_transfer run
run_transfer replay
"$ROOT/env/bin/python" -m scripts.ink_reader "$NEXT" "$NEXT/comparison.html"
```
