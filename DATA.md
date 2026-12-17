# City study data guide

[Cinnamon Bench](README.md) · [City results](https://elouafiqali.github.io/cinnamon-bench/#results) · [Browse tasks](https://elouafiqali.github.io/cinnamon-bench/#data/cases) · [Repeat the checks](REPRODUCING.md)

This guide covers 160 city tasks. The [24 neighborhood errands](NEIGHBORHOODS.md) have their own archive, guide and request ledger.

To inspect one conversation, choose a case in [cases.jsonl](docs/data/cases.jsonl), then filter [turns.jsonl](docs/data/turns.jsonl) by `case_id` and `model`. Sort by the one-based `turn`. Each file uses UTF-8. JSON Lines files contain one object per line. CSV files include headers.

**Model replies are AI-generated.** They can contain factual mistakes and unsupported promises. The prompts, scripted exchanges, reservations, prices, inventory and trip estimates are test scenarios. The nine municipal sources supply dated observations. Nothing here confirms a live booking, opening or route.

## Release 0.4.0

All eight models completed 160 cases. The scored Claude Haiku 5.5 responses use the direct Anthropic API. The four earlier Vertex AI probes received HTTP 429. The Haiku entry in `study.json` identifies those ledger rows in `prior_rejections.receipt_ids`. All other Haiku receipts belong to Anthropic. Missing results receive no performance score.

| Measure | Count |
| --- | ---: |
| Completed primary conversations | 1,280 |
| Evaluated turns | 3,464 |
| Published AI-generated replies | 3,278 |
| Invalid outputs without a usable answer | 178 |
| Replies withheld during disclosure review | 8 |
| Conversations with blind review | 39 |
| Settled provider requests | 10,203 |
| Rejected requests | 11 |

The ledger covers 10,214 requests across verification, primary runs and controls. Estimated spend totals 196.935127¢ at list rates and 151.1867878¢ after reported cache reads. These estimates do not verify an invoice.

## What each file measures

| File | Unit | Useful fields |
| --- | --- | --- |
| [cases.jsonl](docs/data/cases.jsonl) | One test conversation | `id`, `suite`, `city`, `family`, `pair`, `depth`, `turns`, `interruptions` |
| [observations.json](docs/data/observations.json) | A municipal snapshot indexed by source key | `sources` gives attribution, dates and selected fields. `observations` contains 6,591 records. |
| [turns.jsonl](docs/data/turns.jsonl) | One evaluated turn for a model and case | `prompt`, `answer`, `answer_status`, `decision`, `evidence`, `reads`, `rounds`, `latency_ms`, `passed`, `critical` |
| [scores.csv](docs/data/scores.csv) | One completed primary model conversation | `trace_passed`, `critical`, `passed`, `productive`, `review_score`, `review_passed`, `calls`, `cost_usd`, `cache_adjusted_usd` |
| [receipts.csv](docs/data/receipts.csv) | One provider request, including reruns and any rejections | `id`, `attempt`, `phase`, `status`, token counts, quoted rates, latency and estimated costs |
| [study.json](docs/data/study.json) | One public comparison | `models`, `cases`, `results`, `metrics`, `sources`, `budget`, `controls` and withheld count |

The 160 cases contain 433 scored turns. The 48 Classic cases are single-turn regression checks. The 48 matched cases form 24 Chicago–Philadelphia pairs. The 48 context cases cover eight pairs at three depths. The other 16 showcase local differences. Keep these panels separate.

### Replay a case

1. Start a fresh session. Deliver the prompts in order. Only expose the tool rows for authorized reads from the current turn. IDs refer to this turn's rows. An explicit empty `authorized_views` denies every read. Inaccessible views preserve their names and have no public rows.
2. Before the last request, insert the ordered scripted `interruptions`. Their count is `depth`, either 0, 6 or 18. These are unscored and have no provider receipts. The bounded agent keeps six recent exchanges and carries earlier user requests forward. Full-history controls use depth 18.
3. Reserve `required_reads`, `expected` and `reference` for evaluation. The expected decision and evidence IDs define structured success. The reference is one example of a useful answer. The site's `gold` combines the decision, evidence and required reads. Never include these labels in the inference prompt.
4. In the exported replies, `published` preserves AI-generated text, `invalid` means no usable decision was returned and `withheld` marks text omitted during disclosure review. Both omissions leave `answer` empty. A blank review cell indicates an unreviewed conversation.

### Compare models

In the scores CSV, 1 means true and 0 means false. A trace passes when every turn has the correct decision, evidence and required reads. A critical host or blind review finding vetoes success. A productive pass also requires every turn to finish within five seconds. Blind review scores range from 0 to 20 and cover a sample. Structured success does not establish that every claim in the prose is true.

Use `metrics.paired` for comparisons. Each pair contains both cities for both models. The difference is the first model's pass fraction minus the second model's. The 95% intervals resample intact task families with 4,000 seeded draws. Incomplete pairs stay out of paired rates. Context changes compare the same pair against depth zero. The `controls` object reports three additional comparisons separately from primary scores.

- `inkling` compares the redesigned agent with the original two-stage agent on the same 48 Classic cases for each Inkling model. Each of these 96 control runs uses a separate decision and reply process.
- `context` compares bounded and full history for each model on the 16 deepest city cases.
- `repeat` adds four reruns of ten selected cases per completed model. Timing covers all five trials, including the initial run.

In these summaries, `baseline_passes` counts successes for the primary configuration. `control_passes` counts successes for the alternative. A win means only the alternative passed. A loss means only the primary passed. The controls supply aggregate scores and request receipts. The published conversational replies come from the primary configuration.

Rates are USD per million tokens. List cost is input and output usage times their respective rates, divided by one million. Cache-adjusted cost substitutes the cached rate for reported cache reads. These are estimates before credits or taxes. A receipt ID is local to this file. The `attempt` field identifies the run, model, case and dispatch sequence. Early verification requests may count toward primary results. The full ledger includes reruns and any interrupted attempts, so use it for total spend. Sum only final completed runs for per-result comparisons. A rejected request contributes zero in this snapshot. `reserved_usd` is the preflight allowance for a call, never an additional charge.

## Verify and reuse

The [manifest](docs/data/manifest.json) records row counts, byte lengths and SHA-256 digests for the data and notices. It excludes itself. Verify the separate ZIP checksum from the downloads directory with `sha256sum -c commuter-bench.zip.sha256`. From a source checkout, run `python scripts/build_release.py --check` offline. Omitting `--check` regenerates flat tables, the manifest and the deterministic ZIP from the pinned public files. This reproduces the published calculations. New provider calls may produce different answers and costs.

Read [LICENSE.md](LICENSE.md) and [SOURCES.md](SOURCES.md) before reuse. Retain applicable notices and AI-generated answer labels. Cite the release and manifest digest so readers can identify exactly which snapshot you used.
