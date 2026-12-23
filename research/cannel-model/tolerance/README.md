# Before S8 · What changes with five cents and two minutes of flexibility?

**118 of Mini’s 123 route recommendations fall within the proposed allowance (95.9%).** This is a retrospective check of the [original S7 responses](https://github.com/elouafiqAli/cinnamon-bench/blob/113287437083a4a98963db60df8d4c635e7fc89c/research/cannel-model/constraint-matrix/execution.md). Mini received strict instructions in S7. There were no new model calls or weight updates.

## Two different questions

**Were the recommendations close enough?** Allow a route when its total cost is at most five cents above the stated target **and** its arrival is at most two minutes late. Both endpoints are inclusive. Of the 59 originally invalid choices, 54 now qualify. The five remaining choices exceed price by 161 or 165 cents in three cases and time by ten minutes in two.

**Would the same answers complete the task under the new rule?** Recheck every route, including those Mini did not select. Any acceptable route earns credit. X earns credit only when every route is outside the allowance. Of 69 refusals, 59 would now miss an available option. These were correct refusals under the instructions Mini saw.

| Scoring policy | Acceptable among 123 picks | Correct among 69 refusals | Overall | Impossible versions |
|---|---:|---:|---:|---:|
| Original limits | 64 | 69 | 133/192 | 128 |
| Allow 5¢ only | 100 | 36 | 136/192 | 48 |
| Allow 2 minutes only | 82 | 26 | 108/192 | 42 |
| Allow both | 118 | 10 | 128/192 | 12 |

At the revised limits, 180 versions have an acceptable choice and 123 have several. Of 12 genuinely impossible versions, Mini declined ten. Those 12 come from only four errands. The panel contains no price overruns from two through seven cents and no three-minute overruns. It cannot establish behavior at the new cutoffs.

The difference between 133 and 128 measures a change in scoring the same actions. To estimate performance under a flexible policy, give Mini that policy before it decides.

## Which Inkling model?

S7 used the hosted `thinkingmachines/Inkling-2-Mini:peft:65536:free` sampler with no Cannel adapter, worked examples or training updates. The [publisher describes Mini as instruction-tuned](https://huggingface.co/thinkingmachines/Inkling-2-Mini/blob/5703cc202c340ac1bfcaa761345d5fd4cfc1d21c/README.md). We use “frozen” to mean its weights were held fixed in our experiment. This is a baseline before Cannel training. We have no comparison to a pre-instruction-tuning checkpoint or a Cannel-trained model. The service exposed a model identifier without an immutable hosted weight digest.

## Earlier S8 design recommendation (superseded)

**Update from [S7.5](../outcome-evaluator/README.md).** The next representation experiment keeps strict limits in all three conditions. The historical allowance remains an optional offline sensitivity check. The following earlier proposal is retained for context.

For flexible errands, state the allowance explicitly in all three conditions. Preserve strict limits for hard deadlines and spending caps. Compute signed margins and pass/fail checks against the same authorized maximum in every condition.

Use fresh paired errands where a five-cent overrun is accepted and six cents is rejected, or two minutes is accepted and three minutes is rejected. Include within-target choices and larger violations. Recompute the entire feasible set, accept any eligible route, and balance feasible and impossible decisions. Compare the same frozen Mini with calculated arrivals, signed margins and explicit checks. Track preserved viable decisions, correct declines and how often flexibility was used. Any gain would measure the effect of supplied information. Learning requires a separate comparison after a training intervention.

## Reproduction

Run [rescore.py](https://github.com/elouafiqAli/cinnamon-bench/blob/research/cinnamon-world-v2/research/cannel-model/tolerance/rescore.py) with the original S7 replay ZIP. The script uses Python's standard library. The counts also matched a separate check against all 192 private response receipts and independent timetable answers.

```sh
python -B rescore.py cinnamon-mini-s7-matrix.zip
```
