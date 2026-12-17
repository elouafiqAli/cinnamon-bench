# Contributing to Commuter Bench

Questions, corrections and reproducible new city pairs are welcome. Open an issue with the case ID, turn and the relevant public source. Please do not paste API keys, personal information or unreviewed model traces.

## Proposing a case

Write the conversational prompt first. Then list the observations the assistant can read, the action the evidence supports, the required tools and the exact supporting record IDs. Give the case a realistic change of mind or deadline. Preserve uncertainty when a source cannot establish the answer. Supply an equivalent case for the other city or mark it as a local example.

For new municipal data, include publisher, stable catalog URL, field selection, retrieval date, update date, checksum and reuse terms. Label simulation and derivation explicitly. Reuse published data only within its applicable rights. For model results, establish publication rights and screen every public reply. Keep private reasoning, secrets, reviewer notes and hosted service logs outside Git.

## Checking changes

Use Python 3.12 or 3.13 and uv. The test suite uses test doubles for provider requests. No paid API is required.

```sh
uv sync --locked --extra providers
uv run --locked --extra providers pytest -q
uv run --locked --extra providers ruff check .
uv run --locked --extra providers python scripts/build_release.py --check
```

To exercise the reader, charts and download links in Chromium, install Playwright separately from the inference environment.

```sh
uv run --no-project --with playwright python -m playwright install chromium
uv run --no-project --with playwright python scripts/check_site.py
```

Published datasets are pinned. A data correction requires review of the changed source, the affected scores, the publication rights and the hash change. Keep the prior release available under its version. Build new downloads with `python scripts/build_release.py` only after reviewing the input changes. Check the ZIP, manifest and checksum together. The static site is self-contained under `docs/`.

## Opening a pull request

Explain the reader-visible change, how you tested it and which case IDs it affects. Separate changes to scoring from new measurements. For an interface change, include a small-screen example and check keyboard navigation. Submit your original contributions under the [applicable project licenses](LICENSE.md).
