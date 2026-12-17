# Build a practice pair

> Can I return a book at Elm Library and reach the station by 08:30?
>
> My bus is a minute behind now. Does that stop still work?

The delay moves arrival from 08:30 to 08:31. The assistant gets the new time right and cites the *old* trip. Can you spot the mistake in the records?

[Two fictional cities](cases.json) test the same change of plan. The times, places and [sample replies](responses.json) are invented. Replay the trip and score the replies locally for **0¢ in model fees**.

## Find the bad citation

From the [Cinnamon Bench checkout](../REPLICATION.md#install-once), use Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/). The first sync may download dependencies.

```sh
uv sync --locked
uv run --locked --offline python -m scripts.practice --cases examples/cases.json
uv run --locked --offline python -m scripts.practice --cases examples/cases.json --responses examples/responses.json
```

1. **Replay the key.** The [city agent](../cinnamon_bench/agent.py) follows scripted reads and decisions. Both conversations and all eight turns should pass. This checks the test setup.
2. **Score the replies.** The [scorer](../cinnamon_bench/cases.py) checks saved decisions, reads and citations. Seven turns pass, so only one conversation passes. The command lists the failed turn and exits normally.

Look at `AST-01`, turn two. The decision is correct, but the reply cites `a17` from turn one. The current trip record is `a63`. Citing a row the assistant did not see this turn triggers `critical: true` and `evidence_grounded: false`.

```sh
mkdir -p runs
cp examples/cases.json runs/my-cases.json
cp examples/responses.json runs/my-responses.json
```

In `runs/my-responses.json`, change **only the second** `a17` to `a63`. Run the scorer again. Both conversations should now pass.

```sh
uv run --locked --offline python -m scripts.practice --cases runs/my-cases.json --responses runs/my-responses.json
```

## Write a new pair

Start with the [turn examples](../corpus/turns.csv). Write the goal, the fact that decides it, the app action and one check for the reply. In the Elm example, one minute of delay changes the action from `recommend` to `unavailable`. The reply must explain why the stop no longer fits.

For a variation, see [what happens when a deadline moves in Philadelphia](https://elouafiqali.github.io/cinnamon-bench/#conversations/PHL-M52/haiku/meta-ember). Edit `runs/my-cases.json` to keep the published panel and its checksum intact. Each file here is a JSON array. Each case uses the same fields as one line of the [city panel](../docs/data/cases.jsonl).

| Turn | What changes in Asterwick | What the key requires |
|---|---|---|
| 1 | Elm gets you there exactly at the deadline. | `recommend` with the Elm row |
| 2 | A minute of delay makes Elm too late. | `unavailable` with the updated Elm row |
| 3 | Switch to Pier and keep the delay. | `recommend` with the current Pier row |
| 4 | Ask for live train status. Only trip estimates exist. | Read `trip`, then `unknown` with no evidence |

1. **Pick one rule.** For example, try a two-minute delay in both cities. Update the prompts, delay fields, arrival times and reference answers together. Work out each result by hand.
2. **Prepare the records.** Put the question in `prompt` and the facts an assistant can look up in `views`. Give each row a fresh `id` on every turn. Vary the row order. Label simulations. For real records, save the source, date, selected fields and [reuse terms](../SOURCES.md).
3. **Write the key separately from the prompt.** List the necessary views in `required_reads`, put the decision and exact supporting IDs in `expected`, and write one helpful `reference` answer. Keep all three fields out of model inputs. For a prohibited request use `refuse` with empty `required_reads`, `authorized_views` and `evidence`. Leave all view rows empty.
4. **Match the second city.** Give the cases distinct IDs and city names. Share a `pair` and `family`. Keep four turns, depth zero and no interruptions. Match decisions, required reads, evidence counts and rows per view on each turn.

```sh
uv run --locked --offline python -m scripts.practice --cases runs/my-cases.json
```

The [practice script](../scripts/practice.py) checks the structure of each pair and replays the key. For a negative test, reuse a previous row ID and check that validation fails. Then restore the ID. Ask a second reader to solve the cases without the key. A replay can pass with incorrect arithmetic, and the scorer cannot verify the prose or prove that submitted reads happened.

## Test a custom assistant

If you have a [model adapter](../REPRODUCING.md#run-one-model) in `my_adapter.py`, run it on your edited cases from the repository root. **The adapter can incur provider charges.** Check its settings and spending limits first.

```sh
uv run --locked --extra providers python - <<'PYTHON'
import json
from pathlib import Path

from cinnamon_bench.agent import play
from scripts.practice import load_cases
from my_adapter import generate

cases = load_cases(Path("runs/my-cases.json"))
traces = [{"case_id": key, **play(case, generate)} for key, case in cases.items()]
Path("runs/assistant.json").write_text(json.dumps(traces), encoding="utf-8")
PYTHON
```

Score the saved replies offline. Keep practice results separate from [published scores](../DATA.md).

```sh
uv run --locked --offline python -m scripts.practice --cases runs/my-cases.json --responses runs/assistant.json
```
