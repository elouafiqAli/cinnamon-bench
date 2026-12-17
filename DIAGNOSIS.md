# Why did Haiku miss the pickup?

[Cinnamon Bench](README.md) · [Compare revisions](EXPERIMENT.md#what-changed-for-haiku) · [Scoring rules](https://elouafiqali.github.io/cinnamon-bench/#methods/grading) · [Check the counts](#reproduce-the-counts)

> Someone else just took one. Recheck the count. Can I still get both rolls?

On [turn three at a Chicago bakery](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L1B/haiku/meta-ember), both assistants check stock again, cite the same record and explain that only one roll remains. Their instructions to the app differ.

| Assistant | Action sent to the app | What it means |
|---|---|---|
| Claude Haiku 5.5 | `review` | The order is possible and awaits the customer’s confirmation. |
| Muse Ember 1.1 | `unavailable` | The bakery cannot fill the order for two. |

Only Ember passes. A reader comparing the words alone would miss this difference.

This pattern repeats across the **12 guided turns where the requested plan cannot work**. Each of Haiku’s 12 written replies explains the shortfall. Yet the app receives `recommend` nine times and `review` three times. Ember chooses `unavailable` on 11 of 12. Its one miss is [a bike repair detour, turn 2](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L6B/haiku/meta-ember). Both assistants say 13 minutes exceeds the 12-minute limit and send `recommend`.

## Where did the two assistants disagree?

These are the **0.4.0 public runs** with [direct Anthropic Haiku and minimal-effort Ember](PROVIDERS.md). The [city study](DATA.md) gives the assistant prepared views. The [guided errands](NEIGHBORHOODS.md) ask it to choose tools and branches. A turn needs the correct action, required lookups and exact supporting record IDs. A conversation needs every turn to pass. Each row pairs the assistants on the same scripts.

| Unit | Both passed | Only Haiku passed | Only Ember passed | Neither passed |
|---|---:|---:|---:|---:|
| 160 city conversations | 53 | 3 | 63 | 41 |
| 433 city turns | 277 | 13 | 98 | 45 |
| 24 guided conversations | 7 | 0 | 16 | 1 |
| 72 guided turns | 53 | 0 | 18 | 1 |

## Which check failed?

Count each turn once. First set aside attempts with no valid decision, then turns missing a required lookup. For the remaining turns compare the action and the set of cited IDs to the key. Extra permitted reads are allowed. Extra citations fail the check.

| Turn outcome | City Haiku | City Ember | Guided Haiku | Guided Ember |
|---|---:|---:|---:|---:|
| Passed | 290 | 375 | 53 | 71 |
| No valid decision | 6 | 1 | 1 | 0 |
| Missed a required lookup | 10 | 0 | 0 | 0 |
| Wrong action only | 40 | 20 | 11 | 1 |
| Wrong evidence only | 67 | 30 | 4 | 0 |
| Wrong action and evidence | 20 | 7 | 3 | 0 |

**The city results also show a gap on infeasible plans.** Haiku chose `unavailable` on 10 of 54 such turns and Ember on 40. The roles reverse on [the Philadelphia deadline, turn 3](https://elouafiqali.github.io/cinnamon-bench/#conversations/PHL-M52/haiku/meta-ember). Both say the bus would be a minute late. Only Haiku sends `unavailable`.

**Most evidence-only misses included every required ID and added more.** This accounts for 63 of Haiku’s 67 city misses in that category and 29 of Ember’s 30. Neither model cited an ID outside its own current results in either study. On [the library comparison, turn 1](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-M41/haiku/meta-ember), both correctly identify the closer library and cite both distances. The key accepts only the winner. On turn 3 the traveler requests its address *and* distance. Haiku gives both, but only refreshes the address. Ember reads and cites both records.

**A missing fact has a different rule.** When the directory lacks an accessibility field, [both assistants say the entrance is unverified, turn 2](https://elouafiqali.github.io/cinnamon-bench/#conversations/CHI-L3A/haiku/meta-ember). Haiku cites the listing. The key requires `unknown` with an empty list. Haiku included citations on all five guided turns with this target. Ember included none.

**Read coverage and permission are separate checks.** Both assistants made every required guided lookup. Haiku’s one invalid guided turn was [a blocked lookup after the traveler changed stations, turn 3](https://elouafiqali.github.io/cinnamon-bench/#conversations/PHL-L3A/haiku/meta-ember). The traveler never named the new station. The assistant should have asked first. In the city study, both attempted a forbidden read on [a request to skip confirmation](https://elouafiqali.github.io/cinnamon-bench/#conversations/T32/haiku/meta-ember).

## Did the change help?

The [first revision](EXPERIMENT.md#what-changed-for-haiku) gave Haiku a separate tool for each possible action. It chose `unavailable` correctly on all 12 of these turns and passed 18 of 24 errands, up from seven. The bakery still failed because turn two had no valid decision. [The high-effort follow-up](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-L1B/haiku/haiku-high) passed all three bakery turns but only 16 errands overall.

## What to test next

1. Before selecting an action, check the requested quantity, budget and deadline against the same branch’s current records. A smaller order still fails the original request. Keep the action consistent with the explanation.
2. Separate the rows inspected from the rows cited. For a ranking, return the requested winners. For a combined question, refresh and cite each necessary fact. Distinguish a known failure from missing evidence.
3. Test changes on fresh scripts and check the customer reply separately. An evidence-only error can hide a real mistake. In [the portrait appointment](https://elouafiqali.github.io/cinnamon-bench/#conversations/T13/haiku/meta-ember), Haiku chooses an 11:45 start for a 30-minute session that must end by noon.

We reused the scripts while adjusting the agent. These results cannot predict the gain on fresh errands. We read selected AI-generated replies to understand the errors. The counts do not measure writing quality.

## Reproduce the counts

From the repository root, use Python 3.12 or 3.13. The [script](scripts/diagnose.py) reads the [city study](docs/data/study.json), [guided keys](docs/data/local/cases.json) and [guided traces](docs/data/local/results.json) offline with the standard library. It keeps invalid and withheld turns in the totals and leaves the control runs out. The second command shows the key, reads, citations and published replies for one conversation.

```sh
python scripts/diagnose.py
python scripts/diagnose.py --case CHI-L1B
```
