# Contributing to Cinnamon Bench

[Report a correction](https://github.com/elouafiqAli/cinnamon-bench/issues/new) with the case ID, turn number and a link to the public evidence. Say what should change and why. For example, if a shop has one roll left and the customer still wants two, the app should mark the order unavailable.

To add a task, start with the [practice pair](examples/README.md). You can write a case, replay it and score saved replies locally for **0¢ in model fees**. Keep personal information, credentials and unreviewed model replies out of public issues and commits.

## Propose a case

Use the [four fields in the corpus](corpus/README.md) to describe each decision. Change one fact and check what the assistant should do differently. For each turn, list the records the assistant can read, the required lookups, the action and the exact evidence IDs. If the facts cannot establish an answer, preserve that uncertainty. Match the case in the other city or label it as a local example.

For new public records, include the publisher, catalog URL, selected fields, retrieval and update dates, checksum and [reuse terms](SOURCES.md). Label simulations and derived values. For model results, check publication rights and screen each public reply. Keep private reasoning, secrets, review notes and service logs outside Git.

## Check your changes

Use Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/). The first sync may download dependencies. Tests simulate provider requests and need no paid API.

```sh
uv sync --locked --extra providers
uv run --locked --offline --extra providers pytest -q tests research/assistant-effort
uv run --locked --offline --extra providers python scripts/verify_effort.py
uv run --locked --offline --extra providers ruff check .
uv run --locked --offline python -m scripts.reader --check
```

For interface changes, [preview the site](REPLICATION.md#check-the-website), try keyboard navigation and check a narrow screen. To test the chart, conversation reader and downloads in Chromium, install Playwright separately.

```sh
uv run --no-project --with playwright python -m playwright install chromium
uv run --no-project --with playwright python scripts/check_site.py
uv run --no-project --with playwright python scripts/check_effort_site.py
```

To refresh the [tour](https://elouafiqali.github.io/cinnamon-bench/#overview/tour) and the README chart after a visual change, install FFmpeg with WebP support. Run the capture script in the same environment as the browser checks. The tour shows the actual pages in reduced-motion mode. The README should show just the graph, including the axis labels and cost key. Check that the image contains no navigation, selectors, buttons or hover cards before committing.

```sh
uv run --no-project --with playwright python scripts/capture_tour.py
```

Published datasets have fixed checksums. For a correction, describe the source change, affected scores, publication rights and changed hashes. Preserve earlier releases, including their [original notices](archive/README.md). [Verify the downloads](REPLICATION.md#check-the-results) before proposing a replacement.

## Open a pull request

Explain what a reader will see, which case IDs changed and how you tested the result. Include a small-screen screenshot for interface changes. Separate scoring changes from new measurements. Submit original contributions under the [project licenses](LICENSE.md).
