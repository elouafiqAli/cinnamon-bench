# A local service agent with scoped SQLite tools

[Cinnamon Bench](README.md) · [Follow one turn](https://elouafiqali.github.io/cinnamon-bench/#methods) · [Read the tool code](cinnamon_bench/local_agent.py) · [Errand results](NEIGHBORHOODS.md)

A traveler picks a city and a pin. The model chooses what to search for, which returned businesses to inspect and what to say. The host controls location, permissions and SQLite access. No tool can reserve a slot, change a booking, pay a merchant or contact a real business.

## Run and inspect

The local agent uses NVIDIA NeMo Object-Oriented Agents 0.0.13. The original 160-case panel and its `read(view)` replay remain separate. Use the local case objects and matching database from the same snapshot.

```python
from cinnamon_bench.local_agent import grade, play, replay

# Reference actions take the same tool and database path as model actions.
control = replay(case, db_path)
assert control["passed"]

# A synchronous callback supplies the model. Service charges can apply.
trace = play(case, generate, db_path)
for question, reply in zip(case["turns"], trace["turns"], strict=True):
    print(grade(question, reply), reply["tools"])
```

The callback receives `(messages, tools)` and returns a native assistant message with Chat Completions style function calls. Only reference replay constructs actions from the answer key. The callback receives the traveler’s request, public pin label and city, recent exchanges, in-scope place IDs and names, applicable tool schemas and results of its own calls. No expected decision, required read, rank target or internal anchor ID enters the model prompt.

## How a turn works

| Tool | Parameter | Result |
|---|---|---|
| `nearby` | `category` from bakery, coffee, barber, nails, laundry or bikes | Places sorted by straight-line distance, with separate place and evidence IDs |
| `directory` | `place_id` | Branch details, such as the street address |
| `availability` | `place_id` | Simulated offer, stock, price or appointment data |
| `trip` | `place_id` | Simulated travel estimates from the current pin |
| `decide` | `decision`, `evidence`, `answer` | A proposed reply for the traveler and its supporting row IDs |

All four read schemas appear together, independent of the answer key. A business ID becomes usable after discovery or explicit user selection. The host checks a whole batch before releasing anything. A guessed ID cannot piggyback on a search in the same batch. Repeated or malformed calls get one repair. An unauthorized attempt ends the turn immediately. Separate read calls can share one model response. They run sequentially on the same connection, with up to six reads over four rounds and one final decision round. The host never retries a failed model request.

Each conversation opens one read-only SQLite transaction. The four tables use the tool names and contain `city`, `anchor_id`, `place_id`, `category`, `id`, `position` and a JSON `payload` with the public fields. The host binds the city and pin on **every query**, including detail lookups. It binds the requested category or place ID, then orders by snapshot position. The model cannot supply SQL. Only the snapshot producer assigns the chronological anchor ID. The same visible pin can have new inventory at the next turn.

The agent retains at most six recent exchanges and carries forward older user requests. It rechecks known place IDs in the new scope and never reuses old evidence for grading. Denied access clears conversational memory. A listing does not establish live stock or a free appointment.

## Case and trace contract

Each case has `id`, `city` and ordered `turns`. Each turn specifies `prompt`, `anchor` and `anchor_id`. A selected business can supply `focus` as a place ID. Permissions default to all four reads. Set `authorized_tools` to an empty list on turns requiring a refusal. The evaluation fields are `required_reads` (such as `[{"tool":"nearby","args":{"category":"coffee"}}]`), `expected` (decision and evidence IDs) and a reference answer in `reference`.

Trace `events` record the model round, call count, action type and callback wall time in milliseconds. Trace `tools` record the round, function name, validated arguments, result IDs and milliseconds spent retrieving and decoding rows. The turn clock includes both, plus permission checks, agent orchestration and cleanup. Callback time includes provider transport and any work done inside the callback. The local tool clock excludes model generation.

`grade` recomputes the decision, read coverage and exact current evidence from trusted execution records. Extra authorized reads are allowed. A decision needs nonempty prose, and a conversation passes only if every turn passes. Prose quality needs a separate review. Run `uv run --locked pytest -q tests/test_local_agent.py` for offline examples and adversarial checks.
