# Cinnamon World v2

**Can I pick up a coffee and still be home by 18:15?** A two-minute queue gets the commuter to the platform at 17:44. With one minute to board, they make the 17:45 train and get home at 18:10. A three-minute queue puts them on the 18:00 train, home at 18:25. The assistant must check before offering review. Neither branch orders coffee.

[Read the Pedagogical RL plan](methods/README.md) · [See the 48 pilot results](pilot/README.md) · [Download the episode table](pilot/results.csv) · [Inspect the two timetables](transit.md)

## What the evidence says

| Evidence | Finding | What it measures |
|---|---|---|
| [Released Mini responses](methods/recorded.md) | 15 of 32 complete-detail scripts passed. Zero of 16 missing-detail scripts passed | Actual recorded model responses in a simulated setting. Eleven invalid openings warrant a transport check |
| [Historical replay](historical/README.md) | 184 conversations, all 505 turns matched, 29 faults rejected on both paths | Compatibility with the original hosts, evidence and grades. The 48 assistant-effort scripts stay separate |
| [Open pilot](pilot/stories.md) | 12 families, 24 city pairs, 48 scripted episodes, 52 scored turns. All passed and all 40 injected faults failed | A reference policy and verifier exercise all seven actions. A separate agent recovered all 48 first decisions from visible inputs |
| [Training proposal](methods/engineering.md) | First test the ordinary interface, then the privileged teacher and each optimizer in isolation | Readiness and development thresholds are proposals. No new model was trained or evaluated |
| [Application](methods/product.md) | A time check in one operator's checkout | Operator demand and incremental pickup margin still require validation |

The immediate spending decision is whether a native Mini adapter can supply the exact teacher-forced token probabilities. The [backend test](methods/backend.md) specifies how to disprove that assumption cheaply. The [dependency schedule](methods/schedule.md) shows what can be built in parallel, which failures stop downstream work and why admission coverage can be a bottleneck.

## Run locally

From the Cinnamon Bench root with Python 3.12 and a time zone database, run the following without credentials.

```sh
python3 -m world.v2.demo --city CHI
python3 -m world.v2.demo --city PHL
bash scripts/check_world.sh --fast
```

For continuous local feedback, run `python3 scripts/watch_world.py`. It checks immediately and repeats the fast suite on edits, including changes to the archived inputs. Stop with Ctrl-C. It needs no Git hooks or hosted runner.

For the original hosts, use the repository's [locked setup](../../CONTRIBUTING.md). The first sync may download dependencies. All subsequent checks run offline.

```sh
uv sync --locked --extra providers --python 3.12
uv run --locked --offline --extra providers bash scripts/check_world.sh --full
```

[Scope decision](../../docs/decisions/013-cinnamon-world.md) · [Observation contract](contracts.md) · [Schema](../../world/v2/schema.json) · [Verification and exclusions](verification/README.md)

All new people, trips, offers, stock and account events are fictional. The dated [source layers](historical/README.md#trace-a-row-to-a-source) establish listing identities and addresses. Philadelphia storefronts © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [reuse terms](../../LICENSE.md). The archived replies, public pilot and evaluation keys must stay out of teaching data.
