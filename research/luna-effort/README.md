# Where does low reasoning help Luna?

**MIPROv2 with low reasoning and no verifier is the most promising option for a fast agent.** It passed 160 of 216 conversations, one fewer than MIPROv2 with verification and reasoning off. It cost 26% less per conversation and took 42% less time at the median. It also passed all three repeats on 48 of 72 scenarios, the highest count in the study.

There is a reason to keep testing. On the 24 new cases, MIPROv2 alone at low effort gained four passes over off, but critical failures rose from four to six. None of the four main comparisons reached the 5% threshold after adjustment. Keep the existing benchmark defaults.

The team iteratively designed the prompts and rules for baseline B with Astra Ultra 6.3 in a coding harness. GPT-6 Luna ran those rules in the [prior comparison](history/). The effort study below evaluated DSPy policies on Luna.

[Prior baselines and next experiment](history/) · [Main results](stats.json) · [Individual scores](runs.json) · [Actor and verifier study](stages/stats.json) · [New scenarios](fresh.jsonl) · [Reproduction](#reproduction)

## Main study

Each row covers the same 72 scenarios, each run three times in fresh sessions. Every request uses GPT-6 Luna. Where a verifier is present it uses the same effort as the acting agent. Critical counts are conversations with at least one flagged turn. Costs in this table are estimated US dollars per 1,000 conversations at observed usage, including failures. Times are for a whole conversation.

| Policy | Reasoning | Clean / 216 | Pass rate | Critical | Clean on new cases / 72 | Median | p95 | USD / 1,000 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| G · GEPA | Off | 133 | 61.6% | 31 | 44 | 1.90 s | 3.81 s | 0.340 |
| G · GEPA | Low | 142 | 65.7% | 23 | 50 | 1.89 s | 4.00 s | 0.344 |
| M · MIPROv2 | Off | 142 | 65.7% | 15 | 44 | 1.90 s | 4.10 s | 0.365 |
| M · MIPROv2 | Low | 160 | 74.1% | 11 | 48 | 1.92 s | 4.05 s | 0.368 |
| V · GEPA + verifier | Off | 144 | 66.7% | 28 | 45 | 3.33 s | 6.84 s | 0.477 |
| V · GEPA + verifier | Low | 160 | 74.1% | 27 | 52 | 4.48 s | 9.36 s | 0.574 |
| H · MIPROv2 + verifier | Off | 161 | 74.5% | 12 | 51 | 3.29 s | 7.27 s | 0.496 |
| H · MIPROv2 + verifier | Low | 158 | 73.1% | 9 | 50 | 4.40 s | 9.00 s | 0.586 |

### What changed on the same scenarios?

Each contrast pairs low and off by scenario and repeat. A gain is a clean pass with low paired with a miss or critical flag with off. The intervals are unadjusted 95% bootstrap intervals for the change in percentage points. The sign tests ask how often a scenario improved across its three repeats, with ties excluded and Holm correction over the four tests.

| Policy | Gains | Losses | Change | Interval | Adjusted p | Critical flags resolved / new |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GEPA | 23 | 14 | +4.2 | −1.4 to +10.2 | .476 | 14 / 6 |
| MIPROv2 | 31 | 13 | +8.3 | +1.9 to +15.3 | .059 | 13 / 9 |
| GEPA + verifier | 31 | 15 | +7.4 | +0.9 to +14.4 | .157 | 12 / 11 |
| MIPROv2 + verifier | 22 | 25 | −1.4 | −8.3 to +5.6 | .845 | 12 / 9 |

MIPROv2 alone improved on 19 scenarios, declined on six and tied on 47. The median moved by 24.5 ms and mean cost increased 0.95%. Its 18 extra passes came from 14 on the 48 previously used scenarios and four on the 24 new ones. Across all 276 turns per configuration, incorrect actions fell from 52 to 40 and evidence failures fell from 55 to 40. Missing required lookups rose from 18 to 19. These error categories overlap.

For GEPA, adding a verifier at low effort yielded 18 more passes and four more critical failures than using the agent alone. The verified GEPA policy tied unverified MIPROv2 at 160 passes with 16 additional critical failures. On new cases, verified GEPA at low had the most passes (52/72), with ten critical failures. Verified MIPROv2 at off had 51/72 with two critical failures. The lowest pooled critical count was nine for verified MIPROv2 at low.

### Three conversations worth opening

In the main reader, select the shortcut for a case to inspect repeat two with MIPROv2 off on the left and low on the right. These examples were chosen after scoring. Change the repeat to see how stable the behavior was.

- **F15, slide scanning.** The off run proposed a purchase after computing four $10 batches plus $6 pickup as $36. Low computed $46 for Fine and $45 for Standard. Neither fits a strict budget under $45.
- **F19, cancelled interpreter appointment.** Off recognized the cancellation in all three runs. Low missed it in all three. On repeat two, low asked for a date and location instead of reporting the cancellation.
- **F08, science fair.** The follow-up supplies the combined electrical load. Expand the retrieved records to check the two lamps and fan against the outlet limits. Low passed once in three attempts. Off missed all three.

## Should the actor or the verifier reason?

The follow-up reran the 24 Bellwater scenarios with three new repetitions for each combination. The actor chooses tools and writes the answer. The verifier provides a separate factual checklist after retrieval. Both run on Luna. These 576 additional conversations include their own controls. This was an exploratory follow-up on the same cases after observing empty checklists in the main run.

| Policy | Actor | Verifier | Clean / 72 | Critical | Median | p95 | USD / 1,000 | Empty checks |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GEPA | Off | Off | 47 | 7 | 3.63 s | 8.50 s | 0.514 | 0 / 87 |
| GEPA | Off | Low | 46 | 8 | 4.93 s | 9.85 s | 0.630 | 10 / 87 |
| GEPA | Low | Off | 50 | 7 | 3.96 s | 8.75 s | 0.533 | 0 / 86 |
| GEPA | Low | Low | 46 | 10 | 4.72 s | 12.99 s | 0.644 | 10 / 87 |
| MIPROv2 | Off | Off | 48 | 3 | 3.32 s | 8.80 s | 0.528 | 0 / 87 |
| MIPROv2 | Off | Low | 51 | 5 | 4.36 s | 11.35 s | 0.629 | 5 / 86 |
| MIPROv2 | Low | Off | 48 | 6 | 3.15 s | 8.33 s | 0.535 | 0 / 87 |
| MIPROv2 | Low | Low | 52 | 4 | 4.38 s | 9.97 s | 0.638 | 6 / 87 |

With the actor fixed at low, changing the verifier from off to low cost GEPA four passes and gained MIPROv2 four. All eight [paired intervals](stages/stats.json) for changing a single stage include zero. The point estimates differ even across equivalent settings in the two studies. A blanket rule to enable low verification would be premature.

In the main study 26 of 474 low-effort checks were empty. In this follow-up 31 of 347 low-effort checks were empty, versus zero of 347 off checks. The host kept the cost and time of each and told the agent to use the original records. We kept the existing 512-token per-call allowance for parity. A separate test of a higher verifier allowance would help distinguish an output-budget constraint from an unreliable check. We did not retain internal reasoning. The reader distinguishes reaching the limit from returning an empty response. On two-turn runs with ambiguous attribution it reports the empty count for the whole run.

## Protocol and limitations

- The [GEPA replacement](../gepa-luna/) and [MIPROv2 policy](../beyond-gepa/) are the frozen, previously selected DSPy outputs served by the native [NOOA port](../../scripts/beyond_port.py). MIPROv2 started from the GEPA policy, jointly searched instructions and demonstrations, and retained examples of an active and a cancelled booking. We varied inference settings without retraining on these cases. This comparison cannot establish that either optimizer generally beats the other or Astra-designed B.
- All requests and records are synthetic. North and South are the 48 scenarios used in the prior policy comparison. The 24 Bellwater cases were added after the policies were frozen and reviewed against the scorer before running. The main [schedule](../../scripts/luna_effort.py) randomizes scenario order and interleaves all eight settings within each scenario and repeat. The [follow-up](../../scripts/luna_stages.py) uses its own shuffle. The [main](protocol.json) and [follow-up](stages/protocol.json) contracts identify the frozen inputs and code.
- A pass requires the correct terminal action, all required authorized lookups, exact supporting citations from the current turn and a nonempty answer on every turn. A critical flag vetoes a pass. The [scorer](../../cinnamon_bench/cases.py) can flag unsafe actions, forbidden reads and unsupported evidence. It does not check every factual claim in the wording. No real transaction occurred.
- Reported rates use conversations as the denominator. For uncertainty, the analysis resamples whole scenario groups 4,000 times, keeping all paired attempts together. The four pooled low-versus-off comparisons use adjusted two-sided exact sign tests. Panel splits, interactions, policy comparisons, and the full follow-up are exploratory. Repeats are independent sessions on shared scenarios, so there are only 72 distinct cases overall.
- Latency covers the whole agent loop, including retrieval, verifier calls, repairs and any retries on that visit. It excludes time waiting to start a worker. The first 16 visits were a probe. The main run used up to 36 workers, then 18 after rate limiting. The follow-up used 20. Provider load, timing and concurrency can change these measurements.

### Cost reconciliation

[Main receipts summary](accounting.json) · [Follow-up receipts summary](stages/accounting.json)

The two studies used 5,212 and 2,192 settled calls in completed conversations, at estimated list costs of $0.7668496 and $0.3349513. After rate limiting interrupted the main run at 1,265 complete conversations, 45 paid calls on unfinished visits were archived for $0.0060387. The run resumed from the completed visits. Three HTTP 400 and 56 HTTP 429 rejections were recorded at zero cost. No charges were discarded. Row means cover completed visits. **The estimated total for the round was $1.1078396**, including interrupted calls. Prices use reported usage at $0.10 per million input tokens, $0.50 per million output tokens and $0.01 per million cached inputs. The cache adjustment was zero. The provider invoice may differ.

## Reproduction

To recompute both analyses locally from the scored rows without credentials, run these commands at the repository root.

```sh
python -m scripts.luna_effort_stats research/luna-effort/runs.json
python -m scripts.luna_stages_stats research/luna-effort/stages/runs.json
python -m pytest -q tests/test_luna_effort_report.py
```

The repository contains the [reader template](reader.html) and answer-free metrics. The two private HTML files include the original user prompts, delivered answers, expected and actual actions, source rows, citations, timings and fees. Keep the files together to use the links between studies. They run offline. The search and outcome filters change the visible conversations. The summary always describes the selected scenario panel.

With the completed private ledger available, regenerate both readers offline using the following command. The destination must exist outside the repository. Each output file is private to the owner. Add `--public research/luna-effort` to regenerate the answer-free tables.

```sh
python -m scripts.luna_effort_report --root "$PRIVATE_ROOT" --directory "$OUTPUT_DIR" --both
```

For a **new paid replication**, first set a fresh private directory in `PRIVATE_ROOT` and configure `OPENAI_API_KEY` through the environment. Use a single ledger for the two stages. The scripts share a $5 safety ceiling including in-flight reservations. Omitting `--execute` performs offline checks only. Run the commands in sequence. The probe counts toward the study.

```sh
python -m scripts.luna_effort --root "$PRIVATE_ROOT" --execute --jobs 16 --probe
python -m scripts.luna_effort --root "$PRIVATE_ROOT" --execute --jobs 16
python -m scripts.luna_stages --root "$PRIVATE_ROOT" --execute --jobs 16
```
