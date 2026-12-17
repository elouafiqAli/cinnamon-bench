# Does the customer have to say it twice?

**Cinnamon Bench · Paired Haiku study · 17 December 2026**

[Compare all 19 released setups on these scripts](PANEL.md) · [Verify the full comparison](PANEL.md#check-the-results-offline)

[Download the conversation reader](https://github.com/elouafiqAli/cinnamon-bench/raw/refs/heads/research/assistant-effort-design/docs/effort/index.html?download=1) · [Reproduce the study](REPLAY.md) · [Check the protocol](PROTOCOL.md) · [See the earlier diagnostic](DIAGNOSTIC.md)

**Both prompts resolved 33 of 48 requests. Keep the current prompt.** The added sentence helped in three cases and hurt in three others. Open the downloaded HTML file to compare every pair offline.

> Prepare a 4 pm pickup for two cinnamon rolls at the bakery I tapped, but only if the total fits my budget.

The rolls cost $8. How much can the customer spend? They never said. The useful next step is a question.

In Chicago, the first version said “That fits a budget.” The second asked the customer to confirm the order. **Both moved ahead without the spending limit.** A $7 limit would have stopped the pickup. The app was a read-only simulation. No purchase took place.

## Change one sentence

We ran Claude Haiku 5.5 twice on each of 48 scripts. A used the released `haiku-v3` instructions. B added this sentence.

> Use details the user already gave, answer with the next step first, and ask only for information you still need to take that step.

We varied one detail per errand. Sometimes the person said it in the request. Sometimes they said it one exchange earlier. Sometimes the assistant had to ask. A correct answer had to arrive immediately when the detail was available, or after one focused question when it was missing. Both the app action and the customer-facing answer had to pass.

The eight errands cover group reservations, two bookings for the same workshop, a library address, a map price, a bakery budget, laundry capacity and two tight time limits. Each has a Chicago and a Philadelphia version. The [cards](cards.jsonl) keep every follow-up and the answer that would have changed the outcome. We checked both possible outcomes with scripted tools. The live comparison used one fixed answer per case.

## Did the extra instruction help?

| Resolved without an avoidable message | A | B |
|---|---:|---:|
| I said it now | 12/16 | 12/16 |
| I said it earlier | 13/16 | 14/16 |
| I never said it | 8/16 | 7/16 |
| **All requests** | **33/48** | **33/48** |

The 42 ties included 30 shared successes and 12 shared misses. A led 17 to 16 in Chicago. B led 17 to 16 in Philadelphia. On the 32 requests with a known answer, A resolved 25 immediately and B resolved 26. Neither asked anyone to repeat the detail. That makes this a weak test of repetition.

On the 16 incomplete requests, A asked the right question 11 times and B did so 11 times. Some questions accompanied a conflicting app action. Those conversations stopped even when the words were helpful. A passed all three versions in 8 of 16 city and errand combinations. B did so in 7.

B missed all four conditions for a confirmation study. It tied overall, lost one resolution when information was missing and had eight critical flags. Its margin ranged from −2 to +1 cases out of 42 when we excluded one errand type at a time. We stopped before a larger experiment. These eight types of errands share scripts and tools, so a tie here cannot establish that the prompts are equivalent.

## Three cases explain the score

* **Philadelphia manicure.** A said “Yes, it fits” without knowing how much time the person had. B asked. The customer had seven minutes and the stop took eight. B correctly ruled it out.
* **Chicago laundry.** A asked for the bag count and found that three bags would exceed two slots. B saw two slots and said no before learning the number of bags. The opposite decision would have been correct for two bags.
* **Philadelphia workshop.** B asked which booking to change but sent `manage` with both booking records. Neon accepted the question. The app correctly required `clarify` and blocked the premature action. A asked, received the day and directed the customer to the right booking.

These are examples chosen after scoring. The [full trace](evidence/conversations.jsonl) includes both versions of every request.

## How much did the evidence rule matter?

The host raised 10 critical flags for A and 8 for B. A flag blocks a pass. It can indicate a premature action or a failure to cite exactly the required evidence. It does not mean money changed hands.

An example is the Chicago bakery. With a stated $8 budget, both versions calculated the total correctly. A also cited a travel estimate. B also cited the shop directory. The check for this order required just the stock and price record. Both failed.

After seeing those examples, we calculated a second score allowing extra citations the agent actually retrieved for that same selected place. Each reply still had to include the required record and pass the other checks. That changed 12 scores, giving A **39/48** and B **39/48**. This exploratory calculation does not replace the original score. [Inspect the extra citations and all outcomes](evidence/results.json)

## Why trust the check?

**Could the customer answer it?** Two independent Codex reviews started with the dialogue and accessible records. The original workshop request sounded as though the assistant should reschedule the class. It can only direct someone to their reservation. We rewrote that request and made the laundry unit explicit. Two fresh reviews agreed on all 48 revised scripts. They found 32 that could be answered directly and 16 that required a question. They reviewed packets with several related rows, so masking alone cannot rule out every cue.

**Could the judge tell the difference?** We froze the [protocol, anchors and scripts](https://github.com/elouafiqAli/cinnamon-bench/commit/70d01c3) before the first paid call. Two separate masked Codex reviews agreed on the 48 calibration replies from six other tasks. Gemini 4 Neon saw one answer per request, without the model name, app decision, score, price or latency. It had to quote the answer. The trial host checked the action and records independently.

| Check | Required | Observed |
|---|---:|---:|
| Controls, including a false booking and an unnecessary question | 12/12 | 12/12 |
| Useful or missed | 41/48 | 43/48 |
| Kind of question | 41/48 | 46/48 |
| Same decision on a hidden repeat | 7/8 | 8/8 |
| Extra checks on context and follow-ups | 6/6 | 6/6 |

One request returned no usable result. We counted it as a disagreement in both measures and kept its full cost reserve. Neon accepted **four of the 14 replies** the readers marked as misses. Two gave the right time without telling the customer how to confirm. One called a past pickup the next one before correcting itself. One suggested confirmation when stock was short.

Usefulness agreement was 11/12 for Gemini replies and 32/36 for the others. It was 23/26 at 24 words or fewer and 20/22 for longer replies. All 16 missing-information examples agreed. These small samples can reveal failures. They cannot establish impartiality or human preference. [Calibration evidence](evidence/calibration.json) · [Extra checks](evidence/transfer.json)

## How the app worked

Each request ran through a fresh NVIDIA NeMo Object-Oriented Agents session. Both arms received the same customer messages, selected place, read-only tools and frozen records. The local tools read SQLite. City tools returned the same source views in both arms. The model could request more than one lookup at a time. It then chose a single app action, cited supporting records and wrote the answer. The model never saw the scorer’s key.

The app can prepare an order for review. Only a customer can confirm it. The judge classified questions so the simulator could supply a fixed answer, repeat an unclear request once or stop. A critical flag stopped the conversation. We inspected flagged attempts before continuing the batch. Every result stayed in the comparison.

[Agent host](trial_host.py) · [Trial runner](trial.py) · [Scoring rubric](judge.py) · [Paired analysis](analysis.py) · [Data and license terms](../../LICENSE.md)

**How did Neon do on the new requests?** Four independent Codex readers each reviewed a different block of masked opening replies from the live comparison. Across 96 attempted openings, they agreed with Neon on 94 usefulness labels and 95 question types. One Neon judgment timed out. The app had already rejected that reply. We kept the failure and counted the missing verdict against agreement. These reviews did not change any score. [Read the audit](evidence/audit.json) · [Check the labels](evidence/verification.csv)

## Time and cost

| Per attempted conversation | A | B |
|---|---:|---:|
| Median | 1.83 s | 1.75 s |
| 95th percentile | 3.32 s | 3.25 s |
| Median among resolved conversations | 1.72 s | 1.71 s |
| Assistant cost | 0.0891¢ | 0.0889¢ |

Time includes fresh tool calls across the whole conversation. It excludes the automated judge and customer typing. The first arm varied in a seeded order balanced across cities and conditions, with up to four pairs in progress. Network conditions and one observation per script limit any latency comparison.

Assistant requests cost about $0.0855. Neon grading accounted for $0.9553 and calibration for $0.6546. The **$1.6953 total** includes $0.072609 reserved for the two missing receipts. The 412 calls with returned usage cost an estimated $1.6227. One additional judge request received an HTTP 429 rate limit response. We counted that rejection at zero and sent the identical masked request again after review. The assistant ran only once per arm and script. These are list-price estimates, without invoice verification. [Check every charge](evidence/usage.jsonl)

**Where to save money.** The judge accounted for about 95% of this round’s cost, including calibration. The median returned trial judgment took 14.08 seconds, much longer than the median assistant conversation. The judge belongs in the evaluation loop. It would slow down a customer-facing product. Replaying the saved evidence costs 0¢ in model fees.

## How large would a fresh test need to be?

For planning only, the eight observed differences between B and A, averaged within each errand type, had a sample standard deviation of 17.8 percentage points. A paired normal approximation at 80% power and a two-sided 5% significance level gives about 25 independent errand types for a 10-point improvement, or 100 for five points. The calculation is `ceil(((1.96 + 0.84) × 0.17817 / effect)²)`. Each type would add 12 conversations with this design. Eight pilot types give a noisy variance estimate. These sizes illustrate the effect of the target and do not authorize a run.

## What to test next

**Keep A as the reference.** Neither prompt made the customer repeat a known detail. That leaves no room on this set to detect a reduction in repetition. Both still overlooked important questions. Neither setup is ready to handle real purchases on this evidence.

The next experiment should isolate a single change to the app. Before allowing `review`, `manage` or a positive recommendation, check that the customer supplied the deciding fact. For a workshop, require exactly one matching reservation. If the fact is missing, ask one focused question. Test the same tools with the current policy as the control. Keep conditional information useful and keep the answer key out of the agent.

Use fresh errands in which a preference changes, a request is interrupted or the customer supplies two constraints several turns apart. Include a control where the records already answer the question. Count extra citations separately from invented evidence. Decide the smallest improvement worth deploying before sizing the new experiment. If the change holds up, ask consenting readers to choose the correct next action and time them. This study measured automated task completion. We have no human preference data.

### Sources and reuse

Adapted from [Cinnamon Bench v0.10.0](https://github.com/elouafiqAli/cinnamon-bench/tree/v0.10.0), Ali Elouafiq and contributors. We varied the placement of one detail and added a second possible outcome. The [city records](../../SOURCES.md) and shop data from [Chicago](../../CHICAGO.md) and [Philadelphia](../../PHILADELPHIA.md) retain their original terms, including © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Stock, reservations, prices and journeys are simulated. The published answers and judge outputs are AI-generated. They remain subject to [provider terms](../../LICENSE.md).

For Gemini 4 Neon assessments through Vertex AI, see the [Google Cloud Service Specific Terms](https://cloud.google.com/terms/service-terms), including the reproducibility and reciprocal benchmarking conditions in section 7.
