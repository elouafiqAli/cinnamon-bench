# Can GEPA replace the handwritten Luna decision list?

This is a separate experiment with fictional records, independent of Cinnamon Bench's published scores. We use the city agent and its four read-only views. The guided directory agent uses a different interface and is outside this test.

## Protocol

The primary comparison is C against B. Keep B as the default unless C gains clean passes on unseen tasks with no new critical failures and evidence of a repeatable advantage. Treat A and D as secondary. Retain all test outcomes, including invalid calls. Use the same frozen policies on a second complete panel if projected costs including the final request reserve fit the existing cap. Decide on the repeat using cost alone. Report the first panel separately.

| Arm | Tools | Instructions |
| --- | --- | --- |
| A | Native read and decide | Original NOOA agent |
| B | Native read and seven final actions | Released Luna shared rules and city glossary |
| C | Same as B | Fixed protocol, privacy and transaction restrictions, city glossary, and a GEPA-selected replacement for the decision guidance |
| D | Same as B | B verbatim followed by a separately optimized supplement |

B is the released `luna-off` route. The additional follow-up checklist from the earlier study was never enabled for that route. C still benefits from human-written tool descriptions, exact-evidence schemas, the source glossary and the host guardrails. The optimizer for C never receives B's decision list. The [request adapter](../../scripts/gepa_luna.py) changes the system message and final tool interface. NOOA continues to render history, restrict reads, execute tools and handle invalid batches. All calls use GPT-6 Luna with reasoning effort `none`, no sampling overrides, explicit caching without breakpoints, no storage and a 512-token output ceiling. Agent calls require native tools. Policy writing uses plain text on the same model.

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
