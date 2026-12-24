# Cannel model development

**Build an Inkling 2 model that Cannel can improve, operate and recover independently for `cannel-app`.** Cinnamon World supplies the tasks, tools and observable outcomes. The deliverable is a versioned model release with its training recipe, verified weights, inference runtime and recovery evidence.

[Frozen Mini sprint](sprint/README.md) · [World qualification](world-gate/README.md) · [Model roadmap](ROADMAP.md) · [First engineering result](results.md) · [Inkling 2 rights and portability](inkling.md) · [Cost per safe completion](cost.md)

## Before training

**[S14 · Independent timely prices](feasibility/execution.md) missed the gate with 34/48 complete errands against 44 required.** Frozen Mini switched correctly in 288/288 matched comparisons and made 864/864 valid choices. On impossible tables it declined 264/288 times. Every error selected the first displayed route. The S13 shortcut completed no matched four-case group. [Aggregate results](feasibility/results.json)

**[S13 · Generalization with a late route first](late-first/execution.md) passed both placement tests.** Grouping timely routes in the middle or at the end raised correct refusals from 182/192 to 189/192 and 191/192. Mini preserved all 576 valid choices. A simple rule ignoring the selected route’s price could also solve every S13 table. Vary the identity and number of valid routes before drawing conclusions about general reasoning. [Aggregate results](late-first/results.json)

**[S12 · Grouping the timely routes](adjacency/execution.md) passed both gates.** With the same timely route first, putting the other timely route second raised correct refusals from 118/144 to 142/144. Mini preserved 144/144 valid choices. Seventeen fresh errands improved and none worsened. Both remaining errors selected a first row one cent over budget. Keep strict host checks in place. [Aggregate results](adjacency/results.json)

**[S11 · Single swaps](transposition/execution.md) did not meet the replication threshold.** The invalid earliest route was chosen 6/72 times when first and 0/72 after exchanging it with the other timely route. Three errands accounted for the difference. Correct declines improved by only two. All 14 errors across the full panel occurred with the two timely rows separated, an exploratory pattern for a fresh test. [Aggregate results](transposition/results.json)

**[S10 · Position and option letters](position/execution.md) replicated the order effect on fresh errands.** On impossible requests, frozen Mini chose the earliest over-budget route 10/48 times when first and 0/144 when later. All 11 errors selected the first row despite a failed budget check. Mini retained 192/192 valid choices. Only 5/12 errands passed every rotation. [Aggregate results](position/results.json)

**[S9 · Matched price swaps](price-swap/execution.md) tested whether Mini combines time and budget on the same route.** With two passes per constraint held fixed, explicit checks yielded 24/24 correct route switches and 42/48 correct declines. Mini completed 20/24 errands, below the 22/24 criterion. All six errors picked the first displayed route when it also arrived earliest. This exploratory pattern needs a controlled order test. [Aggregate results](price-swap/results.json)

**[S8 · Separate time and budget checks](representation/execution.md) recovered 18 missed declines without losing any valid choices.** On 64 matched Cinnamon World tables, frozen Mini chose every valid route in all three formats. It declined 13/32 impossible cases with arrivals, 19/32 with signed margins and 31/32 with explicit checks. The remaining recommendation was one minute late. Keep host enforcement and hold training and G ranking. [Aggregate results](representation/results.json)

**The [S7.5 outcome evaluator](outcome-evaluator/README.md) passed offline verification.** It preserves all 192 S7 decisions and separates practical usefulness from permission. Scripted World checks cover clarification, stale evidence, refusal and person-only handoffs. S8 used strict limits and reserved flexible scoring for offline analysis.

**The [S7 constraint matrix](constraint-matrix/execution.md) tested one-cent and one-minute changes on the same errands.** Frozen Mini chose every valid route correctly, but declined only 69 of 128 impossible requests. On 49 of 59 errors it chose a different route that had always been invalid. The host must still enforce both limits.

**The [matched over-budget test](over-budget/execution.md) found fewer correct refusals when the expensive route arrived early.** Only three of seven lost refusals turned into that route. Four became affordable late choices. The effect varied across errands, and the host still needs to enforce both limits.

**The [timing diagnostic](timing-diagnostic/execution.md) isolated a remaining failure on impossible requests.** Providing calculated arrivals improved both route selection and abstention against ordinary and length-matched neutral inputs. With arrivals visible, Mini selected every feasible route correctly, yet sometimes recommended an early route that exceeded the budget. The host must still check both limits.

**The [worked-example experiment](worked-transfer/execution.md) found no transfer gain.** All four conditions solved the same invariant family. Choosing between the cheaper and faster demonstrations could not improve the paired score. G ranking and training remain on hold.

The earlier [deliberate second-choice test](second-choice/execution.md) established that Mini can supply alternatives with arrival times provided. The worked-example test asked whether those alternatives help with new errands when the target arrival times are withheld.

The earlier [single-choice result](single-choice/execution.md) measured spontaneous diversity and complete-set reasoning separately. It exposed the price shortcut that the new check addresses.

**World passed a bounded engineering test. Training remains on hold.** All nine expected outcomes matched and ten faulty attempts were rejected. A deadline-only rule could still guess five of six action labels correctly. The [qualification report](world-gate/README.md) explains why evidence, matched interventions and a useful choice among successful demonstrations matter.

**Frozen experiment** · The [sprint](sprint/README.md) separates the value of a successful example from the value of ranking examples by how easily Mini can follow them. Its [asset register](sprint/assets.md) starts with one independently verified World block. The [execution record](sprint/execution.md) documents the simulator tests and scoring interface. A separate proposed conversation panel covers when to remember, ask, act and stop.

## What works today

A simulated resident needs to collect a telescope kit and get home by 16:40. A single train cancellation changes the correct answer. The [World host](../../world/v2/host.py) withholds the difference until the trip lookup. Both scripted conversations passed the verifier and the published Inkling 2 Mini tokenizer reproduced the expected assistant boundaries.

| Question | Current evidence |
|---|---|
| Can the pipeline separate model decisions from tool observations? | Yes on this pair. The tokenizer identified three assistant spans per conversation, including two parallel reads in one span. |
| Does Mini finish the task? | Unmeasured on this public fixture. The actions came from a script. No model weights were loaded. |
| Does Pedagogical RL improve the student? | Unmeasured. The first trained comparison isolates the effect of rewarding demonstrations the student can follow. |
| Can Cannel afford to run the model? | The [comparison code](../../world/cannel/economics.py) is tested. It needs measured costs, traffic volumes, latency limits and competing model results. |
| Can Cannel operate without the training provider? | Public Mini weights and a documented adapter export route exist. Rights for the chosen route, disconnected inference and independent training recovery still need proof. |

## First end-to-end model result to earn

Run frozen Mini on a **fresh** pair. The same initial request should lead to the same appropriate lookup. A changed observation should lead to different, correctly supported decisions. Score both sides together. A guessed answer, stale evidence, unauthorized action or needless question fails the pair. Verify that the same serving stack can also score a forced, nonpreferred token before spending on a teacher update.

The first trained result is a measurable gain on unfamiliar pairs at a fixed student training budget. The [roadmap](ROADMAP.md) separates that result from the comparison against the strongest model Cannel could otherwise run.

## Reproduce the checks

From the Cinnamon Bench checkout with Python 3.12, run the standalone checks without credentials or external data.

```sh
bash scripts/check_cannel.sh
```

[Reproduce the tokenizer measurement](results.md#reproduce-the-token-counts) to check the actual Mini files. The tests above check the local transcript digest and exercise failure handling. They do not load the tokenizer.

This subproject starts with a new fictional World task. Its public example is for engineering only. No benchmark replies, private histories, evaluation keys or model weights are used by these checks.
