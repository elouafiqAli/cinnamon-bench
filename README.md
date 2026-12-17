# Commuter Bench

Can an AI assistant help you pick up two rolls before the train? When the bakery sells one, both Claude Haiku and Muse Ember say there’s only one left. Haiku still tells the app to show the order for review. Ember marks it unavailable. [Read the conversation](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-L1B/haiku/meta-ember).

**[Explore the benchmark](https://elouafiqali.github.io/cannel-bench/commuter-bench/)** · [Compare models](https://elouafiqali.github.io/cannel-bench/commuter-bench/#lab) · [Explore the cities](https://elouafiqali.github.io/cannel-bench/commuter-bench/#shops) · [Methods](https://elouafiqali.github.io/cannel-bench/commuter-bench/#methods) · [Browse the data](https://elouafiqali.github.io/cannel-bench/commuter-bench/#data) · [Run it yourself](REPLICATION.md)

![A train passes a neighborhood café, bakery, barber and nail salon](docs/assets/high-street.svg)

## What we tested

Twelve models handled the same 184 scripted conversations in 18 setups. A setup specifies the model, instructions, tools and reasoning settings. A task passes only if **every turn** passes. We score two kinds of work separately.

* [**160 city tasks**](https://elouafiqali.github.io/cannel-bench/commuter-bench/#results) test changes of plan. When the traveler switches libraries, can the assistant find the new address and cite the correct record? The 48 matched tasks give Chicago and Philadelphia equal weight. The rest cover single questions, interruptions and city-specific examples.
* [**24 neighborhood errands**](https://elouafiqali.github.io/cannel-bench/commuter-bench/#errands) test shop search, prices, stock and timing over three turns. Each city contributes 12 tasks. We use the guided directory for the main comparison. A separate control changes both the directory and the instructions.

The listings come from public sources. We simulated the trips, offers, stock and bookings. No real purchase took place. We revised the agent after reading the original results, then tested it on the same tasks. These scores describe familiar cases. They cannot establish how well the models generalize.

## How the setups compare

With revised instructions, **Gemini 3.8 Flash passed 139 city tasks** and **Muse Ember passed 136**. Ember’s median city turn took 1.73 seconds, compared with 11.37 for Flash. On the matched subset Ember led by one task. Flash passed all 24 errands.

Each row shows completed conversations, median time per city turn and estimated list cost for all 184 tasks in US dollars. Cost includes failures. [Sort the results](https://elouafiqali.github.io/cannel-bench/commuter-bench/#overview/scores/city/passed/all) or [set time and cost limits for the original models](https://elouafiqali.github.io/cannel-bench/commuter-bench/#performance).

| Model | Instructions and effort | City / 160 | Matched / 48 | Errands / 24 | Median city turn | Total cost |
|---|---|---:|---:|---:|---:|---:|
| Gemini 3.8 Flash | Revised · low | 139 | 37 | 24 | 11.374 s | $2.0991 |
| Muse Ember 1.1 | Revised · minimal | 136 | 38 | 18 | 1.729 s | $0.1847 |
| Gemini 3.1 Pro Preview | Revised · low | 125 | 33 | 22 | 7.460 s | $4.4474 |
| Claude Sonnet 5.5 | Revised · low | 118 | 29 | 21 | 2.149 s | $6.3921 |
| Muse Ember 1.1 | Original · minimal | 116 | 28 | 23 | 1.549 s | $0.1333 |
| GPT-6.1 Terra | Revised · low | 112 | 30 | 23 | 4.574 s | $1.2618 |
| Claude Haiku 5.5 | Second prompt · high | 110 | 27 | 16 | 1.427 s | $0.3600 |
| GPT-6.1 Terra | Revised · off | 110 | 31 | 23 | 4.206 s | $1.2435 |
| GPT-6 Luna | Revised · off | 104 | 29 | 18 | 1.970 s | $0.1292 |
| Claude Haiku 5.5 | Second prompt · low | 101 | 26 | 19 | 1.461 s | $0.3577 |
| Claude Haiku 5.5 | Revised · low | 87 | 18 | 18 | 1.446 s | $0.3179 |
| Gemini 3.1 Flash-Lite | Original · minimal | 80 | 14 | 5 | 1.511 s | $0.2301 |
| GPT-6 Luna | Original · off | 79 | 15 | 13 | 1.503 s | $0.0879 |
| Gemini 3.5 Flash-Lite | Original · minimal | 75 | 10 | 7 | 1.551 s | $0.3037 |
| Inkling 2 Small | Original · minimal | 60 | 14 | 12 | 1.633 s | $0.4062 |
| Claude Haiku 5.5 | Original · low | 56 | 9 | 7 | 1.704 s | $0.2161 |
| Inkling 2 Mini | Original · minimal | 49 | 7 | 8 | 1.549 s | $0.2210 |
| Nemotron 3.5 Lightning | Original · default | 45 | 6 | 0 | 2.183 s | $0.1184 |

### Do larger models help?

[Sonnet passed 31 more city tasks than Haiku](https://elouafiqali.github.io/cannel-bench/commuter-bench/#lab/sonnet/haiku-v2/cost) under the shared revision. Its average city task cost about 20 times as much. Gemini 3.1 Pro Preview cost more than Flash and passed fewer tasks. Tool settings and output limits also varied. [Compare the tradeoffs](https://elouafiqali.github.io/cannel-bench/commuter-bench/#lab/size) and [read the exact settings](EXPERIMENT.md).

### Can the same model do better?

Haiku originally passed 7 of 24 errands. With revised instructions and a separate tool for each final action, it passed 18. A second prompt reached 19. Raising effort with that prompt brought the count down to 16. The city score rose from 101 to 110. [Trace the changes](DIAGNOSIS.md) or [inspect the two effort settings](https://elouafiqali.github.io/cannel-bench/commuter-bench/#lab/haiku-high/haiku-v3/success).

## How an answer earns a pass

![The assistant checks the selected café’s offer and cites the returned record](docs/assets/agent-map.svg)

The NVIDIA NeMo Object-Oriented Agents host gives the assistant a question, recent conversation history and a set of read-only tools. It checks permissions before each lookup. [City tasks](commuter_bench/agent.py) use prepared records. [Neighborhood errands](LOCAL_AGENT.md) use a local SQLite database. The assistant sends an action to the app, identifies its evidence and writes a reply.

The grader checks the required lookups, decision, citations and response format. A critical error overrides a pass. A separate [writing review](.agents/skills/commuter-judge/SKILL.md) covered small samples. Most replies received only automated checks. **AI replies can be wrong.** Withheld and invalid answers retain their scores. [Follow one turn through the grader](https://elouafiqali.github.io/cannel-bench/commuter-bench/#methods).

## Check the results for free

With Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/), run these commands from the checkout.

```sh
uv sync --locked --extra providers
uv run --locked --offline python -m scripts.reader --check
uv run --locked --offline python -m scripts.reader --estimate all
```

Expect **3,312 conversations and 9,090 scored turns**. These commands make no inference requests. Generating fresh answers for the ten follow-up setups would cost about **$16.79** at recorded token counts and list rates, before interruptions. [Estimate one run](https://elouafiqali.github.io/cannel-bench/commuter-bench/#methods/cost), [replay the tools](REPLICATION.md), [build two comparable tasks](examples/README.md) or [test your own assistant](REPRODUCING.md).

## Download the evidence

| Study | Data and checksum | Guide |
|---|---|---|
| Original city tasks | [ZIP](docs/data/commuter-bench.zip) · [SHA-256](docs/data/commuter-bench.zip.sha256) | [Cases and scoring](DATA.md) · [Services](PROVIDERS.md) |
| Guided and control errands | [ZIP](docs/data/neighborhoods.zip) · [SHA-256](docs/data/neighborhoods.zip.sha256) | [Design](LOCAL_DESIGN.md) · [Results](NEIGHBORHOODS.md) |
| Revised agent and model comparisons | [ZIP](docs/data/experiment.zip) · [SHA-256](docs/data/experiment.zip.sha256) | [Experiment](EXPERIMENT.md) · [Request costs](docs/data/experiment/receipts.csv) |

## Credit and reuse

Please cite [Commuter Bench by Ali Elouafiq and contributors](CITATION.cff). Original prompts, reference writing, illustrations, documentation and dataset arrangement use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Software uses MIT. See [licenses](LICENSE.md), [source credits](SOURCES.md) and [brand marks](MARKS.md) for the separate terms that apply to records, model replies, fonts and logos.

Storefronts come from the [City of Chicago, Department of Business Affairs and Consumer Protection](CHICAGO.md) and [Philadelphia listings](PHILADELPHIA.md) © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The [street maps for both cities](docs/assets/maps/README.md) also use OpenStreetMap. The OpenStreetMap data is available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
