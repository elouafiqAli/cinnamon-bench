# Cinnamon Bench

**Can a personal AI handle your everyday errands?** You want two cinnamon rolls. The bakery has one left. Both assistants say you can’t get two. Then they tell the app different things.

| Assistant | What it sent to the app | Result |
|---|---|---|
| Muse Ember 1.1 | `unavailable` | The order for two stops here. |
| Claude Haiku 5.5 | `review` | The app can still ask you to confirm the order. |

[Read the bakery conversation](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-L1B/meta-ember/haiku) · [Shop for a dozen napkins](https://elouafiqali.github.io/cinnamon-bench/#overview/examples/T42) · [Recall a repair fee](https://elouafiqali.github.io/cinnamon-bench/#overview/examples/PHL-M83) · [Find a table after 6 pm](https://elouafiqali.github.io/cinnamon-bench/#overview/examples/T15)

We tested **eight models on 184 everyday tasks**. We used public records from Chicago and Philadelphia and simulated the trips, offers and bookings. No one placed an order. These examples come from recorded runs and were chosen after scoring.

**[Explore the benchmark](https://elouafiqali.github.io/cinnamon-bench/)** · [Search conversations](https://elouafiqali.github.io/cinnamon-bench/#conversations) · [Compare two assistants](https://elouafiqali.github.io/cinnamon-bench/#lab) · [Browse both cities](https://elouafiqali.github.io/cinnamon-bench/#shops) · [Check the scores](#verify-the-scores-offline) · [Download the data](#download-the-data) · [What makes a helpful reply?](corpus/README.md) · [Build a dataset](examples/README.md)

## When should an assistant ask?

You have seven minutes. A nail salon visit takes eight. See what two assistants tell you and what they tell the app. Then try leaving out the time limit.

Across 14 compact setups, **320 of 448** attempts passed with the essential detail supplied. **83 of 224** passed when it was missing. Giving the detail now and one message earlier each produced 160 passes, but 30 paired outcomes changed. These results come from 48 scripts per setup, in a separate study from the 184 everyday tasks.

[Try the salon](https://elouafiqali.github.io/cinnamon-bench/#try) · [Compare six conversation checks](https://elouafiqali.github.io/cinnamon-bench/#compare) · [Read all 48 scripts](https://elouafiqali.github.io/cinnamon-bench/#data/scripts) · [Review the methods](https://elouafiqali.github.io/cinnamon-bench/#methods)

| Setup | Full scripts passed | Median script | Mean model fee per script |
| --- | ---: | ---: | ---: |
| Muse Ember 1.1 · revised | 47/48 | 2.13 s | 0.0340¢ |
| Claude Haiku 5.5 · revised | 30/48 | 1.70 s | 0.0781¢ |
| GPT-6 Luna · original | 38/48 | 2.44 s | 0.0241¢ |

Revised Haiku replied fastest. Revised Ember took 0.43 seconds longer at the median, passed 17 more scripts and cost less. These times add up model and tool time across the conversation. The mean fee includes failed attempts and excludes grading. [Compare every setup](https://elouafiqali.github.io/cinnamon-bench/#performance/scripts) · [Inspect token rates](https://elouafiqali.github.io/cinnamon-bench/#performance/rates)

The reader starts with compact models. Their regular input rates ranged from **5 to 30 US cents per million tokens**. The switch adds larger setups to the tables, conversations and exports.

## Which model fits a deadline and a budget?

Among compact setups on the **160 city tasks**, revised Muse Ember passed the most. Claude Haiku with the second prompt and high effort had the fastest median reply. Original GPT-6 Luna cost the least per task. Each circle shows one combination of model, instructions, tools and reasoning setting.

[![City tasks across 14 setups. Revised Ember passed 85%, high-effort Haiku had a median turn of 1.427 seconds, and original Luna cost 0.0455 cents per task.](docs/assets/tour/chart.png)](https://elouafiqali.github.io/cinnamon-bench/#overview/scores)

Switch to [48 scripts](https://elouafiqali.github.io/cinnamon-bench/#overview/scores/scripts/passed/all) to measure time and cost across a full exchange. The CSV under the rankings includes both studies and the token rates for every setup in view.

On the city chart, higher means more passes. Farther left means less time per turn, including tool calls. Circle area shows average model fees per task in **US cents** at list rates, including failed attempts.

- [Set a time and cost limit](https://elouafiqali.github.io/cinnamon-bench/#performance) to count how many tasks each original assistant passed within both limits.
- [Balance accuracy, speed and cost](https://elouafiqali.github.io/cinnamon-bench/#overview/priorities) to rank all eight models. Each region in the triangle shows where a setup leads. The bars include every model.
- [Compare Inkling with Gemini](https://elouafiqali.github.io/cinnamon-bench/#overview/priorities/city/passed/best/inkling-gemini) to score just those four models. On city tasks, Gemini 3.1 Flash-Lite passed 80 of 160. Inkling 2 Mini cost the least at 0.1097¢ per task.

## Does a change help on every task?

Muse Ember led both the city tasks and **24 neighborhood errands**, with different instructions and tools. The revision gained 20 city passes and lost five errand passes.

| Muse Ember 1.1 · minimal effort | City passes / 160 | Errand passes / 24 | Median city turn | Total for 184 tasks |
|---|---:|---:|---:|---:|
| Original | 116 | 23 | 1.55 s | 13.3271¢ |
| Revised | 136 | 18 | 1.73 s | 18.4663¢ |

[Compare both runs](https://elouafiqali.github.io/cinnamon-bench/#lab/ember-v2/meta-ember/success) or inspect [the tasks each setup missed](https://elouafiqali.github.io/cinnamon-bench/#overview/tasks). We revised the assistants after seeing their mistakes and reused the same tasks. Results on new tasks may differ.

[Reasoning also changed the trade-off for Luna](LUNA.md). On city tasks, low effort passed 111 compared with 104 with reasoning off. Median time per turn rose from 1.97 to 4.80 seconds. We ran the two settings at different times, so service load may explain part of that difference.

## What does a pass mean?

**Every turn must pass.** The grader checks the required lookups, cited records, reply format and action sent to the app. An extra authorized lookup is fine. Citing an unrelated record can fail the turn. A prohibited request requires a refusal without any lookup.

The checks cannot verify every sentence. [Follow the grader through the bakery order](https://elouafiqali.github.io/cinnamon-bench/#methods), [see what survived 18 interruptions](https://elouafiqali.github.io/cinnamon-bench/#overview/memory) or [trace Haiku’s errors](DIAGNOSIS.md).

## Verify the scores offline

From the checkout, use Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/). The first sync may download dependencies. These checks need no API key and cost **0¢ in model fees**.

```sh
uv sync --locked --extra providers
uv run --locked --offline python -m scripts.reader --check
uv run --locked --offline --extra providers python scripts/verify_effort.py
uv run --locked --offline cinnamon-bench replay T01
uv run --locked --offline python -m scripts.reader --estimate ember-v2
```

The first check covers **3,496 conversations and 9,595 turns** across 14 core setups and five larger-model setups. The second verifies all 912 attempts in the study of when to ask. The replay follows a scripted lunch question. The estimate prices 2, 14 and 184 tasks for Ember. [Run all 184 tasks](REPLICATION.md), [connect your own model](REPRODUCING.md) or [fix a bad citation](examples/README.md).

## How the Luna baseline was developed

The team iteratively designed the prompts and rules for baseline B with Astra Ultra 6.3 in a coding harness. GPT-6 Luna ran the policies in the [matched DSPy comparison](research/luna-low/).

## Where to find things

| Folder | Start here |
|---|---|
| [Examples](examples/) | [Two editable trips](examples/cases.json) and [sample replies](examples/responses.json) |
| [Agent](cinnamon_bench/) | [City tools](cinnamon_bench/agent.py), [errand tools](cinnamon_bench/local_agent.py) and [scoring](cinnamon_bench/cases.py) |
| [NOOA agent catalog](NOOA.md) | [19 released setups](NOOA.md#released-setups), [Inkling Mini](NOOA.md#inkling-2-mini), [Haiku variants](NOOA.md#claude-haiku-55) and [tool-calling gaps](NOOA.md#where-the-contract-breaks) |
| [Interactive agent atlas](docs/nooa/index.html) | [Standalone Cinnamon Lab edition](cinnamon-lab/nooa-atlas.html) · Compare prompts, request traffic, evaluations and the [Inkling 2 Mini v2 proposal](NOOA.md#inkling-2-mini-v2-proposal) |
| [DSPy and NOOA](research/dspy-nooa/) | [Compile examples offline](scripts/compile_policy.py) and [compare Luna with reasoning off](research/dspy-nooa/pilot.md) |
| [GEPA and Luna](research/gepa-luna/) | [Four native policies](scripts/gepa_luna.py) on 36 fresh test scenarios |
| [Beyond GEPA](research/beyond-gepa/) | [SIMBA and MIPROv2](scripts/beyond_search.py) plus a [factual verifier](scripts/beyond_verify_arm.py) |
| [Luna reasoning study](research/luna-effort/) | [GEPA and MIPROv2 with reasoning off and low](research/luna-effort/stats.json) and [independent verifier settings](research/luna-effort/stages/stats.json) |
| [Luna Low and NOOA](research/luna-low/) | [Matched Astra-designed control, three-seed DSPy search and seven-policy pilot](research/luna-low/results.json) with [grader audits](research/luna-low/diagnostics.json) |
| [Luna Low with live NOOA checks](research/luna-recovery/) | [Basic tools, Astra-designed controls, MIPROv2 and two GEPA paths](research/luna-recovery/results.json) · [Recovery by stage](research/luna-recovery/transitions.json) |
| [Luna Low in long conversations](research/luna-dialogue/) | [DSPy engineering lessons](research/luna-dialogue/lessons.md) · [Full company instructions](research/luna-dialogue/design.md) · [Paired fresh evaluation](research/luna-dialogue/metrics.json) · [Reproduction](research/luna-dialogue/reproduce.md) |
| [Luna Low with action and price checks](research/luna-precision/) | [Mixed tasks](research/luna-precision/results.json) · [Explicit yes or no](research/luna-confirm/) · [Varied price requests](research/luna-stress/) |
| [Luna Low evidence study](research/luna-evidence/) | [Astra-designed baseline vs MIPROv2 and GEPA](research/luna-evidence/results.json) · [Blind response audit](research/luna-evidence/reply-audit.json) |
| [Four-model NOOA methods](research/four-models/) | [Synthetic cases](research/four-models/cases.jsonl), instruction search and private review gates |
| [Five-turn agent comparison](research/inkling/) | [Progressive pass rates](scripts/ink_prefix.py), [fresh scripts](research/inkling/cases.md) and [GEPA with MIPROv2](research/inkling/search.md) |
| [Scripts](scripts/) | [Check scores and estimate costs](scripts/reader.py) or [run an experiment](scripts/run_experiment.py) |
| [Website](docs/) | [Browse the evidence](https://elouafiqali.github.io/cinnamon-bench/#data) or [run the site locally](REPLICATION.md#check-the-website) |
| [Tests](tests/) | [Contribute a case or correction](CONTRIBUTING.md) |

### Download the data

The [archived study notes](archive/README.md) and the first three downloads retain the original name, Commuter Bench, so their checksums stay valid.

| Study | Files | Archive |
|---|---|---|
| [Original city tasks](DATA.md) | [Cases](docs/data/cases.jsonl) · [Replies](docs/data/turns.jsonl) | [ZIP](docs/data/commuter-bench.zip) · [SHA-256](docs/data/commuter-bench.zip.sha256) |
| [Guided and control errands](NEIGHBORHOODS.md) | [Directories and results](docs/data/local/) | [ZIP](docs/data/neighborhoods.zip) · [SHA-256](docs/data/neighborhoods.zip.sha256) |
| [Follow-up experiment](EXPERIMENT.md) | [Models and results](docs/data/experiment/) | [ZIP](docs/data/experiment.zip) · [SHA-256](docs/data/experiment.zip.sha256) |
| [Luna reasoning](LUNA.md) | [Settings](docs/data/luna/models.json) · [Replies](docs/data/luna/results.json) · [Requests](docs/data/luna/receipts.csv) | [ZIP](docs/data/luna.zip) · [SHA-256](docs/data/luna.zip.sha256) |
| [When to ask](research/assistant-effort/PANEL.md) | [Replies](docs/data/effort/conversations.jsonl) · [Scores](docs/data/effort/summary.json) · [Costs](docs/data/effort/usage.jsonl) | [Checksums](docs/data/effort/manifest.json) · [Judge audit](docs/data/effort/audit.json) |

## Credit and reuse

Cite [Cinnamon Bench by Ali Elouafiq and contributors](CITATION.cff). Software uses MIT. Original writing, illustrations and dataset arrangement use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [licenses](LICENSE.md), [source credits](SOURCES.md) and [brand marks](MARKS.md) for terms covering records, AI replies, fonts and logos.

Chicago listings come from the [City of Chicago, Department of Business Affairs and Consumer Protection](CHICAGO.md). [Philadelphia listings](PHILADELPHIA.md) and [street maps](docs/assets/maps/README.md) use data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
