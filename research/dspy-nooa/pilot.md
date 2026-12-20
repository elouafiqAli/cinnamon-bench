# Luna made fewer mistakes on cancelled bookings

**Keep the current errand prompt. Test the compiled city prompt on fresh cases.** With reasoning off, GPT-6 Luna passed 11 of 14 tasks with the DSPy examples and 9 with the baseline. The candidate gained four city tasks, lost one city task and lost one errand. All three critical errors in the baseline involved cancelled bookings. None recurred with the examples.

[Method and reproduction](README.md) · [Aggregate results](luna-pilot.json) · [Prompts](policies.json)

## Paired pilot

| Measure | Released instructions, rerun | With compiled examples |
| --- | ---: | ---: |
| City tasks passed | 4/8 | 7/8 |
| Guided errands passed | 5/6 | 4/6 |
| Total tasks passed | 9/14 | 11/14 |
| Turns passed | 31/38 | 35/38 |
| Turns with a critical flag | 3 | 0 |
| Turns missing a required read | 3 | 2 |
| Turns with a wrong decision | 5 | 1 |
| Turns with wrong evidence | 2 | 2 |
| Model calls | 74 | 75 |
| Median city turn | 1.458 s | 1.422 s |
| Median errand turn | 1.591 s | 1.812 s |
| Estimated list cost | $0.0101408 | $0.0114076 |

A single failed turn fails the conversation. The error counts can overlap. Total estimated fees increased 12.5%. The average fee per passing task, counting all attempts, went from 0.113¢ to 0.104¢. There was no separate model grader.

## What changed

- **Cancelled bookings.** On `T38`, `CHI-M73` and `PHL-M73`, the baseline sent a recommendation or a management action after reading a cancelled booking. The candidate correctly marked all three unavailable. The city examples explicitly covered this pattern. These cases are closely related, so the three gains provide limited evidence of transfer to other decisions.
- **Checking before asking.** For the same group reservation in two cities, both arms asked for the missing detail. The compiled prompt gained `CHI-M71` by reading availability first but lost `PHL-M71` by skipping that read. It also restored the first reservation lookup in `PHL-M73`. That task still needed the corrected cancellation action to pass.
- **Address-only follow-up.** The candidate lost `PHL-L2A`. It retrieved the cafe directory and also cited a nearby ranking. The grader requires just the address record. This was the very distinction the new example tried to teach.
- **Changing time limits.** Both missed `CHI-L6B`. The candidate repaired a trip lookup on turn two but asked for clarification instead of applying the extra minute on turn three. Both arms passed 16 of 18 errand turns. Their errors landed in different conversations.

## A narrower candidate for NOOA

For a follow-up experiment, use the compiled city examples and leave errands unchanged. The native adapter accepts a policy for either domain independently. This snippet prepares the option without sending a request.

```python
from cinnamon_bench import experiment
from scripts.dspy_nooa import provider

reviewed = provider().ROUTES["luna-off+dspy"].policy
city_only = experiment.Policy(city=reviewed.city)
```

Pass `policy=city_only` to `experiment.payload` or `experiment.generate` for `luna-off`. The [wire test](../../tests/test_policy_host.py) checks that the errand request remains byte-for-byte equivalent to the baseline. Give this candidate its own ledger identity before a paid comparison. The live pilot above evaluated both additions together.

## Scope and cost

The two Luna arms used `gpt-6-luna`, reasoning effort `none`, required native calls and a 512-token output cap. Each ran once on the same 14 tasks. We ran the baseline before the candidate at each stage, with one probe worker and up to three pilot workers. Provider load and run order can affect latency and outcomes. The [paired report](../../scripts/compare_policies.py) rechecked all 76 turns against the frozen records. No private answer text or credentials are included.

**Muse Ember 1.1** returned HTTP 402 on the first baseline request. No usage or comparable result was available. The meter kept the full $0.0176792 reservation. The two Luna arms accounted for $0.0215484 across 149 settled calls. Including the unresolved reserve gives **$0.0392276 against a $0.25 cap**. This is a conservative accounting estimate. The provider invoice may differ.

The cases were selected for diagnosis after inspecting previously published failures. The examples and tasks share patterns. The observed change is a pilot result on reused cases, with no blind text review or estimate of performance on unseen tasks. The benchmark defaults and published scores remain unchanged.
