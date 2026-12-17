# Cinnamon Bench

Can an AI assistant stop an order for two when only one cinnamon roll remains? In a [Chicago bakery test](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L1B/haiku/meta-ember), Claude Haiku and Muse Ember both spotted the shortage. Haiku still sent the order for two to the app for review. Ember marked it unavailable.

**[Open the chart](https://elouafiqali.github.io/cinnamon-bench/#overview/scores)** · [Set your priorities](https://elouafiqali.github.io/cinnamon-bench/#overview/priorities) · [Take the tour](https://elouafiqali.github.io/cinnamon-bench/#overview/tour) · [Explore the cities](https://elouafiqali.github.io/cinnamon-bench/#shops) · [Run the tests](REPLICATION.md) · [Build a dataset](examples/README.md)

[![City tasks. Revised Ember leads the core setups on passes. Original Luna costs the least per task. Open the interactive chart.](docs/assets/tour/chart.png)](https://elouafiqali.github.io/cinnamon-bench/#overview/scores)

*The chart shows average cost per city task. The table below totals all 184 tasks, including errands.*

## Which setup fits the task?

The main comparison covers **eight models on 184 conversations**. Each of the [14 core setups](https://elouafiqali.github.io/cinnamon-bench/#overview/scores/city/passed/all) combines a model with instructions, tools and a reasoning setting. A change that helped a model on city tasks could hurt it on errands.

| Muse Ember 1.1 · minimal effort | City / 160 | Errands / 24 | Median city turn | Cost for 184 |
|---|---:|---:|---:|---:|
| Original | 116 | 23 | 1.55 s | 13.3271¢ |
| Revised | 136 | 18 | 1.73 s | 18.4663¢ |

[Compare the two runs](https://elouafiqali.github.io/cinnamon-bench/#lab/ember-v2/meta-ember/success), [find a missed task](https://elouafiqali.github.io/cinnamon-bench/#overview/tasks) or see [what survived 18 interruptions](https://elouafiqali.github.io/cinnamon-bench/#overview/memory).

[Does reasoning help Luna?](LUNA.md) Compare [reasoning off and low](https://elouafiqali.github.io/cinnamon-bench/#lab/luna-low/luna-off/success) with identical instructions, tools and token limits. Open the [Chicago bakery conversation](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-L1B/luna-low/luna-off) to see the stock check and final action in each run.

The [priority triangle](https://elouafiqali.github.io/cinnamon-bench/#overview/priorities) shows which core setup leads for a given mix of task success, speed and savings. We divide each pass rate by the best rate, the fastest median turn by each median turn and the lowest mean task cost by each mean cost. The highest weighted sum wins. The regions describe preferences, not statistical confidence.

**Show larger models** adds five more setups to the bubble chart. The [larger-model comparison](https://elouafiqali.github.io/cinnamon-bench/#lab/size) covers Gemini 3.8 Flash, Gemini 3.1 Pro Preview, Claude Sonnet 5.5 and both GPT-6.1 Terra settings. The [conversation reader](https://elouafiqali.github.io/cinnamon-bench/#conversations) and downloads include all 12 models.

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

The check covers **3,496 conversations and 9,595 turns**. The replay follows a scripted lunch question. The estimate prices 2, 14 and 184 tasks for Ember. [Run all 184 tasks](REPLICATION.md), [connect your own model](REPRODUCING.md) or [fix a bad citation](examples/README.md).

## Where to find things

| Folder | Start here |
|---|---|
| [Examples](examples/) | [Two editable trips](examples/cases.json) and [sample replies](examples/responses.json) |
| [Agent](cinnamon_bench/) | [City tools](cinnamon_bench/agent.py), [errand tools](cinnamon_bench/local_agent.py) and [scoring](cinnamon_bench/cases.py) |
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

## Credit and reuse

Cite [Cinnamon Bench by Ali Elouafiq and contributors](CITATION.cff). Software uses MIT. Original writing, illustrations and dataset arrangement use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [licenses](LICENSE.md), [source credits](SOURCES.md) and [brand marks](MARKS.md) for terms covering records, AI replies, fonts and logos.

Chicago listings come from the [City of Chicago, Department of Business Affairs and Consumer Protection](CHICAGO.md). [Philadelphia listings](PHILADELPHIA.md) and [street maps](docs/assets/maps/README.md) use data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
