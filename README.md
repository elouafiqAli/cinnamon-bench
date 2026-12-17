# Commuter Bench

**Can an AI assistant keep up when plans change?** Commuter Bench follows everyday errands in Chicago and Philadelphia from the first question to the last decision. Explore 160 scripted conversations, nine municipal datasets and 1,187 public AI replies.

[**Explore the results**](https://elouafiqali.github.io/cannel-bench/commuter-bench/) · [Read conversations](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-M11/meta-ember/luna) · [Browse records](https://elouafiqali.github.io/cannel-bench/commuter-bench/#data) · [Download the data](https://raw.githubusercontent.com/elouafiqAli/commuter-bench/main/docs/data/commuter-bench.zip)

![A cream commuter train between the Chicago and Philadelphia skylines](docs/assets/line.svg)

## Start with a library mix-up

Two Chicago libraries have Austin in their names. A reader asks for Austin, switches to Austin-Irving, then switches back. [Read the replies side by side](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-M11/meta-ember/luna). On turn two, both assistants give the correct address. GPT-6 Luna cites a record outside the results returned for that turn. The address alone would hide the difference.

Try the [Philadelphia counterpart](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/PHL-M11/meta-ember/luna), [a transfer with a tight deadline](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-M51/meta-ember/lightning), or [a farmers’ market that takes SNAP](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/PHL-S3B/luna/meta-ember). Expand the evidence to see what each assistant could look up.

## What we found

All three configurations faced the same tasks. The main comparison counts **48 matched conversations**. Each city contributes 24 four-turn conversations across eight families. A single missed turn fails the whole conversation.

| Assistant | Chicago | Philadelphia | Matched | All 160 | Median turn | 95th percentile | List cost for 160 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Muse Ember 1.1 · minimal | 14/24 | 14/24 | **28/48** | 116 | 1.549 s | 2.385 s | $0.11141 |
| GPT-6 Luna | 7/24 | 8/24 | 15/48 | 79 | 1.503 s | 2.184 s | $0.07287 |
| Nemotron 3.5 Lightning 30B A3B | 2/24 | 4/24 | 6/48 | 45 | 2.183 s | 4.279 s | $0.09436 |

Muse Ember completed the most matched conversations. It still missed 20. Its lead over Luna was 27.1 percentage points, with a descriptive 95% interval of 12.5 to 37.5 points from 4,000 paired resamples of whole task families. These eight families are a small, deliberately difficult sample. The results describe the tested configurations on these cases.

Luna had the lowest estimated cost. The 480 completed conversations cost **$0.27863 at list prices** or **$0.24943 with reported cache reads**. Including repeats and other checks, the 3,781 published requests cost an estimated $0.38249 at list or $0.33185 with cache reads. These are estimates in USD on 17 December 2026. [Inspect the individual requests](https://elouafiqali.github.io/cannel-bench/commuter-bench/#data/receipts).

## How it works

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

Each assistant uses the same NVIDIA NeMo Object-Oriented Agents strategy. An automated pass requires the right decision, authorized lookups, the exact supporting records and a valid response. Critical errors veto a pass. A blind Codex review covered 15 conversations. [Review criteria](.agents/skills/commuter-judge/SKILL.md) explain what was assessed beyond the structured checks. Most answers received only automated scoring.

The 160 cases comprise 48 matched conversations, 48 single questions, 16 city-specific examples and 48 memory tests. The latter repeat 16 tasks with 0, 6 and 18 intervening exchanges. Each model handles 433 scored turns. [See the study guide](https://elouafiqali.github.io/cannel-bench/commuter-bench/#methods).

**The replies are AI-generated and can be wrong.** The benchmark combines dated city records with simulated travel, stock and booking information. No actual user conversations, live reservations or real payments are involved. Two replies are withheld after disclosure review and 110 turns yielded no valid answer. Their scores remain visible. Only publishable model results are included. Credentials, hidden reasoning and private review notes are excluded.

## Work with the data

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
uv sync --locked
uv run --locked --offline commuter-bench show CHI-M11
uv run --locked --offline commuter-bench replay
uv run --locked --offline commuter-bench score docs/data/study.json --metrics
uv run --locked --offline python scripts/build_release.py --check
uv run --locked --offline pytest -q
```

See [reproduction instructions](REPRODUCING.md) for a custom assistant or a new hosted run. To serve the static site locally, run `python -m http.server 8080 --bind 127.0.0.1 --directory docs` and open <http://127.0.0.1:8080/>.

## Credit and reuse

Please cite [Commuter Bench by Ali Elouafiq and contributors](CITATION.cff) and credit any city sources you use. Original prompts, reference writing, illustrations, documentation and dataset arrangement are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Software uses the MIT license. City records, AI outputs and fonts have distinct terms. Read [the license guide](LICENSE.md) before redistributing material or considering training use.
