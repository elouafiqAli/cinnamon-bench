# Reproduce a score, then run your own test

You can check the published scores without paying for model calls. Start with the [bakery conversation](https://elouafiqali.github.io/cannel-bench/commuter-bench/#conversations/CHI-L1B/haiku/meta-ember). Both assistants say one roll remains. Only one sends the action that stops an order for two. The scorer checks what the app received.

## 1. Get the measured data

Use Git, [uv](https://docs.astral.sh/uv/), Python 3.12 or 3.13 and a POSIX shell. The initial sync downloads dependencies. Work from the project root.

```sh
git clone --branch v0.6.0 --depth 1 https://github.com/elouafiqAli/commuter-bench.git
cd commuter-bench
uv sync --locked --extra providers
```

The checkout includes the [city files](docs/data/), [neighborhood files](docs/data/local/) and [follow-up experiment](docs/data/experiment/). No separate database, map service, GPU or API key is needed for steps 2 through 4.

## 2. Verify the results offline

```sh
uv run --locked --offline python -m scripts.reader --check
```

Expect **18 configurations, 3,312 complete conversations and 9,090 turns**. The [reader](scripts/reader.py) scores saved turns against the keys and checks the [overview](docs/assets/overview.json) byte for byte. It uses recorded calls, elapsed times and usage. It cannot recreate provider behavior or check the truth of every sentence.

Each setup faced 160 city conversations and 24 guided errands. The 160 include 24 matched pairs, one conversation in each city per pair. A single missed turn fails a conversation. We count failed tasks when calculating mean cost. The separate control and repeated runs stay out of these totals.

To verify the full downloads and the comparison tables, run these checks. They stop on inconsistent inputs. Keep the published files intact when testing changes.

```sh
uv run --locked --offline python scripts/build_release.py --check
uv run --locked --offline python scripts/package_local.py --check
uv run --locked --offline python scripts/analyze_experiment.py --check
uv run --locked --offline python scripts/package_experiment.py --check
```

## 3. Check the tools offline

```sh
uv run --locked --offline commuter-bench replay
uv run --locked --offline python -m scripts.build_local --replay
uv run --locked --offline python -m scripts.build_local --control --replay
```

The replay uses scripted model calls. Expect 160 city tasks across 433 scored turns, then 24 errands across 72 turns in each directory version. A failure here points to a fixture, tool or grading problem. Fix it before asking a model for answers.

For city tasks the [host](commuter_bench/agent.py) returns prepared views. For errands it [queries a local SQLite database](LOCAL_AGENT.md) built from frozen records. The model must choose an authorized lookup, then return the required action, evidence and answer. The key stays with the grader. [Methods](https://elouafiqali.github.io/cannel-bench/commuter-bench/#methods/grading) covers critical errors and the separate writing review.

## 4. Build two comparable tasks

```sh
uv run --locked --offline python -m scripts.practice --cases examples/cases.json
uv run --locked --offline python -m scripts.practice --cases examples/cases.json --responses examples/responses.json
```

The first command checks eight scripted turns. The second scores fictional answers. Seven turns pass but only one of two conversations passes. In AST-01, turn two cites the old trip. Change `a17` to `a63` in a copy of that reply and score the copy. Both conversations should now pass.

[Build a pair](examples/README.md) by changing the places and travel times. Keep the decisions, number of candidates, required reads and evidence counts aligned. Ask someone to solve the cases without seeing the key. Check source dates and [reuse terms](SOURCES.md). For a new neighborhood, use the [directory design](LOCAL_DESIGN.md), [protocol](LOCAL_PROTOCOL.md) and [tool rules](LOCAL_AGENT.md). Keep invented stock and trip details separate from public listings. Save fresh test cases before tuning the assistant.

## 5. Price a run before making calls

```sh
uv run --locked --offline python -m scripts.reader --estimate ember-v2
uv run --locked --offline python -m scripts.reader --estimate all
```

These commands read saved token use. [Choose a setup online](https://elouafiqali.github.io/cannel-bench/commuter-bench/#methods/cost) or use one or more revised keys from [models.json](docs/data/experiment/models.json).

| Cumulative stage per setup | Revised Ember | Ten follow-up setups | Calls for all ten |
|---|---:|---:|---:|
| 1 city task and 1 errand | $0.001567 | $0.145636 | 81 |
| 10 city tasks and 4 errands | $0.010198 | $1.002680 | 546 |
| 160 city tasks and 24 errands | $0.184663 | $16.793437 | 9,845 |

Use the row for the stage you plan to finish. Earlier tasks carry forward. Each amount uses list prices for completed conversations, including failures. Actual usage, discounts and prices can change. Local computing costs are excluded.

Why does the [spending record](docs/data/experiment/spend.json) show more? Interrupted attempts bring the follow-up to 9,913 metered calls and **$17.161726** at list rates. Three timeouts left up to **$1.277648** in unresolved reserves. Reserves are estimates. The provider’s invoice determines the final charge. See the [experiment log](EXPERIMENT.md#metering-and-reproducibility) for the original settings and interruptions.

## 6. Optional paid run

The following commands **can bill a provider account**. Check access, current prices and the provider’s account limit first. For Ember, set `MUSE_API_KEY` in your private environment. Keep secrets out of source control. Other routes use `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or `GOOGLE_CLOUD_PROJECT` with Application Default Credentials. Use `--gcloud` on Vertex runs to select the signed-in CLI account.

Create a fresh private directory outside the checkout. Keep this shell and the same directory across stages and models. One worker makes the first run easy to inspect.

```sh
umask 077
root=$(mktemp -d "$HOME/commuter-run.XXXXXXXX")
uv run --locked --extra providers python -m scripts.run_experiment --root "$root" --model ember-v2 --stage probe --jobs 1
```

Inspect the probe before expanding. The two tasks check for valid reads and decisions. Use this **offline** export to review replies and usage after each completed stage.

```sh
uv run --locked --offline --extra providers python -m scripts.export_experiment --root "$root" --output "$root/review"
```

The [runner](scripts/run_experiment.py) reserves estimated worst-case charges against a shared $45 ledger limit. This is a local safeguard. Each new directory starts a new ledger. If usage is missing, check the provider’s records before retrying. When changing code or policy, use a fresh ledger after accounting for previous spend. The runner fingerprints route settings and data, and code changes alone can go undetected.

Run the **paid pilot** after reviewing the probe. The pilot stops at three invalid turns.

```sh
uv run --locked --extra providers python -m scripts.run_experiment --root "$root" --model ember-v2 --stage pilot --jobs 1
```

If the pilot works and its cost is acceptable, finish the **paid full run**.

```sh
uv run --locked --extra providers python -m scripts.run_experiment --root "$root" --model ember-v2 --stage full --jobs 1
```

Export again. Keep traces private until disclosure and license review. Record the commit, setup, concurrency, provider, dates, prices, retries and exclusions. The published runs used more workers and included a Sonnet transport change. A new run can have different timing, usage and replies. See [original agent and custom models](REPRODUCING.md), [provider terms](PROVIDERS.md) and [experiment limitations](EXPERIMENT.md).

## Check the website

Run `python -m http.server 8080 --bind 127.0.0.1 --directory docs` and visit <http://127.0.0.1:8080/>. The overview uses the verified summary. Opening a conversation loads its study files. The [street maps](docs/assets/maps/README.md) use simplified data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0. They provide visual context. The agent uses the frozen listings and pins to calculate distances.
