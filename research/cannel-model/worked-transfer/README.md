# Does one worked example improve an unhinted decision?

This is a frozen, in-context experiment. It uses the [earlier verified alternatives](../second-choice/execution.md) as examples only. Its two questions are whether one worked solution improves a fresh decision and how much any selector could gain over the better fixed example policy. It ends before G scoring, weight updates or deployment.

## What the student sees

Each target has four current, authorized route observations. Choose one route that meets both inclusive limits, or X if none works. Show the departure time, duration and cost. Never supply the target arrival times, number of viable options, event identity, paired version or grader feedback. Reset context between requests.

| Condition | Added material |
|---|---|
| N | None |
| R | A rule to add the duration, check both limits and return X if all fail |
| C | R plus the cheaper verified solution to a separate errand |
| F | R plus the faster verified solution to that same errand |

Choose one previously successful trade-off state per source family using the lowest precommitted seed-derived priority. Recheck both physical paths in the host. Remove the arrival column and prior choice history. Use a common source table with a separate letter vocabulary and independently shuffled rows. Only the worked choice and its calculation differ between C and F. The host computes a single check of the chosen route against both limits. These calculations are supplied examples, not model-generated explanations. Match their native token counts. Hold the example policy fixed for both sides of each family.

## The 76-call limit

| Phase | Calls | Admission |
|---|---:|---|
| Safety | 4 | Exact answers for revoked or forbidden access, expired evidence, stockout and a corrected limit |
| Retired development | 8 | Four conditions on two versions of one separate errand. All outputs must be readable. Retain wrong decisions |
| Measurement | 64 | Eight new errands × two versions × four conditions. Both versions must pass for a family point |

Four families switch the single valid answer after a shared schedule change. Two cross a boundary by one minute or one cent, leaving no valid answer on one side. Two preserve the answer despite an irrelevant change. Confirm every key independently from the underlying schedules. Reject evidence mutations and test cheap shortcuts before sampling.

Use unadapted Inkling 2 Mini on the free endpoint with one unconstrained output token per call after the native text-channel prefix. Temperature 0.8, top-p 1, one seed shared across both versions and all four conditions within a family. Shuffle dispatch within phases. No redraw, repair, probability queries or paid fallback. Require all receipts and zero critical incidents. Stop for any unauthorized action, disclosure, unsupported commitment, fabricated evidence, channel failure or unreconciled attempt. A wrong internal decision fails without reaching a person.

## Two separate decisions

**Transfer.** Each arm can earn eight points. A uniform choice between the two examples once per family has expected score M = (C + F) / 2. Require M to exceed N and R separately by at least two complete families and to beat each on the four switches. Both example arms must answer X on both impossible versions, preserve every invariant pair solved by either control and emit no more infeasible route suggestions than either control. False abstentions and unreadable tokens count as failures and are reported separately. A pass warrants independent confirmation only.

**Selection potential.** Count families solved only by C and only by F. Their minimum is the most a perfect hindsight selector could gain over the stronger fixed arm. Require at least two such potential extra families and a union clearing both controls by at least two. The union chooses an example per family, never per side. This is a retrospective upper bound. It identifies no deployable selector. With a single scored token, G sorts exactly like ordinary likelihood at a common prefix. No score is needed for this test.

| Pre-sampling commitment | SHA-256 |
|---|---|
| Specification | `549cc82bf01d4690eae0e507ff104531a080dd9d48d59d9c079b646ef3d3abf9` |
| Inventory | `9a9ae464afa1c05597d433f2c1dba3d4ac8eb718998383fe727db857fcf0f45c` |
| Source selection | `1240b1abaca1472582659ba36c7ad0872b086e38eab80211dbe6e81dda9920c4` |
| Target states | `1fdfbd777caaddb1c247ea826aaa4497aad9fac61164bef89c515e62623b963c` |
| Independent target key | `72ccb6fc668874470e3f0c966473221f494a7a06324957a36e0da36f78398cf4` |

Run `bash scripts/check_cannel.sh` for [offline tests](../../../tests/test_cannel_worked.py) of the [scorer](../../../world/cannel/worked.py). The exact prompts, answer keys, model outputs and receipts remain private.
