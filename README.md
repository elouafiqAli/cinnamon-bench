# Commuter Bench

**Can an AI assistant get you two cinnamon rolls before your train?** It has to find the bakery, check the offer and count the minutes. If another customer buys the last roll, can it change the plan?

[**Explore Commuter Bench**](https://elouafiqali.github.io/cannel-bench/commuter-bench/) · [Find a shop](https://elouafiqali.github.io/cannel-bench/commuter-bench/#shops) · [Compare the same conversation](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-L1B/meta-ember/tinker-small) · [Test a deadline and budget](https://elouafiqali.github.io/cannel-bench/commuter-bench/#performance/errands) · [Inspect the evidence](https://elouafiqali.github.io/cannel-bench/commuter-bench/#data)

![A train passes a neighborhood café, bakery, barber and nail salon](docs/assets/high-street.svg)

## Does a bigger model help?

[**Open the agent lab**](https://elouafiqali.github.io/cannel-bench/commuter-bench/#lab) · [See the tool-call diagnosis](DIAGNOSIS.md) · [Read the experiment and model settings](EXPERIMENT.md) · [Download the follow-up](docs/data/experiment.zip) · [SHA-256](docs/data/experiment.zip.sha256)

Haiku spotted a stock shortage but still told the app to show a confirmation screen. Giving each action its own tool and revising the instructions moved Haiku from **7 to 18 of 24 errands** and **56 to 87 of 160 city tasks**. A second prompt reached **101 city tasks and 19 errands**. Raising effort with the same prompt reached **110 and 16**.

Compare [Sonnet with Haiku](https://elouafiqali.github.io/cannel-bench/commuter-bench/#lab/sonnet/haiku-v2/cost), [Gemini Flash with Ember](https://elouafiqali.github.io/cannel-bench/commuter-bench/#lab/gemini-flash/ember-v2/success), [Terra with Luna, both off](https://elouafiqali.github.io/cannel-bench/commuter-bench/#lab/terra-off/luna-off/value) or [Terra with and without low reasoning effort](https://elouafiqali.github.io/cannel-bench/commuter-bench/#lab/terra-low/terra-off/latency). Choose a gain or loss to inspect both conversations. We reused the original scripts to diagnose and refine the agent. The follow-up measures these configurations on familiar tasks.

## Pick an original study

The benchmark includes **184 scripted scenarios**. The two studies test different skills, so each has its own score. Eight hosted assistants completed both the city study and the guided errands.

| Study | Question | Explore | Download |
|---|---|---|---|
| 24 neighborhood errands | Can the assistant choose the right tool, branch and evidence? | [Guided and control results](https://elouafiqali.github.io/cannel-bench/commuter-bench/#errands) · [Method](NEIGHBORHOODS.md) | [Errand data](docs/data/neighborhoods.zip) · [SHA-256](docs/data/neighborhoods.zip.sha256) |
| 160 city tasks | Can it keep track of changing plans using prepared views? | [City results](https://elouafiqali.github.io/cannel-bench/commuter-bench/#results) · [Performance](https://elouafiqali.github.io/cannel-bench/commuter-bench/#performance) · [Method](DATA.md) | [City data](docs/data/commuter-bench.zip) · [SHA-256](docs/data/commuter-bench.zip.sha256) |

## Explore the tradeoffs

[Start with Claude Haiku 5.5](https://elouafiqali.github.io/cannel-bench/commuter-bench/#errands/chart/guided/haiku/latency/all). Pick a task set and city, then compare success with median turn time, price per task or price per request. Select a point or use the model list to inspect p95 latency, case counts and costs. The address follows your selection so you can share the comparison.

Haiku passed **56 of 160** city tasks, **7 of 24** guided errands and **5 of 24** control errands. In [the bakery pickup](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-L1B/haiku/meta-ember) it noticed only one roll remained. It still sent the app the action to continue reviewing a two-roll order. The transcript shows why a clear reply can fail the task.

All scored Haiku replies came from Anthropic’s Claude API. The original study’s 1,506 direct Haiku requests, including the memory and repeat checks, cost an estimated **$0.31513**. Earlier rate-limited Vertex attempts are separate in the [request history](https://elouafiqali.github.io/cannel-bench/commuter-bench/#data/receipts). See [image sources and usage terms](MARKS.md).

## Neighborhood errands

Each city gets two three-turn conversations for each type of stop. Explore [bakeries](https://elouafiqali.github.io/cannel-bench/commuter-bench/#shops/chicago/bakery), [coffee shops](https://elouafiqali.github.io/cannel-bench/commuter-bench/#shops/philadelphia/coffee), [barbers](https://elouafiqali.github.io/cannel-bench/commuter-bench/#shops/chicago/barber), [nail salons](https://elouafiqali.github.io/cannel-bench/commuter-bench/#shops/philadelphia/nails), [laundries](https://elouafiqali.github.io/cannel-bench/commuter-bench/#shops/chicago/laundry) or [bike shops](https://elouafiqali.github.io/cannel-bench/commuter-bench/#shops/philadelphia/bikes).

Muse Ember passed **23 of 24** guided errands. Its [one miss](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-L6B/meta-ember/luna) shows why the benchmark checks the action sent to the app alongside the words a person reads. GPT-6 Luna passed 13 and had the fastest median turn at 1.668 seconds. Inkling 2 Small passed 12 and Mini passed eight. Both did better with more explicit instructions and directory tags. We tested those changes together on the same scripts.

![An assistant checks a two-latte order against a scoped SQLite database and cites the returned evidence](docs/assets/agent-map.svg)

The host checks permissions before each read. Real directory records establish the place. Fictional merchant and trip records supply stock, prices and timing. The [agent guide](LOCAL_AGENT.md) follows each tool call. The [study report](NEIGHBORHOODS.md) explains the scoring rules, blinded review, limitations and costs. Across both errand runs, 2,646 metered requests cost an estimated **$0.59762** at list rates. One additional request has unresolved usage and a $0.07628 maximum estimate. One was rate limited.

Directory credits include the [City of Chicago, Department of Business Affairs and Consumer Protection](CHICAGO.md) and [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) for the [Philadelphia selection](PHILADELPHIA.md) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

## City tasks

![A cream commuter train between the Chicago and Philadelphia skylines](docs/assets/line.svg)

### Start with a library mix-up

Two Chicago libraries have Austin in their names. A reader asks for Austin, switches to Austin-Irving, then switches back. [Read the replies side by side](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-M11/meta-ember/luna). On turn two, both assistants give the correct address. GPT-6 Luna cites a record outside the results returned for that turn. The address alone would hide the difference.

Try the [Philadelphia counterpart](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/PHL-M11/meta-ember/luna), [a transfer with a tight deadline](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-M51/meta-ember/lightning), or [a farmers’ market that takes SNAP](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/PHL-S3B/luna/meta-ember). Expand the evidence to see what each assistant could look up.

### City results

All eight measured configurations faced the same tasks. The main comparison counts **48 matched conversations**. Each city contributes 24 four-turn conversations across eight families. A single missed turn fails the whole conversation.

| Assistant | Chicago | Philadelphia | Matched | All 160 | Median turn | 95th percentile | List cost for 160 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Muse Ember 1.1 · minimal | 14/24 | 14/24 | **28/48** | 116 | 1.549 s | 2.385 s | $0.11141 |
| GPT-6 Luna | 7/24 | 8/24 | 15/48 | 79 | 1.503 s | 2.184 s | $0.07287 |
| Gemini 3.1 Flash-Lite | 7/24 | 7/24 | 14/48 | 80 | 1.511 s | 2.304 s | $0.18122 |
| Inkling 2 Small | 7/24 | 7/24 | 14/48 | 60 | 1.633 s | 2.947 s | $0.33408 |
| Gemini 3.5 Flash-Lite | 5/24 | 5/24 | 10/48 | 75 | 1.551 s | 2.787 s | $0.23554 |
| Claude Haiku 5.5 | 5/24 | 4/24 | 9/48 | 56 | 1.704 s | 2.539 s | $0.18059 |
| Inkling 2 Mini | 4/24 | 3/24 | 7/48 | 49 | 1.549 s | 2.910 s | $0.17558 |
| Nemotron 3.5 Lightning 30B A3B | 2/24 | 4/24 | 6/48 | 45 | 2.183 s | 4.279 s | $0.09436 |

Muse Ember completed the most matched conversations. It still missed 20. Its lead over Luna was 27.1 percentage points, with a descriptive 95% interval of 12.5 to 37.5 points from 4,000 paired resamples of whole task families. These eight families are a small, deliberately difficult sample. The results describe the tested configurations on these cases.

[Compare two assistants on individual tasks](https://elouafiqali.github.io/cannel-bench/commuter-bench/#results/tinker-small/tinker-mini). Inkling 2 Small passed twice as many matched conversations as Mini. It cost about 1.9 times as much for all 160 cases.

In the original city study, Luna had the lowest estimated cost. The 1,280 completed conversations cost **$1.38565 at list prices** or **$1.08862 with reported cache reads**. Including repeats and other checks, the 10,214 city requests cost an estimated $1.96935 at list or $1.51187 with cache reads. These are estimates in USD on 17 December 2026. [Inspect the individual requests](https://elouafiqali.github.io/cannel-bench/commuter-bench/#data/receipts).

### How the city study works

```mermaid
flowchart LR
  U[Scripted question] --> A[Assistant with recent history]
  A -->|Read request| H{Host checks access}
  H -->|Allowed| R[City records or simulated services]
  H -->|Denied| B[Blocked read]
  R -->|Tool result| A
  A --> D[Decision, citations and reply]
  D --> E[Check each turn]
  B --> E
  K[Hidden answer key] --> E
  E --> P[Conversation score]
```

Each assistant uses the same NVIDIA NeMo Object-Oriented Agents strategy. An automated pass requires the right decision, authorized lookups, the exact supporting records and a valid response. Critical errors veto a pass. A blind Codex review covered 39 conversations. [Review criteria](.agents/skills/commuter-judge/SKILL.md) explain what was assessed beyond the structured checks. Most answers received only automated scoring.

The 160 cases comprise 48 matched conversations, 48 single questions, 16 city-specific examples and 48 memory tests. The latter repeat 16 tasks with 0, 6 and 18 intervening exchanges. Each model handles 433 scored turns. [See the study guide](https://elouafiqali.github.io/cannel-bench/commuter-bench/#methods).

**The replies are AI-generated and can be wrong.** The benchmark combines dated city records with simulated travel, stock and booking information. No actual user conversations, live reservations or real payments are involved. In the original study, eight city replies are withheld after disclosure review and 178 turns yielded no valid answer. Their scores remain visible. Only publishable model results are included. Credentials, hidden reasoning and private review notes are excluded.

### City files

| Question | Resource |
|---|---|
| What was the test? | [Cases and answer keys](docs/data/cases.jsonl) · [Field guide](DATA.md) |
| What did the assistant do? | [Turn-by-turn replies](docs/data/turns.jsonl) · [Scores](docs/data/scores.csv) · [Complete comparison](docs/data/study.json) |
| What did each request cost? | [Receipts](docs/data/receipts.csv) · [Service settings and pricing](PROVIDERS.md) |
| Where did the facts come from? | [6,591 observations](docs/data/observations.json) · [City attribution and limitations](SOURCES.md) |
| How can I verify my copy? | [Manifest](docs/data/manifest.json) · [ZIP checksum](docs/data/commuter-bench.zip.sha256) |

## Reproduce the scores

Use Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/). These checks require no inference key. Replay uses scripted responses to test the harness. Scoring independently evaluates the saved decisions and recomputes the metrics.

```sh
uv sync --locked --extra providers
uv run --locked --offline python -m scripts.build_local --replay
uv run --locked --offline python -m scripts.build_local --control --replay
uv run --locked --offline python scripts/package_local.py --check
uv run --locked --offline commuter-bench show CHI-M11
uv run --locked --offline commuter-bench replay
uv run --locked --offline commuter-bench score docs/data/study.json --metrics
uv run --locked --offline python scripts/build_release.py --check
uv run --locked --offline pytest -q
```

See [reproduction instructions](REPRODUCING.md) for a custom assistant or a new hosted run. To serve the static site locally, run `python -m http.server 8080 --bind 127.0.0.1 --directory docs` and open <http://127.0.0.1:8080/>.

## Credit and reuse

Please cite [Commuter Bench by Ali Elouafiq and contributors](CITATION.cff) and credit any city sources you use. Original prompts, reference writing, illustrations, documentation and dataset arrangement are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Software uses the MIT license. City records, AI outputs and fonts have distinct terms. Read [the license guide](LICENSE.md) before redistributing material or considering training use.
