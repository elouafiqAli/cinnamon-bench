# Can GEPA replace the Astra-designed decision list for Luna?

**Keep Astra-designed B as the default.** The GEPA replacement C passed four more runs, but also produced three more runs with critical flags. The observed advantage depends on two scenarios. D tied C using the first supplement Luna wrote, before any GEPA revision.

The team iteratively designed the prompts and rules for baseline B with Astra Ultra 6.3 in a coding harness. GPT-6 Luna ran every policy in this study.

[Protocol](#protocol) · [Selected prompts](policies.json) · [Individual outcomes](runs.json) · [Analysis](results.json) · [Reproduction](#reproduction)

## What happened on fresh cases?

All arms ran GPT-6 Luna with reasoning off. Each of 36 held-out scenarios ran twice with a new NOOA session and the same frozen policy. There are 36 distinct scenarios, 72 runs and 92 turns per arm. These figures describe structured checks.

| Policy | First / 36 | Repeat / 36 | Clean passes / 72 | Passed both times / 36 | Runs with critical flags | Mean fee per run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A · original | 19 | 19 | 38 (52.8%) | 15 | 17 | 0.0221¢ |
| B · Astra-designed rules | 20 | 22 | 42 (58.3%) | 19 | 6 | 0.0320¢ |
| C · GEPA replacement | 23 | 23 | 46 (63.9%) | 21 | 9 | 0.0338¢ |
| D · Astra-designed rules plus supplement | 23 | 23 | 46 (63.9%) | 21 | 8 | 0.0350¢ |

**C versus B.** C gained eight runs, lost four and tied 60. The difference was +5.6 percentage points, with a paired 95% bootstrap interval from −4.2 to +16.7 points. Six scenarios favored C, four favored B and 26 tied when repeats were combined. The exact two-sided sign test gave p = 0.754. The evidence is too weak to establish that C will outperform B on new work. C cost 5.6% more per test run. C introduced five critical flags on previously unflagged runs and resolved two. D gained seven and lost three against B and introduced three critical flags while resolving one.

**What drove the gain.** B missed the live access check at the parcel locker in X05 and the age-tier lookup before asking for a child's age in X14. C passed both scenarios twice. Removing those scenarios after seeing the results leaves both B and C at 42/68. This is a sensitivity check. Over the full test, C reduced turns missing required reads from eight to three. Wrong decisions fell from 24 to 23 and evidence errors rose from 13 to 14. These counts overlap.

**Where it failed.** In X08 C offered confirmation when the user requested only a fee and time window. In X30 C wrongly asserted a ferry pass exclusion from an airport tram record. D passed the structured check on that same run while also misstating the exclusion in prose. In X10 and X25, B, C and D all failed both runs on cancelled bookings. In X10 they could explain the cancellation, yet still sent the app a positive action. The earlier [few-shot pilot](../dspy-nooa/pilot.md) explicitly illustrated cancellations, and its apparent improvement does not establish that GEPA learned this behavior.

**What GEPA contributed.** C evaluated 148 conversations, proposed eight revisions and validated seven candidates including the seed. The selected revision moved from five to seven validation passes out of 12. D evaluated 100 conversations, proposed five revisions and validated five candidates including the seed. The seed tied for best at seven passes with the same critical count and was retained. The test did not include C's seed as a separate arm, so we cannot isolate the benefit of search from Luna's initial writing on fresh cases.

**Cost.** Optimization and reflection used 614 calls at $0.086442. Testing used 708 calls at $0.088448. This study used 1,322 calls at $0.174890 in total. Shared estimated spend was $0.214118 against the $0.25 cap, including the earlier pilot and its unresolved Muse reservation. No other model was called for inference or optimization in this experiment. The available headroom could not cover a third complete panel.

**Next experiment.** Keep the seven native actions and test a narrow check for required lookups before clarification, then separately check that a cancelled booking cannot trigger a positive action. Preserve refusal before any unauthorized read. Use new scenarios for confirmation because these 36 are now known.

This is a separate experiment with fictional records, independent of Cinnamon Bench's published scores. We use the city agent and its four read-only views. The guided directory agent uses a different interface and is outside this test.

## Protocol

The primary comparison is C against B. Keep B as the default unless C gains clean passes on unseen tasks with no new critical failures and evidence of a repeatable advantage. Treat A and D as secondary. Retain all test outcomes, including invalid calls. Use the same frozen policies on a second complete panel if projected costs including the final request reserve fit the existing cap. Decide on the repeat using cost alone. Report the first panel separately.

| Arm | Tools | Instructions |
| --- | --- | --- |
| A | Native read and decide | Original NOOA agent |
| B | Native read and seven final actions | Released Luna shared rules and city glossary |
| C | Same as B | Fixed protocol, privacy and transaction restrictions, city glossary, and a GEPA-selected replacement for the decision guidance |
| D | Same as B | B verbatim followed by a separately optimized supplement |

B is the released `luna-off` route. The additional follow-up checklist from the earlier study was never enabled for that route. C still benefits from the shared tool descriptions, exact-evidence schemas, the source glossary and the host guardrails. The optimizer for C never receives B's decision list. The [request adapter](../../scripts/gepa_luna.py) changes the system message and final tool interface. NOOA continues to render history, restrict reads, execute tools and handle invalid batches. All calls use GPT-6 Luna with reasoning effort `none`, no sampling overrides, explicit caching without breakpoints, no storage and a 512-token output ceiling. Agent calls require native tools. Policy writing uses plain text on the same model.

### Fresh tasks

The scenarios are AI-authored simulations. Each partition has different business domains and independently written requests. All seven actions appear in each. No earlier benchmark conversations or model answers were used as demonstrations. We reviewed the test labels separately and checked reference replay through the host. Each scenario has a distinct group. Related decision types remain shared across domains, so generalization beyond these scenarios is uncertain.

| Partition | Scenarios | Turns | Use |
| --- | ---: | ---: | --- |
| [Training](train.jsonl) | 24 | 30 | Reflect on failures and screen proposals |
| [Validation](val.jsonl) | 12 | 15 | Track candidates and select one per arm |
| [Test](test.jsonl) | 36 | 46 | Run all four arms after both policies are frozen |

### Search

We use [DSPy GEPA](https://dspy.ai/current/api/optimizers/GEPA/overview/) with a custom instruction proposer. Luna first writes a seed for C and independently for D. A DSPy predictor runs one complete native conversation per example, records the trace and exposes only the structured result. The reflection call gets the fixed instructions for its own arm, tool definitions, previous candidate, synthetic training requests and structured feedback about actions, reads and citations. It receives no validation or test requests and no assistant prose.

A clean pass scores 1, a critical failure scores 0 and another failure scores 0.05. On the 12-case validation panel that small difference breaks pass-count ties in favor of fewer critical flags. GEPA uses Pareto selection with seed 714, four-example minibatches, no merging and accepts equal minibatch scores for validation. Approximate evaluation targets are 148 for C and 90 for D. GEPA finishes a batch before stopping. Additional spending stops apply at shared ledger totals of 10¢ for C and 13.7¢ for D. A selected seed remains a seed if no revision beats it.

### Evaluation

Test order is shuffled by scenario and then by arm within each scenario. Up to six workers serve requests concurrently with fewer near the spending limit. A task must pass every turn without critical flags. The [scorer](../../cinnamon_bench/cases.py) checks choices, required reads, exact evidence, access and a nonempty answer. It does not check the meaning of every sentence. A critical flag can indicate an unsupported citation or inappropriate action. No real transactions occur.

Report paired gains and losses and a two-sided exact sign test on each group's net change, excluding ties. Compute a descriptive 95% interval from 4,000 paired bootstrap draws of whole groups including repeats. A repeat measures variability on the same scenarios. The sample size remains 36. The fixed scenarios are a diagnostic challenge set and do not represent a random sample of customer traffic. Latencies include host overhead and budget waits.

## Reproduction

Use Python 3.12, NOOA 0.0.13, DSPy 3.5.1 and GEPA 0.1.4. From the repository root, check the panel locally and exercise the optimizer with a simulated provider.

```sh
uv sync --locked --extra providers
uv run --locked --extra providers python -m scripts.gepa_luna
uv run --locked --extra providers --with dspy==3.5.1 --with gepa==0.1.4 python -m pytest -q tests/test_gepa_luna.py tests/test_analyze_gepa.py
```

Only compilation requires DSPy. The [native runner](../../scripts/gepa_luna.py) calls the same request adapter for the optimizer and the exported test arms. A and B are verified against the original and revised wire payloads. C and D are verified to preserve B's tools, model and transport parameters.

### Billable commands

Configure `OPENAI_API_KEY` in the environment. Set `root` to the same private directory outside the checkout throughout a study, including any earlier runs sharing the cap. A different directory starts a different spending record. Never switch directories to bypass a hold. Give the directory mode 0700. Keep the traces, ledger and credentials private.

```sh
umask 077
uv run --locked --extra providers --with dspy==3.5.1 --with gepa==0.1.4 python -m scripts.gepa_luna --root "$root" --jobs 6 --stage compile --execute
uv run --locked --extra providers python -m scripts.gepa_luna --root "$root" --jobs 6 --stage test --execute
```

The study reserves the maximum before each request in the [shared meter](../../scripts/run_experiment.py). Assumed list prices are $0.10 per million input tokens and $0.50 per million output tokens. The hard cap on estimated list cost is $0.25 including prior spend, outstanding reservations and uncertainty holds. The last dispatch alone requires a $0.025256 reserve. Stop and reconcile incomplete trials before any further work. A second panel uses the test command with `--repeat 1` only if affordable. Provider sampling and load can change results.

When all workers have exited, regrade the private test traces and verify charges offline.

```sh
uv run --locked --extra providers python -m scripts.verify_gepa --root "$root"
```

## Run the exported instructions in NOOA

The [frozen policies](policies.json) contain the selected AI-generated instructions from GPT-6 Luna for C and D, their candidate hashes and validation scores. The [protocol fingerprints](protocol.json) record the data, host files and route used during the live comparison. Keep the generated instructions verbatim for reproduction. The [port](../../scripts/gepa_port.py) checks the reviewed file digest and needs no DSPy at runtime.

```python
from cinnamon_bench import agent
from scripts.gepa_port import bind

# supply a metered callback that returns the raw Luna assistant message
generate = bind("C", metered_luna_transport)
trace = agent.play(city_case, generate)
```

The caller owns model configuration and billing. Use the original Luna transport with reasoning disabled, the provided messages and tools, and the 512-token cap. The wrapper translates final actions for the original host. Avoid a second transformation of the tools or system message. The benchmark default remains unchanged.

## Independent checks

Rebuild the aggregate comparison from the [scored cases](runs.json) without access to provider accounts or the private ledger.

```sh
python -m scripts.analyze_gepa research/gepa-luna/runs.json
```

The [verification result](results.json) also contains per-arm diagnostic counts, charges by stage and total ledger spend in billionths of a US dollar. The private verifier checks host and data fingerprints, candidate identities, receipt sequences and token pricing for test runs, regrades the stored traces and compares the individual results to the exports. Only the selected instructions and structured measurements are included here. The private model replies and billing records remain outside the repository.

Three masked Codex reviews examined the first test panel's user-facing prose after the policies were frozen. Each reviewer saw 12 scenarios with the requests, synthetic reference answers, available records and four replies in independently shuffled order for each case. They did not see arm names, structured grades or tool actions. A single reviewer covered each scenario. The qualitative examples in the findings supplement the structured results. No scores were changed.
