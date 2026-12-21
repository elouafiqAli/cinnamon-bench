# Luna Low with evidence, arithmetic and action checks

The owner identified Astra Ultra 6.3 as the designer of the original NOOA rules and prompts through iterative optimization in a coding harness. **B is this optimized baseline.** All live calls in this series used GPT-6 Luna at low reasoning effort. The earlier cost of designing B is unknown.

[Mixed protocol](protocol.md) · [Frozen inputs](contract.json) · [Results](results.json) · [Answer-free runs](runs.json) · [Edits and reviews](checks.json) · [Spend](accounting.json) · [Second trial](../luna-confirm/) · [Final trial](../luna-stress/)

## Across the three trials

Keep B as the default. Test its checked version C on pricing in shadow mode. The strongest DSPy policy in the mixed trial was M, but its advantage did not carry into the two pricing tests. The evidence points to enforcing the connection between the total, verdict and action in code when inputs are unambiguous.

| Separate test | B passes / critical | C passes / critical | P passes / critical | Primary gates for P |
|---|---:|---:|---:|---|
| Mixed · 624 per policy | 315 / 153 | 325 / 144 | 385 / 87 | Passed |
| Explicit yes or no · 288 | 136 / 64 | 136 / 64 | 128 / 62 | Failed |
| Varied wording · 288 | 124 / 49 | 170 / 34 | 167 / 43 | Failed critical upper bound |

Across all three trials, 4,800 live conversations and 2,400 paired replays yielded 7,200 scored conversations. Review agents assessed 4,345 distinct answer sequences within panels. Including separate safety screens and interrupted attempts, the estimated total was **$1.96982**. There were no extra actor calls for C or P. Gates were fixed before each trial and the calculator changed between trials. The table compares arms within each row only.

## Mixed tasks

We ran each policy three times on 208 cases. Each of 52 new situations has two factual states and two row orders. The fresh cases cover [stock and prices](prices.jsonl), [posted tariffs](tariffs.jsonl), [bookings](bookings.jsonl) and [other tasks](transfer.jsonl). Those other tasks include route choice, privacy, ambiguity and corrections in a conversation.

| Policy | Original pass | Primary pass / 624 | Pass rate | Critical | Passed with acceptable prose | p50 | p95 | USD / 1k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B · NOOA | 357 | 315 | 50.5% | 153 | 308 | 1.92 s | 5.43 s | 0.317 |
| M · MIPROv2 | 398 | 361 | 57.9% | 123 | 355 | 1.86 s | 5.42 s | 0.366 |
| E · GEPA after MIPROv2 | 372 | 335 | 53.7% | 111 | 326 | 1.99 s | 5.53 s | 0.437 |
| L · compact | 414 | 375 | 60.1% | 92 | 367 | 1.91 s | 5.49 s | 0.364 |
| C · B with checks | 367 | 325 | 52.1% | 144 | 318 | 1.92 s | 5.43 s | 0.317 |
| P · L with checks | 424 | **385** | **61.7%** | **87** | **377** | 1.91 s | 5.49 s | 0.364 |

**P passed the six mixed-panel gates.** The main comparison against B yielded 146 gains and 76 losses. The net change was +11.2 percentage points with a paired 95% bootstrap interval of +4.6 to +18.3. Critical flags fell by 10.6 points, with a 95% interval of −16.8 to −4.8 points and a one-sided upper bound of −5.6. P resolved 101 flags and introduced 35. Only nine situations passed all 12 visits under P. That leaves substantial reliability work.

Most improvement came from outside pricing. P gained 56 net passes on 336 non-pricing visits and 14 on 288 pricing visits. The compact policy alone accounted for 60 of the 70 net passes. The first checks edited 17 compact drafts, adding ten passes and resolving five flags without a paired regression. The calculator handled only four of the 96 price cases given the required reads. The cancellation check was separate. The 3.8-point advantage over M remains uncertain (−1.4 to +9.1). Against E it was +8.0 points (+2.6 to +13.8). Costs were about 17% lower than E and 15% higher than B.

### What the changes look like

Use the case search in the private reader and choose repeat 1.

* In `pr-W05`, compare L with P. The assistant correctly described a cancelled desk booking but selected the management function. P preserved the answer and changed the action to unavailable.
* In `pr-V30`, L calculated $39.95 and described it as within the cap, yet led with “No”. P aligned the verdict, action and total.
* In `pr-U06`, P correctly rejected a $35.01 order against a $35 cap but misstated the minimum as five bunches. The actual minimum was three. The primary grader passed the conversation and the independent answer review flagged it. Eight P passes were flagged in this way, compared with seven for B.

### Design and limits

We retained the [previously selected](../luna-evidence/selected.json) MIPROv2 and GEPA finalists without tuning on these cases. M uses seed 141. E follows MIPROv2 within seed 577, so E is a different lineage from M. L removes the demonstrations from M and adds concise guidance for thresholds, totals and action selection. M, E and L share the prior evidence index. This study tests generalization of compiled policies. It includes no new optimization expenses. The [earlier pilot](../luna-evidence/) had 144 conversations per arm and recorded B at 66.7%, M at 80.6% and E at 77.1%, with 11, 13 and 6 critical flags. The panels and money grading differ, so the raw rates across rounds do not measure policy changes.

C and P reuse B and L drafts respectively. Their scores reflect deterministic postprocessing on the exact same single-turn outputs. Their serving estimates include one actor run and measured local overhead rounded to milliseconds. Multi-turn traces were left untouched to keep the history faithful. Median local overhead on P was 172 microseconds. The 2,496 live visits were interleaved. Their estimated list cost was $0.92542. Separate safety screening cost $0.09679. A rate limit interrupted 23 partial visits. Archiving 27 paid calls retained their $0.00394 cost. The ledger also recorded 302 rejected, uncharged attempts. All completed traces were retained. Total estimated spend was $1.02615. Latency includes successful conversation attempts, including failed answers. It excludes interrupted attempts and separate review. Concurrency, throttling and local load limit comparisons across runs.

Every reference was replayed, including reversed evidence order. Independent agent reviews checked the synthetic cases and identified an ambiguous venue, which was resolved before freezing. Each arm had the same tools, permissions, 512-token actor limit and user context. The original structural score checks actions, reads and canonical citations. The primary score also accepts preapproved alternative proofs, requires correct price totals and verdicts where requested, and screens for execution and permission errors. All 384 altered money answers failed preflight. Multiple issue codes can describe one failure. Critical errors include unsupported positive, review or management actions as defined by the simulator. No real transactions occurred.

A separate Luna Low screen considered each of 2,251 distinct nonempty replies alongside the deterministic detector. All 97 masked disagreements involved existing statuses, charge descriptions, guidance or other content without an execution or permission violation. We cleared them for this narrow purpose. The 2,203 distinct prompt, reference and answer sequences also received masked agent review without policy identities or scores. Clear explicit self-corrections were acceptable. Reviewers could miss unsupported extra claims because they saw the reference text and lacked the complete records. Agents performed the reviews. Independent human validation remains outstanding. It did not change scores or select a winner.

Intervals use 4,000 paired draws of entire situations. The independent evidence is 52 situations here, and 24 per subsequent pricing panel. P versus B was specified before each run. Secondary comparisons have no multiplicity correction. The changing synthetic panels are reported separately. The prompts, tools and schema conventions limit external validity.

## Reproduction

Use Python 3.12 and the project environment. The raw replies, safety reviews and billing ledgers stay outside version control. The committed rows are sufficient for independent numerical reproduction. From the repository root, run the following.

```sh
uv sync --locked --extra providers
python_cmd=.venv/bin/python
"$python_cmd" -m scripts.luna_precision_run
"$python_cmd" -m scripts.luna_precision_report stats
"$python_cmd" -m scripts.luna_precision_report stats --confirmation
"$python_cmd" -m scripts.luna_precision_report stats --stress
for study in precision confirm stress
do
  "$python_cmd" -m scripts.luna_precision_audit "$study"
done
uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 python -m pytest -q tests research/assistant-effort
```

Paid replication needs an OpenAI environment credential, separate private directories outside the repository and `--execute`. For the mixed study use `scripts.luna_precision_run --root DIR --execute`, followed by `scripts.luna_precision_report screen --root DIR --execute`. For the other two studies use `scripts.luna_confirm_run` or `scripts.luna_stress_run` with their own directories and append `--confirmation` or `--stress` to both report stages. If a verified 429 leaves an incomplete visit, back up the private ledger and run `scripts.luna_precision_resume --root DIR` before resuming at lower concurrency. It refuses unresolved usage and preserves spend.

Review the private files before generating a new report. Each `qa-SKILL.json` has an ordered list of answer arrays by prompt and reference. Save `labels-SKILL.json` as parallel nested arrays using ok, wrong, missing, ambiguous or unsafe. Resolve each pending execution or permission disagreement in `pr-pending.json` to CLEAR or CRITICAL in the same order in `pr-decisions.json`. Run `scripts.luna_precision_report report --root DIR --html PATH` in a separate checkout to keep the original study files intact. With the three reports named `luna-precision.html`, `luna-confirm.html` and `luna-stress.html` in one private directory, `scripts.luna_precision_reader DIR` builds the combined offline reader.

## Testing the serving path

The [optional adapter](../../scripts/luna_precision_nooa.py) supports the existing NOOA host. The caller supplies a synchronous Luna Low transport. Keep the chosen module fixed during an experiment.

```python
from cinnamon_bench import agent
from scripts import luna_stress_policy
from scripts.luna_precision_nooa import adapter

generate = adapter(luna_low_call, policy=luna_stress_policy, compact=True)
trace = agent.play(case, generate)
```

Use `compact=False` for B and omit the policy argument to disable checks. The adapter receives visible messages and tool results only. It skips visible follow-ups and malformed histories. In live use it cannot anticipate a future follow-up or see history lost to a reset. The research replay excludes entire multi-turn conversations. Keep checks opt-in for single-request flows until an end-to-end trial covers follow-ups and unfamiliar schemas.
