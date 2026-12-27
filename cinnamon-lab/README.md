# Cinnamon Lab

How should a reader explore Cinnamon Bench? This folder preserves four interactive studies and the [design decisions](DECISIONS.md) behind them. The [benchmark site](../docs/index.html) and scoring code stay separate.

**Open [index.html](index.html) in a browser from a local checkout.** GitHub displays the HTML source. To browse on GitHub, use the screenshots below. The gallery and all four studies work offline without a server, API key or build step.

![Cinnamon Lab gallery with the six design directions](assets/previews/gallery.png)

## 1. Compare six ways into the benchmark

Open [the mockups](cinnamon-directions.html) and switch designs with the arrows or menu. Each tests a different first interaction. The links in the last column open screenshots.

| Direction | Try this | Preview |
| --- | --- | --- |
| [Interactive scientific paper](cinnamon-directions.html#interactive-paper) | Start with a finding, then inspect the evidence for the sentence. | [Paper](assets/previews/interactive-paper.png) |
| [Memory X-ray](cinnamon-directions.html#memory-x-ray) | Change the number of interruptions. Select an exchange to see what the host retained. | [X-ray](assets/previews/memory-x-ray.png) |
| [Scenario dashboard](cinnamon-directions.html#scenario-dashboard) | Compare final-turn passes across eight errand families at three depths. | [Dashboard](assets/previews/scenario-dashboard.png) |
| [Behavioral search](cinnamon-directions.html#behavioral-search) | Find replies that chose `unknown` and still failed a check. | [Search](assets/previews/behavioral-search.png) |
| [Counterfactual playground](cinnamon-directions.html#what-if-lab) | Change the order quantity and check which kiosk could fill it. | [What-if lab](assets/previews/what-if-lab.png) |
| [Blind evaluation theatre](cinnamon-directions.html#blind-theatre) | Choose a reply before revealing the setups and scores. | [Theatre](assets/previews/blind-theatre.png) |

## 2. Follow a turn through the research workspace

[Launch the workspace](cinnamon-lab.html) and open **Conversations**. On the third bakery turn, follow the cited record into **World**. Compare the observed action with the answer, then open **Architecture** to inspect the calls that produced it. Each tool can open in a separate browser tab.

| Tool | Desktop | Narrow screen |
| --- | --- | --- |
| [Conversations](cinnamon-lab.html#chat) | [Compare replies](assets/previews/chat.png) · [Phone view](assets/previews/phone.png) | [Preview](assets/previews/chat-n.png) |
| [World](cinnamon-lab.html#world) | [City data](assets/previews/world.png) · [One record across setups](assets/previews/fork.png) | [Preview](assets/previews/world-n.png) |
| [Architecture and trace](cinnamon-lab.html#trace) | [Recorded calls](assets/previews/trace.png) · [Architecture decisions](assets/previews/system.png) | [Preview](assets/previews/trace-n.png) |
| [Prompts](cinnamon-lab.html#rules?a=haiku&b=haiku-v2) | [Compare instructions and tools](assets/previews/rules.png) | [Preview](assets/previews/rules-n.png) |
| [Results](cinnamon-lab.html#grid) | [Inspect a check](assets/previews/grid.png) | [Preview](assets/previews/grid-n.png) |
| [Play a turn](cinnamon-lab.html#play) | [Make a call](assets/previews/play.png) | [Preview](assets/previews/play-n.png) |
| [Desktop](cinnamon-lab.html#desk) | [Pin a window to a turn](assets/previews/desk.png) | [Preview](assets/previews/desk-n.png) |

The workspace covers 24 guided errands × 19 setups × 3 scored turns, or **1,368 turn results**. World contains 30 Chicago listings and 33 Philadelphia listings. The benchmark simulates the service records. Inventory, prices and availability here do not describe live businesses.

## 3. Compare cases where the score stayed the same

[Where the miss moved](where-the-miss-moved.html) isolates five errands where both Haiku setups passed two of three turns and missed different turns. Select a task and inspect each request, expected action, reply and outcome. [See the comparison](assets/previews/moved.png).

## 4. Compare NOOA agents

Open [the standalone atlas](nooa-atlas.html) or save just that file to use it offline. Select **Compare** to put two configurations side by side. Choose **Prompts** to highlight instruction changes or **Traffic** to replay a recorded turn. The [agent catalog](../NOOA.md) documents how the atlas distinguishes released results, research examples and the unscored Inkling 2 Mini v2 proposal.

![Original Inkling 2 Mini compared with the proposed seven-function version](assets/previews/nooa-atlas.png)

## Maintain the archive

- Edit the gallery in [index.html](index.html). Its images live in [assets/previews](assets/previews/).
- Edit the first three studies in [src](src/) and the agent atlas in [docs/nooa](../docs/nooa/). [build.py](build.py) embeds scripts, styles and data into each standalone HTML file. To update the atlas data and prompts, follow [the export instructions](../NOOA.md#interactive-agent-atlas) before rebuilding the lab. See [model image credits](../MARKS.md) for the atlas artwork.
- Inputs come from the released [guided cases and records](../docs/data/local/), [experiment](../docs/data/experiment/), [Luna results](../docs/data/luna/), [cases](../docs/data/cases.jsonl) and [turns](../docs/data/turns.jsonl). [guided-prompts.json](assets/guided-prompts.json) preserves the public prompt and tool definitions used by the workspace. The lab can rebuild without a separate Agent Atlas checkout.
- The builder checks the study populations and selected examples. If a release changes them, review the examples and their captions together.

Run from the repository root with Python 3 and its standard library. The first command verifies the committed pages byte for byte. The second regenerates them after edits.

```sh
python3 cinnamon-lab/build.py --check
python3 cinnamon-lab/build.py
```

For the optional offline browser checks, install Playwright in a temporary directory. The install requires network access. If Chrome or Chromium is already installed, set `CHROMIUM_PATH` to its executable and skip the browser download.

```sh
tools_dir="$(mktemp -d)"
npm install --prefix "$tools_dir" --no-save playwright@1.61.1
"$tools_dir/node_modules/.bin/playwright" install chromium
NODE_PATH="$tools_dir/node_modules" node cinnamon-lab/check.cjs
```

Append `--previews` to the last command to refresh screenshots. [check.cjs](check.cjs) exercises navigation, evidence links, comparison controls and narrow layouts with the browser offline.

## Credits and reuse

Adapted from [Cinnamon Bench](https://github.com/elouafiqAli/cinnamon-bench), © 2026 Ali Elouafiq and contributors. The lab reorganizes the released data into interactive comparisons. See the [repository license](../LICENSE.md) for the original material (CC BY 4.0), software (MIT), third-party records and model output terms.

[Street maps](../docs/assets/maps/README.md) and the [Philadelphia directory](../PHILADELPHIA.md) use data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See the [Chicago business license source and notice](../CHICAGO.md) for the Chicago listings. [DM Sans](../docs/assets/fonts/dm-sans-LICENSE.txt) and [Fraunces](../docs/assets/fonts/fraunces-LICENSE.txt) use the SIL Open Font License 1.1.
