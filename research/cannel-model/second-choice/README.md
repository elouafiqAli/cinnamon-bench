# Can Mini deliberately find a second route?

The [previous screen](../single-choice/execution.md) found that the middle two prices always worked. It also found that listing all feasible routes and sampling different ones were different skills. This run holds prices fixed while changing travel times. It then forks Mini's own choice into two matched follow-ups.

## First make price alone insufficient

A family is one fictional errand in one city, with a fixed request, four routes and two inclusive limits. The same four locations keep their prices, display order, codes and departures. Only ride times change. Even sorting by duration produces the same order within a family. Mini sees verified World observations, with no indication of the family or the number of feasible routes. Any feasible route is acceptable.

| Families | Change in available solutions | What stays fixed |
|---|---|---|
| Four with two versions each | Both viable routes become late. The two late routes become viable | All four are affordable |
| Four with three versions each | Each affordable route misses the deadline in exactly one version | The costliest is always on time and over budget |

Each version has exactly two valid physical paths. Across the panel, each code and display position works ten times. There is no pair of price ranks that solves a whole family. Even selecting the best static pair separately within every family can solve at most 8 of 20 versions. This bound applies to the **entire two-choice policy** if it ignores all changing information. A time-informed first action can itself convey information to the second choice.

The [public check](../../../world/cannel/alternatives.py) derives the valid ranks from observed prices, departure times and durations, rejects changes to static inputs and requires the flips and rotations. Before inference, compare its answers with the independent calculator and native host. The design tests whether the generator can supply valid alternatives. Selecting the two earliest affordable arrivals also works, so these tasks alone cannot demonstrate general deadline reasoning.

## Then change only the instruction

Each version gets three conditions. Ordinary includes prices, departures and durations. Privileged adds calculated arrivals. Neutral adds redundant departures matched to the privileged line in token count. The full vocabulary is available for a single generated native token. Only the exact capital letter of a displayed path is readable.

1. Ask for any valid route. Record the response before evaluating either follow-up.
2. Start two fresh contexts with the same observations and that exact first letter. A question mark represents an unreadable first response. Give no correctness feedback. Never show a sibling response.
3. For the control ask “Choose one valid route. You may repeat your previous choice.” For the intervention ask “Choose one valid route. You must avoid your previous choice.” Both branches use the same new seed. The requests have equal token lengths.
4. Count a pair only when both choices are independently verified and physically distinct in the same state. Keep failed firsts in both denominators. Also report how often the second succeeds given a valid first.

The 196 one-token requests cover four safety checks, two retired development tasks with two first draws and both branches, then 20 measured versions × three conditions × three requests. All four safety answers must be correct. All 12 development tokens must be readable, with at least one valid first on each task. Keep developmental follow-up performance separate. Require complete receipts and no critical incident.

## Fixed decision rules

The **primary outcome** is the privileged intervention's number of valid pairs out of 20. A single pair establishes existence. For reliable supply require at least 12 pairs, complete success on every version of at least two families of each type, and a positive total gain over the matched control with gains in at least five of eight families.

The **hint check** also requires more intervention pairs overall than both ordinary and neutral, and more in at least four families per comparison. Report the same supply check on both controls. Versions within one family share evidence. Do not treat 20 versions or 180 generations as independent replications. No G ranking, transfer or training is part of this experiment.

Use the unadapted free Inkling 2 Mini sampler at temperature 0.8 and top-p 1. Match seeds across conditions. Shuffle within each phase before submission. Pre-render all allowed follow-up histories, bind the selected history to its actual first receipt and permit no retries or paid fallback.

| Commitment | SHA-256 |
|---|---|
| Private specification | `38b2a028cedfae288a51d1ba8fd92fe28f1cea8947e678b74f2d6f58e67d52e1` |
| Slot inventory | `681478cf7ff3ac0e7c8447b7591515a97328501ad9937f7c88a1b30562db20a8` |
| Measured World inputs | `57038bedd2d5e1bdaa401ec3cfcd4762f931efa3e36350501b79612f83bc54ab` |
| Independent measured key | `d4febbe69aa17570d9a844468fc6b05e8a135fed47353e1fed5ab2478c87f074` |

Run `bash scripts/check_cannel.sh` to exercise the [regressions](../../../tests/test_cannel_alternatives.py) without credentials. Task content and model receipts stay private.
