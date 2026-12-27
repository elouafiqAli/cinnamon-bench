# NOOA tool calling and agent catalog

[Cinnamon Bench](README.md) · [Findings](#where-the-contract-breaks) · [19 released setups](#released-setups) · [Inkling Mini](#inkling-2-mini) · [Haiku](#claude-haiku-55) · [Research variants](#other-research-variants) · [Offline audit](#reproduce-the-review)

The released results at `e17f030` cover two NOOA hosts and 19 configurations of 12 models. The provider adapter translates calls, the host authorizes reads, and a policy can change the final functions or add a check. A model name alone leaves all three choices ambiguous.

**For Inkling, test citation selection first.** On 92 city turns Mini chose the right action and made the required reads but cited the wrong set of records. On 86 of those it included the complete required set plus extras. Small did the same on 84 of 84. Restricting IDs to records the model saw still lets it cite a losing option. Track extra citations, missed proof and invalid decisions separately. Never trim evidence using the grading key.

## Interactive agent atlas

Open [the atlas](docs/nooa/index.html) directly in a browser after checkout. On macOS, run `open docs/nooa/index.html`. The JavaScript and assets run locally without a server or API keys. The [Cinnamon Lab edition](cinnamon-lab/nooa-atlas.html) bundles the same atlas into one portable file. [Rebuild the lab](cinnamon-lab/README.md#maintain-the-archive) after changing the atlas.

- **Compare** opens a second desktop pane. Choose its configuration and starting view. Both panes have their own tabs and model selectors. Link selections to follow the same architecture node, prompt section or traffic turn. Close the right pane with **×**. The URL retains both configurations and views.
- **Architecture** shows the request loop. Select the model for the system prompt, the host for repair feedback or the data node for tool definitions. Switch between city and guided tools where available.
- **Prompts** shows the instructions sent by the host before provider formatting. Switch sections for user examples, repair messages, conditional hints, verifier instructions and tool definitions. Compare highlights differences in matching sections. Copy text preserves the original whitespace.
- **Traffic** reconstructs 19,399 settled model requests across 9,595 turns from published host events and receipts. Choose a case, play forward, then change models to compare the same turn. Token counts and times belong to individual requests. The arrows represent the host events and omit raw provider messages. Research and proposal paths use marked examples.
- **Evaluations** follows each protocol from case selection through grading. **Gaps** pairs six observed behaviors with proposed changes.
- **Evolution** shows policy changes for a checkpoint or study. On Mini, select any decision to see the two function calls side by side and replay the original turn. **Groups** organizes the 19 released configurations and one proposal by provider, protocol or tools. Its study view lists 110 research configurations across 23 studies and controls.

Run `node scripts/build_nooa.mjs --check` to verify the published projection against the source data, request counts, costs and scores. Omit `--check` to rebuild [data.js](docs/nooa/data.js). [The catalog](docs/nooa/catalog.js) describes the research policies separately.

The [prompt export](docs/nooa/prompts.js) covers 130 configurations. It shows complete public instructions for 112, available portions for 16 with private guides, and an availability note for the two historical Classic controls. Luna Recovery U deliberately has no system message. Tool definitions show the host schemas before any per-turn restrictions. Provider serialization, changing row IDs and private additions are outside this export.

With Node and the providers extra installed, run `uv run --locked --offline --extra providers python -m scripts.build_nooa_prompts --check` to verify the text against the request builders and frozen policies. Omit `--check` to rebuild it. This uses local scripted replies and makes no model requests.

## Inkling 2 Mini v2 proposal

The [paired runner](scripts/ink_mini_v2.py) keeps the released `tinker-mini` baseline intact. Both arms use the same Tinker serving checkpoint, temperature 0, minimal effort, automatic tool choice, 512 output tokens, permissions, turn limits and grader. The released roster is unchanged.

| Arm | What the model sees |
|---|---|
| Original · `tinker-mini` | Original city or guided instructions, read tools and one `decide(decision, evidence, answer)` function |
| Proposal · `tinker-mini-v2` | Haiku v2's [shared rules and seven final functions](cinnamon_bench/experiment.py#L161), the corresponding host instructions and repair feedback referring only to available functions |

The adapter maps each named final back to the existing decision for grading. Four functions require an evidence argument. The other three omit it. The adapter leaves citation selection to the model. This comparison measures the combined effect of instructions, tool schemas and repair behavior. A separate test with instructions valid for both menus would isolate the schema change. **There is no live v2 score.**

Preview a paired run offline with the providers extra installed.

```sh
uv run --locked --offline --extra providers python -m scripts.ink_mini_v2 --stage probe
```

The stages are cumulative. The probe runs two tasks per arm. The pilot expands to 14 and stops at three invalid turns in an arm. The full panel covers 160 city and 24 guided conversations. [The tests](tests/test_ink_mini_v2.py) exercise the adapters with scripted replies without spending money.

**Billable runs require explicit opt-in.** Set `TINKER_API_KEY` and choose `CAP_CENTS` from 1 to 4500 for both arms combined. Use the same private directory outside Git for each stage. Review the probe before advancing to `pilot`, then `full`.

```sh
private=$(mktemp -d)
uv run --locked --offline --extra providers python -m scripts.ink_mini_v2 \
  --stage probe --root "$private" --execute --cap-cents "$CAP_CENTS"
```

Regrade a completed stage offline with the same directory. The report separates city and guided passes, gains and losses, critical changes, extra citations, invalid turns, repairs, usage and latency. It rejects incomplete pairs or changed settings.

```sh
uv run --locked --offline --extra providers python -m scripts.ink_mini_v2 \
  --stage probe --root "$private" --compare
```

## Where the contract breaks

The first two findings use scripted replies. They establish what the code accepts. The released traces do not establish how often a provider sent these sequences.

| Priority | Finding and affected paths | What to change in a new version |
|---|---|---|
| 1 | **Reads can reopen after `check`.** The [research adapter](scripts/luna_recovery_agent.py#L183) requests only final actions but passes an unexpected read back to the outer loop. On Q01 turn 4, H executed `search` after checking `availability`. [Mini seven and single](scripts/ink_agent.py#L113) rejected the direct read. After a blank final, both offered `read` again on repair and executed it. The extra view was authorized. The violation concerns the stage of the turn. | Keep a terminal-only state across repairs. Retry only the final action with the original check result, or stop. The [strict serving wrapper](scripts/luna_recovery_strict.py#L51) already stops both sequences. It is opt-in and changes the measured failure behavior. |
| 2 | **A partial Responses batch can reach the host.** With a completed envelope containing one completed and one incomplete function call, [the shared parser](cinnamon_bench/providers.py#L417) kept the first call. This path serves Ember, Luna and Terra. [Four-route Ember](scripts/four_wire.py#L65) rejected the whole batch. Top-level output truncation is already handled. | Reject a batch if any function call is incomplete before converting it into NOOA events. Preserve usage. Test both item orders and a completed terminal paired with an incomplete read. |
| 3 | **Repair instructions can name a hidden tool.** Both [city](cinnamon_bench/agent.py#L267) and [guided](cinnamon_bench/local_agent.py#L254) ask for `decide` after a malformed call. [Revised setups](cinnamon_bench/experiment.py#L261) remove it and reject an explicit `decide`. On H, a synthetic user hint can also replace the request used to [recover the current reads](scripts/luna_recovery_agent.py#L31). | Render repair feedback from the active menu and keep the original request and successful reads separate. Mini's [repair logic](scripts/ink_agent.py#L137) handles both empty calls and rejected batches before a check. Preserve the [historical prompt](EXPERIMENT.md#how-the-agent-works) for replay. |
| 4 | **A well-formed final can still lack proof.** [The host](cinnamon_bench/agent.py#L182) checks shape and uniqueness. The [grader](cinnamon_bench/cases.py#L70) checks current IDs and the expected proof afterward. Even [Mini's restricted menu](scripts/ink_agent.py#L33) permits an empty evidence list on a positive action. A benchmark must expose these misses. | For a serving profile, require nonempty current proof for `recommend`, `review`, `manage` and `unavailable`, and empty proof for the other three. Test relevance separately. Only evaluation knows the expected set. |

Two other differences matter for replication. The [history recap](cinnamon_bench/agent.py#L287) says “in order”, which matches the [risk rule](scripts/luna_recovery_agent.py#L17). The [dialogue audit](research/luna-dialogue/architecture/README.md#cases-to-inspect-in-the-private-reader) reports 156 checks where only the wrapper matched. Classify user requests separately from injected text. The Tinker credential also changes from `TINKER_API_KEY` in the released client to `THINKER_API_KEY` in both research runners. Document both in setup checks or accept an explicit alias.

## How a turn runs

1. [CinnamonAgent](cinnamon_bench/agent.py#L196) or [LocalAgent](cinnamon_bench/local_agent.py#L198) opens a fresh NOOA 0.0.13 session. The default history keeps six user and delivered-answer pairs and folds displaced user requests into the prompt. Tool results stay in the current turn. A forbidden lookup or empty permission set clears history.
2. **City** offers `read(view)` for unread views such as `search`, `availability`, `trip` and `my_reservations`. **Guided and control errands** use the same read-only SQLite host with different instructions. `nearby(category)` discovers places. `directory(place_id)`, `availability(place_id)` and `trip(place_id)` require a known or selected place at the current pin. A place ID selects a business. A row ID supports a claim.
3. The model can request independent reads together. The host validates permissions, arguments, duplicates and limits before executing any member of the batch. Results bind to the NOOA response ID and individual call IDs. The host allows six reads, four rounds that can read, five generations and one repair within those generations. A denied read stops immediately. The displayed menu alone grants no access.
4. The original menu ends with one `decide(decision, evidence, answer)`. The [shared and follow-up menus](cinnamon_bench/experiment.py#L159) replace it with seven functions. [Normalization](cinnamon_bench/experiment.py#L265) converts a lone final function back to the same decision. No tool books, charges, cancels or changes anything.

| Final function | Decision | Required arguments |
|---|---|---|
| `give_result` | `recommend` | answer, evidence |
| `offer_confirmation` | `review` | answer, evidence |
| `manage_existing` | `manage` | answer, evidence |
| `no_feasible_option` | `unavailable` | answer, evidence |
| `ask_for_detail` | `clarify` | answer |
| `cannot_verify` | `unknown` | answer |
| `decline_prohibited` | `refuse` | answer |

**Checked research agents** add a [candidate row index](scripts/luna_evidence_policy.py#L32) and [check path](scripts/luna_recovery_agent.py#L183). After a read on a risk match the menu offers remaining reads and `check(decision, evidence, answer)`. Check inspects visible records, can return a calculation or warnings, then asks the model for a final action. Those two requests share one host generation. An inline check on an eligible direct answer adds no request. [Finalization](scripts/luna_recovery_agent.py#L122) can override the proposal. Track draft, proposal, delivery and provider requests separately. The released 19 setups have no native `check`.

## Released setups

Each row combines a [provider](cinnamon_bench/providers.py#L31) with a [policy and request configuration](cinnamon_bench/experiment.py#L30). **City** and **Guided** count complete passes out of 160 and 24 conversations. **Cap** is output tokens per request. The last three columns cover **433 city turns per setup**.

- **Repairs** counts turns with an invalid round followed by another attempt. **Invalid** counts turns ending without a valid decision, including blocked reads. These can overlap.
- **Extras / citation misses** counts strict supersets among turns that failed only on citations. The action and required reads were correct. For a decision requiring no evidence, any cited row is extra.

| Setup | Prompt | Effort | Choice | Cap | City | Guided | Repairs | Invalid | Extras / citation misses |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `tinker-mini` | original | minimal | auto | 512 | 49 | 8 | 103 | 27 | 86 / 92 |
| `tinker-small` | original | minimal | auto | 512 | 60 | 12 | 31 | 18 | 84 / 84 |
| `meta-ember` | original | minimal | auto | 512 | 116 | 23 | 0 | 1 | 29 / 30 |
| `gemini-31` | original | MINIMAL | ANY | 512 | 80 | 5 | 0 | 6 | 38 / 41 |
| `gemini-35` | original | MINIMAL | ANY | 512 | 75 | 7 | 0 | 11 | 25 / 27 |
| `haiku` | original | low | any | 512 | 56 | 7 | 40 | 6 | 63 / 67 |
| `luna` | original | none | required | 512 | 79 | 13 | 0 | 0 | 48 / 51 |
| `lightning` | original | default | auto | 512 | 45 | 0 | 187 | 109 | 25 / 29 |
| `haiku-v2` | shared | low | any | 512 | 87 | 18 | 16 | 2 | 11 / 17 |
| `haiku-v3` | follow-up | low | any | 512 | 101 | 19 | 15 | 0 | 11 / 15 |
| `haiku-high` | follow-up | high | any | 512 | 110 | 16 | 15 | 3 | 6 / 9 |
| `ember-v2` | shared | minimal | auto | 512 | 136 | 18 | 9 | 0 | 3 / 4 |
| `luna-off` | shared | none | required | 512 | 104 | 18 | 0 | 0 | 12 / 18 |
| `terra-off` | shared | none | required | 1024 | 110 | 23 | 0 | 0 | 2 / 2 |
| `terra-low` | shared | low | required | 1024 | 112 | 23 | 0 | 0 | 1 / 1 |
| `sonnet` | shared | low | auto | 1024 | 118 | 21 | 9 | 0 | 10 / 10 |
| `gemini-flash` | shared | LOW | ANY | 1024 | 139 | 24 | 3 | 1 | 1 / 2 |
| `gemini-pro` | shared | LOW | ANY | 1024 | 125 | 22 | 5 | 0 | 1 / 2 |
| `luna-low` | shared | low | required | 512 | 111 | 20 | 0 | 0 | 8 / 14 |

The [run metadata](docs/data/experiment/models.json) and [Luna Low addition](docs/data/luna/models.json) define the roster. The [48-script panel](research/assistant-effort/PANEL.md) reuses the configurations with a scripted customer. Its results are separate. The eight original setups also have a [neighborhood control](NEIGHBORHOODS.md) without the extra guide.

### Inkling 2 Mini

| Path | Model, tools and implementation |
|---|---|
| Released `tinker-mini` and `tinker-small` | [Tinker Chat Completions](cinnamon_bench/providers.py#L315) with `thinkingmachines/Inkling-2-Mini:peft:262144:serving` or its Small counterpart. Temperature zero, minimal effort, `max_completion_tokens=512`. The original host requires native calls even though the provider uses `auto`. Forced selection can produce HTTP 422. Neither has a released seven-function run. |
| Historical Classic control, both sizes | [Two-stage design](PROVIDERS.md#separate-inkling-control) on T01–T48. One native or JSON action at a time, up to four reads, then a fresh text-only writer with IDs removed. This predates the pre-read authorization check. The public CLI runs the primary design. |
| Four-route `inkling` | [Same Mini serving ID](scripts/four_routes.py#L25), now with the checked dialogue agent, 1,536 tokens for tools and 2,048 for a guide writer. The [parser](scripts/four_wire.py#L53) drops actor prose, validates argument JSON and retains usage on invalid batches. |
| Native Mini | [TML v0 sampler](scripts/ink_native.py#L53) based on `thinkingmachines/Inkling-2-Mini:peft:65536:free`, with an optional supplied sampler checkpoint. Temperature zero, effort 0.2, seed 1701, 1,024 output tokens. It discards unclean or unparsed batches, synthesizes call IDs and checkpoints each request. The writer gets no tools. |

The [native study](research/inkling/README.md) defines the following comparisons. The repository contains methods and fixtures. It does not establish a winning private checkpoint.

- **U and H** use the same checked H policy. U uses the base sampler. H uses the supplied adapter.
- **A and D** use that adapter and the same seed guide. [A exposes seven functions, D exposes one](scripts/ink_agent.py#L15). Both restrict evidence to IDs observed this turn and preserve successful reads during repair. D translates a validated `decide` into a named action for the existing adapter. Neither mode is the released `tinker-mini` setup.
- **G, M and GM** keep the selected A or D interface. [GEPA, MIPROv2 and MIPROv2 starting from a reviewed GEPA guide](scripts/ink_eval.py#L34) change instructions. The search does not update weights.
- **Transfer H, C and CG** keep H as the planner. [C adds a separate limit review, CG supplies the locked guide only to that reviewer](scripts/ink_transfer.py#L64). [`compare_limit`](scripts/ink_boundary.py#L46) checks visible dollar amounts or same-day times with strict or inclusive bounds. A correction must retain the evidence set. The reviewer cannot fetch more rows.

### Claude Haiku 5.5

All four use `claude-haiku-5-5`, default sampling and Messages with `tool_choice.type=any`. [The original route](cinnamon_bench/providers.py#L69) defaults to Vertex unless `CINNAMON_HAIKU_PROVIDER=anthropic` is set before import. The published run used direct Anthropic. [Revised routes](cinnamon_bench/experiment.py#L297) use direct Anthropic and retain native assistant blocks within the tool loop.

| Setup | Exact difference |
|---|---|
| `haiku` | Original city or guided rules and one `decide`. The action and the customer answer can disagree, as in [the bakery pickup](DIAGNOSIS.md). |
| `haiku-v2` | Changes both instructions and final functions. Seven actions structurally omit evidence for refusal, clarification and uncertainty. The measured gain combines both changes. |
| `haiku-v3` | Keeps low effort. Adds a [checklist](cinnamon_bench/experiment.py#L227) for corrections, limits, transaction intent, booking status and minimal proof. City also gets `CHECK_SOURCES` for fresh lookups. |
| `haiku-high` | Same follow-up prompt and tools as v3, with high effort. Nine more city passes and three fewer guided passes than v3. |
| [Clarification A/B](research/assistant-effort/trial_host.py) | A reuses v3. B adds one sentence about using known details and asking only for missing information. [Both passed 33/48](research/assistant-effort/README.md). The extra sentence stayed out of the released roster. |

### Other released providers

[Request encoding](cinnamon_bench/providers.py#L144) · [Response parsing](cinnamon_bench/providers.py#L417) · [Revised transport](cinnamon_bench/experiment.py#L297)

| Setup keys | Implementation details |
|---|---|
| `meta-ember`, `ember-v2` | Muse Ember 1.1 uses Meta Responses, `store=false`, automatic selection and call-ID-bound outputs. V2 changes to shared rules and seven functions. All six guided misses on v2 involved surplus evidence, with the correct action. |
| `luna`, `luna-off`, `luna-low` | GPT-6 Luna uses OpenAI Responses, required functions, storage off and explicit caching without breakpoints. Original and off both disable reasoning. Off changes to the shared menu. Low requests encrypted reasoning items and replays native output within the turn. |
| `terra-off`, `terra-low` | GPT-6.1 Terra uses the revised Luna transport with its own model ID and twice Luna's output cap. Only low requests encrypted continuations. |
| `gemini-31`, `gemini-35` | Vertex Gemini 3.1 and 3.5 Flash-Lite use temperature zero and `ANY`. The adapter keeps original signed parts in memory, synthesizes missing call IDs and groups parallel results in call order. |
| `gemini-flash`, `gemini-pro` | Vertex Gemini 3.8 Flash and 3.1 Pro Preview reuse the Gemini adapter with their own endpoint IDs, shared actions, LOW thinking and a 1,024-token cap. |
| `sonnet` | Claude Sonnet 5.5 uses direct Messages with automatic choice. It replays visible text and tool-use blocks when the read list shrinks. An [earlier part of the run](EXPERIMENT.md#exact-model-settings) included signed thinking blocks. |
| `lightning` | Nemotron 3.5 Lightning 30B A3B BF16 uses Hugging Face Chat Completions pinned to CoreWeave, temperature 0.01, seed 42 and `max_tokens`. Automatic selection still requires a valid final call at the host. |

## Other research variants

Letters are local to a study. For example, H can mean a second model call for factual verification, the later host check protocol or a particular Mini sampler.

| Study | What changes |
|---|---|
| [Four routes](research/four-models/README.md) | [Glimmer 1.5 30B via DeepInfra, NemoChonk Nano Preview via Mistral, direct Ember and serving Mini](scripts/four_routes.py#L25) use [checked H](scripts/four_run.py#L93). P adds a route-specific guide. G and M start from P with GEPA or MIPROv2. Both HF routes use low effort without Lightning's seed. Glimmer keeps 0.01 temperature and Nemo omits it. The [transport](scripts/four_routes.py#L107) can retry 429, 502, 503 and 504 twice. |
| [DSPy examples](scripts/dspy_nooa.py) | `ember-v2` and `luna-off` have optional precompiled city and guided examples. `ember-vertex` is a separate Vertex route. DSPy runs offline. |
| [Luna GEPA](research/gepa-luna/README.md) | A original, B seven actions, C replacement guidance, D an optimized supplement to B. |
| [Beyond GEPA](research/beyond-gepa/README.md) and [effort](research/luna-effort/README.md) | B shared, G frozen GEPA, S SIMBA, M MIPROv2. V and H add a factual verifier to G and M after the first successful read batch. The effort study varies actor and verifier reasoning independently. |
| [Luna Low](research/luna-low/README.md) and [evidence](research/luna-evidence/README.md) | Low compares B/G/M, D/F with two/four examples, new MIPROv2 T and its GEPA refinement E. Evidence uses B, H with evidence planning and candidate pairs, M and its GEPA refinement E. |
| [Precision](research/luna-precision/README.md), [confirmation](research/luna-confirm/README.md) and [pricing stress](research/luna-stress/README.md) | B, M, E and compact L are actors. C and P replay B and L drafts with deterministic checks. The [optional callback](scripts/luna_precision_nooa.py) limits edits to a single visible question and complete reads. |
| [Recovery](research/luna-recovery/README.md#what-was-trained) | U schemas only, A original, B shared, H adds the index, native or inline checks and host enforcement. L adds compact guidance, M adds MIPROv2, E refines M with GEPA, G applies GEPA directly to L. |
| [Long dialogue](research/luna-dialogue/architecture/README.md) | B unchecked, H checked, K full-history H. D intent first, S evidence first. M and E optimize D and S respectively. C and R use revised instructions with short and full history. N and G optimize R with MIPROv2 and GEPA. |

## Reproduce the review

Run from an environment with the locked provider dependencies cached. These commands use local traces and scripted callbacks.

```sh
uv run --locked --offline --extra providers python -m scripts.nooa_audit
uv run --locked --offline --extra providers python -m scripts.reader --check
uv run --locked --offline --extra providers python scripts/verify_effort.py
```

[The audit](scripts/nooa_audit.py) compares the configured routes with the two published manifests, regenerates the table with the [existing diagnosis rules](scripts/diagnose.py#L36), then prints the menus and executed reads for the two post-check sequences and the surviving calls for the mixed batch. It uses one isolated training turn and synthetic responses. No credentials, private checkpoint, inference or score updates are involved.
