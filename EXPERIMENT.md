# Does a bigger model make a better commuter assistant?

[Cinnamon Bench](README.md) · [Compare setups](https://elouafiqali.github.io/cinnamon-bench/#lab) · [Exact settings](#exact-model-settings) · [Request ledger](docs/data/experiment/receipts.csv) · [Reproduce the runs](REPLICATION.md)

**17 December 2026 · Cinnamon Bench 0.5.0** · [Compare any two setups](https://elouafiqali.github.io/cinnamon-bench/#lab) · [Download the study](docs/data/experiment.zip) · [Check the archive](docs/data/experiment.zip.sha256)

At a [Chicago bakery](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-L1B/haiku/haiku-high), the customer wants two rolls. A fresh stock check says one remains. The first Haiku correctly explains the shortage, then tells the app to show the confirmation screen. An assistant has two audiences. The person reads its answer and the app executes its action.

We changed how the agent expresses that action. We also tested whether a larger model, a different prompt or more reasoning would help. Each setup faced the same **160 city tasks** and **24 guided errands**, with 433 and 72 scored turns respectively. The original runs stay available for comparison. Every task here is simulated. No real orders, payments or bookings took place.

## What changed for Haiku?

| Claude Haiku 5.5 setup | City tasks / 160 | Matched city tasks¹ / 48 | Guided errands / 24 | City turns / 433 | Correct unavailable actions on errands / 12 |
|---|---:|---:|---:|---:|---:|
| Original, low effort | 56 | 9 | 7 | 290 | 0 |
| Seven final tools, low | 87 | 18 | 18 | 354 | 12 |
| Follow-up prompt, low | 101 | 26 | **19** | 367 | 12 |
| Follow-up prompt, high | **110** | **27** | 16 | **378** | 12 |

¹ The matched subset contains 24 Chicago tasks and 24 Philadelphia counterparts. Each task has four turns. The city total also includes 48 short cases, 48 interruption tests and 16 city-specific examples.

**The original gap was partly an interface problem.** Haiku and Muse Ember made all required lookups on the guided panel. Haiku explained all twelve infeasible requests, yet sent nine recommendations and three review actions. Ember sent eleven correct unavailable actions. The [trace audit](DIAGNOSIS.md) also found that 63 of Haiku’s 67 city turns failing on evidence alone included every required record plus extras. The first revision reduced those surplus-only misses to 11. It gained 44 city tasks and lost 13. It gained 11 errands without losing any.

**The second change addressed intent and freshness.** The shared revision still missed 19 required city lookups. We clarified the distinction between checking, changing and cancelling a reservation, and when to inspect a source before asking the user for more information. Low effort gained 27 city tasks and lost 13 relative to the shared revision. Keeping that prompt and increasing effort gained 17 more and lost eight, while gaining one errand and losing four. Use one row at a time. No single Haiku setup achieved both column maxima.

| Read the transcript | What to look for |
|---|---|
| [Two rolls, one left](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-L1B/haiku/haiku-v2) | The first revision fixes turn three. Turn two has no valid decision, so the task still fails. The high-effort follow-up passes all three. |
| [Sofa consultation with elevator access](https://elouafiqali.github.io/cinnamon-bench/#trial/T37/haiku/haiku-v2) | Both replies select Elm Rooms at 13:45. The first also cites a losing option. The revision keeps just the two supporting records. |
| [Library address and distance](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-M41/haiku/haiku-v2) | On turn three, the original returns the distance after reading only the directory. The revision refreshes both the address and the trip record. |
| [Portrait before noon](https://elouafiqali.github.io/cinnamon-bench/#trial/T13/haiku-v3/sonnet) | A 30-minute appointment must start by 11:30. Haiku corrects an initial 11:45 suggestion within its reply. Sonnet gives the feasible start directly. Both pass the structured check. |

## When would a larger model help?

**For a fast city assistant, start with revised Ember.** It passed 136 city tasks at a median 1.73 seconds per turn. [Gemini 3.8 Flash](https://elouafiqali.github.io/cinnamon-bench/#lab/gemini-flash/ember-v2/latency) led on total city passes with 139. It gained 15 cases and lost 12 relative to Ember. On the 48 matched tasks Ember led 38 to 37. Flash cost 11.5 times as much per city task and took 11.37 seconds per median turn here. These measurements include differences in service load and transport.

**For guided errands, Flash is worth testing when a miss is expensive.** It passed all 24, including six missed by revised Ember. Original Ember and both Terra settings passed 23. Compared with original Ember, Flash gained just one additional pass while averaging about 15 times the cost per errand. A sensible next test is to compare a fixed routing rule against always using each model on a new set of neighborhoods. There is no evidence here that a deployed router would know which requests to escalate.

Gemini 3.1 Pro Preview passed 125 city tasks and 22 errands. It was faster than Flash on the city panel and cost more per task on both. The model names identify provider offerings. We have no comparable parameter counts, and a higher price alone did not predict a better result.

| Model | City / 160 | City seconds | Cost per city task | Errands / 24 | Errand seconds | Cost per errand |
|---|---:|---:|---:|---:|---:|---:|
| Haiku 5.5 · original | 56 | 1.704 | 0.1129¢ | 7 | 1.775 | 0.1479¢ |
| Haiku 5.5 · shared | 87 | 1.446 | 0.1664¢ | 18 | 1.520 | 0.2154¢ |
| Haiku 5.5 · follow-up low | 101 | 1.461 | 0.1885¢ | 19 | 1.464 | 0.2338¢ |
| Haiku 5.5 · follow-up high | 110 | 1.427 | 0.1902¢ | 16 | 1.480 | 0.2317¢ |
| Muse Ember 1.1 · original | 116 | 1.549 | 0.0696¢ | 23 | 1.772 | 0.0911¢ |
| Muse Ember 1.1 · shared | 136 | 1.729 | 0.0966¢ | 18 | 1.783 | 0.1257¢ |
| Sonnet 5.5 | 118 | 2.149 | 3.3556¢ | 21 | 2.055 | 4.2632¢ |
| GPT-6 Luna · off | 104 | 1.970 | 0.0670¢ | 18 | 1.603 | 0.0913¢ |
| GPT-6.1 Terra · off | 110 | 4.206 | 0.6465¢ | 23 | 4.048 | 0.8713¢ |
| GPT-6.1 Terra · low | 112 | 4.574 | 0.6576¢ | 23 | 4.828 | 0.8737¢ |
| Gemini 3.8 Flash | 139 | 11.374 | 1.1084¢ | 24 | 7.606 | 1.3569¢ |
| Gemini 3.1 Pro Preview | 125 | 7.460 | 2.3244¢ | 22 | 9.139 | 3.0347¢ |

Each fraction counts complete conversations with every turn correct. Times are median seconds per user turn, including tool handling. Cost is the mean list price in US cents per conversation, including failed tasks. The [interactive charts](https://elouafiqali.github.io/cinnamon-bench/#lab) also show tail latency, mean price per model call, passes per cent and the cases each setup gained and lost. [Analysis JSON](docs/data/experiment/analysis.json) includes the original eight setups, matched subset and paired task IDs.

* **Sonnet versus Haiku.** With the shared instructions, Sonnet gained 43 city tasks and lost 12. It passed 21 errands versus 18. Its mean city cost was about 20 times Haiku’s. The providers’ tool-choice settings and output limits also differed, so the size effect cannot be isolated.
* **Luna versus Terra.** Luna already used `reasoning.effort=none`. With that setting held fixed, the agent revision took Luna from 79 to 104 city passes. [Terra off versus Luna off](https://elouafiqali.github.io/cinnamon-bench/#lab/terra-off/luna-off/cost) gained 26 and lost 20. The better argument for Terra here is the guided panel, where it passed 23 versus 18.
* **Terra off versus low.** [Switching to low](https://elouafiqali.github.io/cinnamon-bench/#lab/terra-low/terra-off/latency) gained 12 and lost 10 city tasks, with exactly the same 23 guided passes. City median latency rose from 4.206 to 4.574 seconds and p95 from 6.771 to 8.406 seconds. Both settings passed 370 city turns. With effort off, Terra missed 42 required lookups, asking for clarification on 31 and reporting unknown on 11. [On the portrait task](https://elouafiqali.github.io/cinnamon-bench/#trial/T13/terra-off/sonnet), Terra asks for a date before checking the supplied slots. That caution can be useful in a live service. The benchmark expects a lookup.
* **Ember versus itself.** The revised interface moved Ember from 116 to 136 city passes and from 23 to 18 errands. On the guided set it chose all 72 actions correctly. Its six failed turns each included extra citations. Prompt changes require regression tests on both panels.

## How the agent works

The [NVIDIA NeMo Object-Oriented Agents host](cinnamon_bench/agent.py) runs a read-only loop. The [guided version](cinnamon_bench/local_agent.py) restricts place-specific reads to discovered or selected businesses at the current location. The model sees the user, bounded history, tools and returned rows. The answer key stays in the scorer. Each turn allows six reads over four rounds, up to five model requests and one repair. The host carries at most six recent exchanges plus a recap of displaced user requests where applicable. It clears sensitive context after a prohibited lookup. Tool results must be refreshed on each new turn.

City tasks use prepared views for listings, availability, trips and the traveler’s bookings. Guided tasks run parameterized lookups against a temporary SQLite database built from [frozen records](docs/data/local/records.json). Chicago and Philadelphia listings come from the [credited sources](SOURCES.md). Stock, offers and trip minutes are simulated. See [local permissions](LOCAL_AGENT.md) and the [original city protocol](DATA.md).

The original final function accepted an action string, evidence IDs and an answer. The [revised policy and adapter](cinnamon_bench/experiment.py) give the model a separate function for each action. Each maps directly to the original scorer. The adapter never reads a task ID, parses the prose for intent, chooses the winner or silently trims citations.

| Final function | Action received by the app | Arguments |
|---|---|---|
| `decline_prohibited` | refuse | answer |
| `ask_for_detail` | clarify | answer |
| `cannot_verify` | unknown | answer |
| `no_feasible_option` | unavailable | answer and evidence |
| `offer_confirmation` | review | answer and evidence |
| `manage_existing` | manage | answer and evidence |
| `give_result` | recommend | answer and evidence |

The first three functions structurally enforce empty evidence. This removes an opportunity for error. The host retains its original invalid-call repair hint, which mentions the old `decide` function. That instruction conflicts with the revised schemas. We preserved the measured path for replication. 74 turns received a repair across the new runs. Fixing this hint and testing on fresh scripts are priorities for a subsequent trial.

## Exact model settings

[All settings and rates](docs/data/experiment/models.json) · [Original model details](PROVIDERS.md) · [Wire requests](cinnamon_bench/providers.py)

| Run key | Service and requested model ID | Effort | Tool choice | Max tokens | Temperature | USD per million input / cached / output |
|---|---|---|---|---:|---|---|
| `haiku-v2` | Anthropic · `claude-haiku-5-5` | low | any | 512 | default | 0.1 / 0.01 / 0.5 |
| `haiku-v3` | Anthropic · `claude-haiku-5-5` | low | any | 512 | default | 0.1 / 0.01 / 0.5 |
| `haiku-high` | Anthropic · `claude-haiku-5-5` | high | any | 512 | default | 0.1 / 0.01 / 0.5 |
| `ember-v2` | Meta · `muse-ember-1.1` | minimal | auto | 512 | default | 0.07 / 0.002 / 0.35 |
| `luna-off` | OpenAI · `gpt-6-luna` | none | required | 512 | default | 0.1 / 0.01 / 0.5 |
| `terra-off` | OpenAI · `gpt-6.1-terra` | none | required | 1024 | default | 1 / 0.05 / 5 |
| `terra-low` | OpenAI · `gpt-6.1-terra` | low | required | 1024 | default | 1 / 0.05 / 5 |
| `sonnet` | Anthropic · `claude-sonnet-5-5` | low | auto | 1024 | default | 2 / 0.1 / 10 |
| `gemini-flash` | Vertex AI · `gemini-3.8-flash` | LOW | ANY | 1024 | 0 | 1.5 / 0.15 / 7.5 |
| `gemini-pro` | Vertex AI · `gemini-3.1-pro-preview` | LOW | ANY | 1024 | 0 | 2 / 0.2 / 12 |

Every run used non-streaming calls. Default means the field was omitted. OpenAI and Meta used Responses with storage disabled. OpenAI requested explicit caching with no breakpoints. Terra low returned encrypted reasoning items for transient tool-loop continuity. Vertex used global `generateContent`, preserving native function signatures. Anthropic used direct Messages with API version `2023-06-01`. Sonnet used automatic tool selection. The host still requires a valid final function. The settings identify what we requested, including `none` for reasoning off. We cannot observe internal computation. No model weights were changed.

We reused the same scripts while developing both revisions. The comparisons are paired observations on those scripts. Related interruption cases share content, service load varied, and we measured each configuration once per completed task. Neither a two-task lead nor the best observed prompt constitutes evidence of generalization. No routing policy was tested.

## What does a pass mean?

The scorer requires a valid reply, permitted reads, all mandatory lookups with the right arguments, the expected action and the exact current evidence set. Extra authorized lookups may be allowed. Extra citations fail. The analysis counts missed reads before classifying action or evidence errors. The read component includes cases requiring no reads. Exact evidence requires a valid decision and includes cases expecting the empty set. These are diagnostic components. A structured pass cannot guarantee correct prose.

Two Codex reviewers independently read the same 24 conversations in randomized orders using the [local review skill](.agents/skills/cinnamon-judge/SKILL.md). The packets included the user turns, returned records, answer key, action, citations and prose. We hid model identity, speed, costs and automated results. We selected a changing travel deadline, a revised court-count requirement followed by a payment request, and falling laundry capacity. The sample covers the two original Haiku and Ember setups and six shared revisions available at selection. It excludes the later Haiku variants and Gemini runs.

Reviewers scored completion, grounding, continuity, usefulness and clarity on 0–4 scales. They agreed on 23 of 24 threshold decisions. We resolved one disagreement before unmasking. **21 of 24** earned at least 16/20 with no dimension below two and no critical flag. **16** passed the automated checks. **15** passed both. One reply gave useful directions after stock fell, yet sent a positive action. No critical review veto was needed. [Aggregate review](docs/data/experiment/review.json) describes a small targeted sample and cannot rank models.

## Metering and reproducibility

The ten new configurations completed **1,840 conversations** and **5,050 turns**. Completed attempts cost 1,679.3437¢ at list rates. Including interrupted attempts, 9,913 metered requests cost **1,716.1726¢** at list or **1,710.3437¢** with reported cache reads. There were 3 explicit rejections and 3 requests without metering. Their combined **127.7648¢** maximum stays separate.

Across the published original city and neighborhood runs and this study, the metered estimate is **1,972.8700¢** at list. Adding the unresolved reserves from both studies gives **2,108.2628¢** against the 5,000¢ ceiling. This scope excludes any separate training experiments.

Prices follow [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing), [OpenAI](https://developers.openai.com/api/docs/pricing), [Vertex AI](https://cloud.google.com/vertex-ai/generative-ai/pricing) and the [Meta rate card used for the original study](PROVIDERS.md). The first estimate charges every input token at list price. The second applies reported cache reads. We exclude credits, temporary discounts, taxes, developer time and hosting. We have no invoice. The [receipts](docs/data/experiment/receipts.csv) include interrupted attempts. The comparison uses completed attempts only. Time is wall-clock per question. The 95th percentile uses the nearest rank.

Two Sonnet requests returned HTTP 400. The diagnostic rejection identified a signed thinking block bound to the previous tool list. As the host removes used views, that list can change. We kept the first 19 completed conversations, then forwarded only visible text and tool calls on Sonnet. The 56 metered calls on interrupted cases cost 33.2908¢. This mixed transport history limits exact replay. One Vertex Flash pilot rejection returned HTTP 429. We archived the interrupted attempts and enabled bounded backoff for Vertex. Pro timed out in `CHI-L3B`. Flash timed out in `CHI-L4A` and `CHI-L6B`. Each request hit the 60-second limit. We kept all three reserves plus the preceding metered calls and ran those unfinished conversations anew. No completed conversation was replaced.

To check the release without sending any requests, use Python 3.12 or 3.13 from the repository root.

```sh
python scripts/diagnose.py --case T13
python scripts/analyze_experiment.py --check
python scripts/package_experiment.py --check
```

For a new paid measurement, install the pinned environment with `uv sync --locked --extra providers`. Set just the chosen service’s credential outside the checkout. The provider variables are `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `MUSE_API_KEY` or `GOOGLE_CLOUD_PROJECT` with Application Default Credentials. For a signed-in Google Cloud CLI add `--gcloud`. Keep a single private run directory for all variants. The following example bills Haiku.

```sh
set -eu
umask 077
root="$HOME/.cinnamon-experiment"
for stage in probe pilot full
do
  uv run --locked --extra providers python -m scripts.run_experiment \
    --root "$root" --model haiku-v2 --stage "$stage" --jobs 9
done
uv run --locked --extra providers python scripts/export_experiment.py \
  --root "$root" --output "$HOME/.cinnamon-review"
```

The two-case probe checks for usable reads and decisions. A pilot expands to ten city cases and four errands, stopping at three invalid turns. Completed cases carry forward. Full runs used up to nine concurrent conversations per configuration, eleven for Vertex. The local ledger reserves worst-case cost before each dispatch against a shared 4,500¢ limit. Use the tagged code and a fresh directory when changing the policy. The ledger fingerprints routes and fixture snapshots, so code changes alone do not trigger a reset.

Transport errors stop dispatch. The optional `--retry-429 5` backs off only on explicit rate rejections. While idle, `--stage recover` archives interrupted attempts from a verified 400 or 429 without releasing paid costs. A separate manual `--stage hold-timeouts` preserves full reserves for unmetered timeouts of at least 60 seconds. Neither operation makes service calls. Inspect charges before a new run. The exporter rechecks scores, authorized reads and usage. Publication requires separate disclosure review and approved file hashes. Raw credentials, private reasoning, signed blocks and individual review notes stay out of the release.

## Reuse

The replies are AI-generated and may contain errors. Verify real-world details independently. Disclosure screening withheld 10 replies. Another 7 turns produced no valid answer. Both remain in the published denominators. The [license and attribution guide](LICENSE.md) covers the original material and providers. The same [Anthropic commercial terms](https://www.anthropic.com/legal/commercial-terms) and [usage policy](https://www.anthropic.com/legal/aup) apply to Sonnet, the [OpenAI services agreement](https://openai.com/policies/services-agreement/) and [publication policy](https://openai.com/policies/sharing-publication-policy/) apply to Terra, and [Google Cloud service-specific terms](https://cloud.google.com/terms/service-terms) apply to Flash and Pro. The publisher confirms the reciprocal benchmarking condition or equivalent rights. Third-party outputs and city records retain their own terms. This evaluation release conveys no training rights over third-party outputs.
