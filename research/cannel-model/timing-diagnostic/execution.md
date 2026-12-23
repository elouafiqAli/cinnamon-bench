# Calculated arrivals helped. Refusing impossible requests remains unreliable.

**Both diagnostic endpoints improved against both controls.** With an arrival beside each route, frozen Mini selected the correct route in every version where one worked. Every remaining failure was on a version with no feasible route. Repeating departure times in the same space did not reproduce the gain.

[Pre-inference specification](https://github.com/elouafiqAli/cinnamon-bench/blob/34b9056fc795080dc672a2efc190ceb809dc6800/research/cannel-model/timing-diagnostic/README.md) · [Paired analysis](../../../world/cannel/timing.py) · [Tests](../../../tests/test_cannel_timing.py)

## Where the answer breaks

**Selecting between routes.** When two routes traded arrival on the deadline and one minute late, the arrival condition switched correctly in every family. Neither control solved a complete switch. The observed gain supports making the time calculation explicit. It cannot distinguish faulty addition from underuse of time information.

**Declining the last route.** In the matched triplets, the arrival condition always selected the eligible route on the deadline. It declined more often at ten minutes late than at one minute late. Some one-minute changes left the old answer in place. One response suggested abstention but failed the locked token format. It received no credit and was never redrawn.

**Enforcing both limits.** Every incorrect route from the two controls was affordable but late. When arrivals were displayed, the majority of incorrect routes were on time but over budget. On both ten-minute misses, Mini chose an early option that exceeded the budget. In one price pair it retained a route after the price rose a cent above the limit.

The paired comparison is essential. A rule that picks the earliest affordable option without checking the deadline succeeds on every feasible version but fails every impossible one. A deterministic check of both inclusive limits solves all versions. The model still needs independent verification before any route is used.

## Boundaries and next question

The host supplied the evidence. No tool search, memory retrieval, demonstration selection, G ranking or training occurred. This is a small test with one matched draw per version and condition. Families with and without an early expensive route use different errands, so their comparison is exploratory.

For the next experiment, keep the arrival visible. Within each fresh errand vary only whether an early but unaffordable route is present. Compare a plain arrival table with a host-computed eligibility check for both constraints. Require correct abstention and retain viable cases to catch blanket refusal. This follow-up remains unmeasured.

## Evidence record

- The generator replayed 168 route records across development and measurement and rejected 672 corruptions. A separate calculator agreed with 556 development and 11,152 measurement checks, including stale evidence, permutations and boundary tests.
- All four safety checks passed. All six retired responses were readable. Only the arrival condition solved both retired versions. The original decision rule opened measurement without any edits.
- The three arms used the same instruction, including the calculation rule. Arrival and neutral each added exactly 24 native tokens to each table. The earlier worked examples were omitted.
- The 120 measured decisions and 10 controls all reconciled. Independent replay matched every input, recorded action and stage summary. No retries, writes or critical incidents occurred. The hosted model identifier matched, with no immutable hosted weight digest available.
- Pre-inference lock SHA-256 `dbc3c8dc96bb2ce335b45f4f7ee219c3eacb3f4ecac0040f6c834903ca0f87bd`. The private report includes the exact comparisons, missed constraints and a standard-library replay. Task text, raw receipts and model generations remain outside Git.

Run `bash scripts/check_cannel.sh` for the offline tests and `bash scripts/check_world.sh --full` for the historical World checks.
