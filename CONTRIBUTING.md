# Contributing to Cinnamon Bench

To report a correction, open an issue with the case ID, turn number and supporting public source. Keep personal information, credentials and unreviewed model replies out of the issue.

## Propose a case

Start with the [editable example](examples/README.md). Write a realistic request and one change of plan. For each turn, list the records the assistant can read, the required lookups, the action and the exact evidence IDs. If the facts cannot establish an answer, preserve that uncertainty. Match the case in the other city or label it as a local example.

For new public records, include the publisher, catalog URL, selected fields, retrieval and update dates, checksum and [reuse terms](SOURCES.md). Label simulations and derived values. For model results, check publication rights and screen each public reply. Keep private reasoning, secrets, review notes and service logs outside Git.

## Check your changes

Use Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/). The first sync may download dependencies. Tests simulate provider requests and need no paid API.

```sh
uv sync --locked --extra providers
uv run --locked --offline --extra providers pytest -q
uv run --locked --offline --extra providers ruff check .
uv run --locked --offline python -m scripts.reader --check
```

For interface changes, [preview the site](REPLICATION.md#check-the-website), try keyboard navigation and check a narrow screen. To test the chart, conversation reader and downloads in Chromium, install Playwright separately.

```sh
uv run --no-project --with playwright python -m playwright install chromium
uv run --no-project --with playwright python scripts/check_site.py
```

To refresh the [tour](https://elouafiqali.github.io/cinnamon-bench/#overview/tour) and the README chart after a visual change, install FFmpeg with WebP support. Run the capture script in the same environment as the browser checks. It serves the local site and screenshots the actual pages in reduced-motion mode. Inspect the resulting images before committing.

```sh
uv run --no-project --with playwright python scripts/capture_tour.py
```

Published datasets have fixed checksums. For a correction, describe the source change, affected scores, publication rights and changed hashes. Preserve earlier releases, including their [original notices](archive/README.md). [Verify the downloads](REPLICATION.md#check-the-results) before proposing a replacement.

## Open a pull request

Explain what a reader will see, which case IDs changed and how you tested the result. Include a small-screen screenshot for interface changes. Separate scoring changes from new measurements. Submit original contributions under the [project licenses](LICENSE.md).
