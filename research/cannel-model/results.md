# First result · Does the interface preserve the evidence boundary?

**Yes, on one scripted task with two possible timetables.** Both conversations use the same request and read calls. The first difference is in the trip result. The published Mini chat template and tokenizer mark only the assistant’s two call batches and final answer for prediction.

A resident borrows a telescope kit from a fictional civic center in Chicago. They leave at 16:00 and need to be home for a club call by 16:40. Walking to the center takes four minutes. The wait and pickup take seven minutes in total. A four-minute walk to the platform and one minute to board put them on the 16:16 departure exactly. The ride and final walk take 18 minutes.

| World observation | Home via pickup | Home directly | Supported decision | Final simulated state |
|---|---:|---:|---|---|
| 16:16 train runs | 16:34 | 16:24 | Recommend the stop | Informed |
| 16:16 train cancelled, next train 16:29 | 16:47 | 16:24 | Skip the stop | Taking the fallback |

The [fixture](../../world/cannel/fixture.py) changes one operational fact. The person, deadline, place, visible identifiers and initial observations stay fixed. The [tests](../../tests/test_cannel_fixture.py) compare two journey calculations, swap the answers, substitute expired proof and remove the trip read. The verifier rejects each corrupted script, even when a swapped answer cites the same row identifiers.

## What the Mini tokenizer saw

| Timetable | Total tokens | Assistant targets | Excluded from loss | Target ranges, zero-based, end excluded |
|---|---:|---:|---:|---|
| Runs | 1,091 | 209 | 882 | [230, 258), [382, 437), [965, 1091) |
| Cancelled | 1,109 | 226 | 883 | [230, 258), [382, 437), [966, 1109) |

The [checker](../../world/cannel/inkling.py) serializes a read for search, then parallel reads for availability and trip. It binds each result to its view. It renders every prefix of the eight messages again with the published chat template at effort `none`. Every earlier token ID must stay fixed when a message is appended. Every assistant span must end at the sampling stop. The template’s mask must match the spans derived separately from the prefix lengths. The [machine-readable record](format.json) includes input and token digests. The two local runs produced byte-identical reports.

This measures serialization on public scripts. Live decoding, generated tool syntax, probability alignment, hidden reasoning behavior, accuracy, model cost and accelerator throughput remain untested. No parameter updates took place. Keep this fixture out of training and model selection.

## Reproduce the token counts

Download only the three public text assets to a temporary directory. The [published revision](https://huggingface.co/thinkingmachines/Inkling-2-Mini/tree/5703cc202c340ac1bfcaa761345d5fd4cfc1d21c) and local digests are pinned. Run from the repository root. The first run may download Python packages.

```sh
set -eu
assets=$(mktemp -d)
revision=5703cc202c340ac1bfcaa761345d5fd4cfc1d21c
for name in tokenizer.json tokenizer_config.json chat_template.jinja
do
  curl -fsSL "https://huggingface.co/thinkingmachines/Inkling-2-Mini/resolve/$revision/$name" -o "$assets/$name"
done
HF_HUB_OFFLINE=1 uv run --no-project --python 3.12 \
  --with transformers==5.5.0 --with tokenizers==0.22.2 --with jinja2==3.1.6 \
  python -m world.cannel.inkling "$assets" --check
```

For subsequent offline runs, reuse the assets and add `--offline` after `uv run`. A file change, shifted token, unexpected mask or changed transcript stops the check. The checker loads no weights and calls no model service.
