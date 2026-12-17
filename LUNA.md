# Does reasoning help GPT-6 Luna?

[Compare the runs](https://elouafiqali.github.io/cinnamon-bench/#lab/luna-low/luna-off/success) · [Read both replies](https://elouafiqali.github.io/cinnamon-bench/#trial/T15/luna-low/luna-off) · [Download the low-effort run](docs/data/luna.zip) · [Verify its checksum](docs/data/luna.zip.sha256)

Low effort passed **111 of 160 city tasks** and **20 of 24 errands**. With reasoning off, the same agent passed 104 and 18. The low-effort run cost an estimated **13.0447¢** across all 184 tasks, about 0.13¢ more in total. Its median city turn took 4.80 seconds, up from 1.97 seconds in the earlier run.

## Same tasks, two reasoning settings

| Task set | Reasoning | Passed | Median turn | 95th percentile | Mean cost per task | API calls |
|---|---|---:|---:|---:|---:|---:|
| City | Off | 104 / 160 | 1.970 s | 3.396 s | 0.06704¢ | 839 |
| City | Low | 111 / 160 | 4.804 s | 9.131 s | 0.06812¢ | 840 |
| Guided errands | Off | 18 / 24 | 1.604 s | 2.427 s | 0.09131¢ | 150 |
| Guided errands | Low | 20 / 24 | 4.889 s | 14.704 s | 0.08938¢ | 147 |

Low effort gained 16 city tasks and lost nine. It gained four errands and lost two. On the matched city tasks, Chicago went from 16 to 17 passes and Philadelphia from 13 to 14, each out of 24.

The [grader](cinnamon_bench/cases.py) flagged 25 of 433 city turns as critical with low effort and 21 with reasoning off. A critical flag can mean an unsupported citation or inappropriate app action. Either fails the task. Neither setup received a critical flag on the 72 errand turns. More completed tasks alone would be a poor reason to change a production default.

A gain means only low effort passed. A loss means only reasoning off passed. Each conversation counts once, even if several turns failed. We report city tasks and guided errands separately. Repeated journeys share scenarios, and 24 errands give little room to distinguish nearby scores.

## Look at the tool calls

* [A dinner for four](https://elouafiqali.github.io/cinnamon-bench/#trial/T15/luna-low/luna-off). The request said **after** 18:00. With reasoning off, Luna offered 18:00. With low effort, it chose the first later table, at 18:45.
* [A delayed pickup](https://elouafiqali.github.io/cinnamon-bench/#trial/T09/luna-low/luna-off). Low effort used the trip record to explain why an 18:09 finish missed the deadline. With reasoning off, Luna said it could not verify the timing.
* [An exhibit](https://elouafiqali.github.io/cinnamon-bench/#trial/T11/luna-low/luna-off). The search record established that Cyan Vault was free and the exhibit was on display. Only the reasoning-off run recommended it.
* [A bakery address](https://elouafiqali.github.io/cinnamon-bench/#trial/PHL-L1A/luna-low/luna-off). Both replies gave the correct address on turn two. Low effort cited an extra record, so it missed the exact evidence check. This is a failure of the evidence contract even though a reader could use the address.

These examples were chosen after scoring. The replies are AI-generated. The benchmark simulates travel, stock, availability and transactions. No one booked or purchased anything.

## What we held fixed

We reused the [revised agent](cinnamon_bench/experiment.py), the original 160 city tasks and the same 24 guided errands. The [baseline](docs/data/experiment/models.json) is `luna-off`. The [new setup](docs/data/luna/models.json) is `luna-low`. The older `luna` setup uses different tools and instructions and is excluded from this pair.

Both runs used the OpenAI Responses API, model ID `gpt-6-luna`, required tool use, explicit caching without breakpoints, no temperature override, no streaming, `store=false` and a 512-token output limit per request. We changed `reasoning.effort` from `none` to `low`. The reasoning-enabled adapter requests encrypted continuity data for the current tool loop. The public export excludes those items. The label records the setting requested, without an assumption about how many reasoning tokens any one request used.

The baseline and the new run were measured at different times. Service load, routing and sampling can affect the result. We did not randomize traffic between the settings. Treat the times as observed waits for this run. Measuring the latency penalty attributable to reasoning would require repeated, interleaved trials.

## Run record

We used the runner at [f70b979](https://github.com/elouafiqAli/cinnamon-bench/tree/f70b979) on 17 December 2026. The two-task probe passed both cases. The 14-task pilot passed eight of ten city tasks and three of four errands. It had no invalid turns. Completed tasks carried forward. Concurrency limits were one, three and nine conversations, with up to four retries on explicit rate-limit rejections. The private ledger reserved each request against a separate 200¢ cap within the shared study budget.

All 987 requests had [usage receipts](docs/data/luna/receipts.csv). There were no rejections or unresolved charges in this run. We priced one million tokens at 10¢ for input, 1¢ for cached input and 50¢ for output. Both the list estimate and the estimate after reported cache discounts were 13.0447¢. The average request cost 0.01322¢. We used [reported usage](docs/data/luna/spend.json) to estimate cost. We did not have an invoice. The baseline cost 12.91734¢ for 989 requests.

The [public replies](docs/data/luna/results.json) contain final actions, evidence, tool rounds, timings and scored turns. The export filters potential contact details, credentials and private reasoning. We screened the exported answers for disclosure before publication. This was an unblinded publication check. No external grading API or new prose scores were used.

## Reproduce the comparison

After [installation](REPLICATION.md#install-once), verify the files and the headline numbers offline.

```sh
uv run --locked --offline python -m scripts.package_luna --check
uv run --locked --offline python -m scripts.reader --check
uv run --locked --offline python -m scripts.reader --estimate luna-low
```

For fresh measurements, follow the [paid stages](REPLICATION.md#run-a-model) with `OPENAI_API_KEY` and `--model luna-low`. Repeat with `--model luna-off` to collect a contemporary baseline. The default runner cap is higher than the 200¢ limit used here. To repeat the lower cap, replace `python -m scripts.run_experiment` with `python -c 'from scripts import run_experiment as r; r.CAP=2_000_000_000; r.main()'`. Keep a private ledger outside the checkout. Inspect each stage before continuing.

The original [ten-setup archive](docs/data/experiment.zip) remains unchanged. See [model output terms](LICENSE.md), [source credits](SOURCES.md) and [publication rules](CONTRIBUTING.md).
