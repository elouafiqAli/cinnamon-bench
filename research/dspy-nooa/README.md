# Compiling DSPy examples for NVIDIA NeMo Object-Oriented Agents

[Live pilot](pilot.md) · [Compiled prompts](policies.json) · [Compiler](../../scripts/compile_policy.py) · [NOOA integration](../../cinnamon_bench/experiment.py) · [Run a comparison](#run-a-comparison)

Can an assistant learn when to look something up and when to stop citing records? Try a small, reversible change. Compile examples offline, add them to the system instructions, and run the same [NVIDIA NOOA](https://github.com/NVIDIA-NeMo/labs-OO-Agents) agent. There is no DSPy call or judge in the serving path. Model weights stay fixed.

## Start with two specific mistakes

The [released comparison](../../docs/data/experiment/analysis.json) already used seven distinct final functions. Each experiment below compares a model with its own revised setup at the same reasoning effort, tool choice and 512-token output limit.

| Model and route | Historical city passes | Historical errand passes | First question to test |
| --- | ---: | ---: | --- |
| Muse Ember 1.1 · `ember-v2` · minimal | 136/160 | 18/24 | Can it use a previous ranking to identify a shop and cite only the requested address? |
| GPT-6 Luna · `luna-off` · reasoning off | 104/160 | 18/24 | Can it check an authorized source before asking a question that the source may answer? |

**Ember.** All six errand misses included the correct action and every required citation, plus extra citations. In a question about the farther cafe's street, the ranking tells the agent which cafe to check. The directory alone establishes the street. Asking for both location order and address would require both sources. Watch for overcorrection on that second request.

**Luna.** Of 24 city turns that missed a required read, 19 went directly to clarification without a lookup. These occurred in 15 conversations. In ten, that pattern accounted for every failed turn. The distinction matters for an authorized search with two departures and for a privacy violation. Only the former warrants a lookup.

These counts describe the old traces. They cannot predict how many tasks a prompt will fix. The [historical test](../../tests/test_policy_compiler.py) reproduces them. The [earlier paired study](../assistant-effort/README.md) showed why to track individual gains and losses even when overall passes tie.

## What DSPy compiles

1. The historical diagnosis informed the examples and pilot selection. The only benchmark data the compiler reads are the checksum-pinned aggregate failure counts. Each domain has four new fictional demonstrations covering a missed read, a wrong action, wrong evidence or both. Invalid output has no demonstration.
2. A DSPy signature maps `situation -> lookup, action, evidence`. For each model and domain, order examples by descending frequency of the corresponding failure. Skip zero counts and break ties in authored order. [LabeledFewShot](https://dspy.ai/current/api/optimizers/LabeledFewShot/) with `k=3, sample=False` attaches the first three available examples. This is deterministic selection. DSPy did no instruction search, teacher inference or fine-tuning.
3. Export the compiled signature instructions and displayed demonstration fields into [four plain strings](policies.json). The [DSPy saving guide](https://dspy.ai/current/tutorials/saving/) describes richer state for reloading a DSPy program. NOOA needs only the text here. The runner checks the file digest before use and includes both strings in the candidate's ledger fingerprint.
4. The [adapter](../../scripts/dspy_nooa.py) appends the relevant string after `experiment.revised` selects the host's city or guided rules. The user cannot choose the domain. NOOA 0.0.13 still owns read authorization, history, native calls, repairs and final actions. Its request size check and the scorer stay in place. Removing the optional policy restores the baseline.

Both city prompts contain the same examples in different orders. Ember's errand prompt contains just the address example. Luna's adds a fresh directory lookup and a feasible pickup at the exact price limit. This pilot compares the entire addition, so it cannot isolate the effect of individual examples or their order.

The compiler uses no published model replies, private reasoning, native transcripts, case identifiers, scorer keys or real row IDs as demonstrations. See the [reuse terms](../../LICENSE.md#model-answers) before using any provider output for distillation.

## Verify without sending requests

From the repository root, use Python 3.12 or 3.13 and uv. Dependency downloads may need the network. DSPy 3.5.1 is an isolated build-time dependency.

```sh
uv sync --locked --extra providers
uv run --locked --extra providers --with dspy==3.5.1 python -m scripts.compile_policy --check
uv run --locked --offline --extra providers pytest -qs tests/test_policy_compiler.py tests/test_policy_host.py tests/test_compare_policies.py
uv run --locked --offline --extra providers python -m scripts.dspy_nooa --model luna-off --stage pilot
```

Omit `--check` to inspect the JSON on stdout. Review any new text before changing the checked-in file and `REVIEWED` digest. Keep each experiment's code and artifacts fixed for the duration of a run.

The [host tests](../../tests/test_policy_host.py) replay all 184 tasks with scripted actions. Across both routes, 1,988 paired request bodies matched outside the system text. The additions span 410–765 UTF-8 bytes per request including the leading newline. The largest serialized candidate was 9,412 bytes against a 90,000-byte limit. Separate mock HTTP tests verify native actions and blocked reads. Scripted replay tests compatibility only.

## Run a comparison

The [14-task pilot](../../scripts/dspy_nooa.py) retains the two probes and includes all seven decisions. The standard pilot lacks a clarification target and an address-only errand follow-up. The research pilot uses `T01`, `T03`, `T08`, `T38` and both cities' `M71`, `M73`, `L1A`, `L2A` and `L6B`. That gives eight city tasks and six errands, 38 turns per arm. These are **development cases** selected after looking at historical failures.

The following commands are **billable** with `--execute`. Configure `OPENAI_API_KEY` for `luna-off` or `MUSE_API_KEY` for `ember-v2` in the environment. Use one new, private directory outside the checkout for the whole comparison. Keep the same directory across models and stages. Changing directories resets the spending record.

```sh
umask 077
root=$(mktemp -d ../cinnamon-policy.XXXXXXXX)
model=luna-off
uv run --locked --extra providers python -m scripts.dspy_nooa --root "$root" --model "$model" --stage probe --cap-cents 25 --execute
uv run --locked --offline --extra providers python -m scripts.compare_policies --root "$root" --model "$model" --stage probe
```

Inspect the probe before continuing. The pilot reuses settled probes. Each stage runs the base first, then `+dspy`. Use `model=ember-v2` with the same root to test Ember separately.

```sh
uv run --locked --extra providers python -m scripts.dspy_nooa --root "$root" --model "$model" --stage pilot --jobs 3 --cap-cents 25 --execute
uv run --locked --offline --extra providers python -m scripts.compare_policies --root "$root" --model "$model" --stage pilot
```

The [meter](../../scripts/run_experiment.py) reserves a conservative maximum before each dispatch, counts uncertain charges at the reserved amount and uses the benchmark's list rates. The 25-cent default applies to total ledger spend across both models and arms. Keep the same cap on every invocation. It is an estimate, independent of provider invoices. Unknown usage stops that route. If a limit interrupts a partially charged task, the runner blocks automatic resume. Check provider records before attempting recovery. Keep the ledger private.

After workers stop, the [report](../../scripts/compare_policies.py) verifies matching route fingerprints, requires complete settled pairs, regrades the traces and replays guided lookups. It reports whole-task wins and losses by domain, new and resolved critical turns, calls, median turn time and list cost. A task needs every turn correct and no critical flags. These checks evaluate actions, read coverage, citations and a nonempty answer. They cannot establish that every sentence is accurate.

### Muse Ember through Google Cloud

The [Vertex AI Meta endpoint](https://docs.cloud.google.com/gemini/platform/models/partner-models/meta#use-meta-models) accepts the same stateless Responses body for [Muse Ember 1.1](https://docs.cloud.google.com/gemini/platform/models/partner-models/meta/muse-ember-1-1). The `ember-vertex` pair preserves Ember's minimal effort, automatic tool choice, 512-token cap and reviewed examples. Both arms use the global Google endpoint. Neither reads a Meta API key. Check [partner model access](https://console.cloud.google.com/agent-platform/publishers/meta/model-garden/muse-ember-1.1) and [pricing](https://cloud.google.com/model-garden/partner-models/pricing#metas-models) in the intended project first.

Use the same private `root` and total cap as the other arms. Set `GOOGLE_CLOUD_PROJECT` to the project ID. Keep that value for offline reports too, since changing projects changes the route fingerprint. The CLI accepts Application Default Credentials or the signed-in Google Cloud CLI account with `--gcloud`.

```sh
gcloud auth login
export GOOGLE_CLOUD_PROJECT="$(gcloud config get-value project)"
uv run --locked --extra providers python -m scripts.dspy_nooa --model ember-vertex --gcloud --stage probe
```

That last command checks the plan without making a model call. The following probe is **billable**. After reviewing it, replace `probe` with `pilot` in both commands to complete the same 14 tasks.

```sh
uv run --locked --extra providers python -m scripts.dspy_nooa --root "$root" --model ember-vertex --gcloud --stage probe --jobs 3 --cap-cents 25 --execute
uv run --locked --offline --extra providers python -m scripts.compare_policies --root "$root" --model ember-vertex --stage probe
```

## What to optimize next

- **Try [GEPA](https://dspy.ai/current/getting-started/gepa-optimization/) first for recurring errors.** Let it revise only the optional guidance. Score a complete NOOA conversation as one for a clean pass and zero otherwise. Return short feedback such as “asked which departure before checking availability” or “cited the ranking for an address-only request.” Keep private records out of feedback. Count every proposal and trial against a separate budget.
- **Use [MIPROv2](https://dspy.ai/current/api/optimizers/MIPROv2/) to test whether wording or examples matter.** Compare instruction-only, examples-only and combined candidates. Search separately for each route. Use [BootstrapFewShot](https://dspy.ai/current/api/optimizers/BootstrapFewShot/) only with authorized teacher data and filter on complete clean trajectories.
- **Validate the actual port.** Use fresh fictional train, validation and test tasks. Keep paired cities, related templates, context depths and follow-ups together. Freeze the winner before opening the test set. Repeat against a concurrent baseline with randomized arm order. Check the customer-facing text blind, veto new critical failures, and report costs and latency alongside gains and losses in each domain. Retain the baseline if the advantage disappears after export.
