# Finding the right shop after a change of plan

[Cinnamon Bench](README.md) · [Explore both cities](https://elouafiqali.github.io/cinnamon-bench/#shops) · [Experiment plan](LOCAL_PROTOCOL.md) · [Write your own tasks](examples/README.md)

> I need a trim before a family photo. Find the nearest barber shop and give me its street address.

[Follow the Philadelphia conversation](https://elouafiqali.github.io/cinnamon-bench/#conversations/PHL-L3A/haiku/meta-ember). The customer next asks whether the entrance is step-free, then mentions “the other station.” The directory can establish the address. It says nothing about steps. And until the customer names the station, the assistant has no new location to search.

The [neighborhood study](LOCAL_PROTOCOL.md) adds **24 scripted conversations**. Chicago and Philadelphia each have two scripts per category across bakeries, coffee shops, barbers, nail salons, laundries and bike shops. Public pins and storefronts come from dated snapshots. Prices, stock, slots and detours are simulated.

## Why follow the conversation past the first answer?

In the [original seven-model study](https://github.com/elouafiqAli/cinnamon-bench/blob/v0.3.0/docs/data/turns.jsonl), six library scenarios across seven measured configurations produced 42 runs. All 42 passed the opening question. Across four turns, 140 of 168 answers passed, yet only **21 of 42 conversations** passed every turn. Filter to `suite=matched` and `family=wayfinding` to check the counts.

* [Can I get in right now?](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-M11/meta-ember/gemini-31) On the last turn of the two M11 cases, only 5 of 14 passed. Four recommended a branch without live evidence, four returned invalid actions and one chose `unknown` but attached a listing. This motivates testing stock and appointment limits separately from branch identity.
* [Which library did they mean?](https://elouafiqali.github.io/cinnamon-bench/#conversations/PHL-M13/meta-ember/gemini-31) On turn three of M13, 13 of 14 asked for clarification. Eight of those cited both candidate records and failed the original empty-evidence rule. When diagnosing failures, distinguish citing alternatives from choosing the wrong branch.

These are repeated tests of six scripts. They do not estimate how often real customers encounter these problems.

## From Cannel to a controlled test

Cannel is a local search app. We turned four common actions into tools an assistant can use. Each tool answers a different question about a place.

| What a visitor does in Cannel | What the benchmark tests |
|---|---|
| Choose a station or pin, then change the search area or category. | `nearby(category)` returns up to three closest matches within 1 km of the selected pin. A correction should replace the old choice while preserving constraints the user kept. An unresolved location calls for clarification. |
| Open a branch card and inspect venue notes, their source and the date checked. | `directory(place_id)` verifies the exact branch and address. A similar name or a category match cannot establish an offer. A suggested address correction is a report for review, never authority to rewrite a record. |
| Check a pickup or service window, then review it in the app. | `availability(place_id)` checks the simulated offer at that branch. Test the requested quantity and time, including the last available slot. Only the user can confirm a reservation. |
| Decide whether a stop fits the journey. | `trip(place_id)` supplies a simulated detour. A short distance cannot establish arrival time. Keep the deadline when the user changes shops. |

Cannel separates local search from optional live lookup. With consent, the model can receive recent questions and a places provider can receive the selected location and category.

In this study the model chooses the tool, arguments and branch. The four reads query a frozen SQLite database. Hosted models see scripted questions and tool results. No live location lookup, private reservation access, payment or booking is available.

The [original agent](LOCAL_AGENT.md) submits its decision, evidence and reply through `decide`. The [follow-up study](EXPERIMENT.md#how-the-agent-works) gives the assistant a separate tool for each final action. Both versions use the same scoring rules.

## Reading a run

Start at the first failed turn. Did the assistant choose the right branch and say only what the records support? In [the Chicago bike repair task](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L6B/haiku/meta-ember), both assistants explain that a 13-minute stop exceeds the 12-minute limit. Both still recommend the stop.

Decision accuracy measures the chosen action alone. A full pass also requires the right tools and arguments, exact evidence from this turn and a valid answer. On a clarification requiring no evidence, citing two alternatives still fails that check.

A turn can take several model requests. Add the cost of each request, including repairs, to get the cost of the turn. Sum the turns for the cost of the conversation.

For speed, use elapsed wall time. A local read takes time but adds no model fee. Adding its time to the turn total would count it twice. Compare only complete sets of scripts and give each city equal weight.
