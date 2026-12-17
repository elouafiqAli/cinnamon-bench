# Reproduce the original city study

[Cinnamon Bench](README.md) · [All 19 setups](REPLICATION.md) · [Score your responses](#score-your-own-responses) · [Run a model](#run-one-model)

> I have $12 for lunch. Which vegetarian sandwich in Ardmore is cheapest?

In [the lunch conversation](https://elouafiqali.github.io/cinnamon-bench/#conversations/T01/haiku/meta-ember), Haiku and Ember both find the $11 bean pita. Haiku also cites the $12 mushroom roll. Only Ember passes because the question asks for the cheapest sandwich and the key accepts just that record.

This guide covers the original eight setups on 160 city tasks. [Replay the tools](#verify-the-release-offline) to see how the answer key works, or [rescore the saved decisions](#recompute-the-published-numbers) to verify the results. Both checks cost **0¢ in model fees**. A [fresh model run](#run-one-model) can incur charges.

## Verify the release offline

Use Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/). Run these commands from the release checkout. The initial sync downloads dependencies if they are missing. The subsequent checks need no credentials or network access.

```sh
uv sync --locked --extra providers
uv run --locked --offline cinnamon-bench list
uv run --locked --offline cinnamon-bench show CHI-C1-18
uv run --locked --offline cinnamon-bench replay T01
uv run --locked --offline cinnamon-bench replay
uv run --locked --offline --extra providers pytest -q
```

The full replay should report

```json
{"completed": 160, "passed": 160, "turns": 433, "failed": []}
```

The replay checks the tools and answer key. A script sends the expected tool calls through [NVIDIA NeMo Object-Oriented Agents](https://github.com/NVIDIA-NeMo/labs-OO-Agents). No model answers these questions. Look at the `T01` replay to see the action and evidence for lunch, along with the reply, events and local timing. The full replay exits with status 1 if a case fails.

[The scenario file](docs/data/cases.jsonl) is shared by the website and runtime. Its SHA-256 digest is checked after newline normalization. The wheel bundles that file, so installed users can run `cinnamon-bench replay` from any directory. The study and website assets stay in the checkout.

| Suite | Conversations | Interpretation |
|---|---:|---|
| Classic | 48 | Single questions with simulated businesses, appointments and bookings |
| Matched | 48 | 24 Chicago and Philadelphia pairs, four turns each |
| Context | 48 | Eight journeys per city, each with 0, 6 and 18 interruptions |
| Showcase | 16 | Eight per city using city-specific fields, outside the paired estimate |

The municipal records describe snapshots. Live availability and travel scenarios use simulations. The prompts, tool rows and expected decisions are public. Keep them out of model context except where the agent explicitly supplies a prompt or authorized observation.

## Recompute the published numbers

Run the scorer on the release checkout and compare the result to the stored metrics.

```sh
mkdir -p runs
uv run --locked --offline cinnamon-bench score docs/data/study.json --metrics > runs/metrics.json
uv run --locked --offline python - <<'PY'
import json
from pathlib import Path

study = json.loads(Path("docs/data/study.json").read_text(encoding="utf-8"))
measured = json.loads(Path("runs/metrics.json").read_text(encoding="utf-8"))
assert measured == study["metrics"]
print("All published metrics reproduced.")
PY
```

All eight configurations completed 160 primary conversations each. That gives 1,280 scored conversations and 3,464 turns. The 28 comparisons between models use the same 24 city pairs. For direct Claude Haiku 5.5 runs and the route-specific receipt history, see [provider settings](PROVIDERS.md#direct-haiku-replication).

The scorer rechecks decisions, reads, citations and denied attempts to decide which turns passed and which had critical errors. It uses the stored timings, prices, call counts and qualitative reviews.

Some public replies have withheld text. The scorer accepts their recorded decisions only in the matching study snapshot. New traces require nonempty answers. Keep the host’s execution records for audit. The scorer cannot judge the writing or verify that a submitted read actually happened.

A conversation passes when **every turn** passes. Required reads must be present. Extra authorized reads are counted separately. Evidence must match the exact set of required row IDs and appear in the current turn's reads. A denied read fails the turn before rows are released. The productive rate additionally requires every turn to finish within 5,000 ms. A critical review vetoes success in aggregate reports.

The [analysis code](cinnamon_bench/metrics.py) compares models only on city pairs both completed. It keeps task families together across 4,000 seeded bootstrap draws. Unobserved results and unknown prices stay missing.

To measure the effect of interruptions, compare each journey with six or 18 interruptions to the same journey with none. Keep repeat and full-history runs separate from the primary observations.

## Score your own responses

Supply one object per conversation in JSON or JSON Lines, or a JSON array. Order turns chronologically. For example, inspect T01 with `show`, then submit its structured result through standard input.

```sh
uv run --locked --offline cinnamon-bench score - <<'JSON'
{
  "case_id": "T01",
  "turns": [{
    "decision": "recommend",
    "evidence": ["a575"],
    "reads": ["search"],
    "answer": "The bean pita at Mint Lantern in Ardmore is $11."
  }]
}
JSON
```

The response gives each turn's decision accuracy, evidence grounding, read coverage, critical flag and pass status. Submitted pass flags are ignored. An incomplete episode or unknown ID is an input error. For aggregate comparisons add `model`, `calls`, `latency_ms` and `cost_usd` at conversation level and `latency_ms` to each turn. Use `null` for unmeasured cost. Submit one record per model and scenario to `score FILE --metrics`. The CLI's `run` output already contains these fields.

## Run one model

For supported services, request settings, prices and the original evaluation order, see [the hosted run guide](PROVIDERS.md). Each invocation selects one case and can issue up to five requests per scored turn. Use an account-level spend limit. The CLI applies no dollar cap and performs no automatic retries after transport errors. Review incomplete usage with your provider before trying again.

List the provider keys and requested model IDs without calling a service.

```sh
mkdir -p runs
uv sync --locked --extra providers
uv run --locked --offline --extra providers cinnamon-bench models
```

To compare Inkling 2 Mini and Inkling 2 Small on the same question, configure `TINKER_API_KEY` in your environment. The first two commands below are billable. The last command scores both traces offline. Replace the keys with `gemini-31` or `gemini-35` for Vertex AI after configuring Google credentials.

```sh
uv run --locked --extra providers cinnamon-bench run T01 --model tinker-mini > runs/mini.json
uv run --locked --extra providers cinnamon-bench run T01 --model tinker-small > runs/small.json
cat runs/mini.json runs/small.json | uv run --locked --offline --extra providers cinnamon-bench score - --metrics
```

### Connect a different model

Supply a trusted Python module with a synchronous `generate(messages, tools)` function. It receives Chat Completions style messages and native function schemas. Return one assistant message with a `tool_calls` array. Each entry needs a unique `id` within the response, `type` set to `function`, and a `function` object with a `name` and JSON string `arguments`.

Your adapter handles credentials, spending limits and metering. Its reported cost defaults to `null`. An installed module works with the console command. For a local `my_adapter.py` use the module invocation below.

```sh
mkdir -p runs
uv run --locked python -m cinnamon_bench run T01 --adapter my_adapter:generate > runs/t01.json
uv run --locked cinnamon-bench score runs/t01.json
```

The [agent](cinnamon_bench/agent.py) accepts independent `read` calls together, pairs each result to its call ID and expects a single `decide` call carrying decision, evidence and answer. It permits one repair for malformed actions. The callback receives no answer key or grading feedback.

The agent starts fresh tools each turn and keeps up to six earlier exchanges, carrying older user requests into the current prompt. The final turn of a context case includes its scripted interruptions. Add `--full-history` to retain all exchanges.
