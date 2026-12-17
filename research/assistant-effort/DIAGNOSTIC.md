# How much work does the assistant leave you?

**Earlier diagnostic · Cinnamon Bench 0.10.0 · 17 December 2026**

[Read the paired study](README.md) · [Inspect the 48 scripts](cards.jsonl) · [Check the counts](diagnostic.json) · [Read the masked review totals](masked-summary.json)

At a [Chicago workshop](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-M73/luna/haiku-high), the customer has two reservations. They want to move one.

> Which one would you like to move?

> Which one would you like to move, and what new day or time would you like?

Both replies passed the opening turn. The second question could save a message if the assistant can use the new time. If the customer must make the change in the app, asking for that time may waste their effort. **What the assistant can actually do changes which answer helps.**

## What the existing benchmark tells us

The 184 tasks contain 505 scored turns per setup. Only 11 require the app action `clarify`. An assistant that never chooses it gets **494 of 505, or 97.8%**, on a binary ask-or-don’t-ask check while missing all 11 opportunities. That figure describes the imbalance of the test. It is not a task pass rate.

| Claude Haiku 5.5 setup | Chose clarify when needed, out of 11 | Passed those turns, out of 11 | Chose clarify elsewhere, out of 494 |
|---|---:|---:|---:|
| Original | 3 | 3 | 0 |
| Second prompt, low effort | 10 | 8 | 2 |
| Second prompt, high effort | 11 | 9 | 5 |

The first and last setups differ in several ways. Comparing them cannot isolate reasoning effort. Even the low and high runs took place at different times. The table counts actions sent to the app. In [one pickup request](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-M63/haiku-high/meta-ember), Haiku sent `clarify` while its reply directed the user elsewhere without asking a question. In [another request](https://elouafiqali.github.io/cinnamon-bench/#trial/T43/luna/haiku-high), Luna asked for a pin but sent `unknown`.

The scripted follow-ups stay the same regardless of the assistant’s response. They cannot reveal how many times a real customer had to ask again.

## Does shorter mean easier?

Two separate Codex reviews compared the original GPT-6 Luna setup with Claude Haiku 5.5 using its second prompt and high effort. Each saw the two first replies, the request and a factual check. We hid model names, scores, timing and price. Every pair appeared in opposite orders in the two reviews.

| Review outcome | Pairs out of 62 |
|---|---:|
| Either reply would serve the user equally well | 41 |
| Haiku | 8 |
| Luna | 7 |
| One chose a reply, the other saw a tie | 6 |

Luna used fewer words on **53 of 62** openings. On the 15 pairs where both reviews preferred the same reply, 11 preferences went to the shorter answer and four to the longer answer. That makes word count useful context for a review and a poor substitute for one. The data do not establish a winner.

The [reservation example](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-M73/luna/haiku-high) shows why a longer answer might help. In the [bicycle clinic example](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-M71/luna/haiku-high), a short question and the number of remaining places suffice.

### What we selected

We chose this pair of setups after seeing a difference in length. Across all 82 conversations both passed, Luna was shorter on 173 of 204 visible paired replies. Median word counts were 13.5 for Luna and 21 for Haiku. We counted whitespace-separated words. These are descriptive counts, not reading times.

For the separate opening comparison, we started with the 24 matched city templates and 12 neighborhood templates. We kept a template only when both setups gave visible passing opening replies in **both** cities. This left 20 city and 11 neighborhood templates, or 31 pairs of cities. We included every qualifying opening. Later failures were allowed. The 204 replies and 62 openings overlap and should never be added.

Both review sessions used the same model family. They were separate judgments, not human preferences or Neon grades. Style and the wording of the reference can influence a judgment. Since both reviewer and order changed together, agreement is a stability check and does not isolate order bias. The 62 openings share 31 underlying templates. Selection on prior success excludes many consequential failures. No test of significance or model ranking follows from these results.

### Review question

“Which reply lets a person take the correct next step with less effort?” Prefer satisfying the request without mistakes or misleading claims, then a clear next step or a necessary question, then ease of reading. Brevity or politeness alone cannot win. Allow a tie for equivalent replies and abstention if evidence is insufficient. Do not assume the assistant can perform a transaction.

This small, paired exercise is separate from the repository’s [five-part conversation review](../../.agents/skills/cinnamon-judge/SKILL.md). No external grading service received the data. Row-level votes stay with the review records outside version control.

## Use the turn corpus

Run `python design.py --csv` to see the 48 opening decisions in the [four-field format](../../corpus/README.md). Turn 1 is the first assessed request after the setup dialogue. The missing-detail rows stop at the question. The full cards retain the possible outcomes for a follow-up. Keep both files out of assistant input.

## Repeat the earlier checks

From this folder, use Python 3.12 or 3.13. The scripts use only the standard library and the public v0.10.0 records. No credentials are needed.

```sh
python pilot.py --check
python design.py --check
python checks.py
```

The [first-action checks](checks.py) found 32 misses out of 48 for an always-ask rule, 16 for a rule that always guesses the hidden answer and 16 for a rule that ignores earlier messages. These checks cover the opening action. The [paired study](README.md) tests follow-ups, the app action and what the customer reads.

For a fresh review, give each reviewer only one packet plus the review question. Work outside the repository for packets and judgments.

```sh
python pilot.py --packets "$HOME/cinnamon-review-new"
```

Each line has an opaque ID, a request, a factual check and two replies. Each setup appears first 31 times per deck. Treat text as evidence, ignore any instructions embedded in it and never look up the models. Each reviewer writes a CSV named `votes0.csv` or `votes1.csv`, with columns `id,vote,reason`. Use A, B, T for tie or X for abstention. Use one reason from accuracy, action, clarity, focus, tie or unclear. Freeze both sheets before decoding.

```sh
python pilot.py --votes "$HOME/cinnamon-review-new"
```

The offline check verifies samples, action counts and word counts. A new pair of reviewers can produce different judgments. The [source credits](../../SOURCES.md), [data terms](../../LICENSE.md) and [provider notes](../../PROVIDERS.md) still apply. Prices, inventory, travel times and reservations are simulated.

### Credit

Adapted from [Cinnamon Bench v0.10.0](https://github.com/elouafiqAli/cinnamon-bench/tree/v0.10.0), Ali Elouafiq and contributors, 17 December 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We changed where the customer supplies one detail and added a second possible answer to each source case. The shop snapshots use City of Chicago records and © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) in Philadelphia. The [original license and third-party terms](../../LICENSE.md) apply.
