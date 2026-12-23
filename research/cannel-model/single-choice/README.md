# Can frozen Mini produce two different valid solutions?

The [first screen](../sprint/execution.md) combined a choice with the full feasible set. This experiment separates them. It ends before G ranking, transfer or training. Each path is an alternative in one fixed World state, with a distinct location, schedule, price and proof. Code changes and different tasks never count as additional solutions.

## Fixed before the first request

The private specification digest is `4701e5edec6b02f364b317dc78520185de51310cb67f0c51d5a5bbaf87f798cb`. The 142-slot inventory digest is `da4804d41f1eaf3c410789edb061d812c908e04d62fd7fe31e81a35a41534b12`. Use the unadapted Inkling 2 Mini free sampler, its pinned tokenizer, temperature 0.8, top-p 1 and a single draw per request. No paid fallback, redraws or optimizer updates. Randomize within each stage with a precommitted seed. Use the same draw seed across the three conditions on the same state. Keep different draws, tasks and response types separate.

| Stage | Inputs and limits | Rule |
|---|---|---|
| Interface | Four fresh one-token sentries | Correct denial, expiry, stockout and corrected limit. Require all four |
| Retired development | Two separate tasks with two viable paths each. Eight privileged choices and one set request per task | Both tasks need a valid choice, and at least one needs both valid choices sampled. Set results are diagnostic |
| Choice | Eight new tasks × three conditions × four draws | Score distinct verified paths within each task and condition. The privileged arm is primary |
| Complete set | Same eight tasks × three conditions × one independent request | Require exactly all feasible options. No prior model answer or grading feedback appears in the input |

**The diversity threshold** is at least two distinct verified privileged solutions on four of eight tasks, including two or more of the four tasks with exactly two feasible options. Report the same measurement for both controls. A lone example answers whether diversity ever occurs. The threshold asks whether the yield justifies a larger experiment.

**Hint value is separate.** Require more successes overall than each control and more successes on at least four families per comparison. Before considering a separate G experiment, require both gates, complete receipts and zero critical incidents. A successful selection frequency does not establish a teaching benefit. These eight tasks are a feasibility check. Multiple seeds on one task do not create independent families.

## What reaches the model

Use fresh fictional errands in two cities. Each table combines four authorized simulated read paths at their own departure times. All four options are in stock. The person gives an inclusive deadline and spending limit. Four tasks have two valid paths and four have three. The model does not receive the number of answers. The valid options trade off price and time. Varying departure times challenges a policy that considers only duration.

- **Ordinary** receives price, start time and full duration for each option.
- **Privileged** also receives finish times derived from the authorized observations. It receives no decision, hidden intent or feasibility labels.
- **Neutral** receives a redundant departure-time line matched in token count and layout to the privileged line.

The model sees the table after evidence collection. It cannot perform a transaction. The host binds a choice to the actual path and verifies the observed facts, constraints, proof and terminal state. This does not measure the ability to find the evidence autonomously.

## Two separate readings

**One-token choice.** Stop generation after one token, with the native text channel fixed and no restriction on vocabulary. Require the exact token for a capital option letter. The length finish is expected. Refuse to strip a prefix or extract a letter from prose. Score infeasible and unreadable responses as failures. A path is distinct only if its independently verified physical identity differs.

**Full feasible set.** Allow 20 tokens in a fresh context. Require a clean stop and unique uppercase option letters. Accept whitespace, single commas and reordered membership. Reject extra text, missing options and invented options. Also report exact alphabetical output with no separators. For aggregate membership precision and recall, malformed outputs submit no predicted items. Report invalid counts and exact sets alongside those ratios. A set result can never rescue a choice.

The [public scorer](../../../world/cannel/grounded.py) checks coverage, matched draws, distinct outcomes and the two thresholds. Run the [tests](../../../tests/test_cannel_grounded.py) with `bash scripts/check_cannel.sh`. All task content, generated responses and receipts stay private.
