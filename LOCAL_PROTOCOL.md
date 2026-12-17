# Neighborhood errands · experiment plan

[Cinnamon Bench](README.md) · [Task design](LOCAL_DESIGN.md) · [Tools and permissions](LOCAL_AGENT.md) · [Results and costs](NEIGHBORHOODS.md)

A commuter sees a nearby shop on the map. Can an assistant find the right branch, remember a change of plan and use the right source for a purchase or service question?

## Decisions before measurement

* Keep the 160-case city comparison intact. A second bank has two scripts per business type in each city. Every completed model sees the same scripted questions, offered tools and selected pins. Each city counts equally. Only complete coverage qualifies for a comparison.
* Use six categories including coffee, bakeries, barbers, nail salons, laundry and bikes. Keep real listings with source IDs and licenses separate from fictional offers, stock changes, appointments and travel estimates. Never imply a real business has a vacancy. These are examples drawn from curated snapshots, not exhaustive neighborhood search.
* Run a shared NVIDIA OO Agents policy against read-only SQLite. It must choose a tool, its arguments and a branch. Preselecting the right rows for each question makes retrieval artificially easy. Live search changes between runs and can send private locations to providers. A fixed local snapshot lets us audit every lookup. No personal location, customer history, merchant writes or live reservations.
* Check decisions, required calls and exact current evidence separately. Report invalid answers, unauthorized access, latency and token costs. Verify the scored cases with a scripted oracle before inference. The oracle tests the setup only. Sample actual replies for groundedness and flag consequential errors. Keep code-derived scores separate from qualitative observations.
* Gate hosted work with an offline test, a small per-model probe and a persistent pre-dispatch budget reservation. Stop a route after access errors, uncertain usage or a failed tool round trip. Only compare completed cases. Report rejected requests and missing measurements explicitly. No additional training or GPU rental.
* Freeze branch and inputs for a run. Recover only from checked receipts. Limit public artifacts to attributed facts, authored inputs, screened final answers, structured calls, grades and metering. No keys, private payloads or hidden reasoning.

## Release checks

| Work | Evidence |
| --- | --- |
| #6 · Two source snapshots | Field allowlists, stable IDs, dated sources, computed distances, correct attribution and reuse terms |
| #7 · Agent and measurement | Argument checks, permission failures, exact trace replay, balanced coverage, receipt reconciliation, tested offline entry points |
| #8 · Public guide and results | Reachable cases and evidence, latency and price units, paired coverage, accessible illustrations, phone and desktop checks, verified downloads |

The baseline release stays available as v0.2.0. If an input or publication check fails, hold that result and restore the last verified site. Each new snapshot is versioned separately.

## Follow-up after the initial run

The common directory schema excluded an OpenStreetMap self-service tag. Also, some agents retrieved the right shop but cited unrelated details. Freeze the first arm as a control. Repeat the 24 scripts with a richer directory that preserves explicit bicycle repair and self-service tags, and a more specific explanation of when to use each tool and what to cite. Keep the same host, model profiles, question wording, constraints and scoring rule. PHL-L5A turn two has a different key because the published tag now answers the question. Show both results. This comparison measures the combined design change. It cannot isolate either change or estimate generalization to unseen questions.

The control had a Gemini 3.5 request with uncertain usage. Retain the maximum reservation for it, leave the incomplete conversation unscored and never retry that dispatch. Run the guided arm separately. Do not rerun Haiku after the access rejection. Report partial coverage without extrapolation.

## Direct Haiku replication

A separately authorized Anthropic API run used the frozen prompts, controls, SQL queries and grading rules of the seven-model study. The Vertex route remains stopped. The direct route completed the same 24 cases in each arm after a successful probe. Keep provider identifiers in the receipts and count the earlier Vertex rejection only in the request ledger. Reader-facing Haiku text received disclosure screening. The original masked prose sample is unchanged.
