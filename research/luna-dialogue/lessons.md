# DSPy engineering lessons from long NOOA conversations

**Keep checked Astra as the control. Train for the conversation and verify the action.** Our first two DSPy winners both increased validation reward while losing their starting policy’s only complete pass. In round two, the policy with the most complete passes and the policy with the most consistently helpful replies were different. A single average concealed both tradeoffs.

## Start with a decision the agent got wrong

In [P08](plans.jsonl), repeat 1, turn 8, the user needed to arrive **strictly before** last entry. Leaving at 17:03 and walking 17 minutes meant arriving exactly at the 17:20 cutoff.

| Setup | What the customer heard | Function delivered |
|---|---|---|
| H · Checked Astra | No, arrival equals the cutoff | `no_feasible_option` |
| N · MIPROv2 from R | No, arrival equals the cutoff | `give_result` |
| G · GEPA from R | Yes, followed by arithmetic showing equality | `give_result` |

N got the customer-facing explanation right and sent the wrong action. G also contradicted its own arithmetic. In the [architecture reader](architecture/README.md), compare H and N under **Decision replay → Right answer, wrong action**, then switch N to G.

Across all 11 setups, reviewers accepted the visible reply on 116 of 136 critical turns. On **69 turns** the only recorded failure was a positive action for a verified negative outcome and its associated critical flag. Those errors accounted for every critical flag in 58 conversations. Only **three** of those conversations passed every other requirement, including helpfulness. Fixing this class of action could address a large share of critical failures while leaving most incomplete conversations unresolved. These are [observed error counts](diagnosis.json). A future intervention could also change later replies.

## How the company instructions became a compiled NOOA policy

All live training, reflection and evaluation calls used GPT-6 Luna with low reasoning. The team had previously designed the Astra controls using Astra Ultra 6.3 in a coding harness. No weights changed.

1. **Establish the control.** B retained the earlier company rules. H added the evidence index, native check, inline checks and host enforcement. We compared new designs with H under those same controls.
2. **Explore two independent starting points.** Engineers wrote D to preserve conversational intent and S to test claims against fresh evidence. MIPROv2 rewrote D and chose an example. GEPA rewrote S using feedback from complete training conversations. These paths had different starting policies, so their difference mixes optimizer and design effects.
3. **Redesign from observed failures.** In training, Luna guessed a travel origin, recommended a walk that exceeded a deadline and refused a permitted request to prepare an order. Engineers wrote [R](revision.json) to distinguish missing user choices from retrievable facts and tie verified outcomes to named functions. R preserved earlier user and assistant messages. C tested the same text with the shorter history renderer.
4. **Search twice from exactly R.** The second searches ran independently. Neither used the other’s output. Each retained the earliest highest-scoring full validation block.

| Saved configuration | How it was selected | What NOOA received |
|---|---|---|
| [N · MIPROv2](search-N.json) | Seed 811, five writer proposals, 12 Optuna trials plus the starting block, 78 scored conversations | Proposal 3 combined with training excerpt 4, a four-turn example about resolving a booking and checking a walk |
| [G · GEPA](search-G.json) | Seed 953, four reflective proposals, two training conversations per reflection, 46 scored conversations including validation | Proposal 2 with no demonstration, explicitly separating journey time from compliance with a time limit |

Proposal and excerpt numbers above start at one. Both winners are at array index 2 in their respective validation records. The [writer reconstruction](../../scripts/luna_architecture_training.py) checks the instruction and example separately. That distinction matters because MIPROv2 can combine them from different sources.

Compilation saved the chosen behavior and history configuration. At dispatch, [the adapter](../../scripts/luna_dialogue.py) constructs the system message from the fixed contract, check protocol and selected behavior. The behavior replaces the earlier company instructions. NOOA still supplies the history, available tools, conditional evidence hint and final enforcement. [Reusing the saved policy](reproduce.md#reuse-a-compiled-policy-in-nooa) requires those runtime pieces. Copying the winning paragraph alone would change the experiment.

## Three decisions use different evidence

**Search.** Six eight-turn training situations supplied examples or reflective feedback. Six separate validation situations ranked candidates. The [live scorer](../../scripts/luna_dialogue.py) gave 100 for a clean turn, 98 for an actual recovery and zero for a critical turn. Other misses earned 10 points each for the correct decision, grounded evidence and required reads. Clarifications, resolutions, revisions and returns received double weight. The scorer rounded the weighted mean, then applied the following rule.

```python
if critical:
    units = min(39, round(0.4 * units))
elif not passed:
    units = min(94, units)
```

**Selection.** On three separate situations, the eight eligible challengers ranked by fewest critical conversations, most complete passes, highest summed reward, shorter system text and finally setup ID. None completed a whole situation. S and M had zero critical conversations. S [won the tie-break](selection-gate.md) by 236 points to 204.

**Fresh evaluation.** Twelve new scripted situations ran twice per setup with ten turns each. The [preselected comparison](outcome.json) failed. S and H each passed 2/24. The paired 95% interval for the pass difference was −12.5 to +12.5 percentage points. S reduced critical conversations from 11 to 10 but lost 14 turns that passed both the grader and the masked review.

| Setup | Complete / 24 | Critical / 24 ↓ | All replies helpful / 24 | Asked and resolved / 24 | Successful returns / 30 |
|---|---:|---:|---:|---:|---:|
| H · Checked Astra | 2 | 11 | 8 | 17 | 15 |
| S · Selected challenger | 2 | 10 | 8 | 12 | 17 |
| R · Common engineering seed | 1 | 7 | 7 | 16 | 20 |
| N · MIPROv2 | 4 | 9 | 7 | 14 | 23 |
| G · GEPA | 1 | 7 | 11 | 18 | 24 |

**Compare each child with its own parent.** Relative to R, N gained three complete passes and added two critical conversations. G tied R on both counts while gaining four conversations with ten helpful replies. N asked all 24 needed questions and 16 unnecessary ones. Counting successful follow-through reveals a different result from counting questions.

The [paired results](metrics.json) are exploratory outside S versus H. Both repeats share one situation. The users followed fixed scripts and the [masked reviewers](review.md) were agents. Even the identical starting R scored 64.17 and 37.50 across the two searches. Repeat the incumbent and finalists equally before trusting small validation gains.

## What to test next

The following combination is a proposal. The four completed searches optimized whole instructions.

1. **Validate the outcome before choosing the function.** Use current records to check the observed value, limit, units and comparator. Exercise strict and inclusive limits, missing evidence and cancellation. Derive the terminal action from the verified result. Start with R under the existing rules and measure this change alone.
2. **Separate memory from lookup routing.** Track the current person, active task, continued constraints and unresolved choices. In the original short renderer, “Earlier user requests in order” matched the risk keyword “order”. The [replay audit](architecture/README.md#cases-to-inspect-in-the-private-reader) found 156 native checks where that wrapper supplied the only matching term. Test a renderer that keeps historical context separate from the current request. Measure missed safeguards as well as calls and latency.
3. **Optimize complementary skills.** Test GEPA on intent and clarification, then MIPROv2 on evidence selection and reply examples. Run each change independently and together under the same tools, budget and cases. Include matched examples where the missing detail is sometimes a user preference and sometimes a fact available through a second lookup, as in [V08](visits.jsonl), turn 3.
4. **Gate the next score before live search.** Calibrate critical labels on development cases. The [offline priority score](../../scripts/luna_dialogue_alignment.py) for a block of six sums the following value per conversation.

```python
score = 4207 * (not critical) + 601 * passed + units
```

With units in 0–100, one complete pass outweighs all 600 possible dense points. One fewer critical conversation outweighs the six possible pass bonuses plus all dense points. The [tests](../../tests/test_luna_dialogue_report.py) verify these bounds. Recompute the coefficients for other block sizes and update the optimizer scale and replay checks before use. This score has **not** been tested in live optimization.

Freeze a new selection panel and a fresh test panel before running the next comparison. Keep the original [promotion criteria](protocol.md), report errors and helpfulness separately, and reserve these published cases for regression testing.
