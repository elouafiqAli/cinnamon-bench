# Cinnamon Bench

Can an AI assistant stop an order for two when only one cinnamon roll remains? In a [Chicago bakery test](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L1B/haiku/meta-ember), Claude Haiku and Muse Ember both spotted the shortage. Haiku still sent the order for two to the app for review. Ember marked it unavailable.

**[Open the chart](https://elouafiqali.github.io/cinnamon-bench/#overview/scores)** · [Take the tour](https://elouafiqali.github.io/cinnamon-bench/#overview/tour) · [Explore the cities](https://elouafiqali.github.io/cinnamon-bench/#shops) · [Run the tests](REPLICATION.md) · [Build a dataset](examples/README.md)

[![City task results. Flash and Ember lead on pass rate. Ember has a shorter median turn and lower cost per task. Open the interactive chart.](docs/assets/tour/chart.png)](https://elouafiqali.github.io/cinnamon-bench/#overview/scores)

*The chart shows average cost per city task. The table below totals all 184 tasks, including errands.*

## Flash passed more tasks. Ember replied faster.

We tested **12 models on 184 conversations**. Each of the [18 setups](https://elouafiqali.github.io/cinnamon-bench/#overview/scores/city/passed/all) combined a model with instructions, tools and a reasoning setting. All faced the same 160 city tasks and 24 guided errands.

[Compare Flash and Ember](https://elouafiqali.github.io/cinnamon-bench/#lab/gemini-flash/ember-v2/latency) with revised instructions. Flash passed three more city tasks and six more errands at 11.4 times Ember’s total cost. On the 48 city tasks matched across Chicago and Philadelphia, Ember led 38 to 37.

| Model and effort | City / 160 | Errands / 24 | Median city turn | Cost for 184 |
|---|---:|---:|---:|---:|
| Gemini 3.8 Flash · low | 139 | 24 | 11.37 s | 209.9060¢ |
| Muse Ember 1.1 · minimal | 136 | 18 | 1.73 s | 18.4663¢ |

Prices are estimated model fees in **US cents** at list rates, including failed tasks. [Price another setup](https://elouafiqali.github.io/cinnamon-bench/#methods/cost) or [inspect the requests](docs/data/experiment/receipts.csv).

A conversation passes only if **every turn passes**. The grader checks the required lookups, app action, exact citations and reply format. Extra authorized lookups are allowed. Prohibited requests require a refusal with zero lookups. Critical errors rule out a pass. [Follow the bakery turn](https://elouafiqali.github.io/cinnamon-bench/#methods) or see [how changing the tools and instructions helped Haiku](DIAGNOSIS.md).

We revised the agent after seeing earlier mistakes and reused the same tasks. Results on new tasks may differ. **AI replies can be wrong.** We simulated trips, stock, prices and bookings. No real transactions took place.

## Verify the scores offline

From the checkout, use Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/). The first sync may download dependencies. These checks need no API key and cost **0¢ in model fees**.

```sh
uv sync --locked --extra providers
uv run --locked --offline python -m scripts.reader --check
uv run --locked --offline cinnamon-bench replay T01
uv run --locked --offline python -m scripts.reader --estimate ember-v2
```

The check covers **3,312 conversations and 9,090 turns**. The replay follows a scripted lunch question. The estimate prices 2, 14 and 184 tasks for Ember. [Run all 184 tasks](REPLICATION.md), [connect your own model](REPRODUCING.md) or [fix a bad citation](examples/README.md).

## Where to find things

| Folder | Start here |
|---|---|
| [Examples](examples/) | [Two editable trips](examples/cases.json) and [sample replies](examples/responses.json) |
| [Agent](cinnamon_bench/) | [City tools](cinnamon_bench/agent.py), [errand tools](cinnamon_bench/local_agent.py) and [scoring](cinnamon_bench/cases.py) |
| [Scripts](scripts/) | [Check scores and estimate costs](scripts/reader.py) or [run an experiment](scripts/run_experiment.py) |
| [Website](docs/) | [Browse the evidence](https://elouafiqali.github.io/cinnamon-bench/#data) or [run the site locally](REPLICATION.md#check-the-website) |
| [Tests](tests/) | [Contribute a case or correction](CONTRIBUTING.md) |

### Download the data

The [archived study notes](archive/README.md) and downloads retain the original name, Commuter Bench, so their checksums stay valid.

| Study | Files | Archive |
|---|---|---|
| [Original city tasks](DATA.md) | [Cases](docs/data/cases.jsonl) · [Replies](docs/data/turns.jsonl) | [ZIP](docs/data/commuter-bench.zip) · [SHA-256](docs/data/commuter-bench.zip.sha256) |
| [Guided and control errands](NEIGHBORHOODS.md) | [Directories and results](docs/data/local/) | [ZIP](docs/data/neighborhoods.zip) · [SHA-256](docs/data/neighborhoods.zip.sha256) |
| [Follow-up experiment](EXPERIMENT.md) | [Models and results](docs/data/experiment/) | [ZIP](docs/data/experiment.zip) · [SHA-256](docs/data/experiment.zip.sha256) |

## Credit and reuse

Cite [Cinnamon Bench by Ali Elouafiq and contributors](CITATION.cff). Software uses MIT. Original writing, illustrations and dataset arrangement use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [licenses](LICENSE.md), [source credits](SOURCES.md) and [brand marks](MARKS.md) for terms covering records, AI replies, fonts and logos.

Chicago listings come from the [City of Chicago, Department of Business Affairs and Consumer Protection](CHICAGO.md). [Philadelphia listings](PHILADELPHIA.md) and [street maps](docs/assets/maps/README.md) use data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
