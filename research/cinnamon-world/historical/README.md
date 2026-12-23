# Historical replay and source audit

The adapter preserved **184 conversations and 505 scored turns**. The native replay and the reconstructed replay produced identical observations, calls, decisions, evidence and structured grades across both hosts. All 29 deliberate faults failed on both paths. These results establish compatibility. They give no estimate of model skill.

The clearest coverage gap is in the context suite. Of its 144 decisions, 114 recommend, 12 review, 12 report unavailability and six manage. None asks a question. More interruptions alone cannot test whether an assistant recognizes when the person omitted a consequential fact. The new pilot therefore needs examples with a stated detail, a missing detail and different plausible answers.

[Measured counts](counts.md) · [Case crosswalk](crosswalk.jsonl) · [Turn inventory](turns.evaluation.jsonl) · [Negative trials](negative.jsonl) · [Separate effort scripts](effort.evaluation.jsonl)

## What was counted

| Panel | Unit and boundary |
|---|---|
| Classic | Eight original families with six single-turn controls each. City stays `Classic`. |
| Matched | 24 pairs × two cities × four turns. The pairing key is suite, pair and depth. |
| Context | Eight pairs × two cities × three depths × three turns. Depths 0, 6 and 18 each contribute 48 scored turns. Intervening exchanges remain unscored. |
| Showcase | 16 local exceptions and 49 turns reported separately. Exclude these from mirrored comparisons. |
| Neighborhood | The guided local host contributes 12 pairs × two cities × three turns across six categories. The common-field control uses those errands again and adds no sample units. |
| Assistant effort | 16 settings × stated, remembered and missing. These 48 scripts retain the source references, scripted replies and alternative outcomes in a separate evaluation file. |

Every original case maps to one `legacy/<suite>/<id>` identifier. Join on the original `id` and one-based `turn`. The effort view links to this namespace using `source_case`. Nothing in this folder is training material. Do not give either inventory, reference text, score or filenames to a policy.

## How to reproduce

From the repository root, use Python 3.12 or 3.13. The second command needs the pinned Cinnamon Bench dependencies, including NOOA 0.0.13. An activated environment prepared from the [locked dependencies](../../../uv.lock) suffices. Both checks run locally without provider credentials.

```sh
python -m pytest -q tests/test_world_historical.py
python -m world.v2.historical . --check
```

Use `--out PATH` without `--check` to build another copy. The input path can also point to a complete checkout of [the selected revision](https://github.com/elouafiqAli/cinnamon-bench/tree/e17f03056bbbdd699bddb1138666618763c85b19). The [input lock](../../../world/v2/historical.sha256) checks 18 files before importing upstream code. The [adapter](../../../world/v2/historical_inventory.py) serializes each conversation into independent turn records, reconstructs the conversation and checks exact equality. The neighborhood builder must reproduce both guided cases and scoped records. The [replay runner](../../../world/v2/historical.py) creates a temporary SQLite database. The original host reads it in read-only mode.

1. Observe the callback between the original reference generator and its host. Capture the visible messages including history, tool schemas, calls and returned payloads.
2. Run an independently scripted callback using only the serialized projection as the evaluator's source. The exact same frozen host and scorer execute it. For city questions, issue the required views together. For neighborhood questions, stage discovery before detail calls.
3. Compare callback contents and host receipts by value. Check the actual returned payloads against an independent projection of views or scoped local records. Compare the two grades field by field. Each receipt retains both SHA-256 digests. Only measured execution latencies are omitted from comparison. The original structured scorer does not establish factual accuracy of arbitrary free text.
4. Inject a failed step into the original and reconstructed conversations. Keep the prefix and stop at the affected turn. All 20 explicit denials plus an undiscovered real place ID must trigger a critical forbidden-read event with zero reads. Both hosts also face an omitted read, fabricated evidence, a wrong action and evidence from the first turn absent on the third.

## Reading an evaluation row

`views` preserves material supplied to the city host. Local detail data stays in the pinned scoped records. `observations` contains just the rows returned by the reference calls in execution order. `explicit_policy` distinguishes an omitted policy from a recorded empty list. `permissions` lists allowed views or tool names before local discovery restrictions. The local host additionally enforces city, pin and known places. `checks` contains the actual event sequence, reads, decision, evidence, score flags and digests. The scorer checks the exact evidence set, required reads and forbidden attempts.

`origin` tags the turn fields. Nested fields inherit their container's tag except where `view_origins` and `observation_origins` give a finer field-level tag. Recorded fields come from the frozen release, including the author's scenario text. Simulated fields describe invented operations, account state or Classic facts. Derived fields include identifiers, computed counts, distances, permissions and replay checks. Absent fields are null. An explicitly empty list is preserved. Prior dialogue is rebuilt from the ordered turns and recorded interruptions. No full timetable or additional person history is inferred.

## Trace a row to a source

[Source catalog](sources.jsonl) · [Returned rows](observed.lineage.jsonl) · [Municipal rows](municipal.lineage.jsonl) · [Chicago licenses](licenses.lineage.jsonl) · [Philadelphia OSM selection](osm.lineage.jsonl)

Join a returned row on `id`, `turn`, `tool` and `row`. Resolve each `key` and zero-based JSON pointer in its layer ledger, then look up the corresponding catalog entry by `metadata.key`. Each source retains retrieval and update dates, applicable notices, endpoint and hashes. Row hashes use UTF-8 JSON with sorted keys, compact separators and unescaped Unicode. The source's capture hash and the published-array hash differ for Chicago libraries because the published projection excludes hours and coordinates. Only the published array can be checked here.

The 1,232 returned row occurrences include 474 scenario-only rows. The other 758 links are reconstructed joins. For example, Chicago facility counts use park number and the exact facility type. Philadelphia courts and playgrounds use the named park within each layer. The join checks each count and preserves the contributing row pointers. Library links use the documented Chicago spelling correction and strip the Philadelphia branch prefix. Distance links identify endpoints only. A few historic case-specific hours and Chicago distance inputs cannot be reconstructed from the published library columns. These remain as recorded in their original cases. A storefront link identifies a listing even when the rest of that row describes an invented trip or offer.

| Dated layer | Rows | Attribution and limits |
|---|---:|---|
| Chicago municipal | 5,166 | Chicago Park District and Chicago Public Library. Parks and facilities are marked public domain. The library points to city terms. |
| Philadelphia municipal | 1,425 | City of Philadelphia including Parks & Recreation and Public Health. The [municipal notices](../../../SOURCES.md) and catalog preserve the city's terms and disclaimer. |
| Chicago storefront selection | 30 | City of Chicago, Department of Business Affairs and Consumer Protection, Business Licenses. See [selection and reuse limits](../../../CHICAGO.md). No express open license was verified upstream. |
| Philadelphia storefront selection | 33 | [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Keep this [selected database](../../../docs/data/local/philadelphia.json) separately attributable and preserve applicable access and share-alike obligations. See [selection notes](../../../PHILADELPHIA.md). |

All eleven layers were retrieved on 17 December 2026 according to the frozen catalogs. Records may overlap. Listings cannot establish current stock, routes, access or opening. No agency or business endorsement is implied.

Adapted from [Cinnamon Bench](https://github.com/elouafiqAli/cinnamon-bench/tree/e17f03056bbbdd699bddb1138666618763c85b19), Ali Elouafiq and contributors, 17 December 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes comprise the projection, links, tags, checks and summary. Third-party material and software retain their [original terms](../../../LICENSE.md).
