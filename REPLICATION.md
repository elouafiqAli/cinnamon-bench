# Run Cinnamon Bench

[Check published scores](#check-the-results) · [Replay the tools](#replay-the-tools) · [Build a dataset](#build-a-dataset) · [Estimate costs](#estimate-costs) · [Run a model](#run-a-model) · [Preview the site](#check-the-website)

How can two assistants agree that the bakery has one roll left and get different scores? [Read the Chicago exchange](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L1B/haiku/meta-ember), then check the decision each assistant sent to the app.

You can verify all the scores, replay the tools, build a practice dataset and estimate a run locally for **0¢ in model fees**. Only [running a model](#run-a-model) sends paid requests.

The [when-to-ask study](research/assistant-effort/PANEL.md#check-the-results-offline) has its own 912-attempt verifier and [paid run instructions](research/assistant-effort/PANEL-RUN.md). Use the checkout containing that study. The commands below reproduce the earlier 184-task release.

## Install once

Use Git, [uv](https://docs.astral.sh/uv/), Python 3.12 or 3.13 and a POSIX shell. The first sync may download dependencies. Run the rest of the commands from the repository root.

```sh
git clone --branch v0.10.0 --depth 1 https://github.com/elouafiqAli/cinnamon-bench.git
cd cinnamon-bench
uv sync --locked --extra providers
```

The checkout includes [city data](docs/data/), [neighborhood records](docs/data/local/), [follow-up results](docs/data/experiment/) and the [Luna reasoning study](docs/data/luna/). The offline checks need no account, GPU or separate database.

## Check the results

```sh
uv run --locked --offline python -m scripts.reader --check
```

Expect **19 setups, 3,496 conversations and 9,595 turns**. The main comparison has 14 setups across eight models. [Four larger models](https://elouafiqali.github.io/cinnamon-bench/#lab/size) add five setups because Terra ran at two reasoning levels.

Each setup faced the same 160 city tasks (433 turns) and 24 guided errands (72 turns). The totals exclude control and repeat runs.

The [reader](scripts/reader.py) rescores each saved turn and compares the regenerated [chart data](docs/assets/overview.json) byte for byte. It uses recorded timings and usage. It cannot verify every sentence.

On turn three at the bakery, Haiku sends `review` for a two-roll order. Ember sends `unavailable`, which matches the key. A single missed turn fails the conversation. [Inspect the saved tool calls](DIAGNOSIS.md#reproduce-the-counts) or [see the grading rules](https://elouafiqali.github.io/cinnamon-bench/#methods/grading).

<details>
<summary>Check the published archives and comparison tables</summary>

```sh
uv run --locked --offline python scripts/build_release.py --check
uv run --locked --offline python scripts/package_local.py --check
uv run --locked --offline python scripts/analyze_experiment.py --check
uv run --locked --offline python scripts/package_experiment.py --check
uv run --locked --offline python -m scripts.package_luna --check
```

The original archives preserve their study names, files and instructions. The Luna results ship separately. Use the commands on this page with v0.10.0.

</details>

## Replay the tools

```sh
uv run --locked --offline cinnamon-bench replay
uv run --locked --offline python -m scripts.build_local --replay
uv run --locked --offline python -m scripts.build_local --control --replay
```

A scripted assistant follows the answer key through the real tools. Expect 160 city tasks across 433 turns, then 24 errands across 72 turns for each directory version. All should pass. A failure here points to a problem with the records, tools or grader.

The [city agent](cinnamon_bench/agent.py) returns prepared records. The [errand agent](cinnamon_bench/local_agent.py) searches a local SQLite database. On a live run the model sees the question, allowed history and tool results. The key stays with the grader. Each turn needs its required lookups. Extra authorized reads are allowed. Prohibited requests require a refusal with zero reads.

## Build a dataset

```sh
uv run --locked --offline python -m scripts.practice --cases examples/cases.json
uv run --locked --offline python -m scripts.practice --cases examples/cases.json --responses examples/responses.json
```

The first command replays two trips and passes all eight turns. The second scores fictional replies. Seven turns pass, but only one conversation passes. On turn two of `AST-01`, the reply cites the earlier trip. [Fix that citation and write your own pair](examples/README.md).

For neighborhood errands, start with the [directory design](LOCAL_DESIGN.md), [protocol](LOCAL_PROTOCOL.md) and [tool rules](LOCAL_AGENT.md). Record source dates and [reuse terms](SOURCES.md). Keep invented offers, stock and travel times separate from public listings. Have someone solve the cases without the key. Reserve fresh cases for evaluation before tuning the assistant.

## Estimate costs

```sh
uv run --locked --offline python -m scripts.reader --estimate ember-v2
uv run --locked --offline python -m scripts.reader --estimate all
```

The first command estimates a run of revised Ember. The second covers the [ten revised setups](docs/data/experiment/models.json) plus [Luna with low reasoning](docs/data/luna/models.json). For a different selection, pass one or more revised setup keys or [use the calculator](https://elouafiqali.github.io/cinnamon-bench/#methods/cost).

| Stage per setup | Revised Ember | All eleven setups | Calls for all eleven |
|---|---:|---:|---:|
| Probe · 1 city task + 1 errand | 0.1567¢ | 14.6747¢ | 89 |
| Pilot · 10 city tasks + 4 errands | 1.0198¢ | 101.0550¢ | 604 |
| Full · 160 city tasks + 24 errands | 18.4663¢ | 1,692.3884¢ | 10,832 |

**Use one row.** Later stages include the earlier tasks. These amounts are US cents at list prices for completed conversations, including failures. Each turn can require several model calls. The estimates exclude local computing costs. New answers, discounts and service prices can change the bill.

**What did the eleven runs cost including interrupted attempts?** The [first ten setups](docs/data/experiment/spend.json) used 9,913 metered calls at 1,716.1726¢. [Luna with low reasoning](docs/data/luna/spend.json) added 987 calls at 13.0447¢. Together that is **1,729.2173¢ for 10,900 metered calls** at list prices. To check the math, multiply each ledger’s `total.cost_usd` by 100.

The runner held up to **127.7648¢** separately for three timeouts with unknown charges. Check provider records for actual charges. See the [experiment log](EXPERIMENT.md#metering-and-reproducibility).

## Run a model

**The probe, pilot and full run can bill your provider account.** Check access, current prices and the provider’s spending limit first. For Ember, set `MUSE_API_KEY` privately. For the [Luna comparison](LUNA.md), use `OPENAI_API_KEY` and replace `ember-v2` with `luna-low` in all three stages. Other routes use `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or `GOOGLE_CLOUD_PROJECT` with Application Default Credentials. On Vertex, `--gcloud` selects the signed-in CLI account. Keep credentials outside Git.

### Probe two tasks

Use a private directory outside the checkout. Keep the same shell and directory across stages and models. One worker makes the first run easier to inspect.

```sh
umask 077
root=$(mktemp -d "$HOME/cinnamon-run.XXXXXXXX") &&
uv run --locked --extra providers python -m scripts.run_experiment --root "$root" --model ember-v2 --stage probe --jobs 1
```

The [runner](scripts/run_experiment.py) reserves estimated worst-case charges against a shared limit of 4,500¢ (US$45). Each new directory starts a fresh spending record. If usage is missing, check provider records before retrying. Use a new directory when changing the policy or code, after accounting for prior spend. The runner tracks route settings and data. Code changes alone can go undetected.

### Inspect the answers offline

```sh
uv run --locked --offline --extra providers python -m scripts.export_experiment --root "$root" --output "$root/review"
```

In `$root/review`, check `results.json` for tool calls and decisions, `receipts.csv` for individual requests and `spend.json` for totals. Repeat this export after each stage. Keep traces private until disclosure and license review.

### Expand to 14 tasks, then 184

Run the **paid pilot** after reviewing the probe. It stops at three invalid turns.

```sh
uv run --locked --extra providers python -m scripts.run_experiment --root "$root" --model ember-v2 --stage pilot --jobs 1
```

If the pilot works and its cost is acceptable, finish the **paid full run**.

```sh
uv run --locked --extra providers python -m scripts.run_experiment --root "$root" --model ember-v2 --stage full --jobs 1
```

Record the commit, setup, provider, concurrency, dates, prices, retries and exclusions. The published runs used more workers and included a Sonnet transport change. New timing, usage and replies may differ. See [custom models](REPRODUCING.md), [provider terms](PROVIDERS.md) and [experiment limitations](EXPERIMENT.md).

## Check the website

```sh
python -m http.server 8080 --bind 127.0.0.1 --directory docs
```

Open <http://127.0.0.1:8080/>. The chart loads the verified summary. Opening a conversation loads the study files. The [street maps](docs/assets/maps/README.md) use simplified data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0. The agent calculates distances from the frozen listings and pins.

To check the website at four screen widths, run `python scripts/check_site.py` in an environment with Playwright for Python and Chromium. The script starts its own local server. It also checks the six opening exchanges against the summary and tests the all-model and Inkling vs Gemini views.

To refresh just the static README graph, run `python scripts/capture_tour.py --chart-only`. It plots the same 14 city setups as the interactive chart, labels every point and checks that the labels fit. Omit the flag to regenerate the six tour screenshots and the radar preview too. Those captures also require ffmpeg.

See the [reader checks](research/street-reader/README.md) to verify the script rates and six radar measures, replay shared links and record the phone and desktop tours.
