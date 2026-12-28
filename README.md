# Cinnamon Bench

**Can a personal AI handle your everyday errands?** You want two cinnamon rolls. The bakery has one left. Both assistants say you can’t get two. Then they tell the app different things.

| Assistant | What it sent to the app | Result |
|---|---|---|
| Muse Ember 1.1 | `unavailable` | The order for two stops here. |
| Claude Haiku 5.5 | `review` | The app can still ask you to confirm the order. |

[Read the bakery conversation](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-L1B/meta-ember/haiku) · [Shop for a dozen napkins](https://elouafiqali.github.io/cinnamon-bench/#overview/examples/T42) · [Recall a repair fee](https://elouafiqali.github.io/cinnamon-bench/#overview/examples/PHL-M83) · [Find a table after 6 pm](https://elouafiqali.github.io/cinnamon-bench/#overview/examples/T15)

Both assistants looked up stock again and cited the same record. Imagine writing the next line of the app. Do you show a confirmation button? Haiku’s words say the bakery has too few rolls. Its action still allows the app to offer confirmation. The action controls the button.

The original comparison ran **eight models on 184 everyday tasks**. Follow-up runs brought the [released comparison](NOOA.md#released-setups) to **12 models and 19 setups**. A setup fixes the model, instructions, tools and generation settings. The 184 tasks comprise 160 city conversations and 24 guided errands. They use public records from Chicago and Philadelphia alongside simulated trips, offers and bookings. No one placed an order. We chose these recorded examples after scoring.

Start with the [Cinnamon Lab walkthrough](cinnamon-lab/README.md) to follow one request from the customer to the grader. The [model guide](cinnamon-lab/README.md#what-the-model-cards-can-tell-us) pairs each provider’s claims with outside evaluations and a test you can inspect here.

**[Explore the benchmark](https://elouafiqali.github.io/cinnamon-bench/)** · [Search conversations](https://elouafiqali.github.io/cinnamon-bench/#conversations) · [Compare two assistants](https://elouafiqali.github.io/cinnamon-bench/#lab) · [Browse both cities](https://elouafiqali.github.io/cinnamon-bench/#shops) · [Check the scores](#verify-the-scores-offline) · [Download the data](#download-the-data) · [What makes a helpful reply?](corpus/README.md) · [Build a dataset](examples/README.md)

## When should an assistant ask?

You have seven minutes. A nail salon visit takes eight. The assistant can rule it out. Take away the seven-minute limit and ask whether you have enough time. The salon can tell you how long the service takes. Only you know when you have to leave.

That distinction changes what a good assistant does first. If it has the deadline, it should use it. If the deadline is missing, it should ask. If the missing fact is in the directory, it should look it up. The [scripted customer](research/assistant-effort/PANEL.md) lets us change where the detail appears while keeping the errand fixed.

Across 14 compact setups, **320 of 448** attempts passed with the essential detail supplied. **83 of 224** passed when it was missing. Giving the detail now and one message earlier each produced 160 passes out of 224. Pair the same errands and 15 passes turn into failures while 15 failures turn into passes. The totals hide every switch. These 48 scripts per setup form a separate study from the 184 everyday tasks.

[Try the salon](https://elouafiqali.github.io/cinnamon-bench/#try) · [Compare six conversation checks](https://elouafiqali.github.io/cinnamon-bench/#compare) · [Read all 48 scripts](https://elouafiqali.github.io/cinnamon-bench/#data/scripts) · [Review the methods](https://elouafiqali.github.io/cinnamon-bench/#methods)

| Setup | Full scripts passed | Median script | Mean model fee per script |
| --- | ---: | ---: | ---: |
| Muse Ember 1.1 · revised | 47/48 | 2.13 s | 0.0340¢ |
| Claude Haiku 5.5 · revised | 30/48 | 1.70 s | 0.0781¢ |
| GPT-6 Luna · original | 38/48 | 2.44 s | 0.0241¢ |

Revised Haiku replied fastest. Revised Ember took 0.43 seconds longer at the median, passed 17 more scripts and cost less. These times add up model and tool time across the conversation. The mean fee includes failed attempts and excludes grading. [Compare every setup](https://elouafiqali.github.io/cinnamon-bench/#performance/scripts) · [Inspect token rates](https://elouafiqali.github.io/cinnamon-bench/#performance/rates)

The reader starts with compact models. Their regular input rates ranged from **5 to 30 US cents per million tokens**. The switch adds larger setups to the tables, conversations and exports.

## Which model fits a deadline and a budget?

Suppose the app must answer before a commuter leaves the platform. A cheap first request buys little if the model spends a second request correcting its first call. For a deadline, measure the whole turn. For a budget, add up every request in the task, including failed attempts.

Among compact setups on the **160 city tasks**, revised Muse Ember passed the most. Claude Haiku with the follow-up checklist and high effort had the fastest median reply. Original GPT-6 Luna cost the least per task. Each circle shows one combination of model, instructions, tools and reasoning setting.

[![City tasks across 14 setups. Revised Ember passed 85%, high-effort Haiku had a median turn of 1.427 seconds, and original Luna cost 0.0455 cents per task.](docs/assets/tour/chart.png)](https://elouafiqali.github.io/cinnamon-bench/#overview/scores)

Switch to [48 scripts](https://elouafiqali.github.io/cinnamon-bench/#overview/scores/scripts/passed/all) to measure time and cost across a full exchange. The CSV under the rankings includes both studies and the token rates for every setup in view.

On the city chart, higher means more passes. Farther left means less time per turn, including tool calls. Circle area shows average model fees per task in **US cents** at list rates, including failed attempts.

- [Set a time and cost limit](https://elouafiqali.github.io/cinnamon-bench/#performance) to count how many tasks each original assistant passed within both limits.
- [Balance accuracy, speed and cost](https://elouafiqali.github.io/cinnamon-bench/#overview/priorities) to rank the original eight models. Each region in the triangle shows where a setup leads. The bars include every model in the comparison.
- [Compare Inkling with Gemini](https://elouafiqali.github.io/cinnamon-bench/#overview/priorities/city/passed/best/inkling-gemini) to score just those four models. On city tasks, Gemini 3.1 Flash-Lite passed 80 of 160. Inkling 2 Mini cost the least at 0.1097¢ per task.

## Does a change help on every task?

Which version of Muse Ember would you ship? The revision **fixed 34 city tasks and broke 14** that the original passed. Across the 24 guided neighborhood errands it fixed one and broke six. A team working on the neighborhood directory would make the opposite choice from a team looking only at the city total.

| Muse Ember 1.1 · minimal effort | City passes / 160 | Errand passes / 24 | Median city turn | Total for 184 tasks |
|---|---:|---:|---:|---:|
| Original | 116 | 23 | 1.55 s | 13.3271¢ |
| Revised | 136 | 18 | 1.73 s | 18.4663¢ |

[Compare both runs](https://elouafiqali.github.io/cinnamon-bench/#lab/ember-v2/meta-ember/success) or inspect [the tasks each setup missed](https://elouafiqali.github.io/cinnamon-bench/#overview/tasks). We revised the assistants after seeing their mistakes and reused the same tasks. Results on new tasks may differ.

What changed? The original sends one `decide` call with a decision code. The revision lets the model choose one of [seven final functions](cinnamon_bench/experiment.py#L161). A refusal takes an answer alone. A recommendation also takes supporting record IDs. We rewrote the instructions at the same time. The comparison measures the package. It cannot tell us how many of the 34 gains came from naming the functions.

[Reasoning also changed the trade-off for Luna](LUNA.md). On city tasks, low effort passed 111 compared with 104 with reasoning off. Median time per turn rose from 1.97 to 4.80 seconds. We ran the two settings at different times, so service load may explain part of that difference.

## What does a pass mean?

**Every turn must pass.** The grader checks the required lookups, cited records, reply format and action sent to the app. An extra authorized lookup is fine. Citing an unrelated record can fail the turn. A prohibited request requires a refusal without any lookup.

Take [the lunch question in T01](docs/data/cases.jsonl#L1). The customer has $12 and wants the cheapest vegetarian sandwich in Ardmore. Mint Lantern’s $11 bean pita wins. Its $9 pita is at another branch. Tea Harbor’s $12 mushroom roll is a valid alternative, but the customer only asked for the winner.

Both Inkling sizes returned `recommend` and cited the winner **and** the runner-up. Both failed. Revised Haiku read an extra view and cited just the winner. It passed. The difference matters if an app displays each cited row as a reason for the recommendation. A product that wants to explain the full comparison might reasonably choose a different evidence rule.

The checks cannot verify every sentence. [Follow the grader through the bakery order](https://elouafiqali.github.io/cinnamon-bench/#methods), [see what survived 18 interruptions](https://elouafiqali.github.io/cinnamon-bench/#overview/memory) or [trace Haiku’s errors](DIAGNOSIS.md).

## Verify the scores offline

Start by replaying T01. The scripted assistant supplies the reference calls to the same host that ran the models. This tells you whether the host can serve the records and score the intended answer. To see what a model actually did, open [Mini’s recorded turn](cinnamon-lab/nooa-atlas.html#agent=tinker-mini&view=Traffic&case=T01&turn=0) in a local checkout.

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

The team used Astra Ultra 6.3 as a coding assistant to refine the instructions and rules for baseline B. GPT-6 Luna ran the policies. By the time we tried automatic prompt optimization, the baseline had already been through several rounds of engineering.

A parent asks which district day pass covers their child. Should the assistant ask how old the child is? The fare table says age **on the travel date** determines the tier. In [scenario X14](research/gepa-luna/test.jsonl#L14), the baseline skipped that lookup. A useful error report says which source the agent skipped and what it did instead. A zero alone tells the next attempt very little.

[DSPy’s GEPA optimizer](https://dspy.ai/current/api/optimizers/GEPA/overview/) can use feedback like that to propose new instructions. X14 stayed in the test set. After training on other scenarios, the replacement passed X14 twice. It also offered confirmation on a different task where the customer had only asked for a price and time window.

The [held-out comparison](research/gepa-luna/) produced 46 clean passes in 72 runs for the replacement and 42 for B. Runs with critical flags rose from six to nine. **We kept B as the control.** The [Lab walkthrough of GEPA and MIPROv2](cinnamon-lab/README.md#how-do-you-improve-a-prompt-without-teaching-the-test) follows the feedback, cost and decision to keep testing. The [matched Luna Low study](research/luna-low/) repeats the question at a different reasoning effort.

## Where to find things

For a surprising answer, start with the case, then inspect the request and grader. For a proposed change, find the study that kept the other settings fixed. The [agent atlas](cinnamon-lab/nooa-atlas.html) puts both paths side by side and works offline as a single file.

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

Choose the archive by the question you want to reproduce. Cases say what the customer asked and what evidence counts. Replies show the delivered decision. Receipts record individual requests, so one turn can occupy several rows. Use the setup and case ID together when joining them. Keep the clarification scripts separate because the next customer message depends on the preceding reply.

The [archived study notes](archive/README.md) and the first three downloads retain the original name, Commuter Bench, so their checksums stay valid.

| Study | Files | Archive |
|---|---|---|
| [Original city tasks](DATA.md) | [Cases](docs/data/cases.jsonl) · [Replies](docs/data/turns.jsonl) | [ZIP](docs/data/commuter-bench.zip) · [SHA-256](docs/data/commuter-bench.zip.sha256) |
| [Guided and control errands](NEIGHBORHOODS.md) | [Directories and results](docs/data/local/) | [ZIP](docs/data/neighborhoods.zip) · [SHA-256](docs/data/neighborhoods.zip.sha256) |
| [Follow-up experiment](EXPERIMENT.md) | [Models and results](docs/data/experiment/) | [ZIP](docs/data/experiment.zip) · [SHA-256](docs/data/experiment.zip.sha256) |
| [Luna reasoning](LUNA.md) | [Settings](docs/data/luna/models.json) · [Replies](docs/data/luna/results.json) · [Requests](docs/data/luna/receipts.csv) | [ZIP](docs/data/luna.zip) · [SHA-256](docs/data/luna.zip.sha256) |
| [When to ask](research/assistant-effort/PANEL.md) | [Replies](docs/data/effort/conversations.jsonl) · [Scores](docs/data/effort/summary.json) · [Costs](docs/data/effort/usage.jsonl) | [Checksums](docs/data/effort/manifest.json) · [Judge audit](docs/data/effort/audit.json) |

## Credit and reuse

The bakery location and the number of rolls on its shelf have different origins. The directory uses public listings. We invented the stock, pickup time and price for the exercise. Preserve that distinction when publishing an example so a reader can tell which details describe a place and which belong to the test.

Cite [Cinnamon Bench by Ali Elouafiq and contributors](CITATION.cff). Software uses MIT. Original writing, illustrations and dataset arrangement use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [licenses](LICENSE.md), [source credits](SOURCES.md) and [brand marks](MARKS.md) for terms covering records, AI replies, fonts and logos.

Chicago listings come from the [City of Chicago, Department of Business Affairs and Consumer Protection](CHICAGO.md). [Philadelphia listings](PHILADELPHIA.md) and [street maps](docs/assets/maps/README.md) use data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
