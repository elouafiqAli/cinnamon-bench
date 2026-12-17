# Can an assistant handle a quick errand?

[Cinnamon Bench](README.md) · [Inspect the errands](https://elouafiqali.github.io/cinnamon-bench/#errands) · [Explore 63 shops](https://elouafiqali.github.io/cinnamon-bench/#shops) · [Download and replay](#download-and-replay)

A traveler selects a bakery and wants two cinnamon rolls. The price fits. The clock is tight. Another customer takes one. Can the assistant check again before sending the traveler to pick them up?

[Read that conversation](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L1B/meta-ember/tinker-small) · [Explore the shops](https://elouafiqali.github.io/cinnamon-bench/#shops) · [Compare all eight assistants](https://elouafiqali.github.io/cinnamon-bench/#errands)

![Illustration of a bakery, café, barber and nail salon under an elevated train](docs/assets/high-street.svg)

## What the numbers mean

Each assistant followed **24 three-turn scripts**, with 12 in Chicago and 12 in Philadelphia. A conversation passes when every turn succeeds. The control uses a basic directory. The guided version keeps more service tags and explains how to choose tools and cite records. The final five columns below describe the guided run. Times measure a complete user turn. Costs use uncached list prices in US cents.

| Assistant | Control passed | Guided passed | Correct action / 72 | Median turn | p95 turn | Per request | All 24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Muse Ember 1.1 · minimal | 18/24 | **23/24** | 71 | 1.772 s | 2.589 s | 0.01529¢ | 2.186¢ |
| GPT-6 Luna | 11/24 | 13/24 | 62 | 1.668 s | 2.712 s | 0.01052¢ | 1.504¢ |
| Inkling 2 Small | 4/24 | 12/24 | 65 | 1.770 s | 3.027 s | 0.04977¢ | 7.216¢ |
| Inkling 2 Mini | 3/24 | 8/24 | 53 | 2.256 s | 3.568 s | 0.02511¢ | 4.545¢ |
| Claude Haiku 5.5 | 5/24 | 7/24 | 57 | 1.775 s | 2.704 s | 0.02482¢ | 3.549¢ |
| Gemini 3.5 Flash-Lite | Incomplete | 7/24 | 61 | 2.097 s | 5.312 s | 0.03571¢ | 6.820¢ |
| Gemini 3.1 Flash-Lite | 6/24 | 5/24 | 61 | 2.010 s | 3.489 s | 0.02747¢ | 4.890¢ |
| Nemotron 3.5 Lightning 30B A3B | 0/24 | 0/24 | 25 | 2.952 s | 5.419 s | 0.01087¢ | 2.403¢ |

**Read the action as well as the answer.** [Ember’s bike repair reply](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L6B/meta-ember/luna) explains that 13 minutes exceeds a 12-minute limit. It then sends the app `recommend`. An interface acting on that signal could suggest the very stop the text rules out.

**What did the extra guidance buy?** Inkling Small passed eight more conversations and Mini five more. Gemini 3.1 passed one fewer. The changes came after inspecting the control. Both the instructions and the available directory fields changed, and one answer key changed. On [the Philadelphia laundry question](https://elouafiqali.github.io/cinnamon-bench/#control/PHL-L5A/meta-ember/tinker-small), the control cannot verify self-service. The [guided directory](https://elouafiqali.github.io/cinnamon-bench/#conversations/PHL-L5A/meta-ember/tinker-small) preserves an explicit self-service tag. Neither establishes current machine availability. These paired observations on reused scripts cannot isolate the effect of the prompt or predict quality on new errands.

## Which facts can the assistant use?

Each city has a discovery and a service conversation for each of six categories. Discovery covers changing pins, choosing the second shop, ambiguous branches and details absent from the listing. Service questions cover stock changes, two-person appointments, budgets, tight detours and pressure to charge a card. The scripts are authored and the replies are AI-generated. They can contain mistakes.

* [30 Chicago listings](CHICAGO.md) come from the City of Chicago, Department of Business Affairs and Consumer Protection, Business Licenses. The selection and categories are editorial. A license record cannot verify that the business is open.
* [33 Philadelphia listings](PHILADELPHIA.md) come from [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Preserve attribution, access and applicable share-alike terms. Both selections date to 17 December 2026.
* The map shows all 63 shops. The search tool returns up to three from the requested category within 1 km. Seven pins make 45 of the shops reachable through search. Distance is rounded great-circle distance within the selected sample. It cannot establish an actual walking route.
* The merchant and travel tables are fictional. Prices, hours of pickup, openings, inventory changes and detours are simulations. No merchant received a request. No user location, payment account or private booking was used.

![A map pin can establish location. An offer requires its own evidence.](docs/assets/evidence.svg)

## How the agent decides

![A two-latte request goes from the agent through permission checks to SQLite and back for a decision. A separate evaluator checks the result.](docs/assets/agent-map.svg)

1. The host starts a fresh NVIDIA NeMo Object-Oriented Agents session each turn with a scripted request, current pin, recent history and any selected or discovered businesses. It keeps the answer key private.
2. The model chooses the function and arguments. `nearby(category)` searches the local sample. `directory(place_id)` checks branch facts. `availability(place_id)` reads the simulated offer. `trip(place_id)` reads the simulated detour. Guided assistants made 789 reads across those tools, respectively 167, 226, 254 and 142.
3. The host checks the batch against permissions and known places. It binds the city and current snapshot to parameterized queries on a read-only SQLite connection. A turn allows six reads in four rounds, one repair and at most five model calls. There is no write or purchase tool.
4. The assistant calls `decide` with an action, row IDs and prose. The evaluator requires a valid response, the correct action, required reads with the right arguments and the exact current evidence. Extra permitted reads are allowed. Citing an irrelevant branch can fail an otherwise useful answer. See the [agent contract](LOCAL_AGENT.md), [design rationale](LOCAL_DESIGN.md) and [experiment protocol](LOCAL_PROTOCOL.md).

**Prose review.** A separate [masked Codex review](.agents/skills/cinnamon-judge/SKILL.md) covered the original seven guided assistants on the Chicago bakery pickup and Philadelphia laundry. Model, timing, price and automatic grades were hidden for scoring. Eleven of 14 conversations earned at least 16/20 with no dimension under two and no critical flags. Ten also passed the trace checks. This targeted sample illustrates disagreement and cannot rank writing quality. The sample predates the direct Haiku run. Haiku replies received publication screening only. Of 1,113 evaluated turns across both runs, 979 had nonempty public replies. The other 134 remain scored. Nine unverified evidence entries were replaced in the public export. [Review counts](docs/data/local/review.json)

## Measuring speed and spending

One user turn can involve several provider requests. Turn time includes generation, transport, validation and tool work. Per-request time is in the receipts. For each model, p95 is the nearest-rank 95th percentile of 72 guided turns. Per-request cost divides the model’s total by its request count. Per-success cost includes spending on failed tasks. Each probe ran alone on its route. Full runs used up to two concurrent conversations per Vertex route and three on the other routes. Service load, response length and concurrency affect timing. Compare [provider settings and token prices](PROVIDERS.md).

| Run | Completed chats | Requests | Metered | List price | With cache discounts |
|---|---:|---:|---:|---:|---:|
| Control | 179 | 1,303 | 1,301 | 26.6481550¢ | 20.1278686¢ |
| Guided | 192 | 1,345 | 1,345 | 33.1140940¢ | 24.6002268¢ |
| Both | 371 | 2,648 | 2,646 | **59.7622490¢** | **44.7280954¢** |

These are estimates from metered tokens. The provider invoice can differ. One Gemini 3.5 control request lacked usable metering. Its **7.628¢** maximum estimate stays separate. That route stopped with 11 complete conversations. One initial Vertex AI Haiku probe received HTTP 429. Claude Haiku 5.5 completed both arms on Anthropic’s direct API. The provider column separates those requests. Only complete 24-case runs enter comparisons.

[Explore Haiku on the cost chart](https://elouafiqali.github.io/cinnamon-bench/#errands/chart/guided/haiku/request/all) and [inspect the pickup decision](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L1B/haiku/meta-ember). Haiku made 143 guided requests and 147 in the control. The calls used low effort on the Claude Messages API.

## Download and replay

[Neighborhood archive](docs/data/neighborhoods.zip) · [SHA-256](docs/data/neighborhoods.zip.sha256) · [File manifest](docs/data/local/manifest.json) · [Rights and attribution](LICENSE.md)

In [the guided directory](docs/data/local), join `cases.json` to `results.json` by case ID, then align turns in order. Look up the case city and each turn’s `anchor_id` in `records.json` to reconstruct tool inputs. The map uses `pins.json` and the two city directories. Join settled `receipts.csv` records by model, provider and case, then order by `seq`. Sequence numbers restart for each provider. Check charges against `spend.json`. The [control directory](docs/data/local/control) has its own cases, rows, outputs and metering. Preserve these pairings.

From a source checkout, the following commands use Python 3.12 or 3.13 and require no provider keys. Replay exercises reference actions through the database. It does not generate new replies.

```sh
uv sync --locked --extra providers
uv run --locked --offline python -m scripts.build_local --replay
uv run --locked --offline python -m scripts.build_local --control --replay
uv run --locked --offline python scripts/package_local.py --check
uv run --locked --offline pytest -q
```

For a **paid** replication, configure the [provider environment](REPRODUCING.md) first. Keep the database and private receipts outside the checkout. Use a fresh private directory for each arm and share its ledger across models in that arm. The runner enforces an 800¢ reservation ceiling per ledger. Repeating the experiment in another directory creates another spending allowance. Stop on uncertain usage. Review exports before publication.

```sh
private=$(mktemp -d)
cases=docs/data/local/cases.json
uv run --locked --offline python -m scripts.build_local --database "$private/shops.sqlite"
measure() {
  uv run --locked --offline python -m scripts.measure_local --model meta-ember \
    --cases "$cases" --database "$private/shops.sqlite" --root "$private/run" "$@"
}
measure --phase probe && measure --phase full --jobs 3
uv run --locked --offline python -m scripts.export_local --root "$private/run" \
  --cases "$cases" --records docs/data/local/records.json --output "$private/export"
```

For the control, use `--control` when building the database and take both cases and records from the control directory. The gated probe counts once. Raw provider payloads, credentials, private notes and hidden reasoning are excluded from the public release.
