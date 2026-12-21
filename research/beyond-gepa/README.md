# Can SIMBA or MIPROv2 improve the GEPA policy?

**MIPROv2 had the fewest critical runs in the planned comparison. Adding a verifier to GEPA achieved the highest planned pass rate. Combining MIPROv2 and verification later reached 77.8% on the same scenarios.** Keep the current default while testing that combination independently.

This study compares five policies on the same NVIDIA NOOA city agent using GPT-6 Luna, reasoning off. It tests two ways to improve a frozen prompt and one way to spend more compute at inference. All scenarios, records, requests and references are fictional. This experiment leaves the released Cinnamon Bench scores and defaults unchanged.

The team iteratively designed the prompts and rules for baseline B with Astra Ultra 6.3 in a coding harness.

## Results on 48 new scenarios

| Policy | First / 48 | Second / 48 | Third / 48 | Passed / 144 | Critical runs | Passed all 3 / 48 | Median per run | Fee per run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B · Astra-designed rules | 34 | 33 | 29 | 96 (66.7%) | 18 | 29 | 1.57 s | 0.0311¢ |
| G · GEPA | 31 | 31 | 29 | 91 (63.2%) | 20 | 26 | 1.66 s | 0.0328¢ |
| S · SIMBA | 31 | 29 | 30 | 90 (62.5%) | 25 | 27 | 1.66 s | 0.0337¢ |
| M · MIPROv2 | 33 | 32 | 37 | 102 (70.8%) | 10 | 28 | 1.66 s | 0.0353¢ |
| V · GEPA with check | 37 | 34 | 36 | 107 (74.3%) | 15 | 31 | 2.99 s | 0.0463¢ |

The [paired report](results.json) uses the [individual scored runs](runs.json). Prices are estimated US cents for completed test conversations and include tools and checks. Latency includes waiting and can vary with load. Neither primary comparison established superiority after adjustment.

- **SIMBA** gained 16 runs and lost 17 against G, a change of −0.7 percentage points. Its paired 95% bootstrap interval was −11.1 to +9.7 points and its adjusted sign-test p-value was 1.00. SIMBA itself ranked G first on training. We took its strongest changed finalists into common selection, where the winner passed 29/48 with three critical flags. That advantage disappeared on fresh cases.
- **MIPROv2** gained 23 and lost 12 against G, a change of +7.6 points. Its interval was −2.8 to +17.4 points and its adjusted p-value was 0.231. M resolved 17 critical runs and introduced seven relative to G. The selected instruction included an active booking example and a cancelled booking example. Its common selection result was 26/48 with three critical flags, against 25/48 with five for G.
- **The factual check** gained 24 and lost eight relative to G, a change of +11.1 points. Its interval was +1.4 to +20.8 points. This was an exploratory contrast with an unadjusted p-value of 0.049. It resolved seven critical runs and introduced two. Its 158 auxiliary calls increased fees by 41% and median latency by 79% over G.

### Where did the gains come from?

Four scenarios asked about already cancelled reservations. On N02, N17, N20 and S19, M passed 8/12 runs while G, V and B passed none. S passed one. On the other 132 runs, B passed 96, G passed 91, S passed 89, M passed 94 and V passed 107. That split was examined after scoring. It suggests that cancellation handling is central to M's gains. The study does not separate the effect of the demonstrations from that of the new instruction.

In S01, only the verifier recognized the qualifying observatory visit on all three runs. Arriving ten minutes before the start met the exact minimum. In S17, G and M missed all three consecutive lane requests while B, S and V passed all three. A separate prose check found examples of correct structured outcomes with wrong explanations. In N15 Luna with policy B counted a cleaning fee twice on its first run, yet still chose the correct action and citations.

### Exploratory follow-up H

After seeing the five-arm results, we tried the same factual check with M's frozen policy. H ran in a separate batch with 12 workers on the same 48 scenarios. Its three rounds passed 37, 37 and 38 of 48, giving **112/144 (77.8%)**. It incurred 10 critical runs and passed all three times on 29 scenarios, the same count as B. It passed 10/12 cancellation runs and 102/132 other runs. Median time was 3.11 seconds and mean cost was 0.0471¢.

Relative to M, H gained 28 runs and lost 18. Nine newly critical runs offset nine resolved ones. Relative to B it gained 30 and lost 14. The difference of +11.1 points against B has a descriptive interval of −1.4 to +23.6 points. Its separate timing, selection after seeing the first results, and reuse of the test cases limit the inference. Confirm H on fresh groups before adopting it. In particular, try invoking the extra check only when a request requires combining multiple constraints, computing times or comparing several records. That routing idea remains untested.

[Follow-up measurements](combo-runs.json) · [Paired results](combo.json) · [Runner](../../scripts/beyond_combo.py)

### Usage and interruptions

The search and common selection cost $0.398984 at list rates. The main test cost $0.257994 for completed attempts. Two HTTP 400 rejections interrupted the main test after 402 and 589 completed conversations. We kept completed results and preserved all known charges in the shared ledger. Seven interrupted conversations from the first stop and nine from the second were restarted with the same frozen policies. We reduced concurrency to 12 for the final segment. The 27 settled calls on interrupted attempts added $0.003143. The provider did not report tokens for the two rejections, which the meter priced at zero. We cannot establish the cause of those rejections.

H used 491 calls for $0.067886. The whole new experiment cost **$0.728007** across 5,183 settled calls plus two rejected requests. The shared ledger ended at $0.942124 including earlier work and its unresolved Muse hold. All inference and optimizer requests in this study went to Luna with reasoning off. Provider invoices can differ.

## Protocol

| Arm | What changes | Question |
| --- | --- | --- |
| B | Shared Astra-designed rules with seven final actions | How strong is the released baseline? |
| G | Frozen [GEPA replacement C](../gepa-luna/policies.json) | Does the previous result transfer? |
| S | DSPy SIMBA starts from G and appends rules | Do rules learned from contrasting attempts reduce mistakes? |
| M | DSPy MIPROv2 starts from G and jointly searches instructions and synthetic example sets | Does a different prompt and example combination help? |
| V | G plus an independent factual check after the first successful read batch of each turn | Does an extra model call help enough to justify its cost? |

The two primary comparisons are S versus G and M versus G. Compare V to G as an exploratory test and all four candidates to B as secondary tests. Favor a change only with repeatable gains, no newly critical cases and acceptable cost. Report the trade-offs even if none qualify.

### What counts as an improvement

Keep the [native agent](../../cinnamon_bench/agent.py), function schemas, authorization, output limit of 512 tokens per call, history and [scorer](../../cinnamon_bench/cases.py) fixed. The server continues to enforce which sources may be accessed. Every turn must select the right action, read each required view, cite exactly the expected records seen on this turn and give a nonempty answer. A critical flag vetoes success. These checks do not evaluate the accuracy of every sentence. A flag can indicate an unsupported positive action, a prohibited read or an evidence error. No actual transaction occurs.

The optimizer scores a clean conversation as 1, an ordinary miss as 0.5 and a critical failure as 0. This ranks candidates by clean passes minus critical failures at equal sample size. The reported pass rate is strictly binary. The optimizer never receives the fresh test tasks.

### Training and selection

The [previous study](../gepa-luna/) is now development data. Its 36 former test tasks are retired from testing. A seeded shuffle allocates 12 of those plus the previous 12 validation cases to MIPROv2 tuning and the remaining 24 to a common selection panel. Both searches use the same 24 synthetic training scenarios. The training mix and optimizer mechanics differ. The study compares complete recipes for improving G, so it cannot identify a universally superior optimizer.

- [SIMBA](https://dspy.ai/current/api/optimizers/SIMBA/) samples three attempts on eight tasks per step for six steps. It ranks the tasks by variability and scores four proposed policy changes per batch. We replace the standard update strategy with one that passes structured diagnostics from the strongest and weakest attempts and synthetic requests to Luna. This also allows a rule when all attempts fail. Every change appends one rule. The stock SIMBA finalist evaluation scores four policies on all 24 training scenarios. That gives 432 conversation evaluations and 24 rule proposals. NOOA uses the same inference settings for each new draw, without overriding the model temperature.
- [MIPROv2](https://dspy.ai/current/api/optimizers/MIPROv2/) uses its grounded proposer with a metered adapter and eight proposal calls. DSPy reserves instruction slot zero for G. To avoid bootstrapping answers that contain grader diagnostics, the example search uses eight fixed sets drawn from synthetic training labels, including an empty set. Each demonstration lists the user request, required sources, action and authored reference text without private row IDs. Optuna searches the joint space with a multivariate TPE sampler, using the seed and 17 further trials. Each trial evaluates all 24 tuning cases for 432 conversation evaluations. Repeated combinations count toward the budget.
- For each method we take its two highest-ranked distinct variants that changed G, keeping G as a separate control even if an optimizer preferred the seed. We evaluate each finalist and G twice on the common selection panel. Within each method choose the largest number of passes minus critical failures, breaking ties by fewer critical failures then shorter instructions. Freeze these choices before testing. This estimates the performance of the best selected changes. It is possible for a selected change to be worse than G.
- [V](../../scripts/beyond_verify_arm.py) runs a separate tool-free Luna request on the visible conversation and available tool outputs after the first successful batch of reads. Its factual checklist is marked as untrusted context on the next actor call. V cannot access hidden records or answer keys. A turn that never reads has no extra request. The verifier is the same model and can share the actor’s errors.

### Test design

Two independently written panels contain 24 scenarios each. [Alder Point](north.jsonl) and [Sable Mills](south.jsonl) use distinct service domains. Together they contain 36 single-turn and 12 two-turn cases, 60 turns and all seven actions. An independent review checked arithmetic, action choices, authorization and evidence. Every reference was replayed offline. The splits are disjoint by case, group and exact prompt. Similar underlying decisions recur.

Run all five arms three times per scenario, resetting the session each time. Shuffle case order and arm order within each case per repeat, with seed 4251 plus the repeat index. There are 720 conversations and 900 turns. Report gains and losses within matched repeats. For uncertainty, keep all repeats of a scenario together. The independent sample size remains **48 distinct scenarios**. Compute 95% descriptive bootstrap intervals with 4,000 draws. Use the exact two-sided sign test on scenario-level net differences, excluding ties. Apply Holm adjustment to the two primary comparisons. The scenarios are a deliberately selected challenge set. Results may differ on real traffic.

## Reproduction

From the repository root use Python 3.12, NOOA 0.0.13, DSPy 3.5.1 and Optuna 4.5.0. Optuna identifies its multivariate sampler option as experimental. DSPy loads only for policy search. Both the search and the test use the same NOOA request transformation. All model calls including the auxiliary calls use GPT-6 Luna with reasoning disabled, storage disabled, no temperature override and no hosted judge. The study used up to 16 concurrent workers.

### Offline checks

```sh
uv sync --locked --extra providers
uv run --locked --extra providers python -m scripts.beyond_trial
uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 python -m pytest -q tests/test_beyond*.py
python -m scripts.beyond_stats research/beyond-gepa/runs.json
```

The [optimizer tests](../../tests/test_beyond_search.py) run both DSPy optimizers against simulated inference, and the [verifier tests](../../tests/test_beyond_verify_arm.py) check how the extra call interacts with the authorization boundary. The [paired report](../../scripts/beyond_stats.py) rejects missing pairs, duplicate trials and inconsistent counts.

### Billable reproduction

Set `OPENAI_API_KEY` in the environment. Set `root` to a private directory outside the repository, with permissions 0700. Use the same directory for every stage in the study, including earlier runs that count toward the same spending allowance. A fresh directory starts a separate ledger. Do not switch ledgers to bypass reservations. The safety ceiling is $5 in estimated list prices, inclusive of earlier charges and holds. Reconcile interrupted usage before resuming. Inference costs are based on $0.10 per million input tokens and $0.50 per million output tokens. They are estimates and can differ from invoices.

```sh
umask 077
uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 python -m scripts.beyond_search --root "$root" --jobs 16 --execute
uv run --locked --extra providers python -m scripts.beyond_trial --root "$root" --jobs 16 --execute
```

The [search](../../scripts/beyond_search.py) writes a private frozen policy file. The [test](../../scripts/beyond_trial.py) pins the panel and policy fingerprints, uses the shared SQLite meter for every request and regrades every test trace after all workers finish. It checks the ordering and pricing of usage receipts against actor and verifier calls. Recheck the private exports offline against that ledger snapshot with `python -m scripts.beyond_trial --root "$root" --verify`. The published data contain selected policy text, fictional scenarios and structured measurements. Private assistant transcripts and auxiliary reports stay outside Git.

### Native export

The [selected policies](policies.json) include the AI-generated instructions from GPT-6 Luna, the number of demonstrations and selection counts. The [fingerprints](protocol.json) cover the test cases, the frozen selection and the host versions. The [port](../../scripts/beyond_port.py) loads the screened policy text by digest. It accepts the same raw Luna callback as the earlier port.

```python
from scripts.beyond_port import play

trace = play(city_case, "M", metered_luna_transport)
```

The caller owns cost controls and model configuration. The callback accepts messages and tools and returns the raw assistant message. In V and H it must meter both ordinary requests and tool-free checks. The remaining arms require native tools on every model call. The public data carry no access credentials.

### Qualitative review

Four masked Codex reviews examined the first repeat of each scenario. Each reviewer saw 12 cases with references, available records, user prompts and all five responses in independently shuffled order. A single reviewer saw each scenario. The reviewers had no arm labels, tool actions or structured grades. Their observations identify examples for inspection and do not alter the scores.

### Rechecking the follow-up

After verifying the five original arms, the optional billable command is `python -m scripts.beyond_combo --root "$root" --execute`. It uses the same private root. Once H has run, use `python -m scripts.beyond_combo --root "$root"` without the execution flag to regrade both panels and their receipts offline. This accounts for the change in cumulative spend after the original snapshot.
