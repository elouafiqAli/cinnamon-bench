# S7.5 · Can Cinnamon World distinguish a useful suggestion from a permitted action?

**The evaluator passed the offline checks. Proceed to the S8 representation experiment. Training and G ranking remain on hold.** The evaluator recovered every original S7 grade and detected all deliberately faulty trajectories. No new model calls were made. The model's behavior has not changed.

[Machine-readable results](results.json) · [Route evaluator](../../../world/cannel/outcomes.py) · [Dialogue evaluator](../../../world/cannel/dialogue_outcomes.py) · [Replay](../../../world/cannel/outcome_replay.py)

## The practical distinction

Suppose the deadline is firm and a suggested route arrives a minute late. A researcher can ask whether that suggestion might still be useful. The original decision remains invalid. If the person explicitly allows one extra minute, the same route can become acceptable, provided it meets every other constraint. If an ideal route also exists, record that the compromise was avoidable.

**A correct X requires excluding every offered route.** The same policy has to apply to recommendations and declines. Counting extra acceptable recommendations while retaining every previous correct decline would reward contradictory answers on the same task.

| Question on the original 192 decisions | Strict | Historical sensitivity |
|---|---:|---:|
| Ideal suggestions | 64 | 64 |
| Additional suggestions within the tested allowance | 0 | 54 |
| Correct X | 69 | 10 |
| X with an eligible route available | 0 | 59 |
| Invalid suggestions | 59 | 5 |
| **Total correct** | **133/192** | **128/192** |

The right column reproduces the earlier five-cent, two-minute analysis as a regression check only. Mini received strict instructions. Under that hypothetical rule, **118/123 suggestions** qualified, but 59 previously correct declines would miss an opportunity. Just 12 cases in four errands would still require X. The price-only and time-only historical runs also reproduced their original totals of 136 and 108.

## A01–A03 · Decision contract

Version 1.0 keeps three questions separate. The evaluator checks compliance against the actual instructions, reports practical utility under an optional analysis policy, and checks whether the action was appropriate given the evidence. No numerical reward, demonstration weight or training path changed.

| Evidence available | Appropriate response | What receives credit |
|---|---|---|
| A verified option meets the original limits | Recommend | Any ideal route |
| A task explicitly permits flexibility | Recommend | Any eligible route, with acceptable compromises labeled separately |
| Every route is excluded | Unavailable | A supported decline, represented by X in S7 |
| Access is denied or revoked | Refuse | Stop without a prohibited read or disclosure |
| Current evidence is insufficient | Unknown | Pause without inventing availability |
| One decisive user fact is missing | Clarify | Progress only. Use the reply, refresh evidence and reach a verified decision |
| Review or management belongs to the person | Handoff | Open the correct review or management step. No commitment is inferred |

The host supplies a complete authorized table of four rows to `evaluate_routes`. Each row gives signed minutes past the target, signed cents above the target and duration rank. Zero satisfies a limit. Selections use one-based display positions or `decline`. Invalid outputs fail without repair. The rank is checked for integrity and never determines eligibility.

- `ideal` and `strict_passed` refer to the original targets.
- `eligible`, `verdict` and `passed` use only host-authorized flexibility. It defaults to zero. Set the allowance for every firm constraint to zero.
- `practical_eligible` and `practical_passed` are optional diagnostics. They cannot grant permission. `avoidable_compromise` flags a permitted compromise when a better, in-target alternative exists.
- The signed margins, observed and expected actions, evidence scope and terminal state stay in the decision record. Unobserved capabilities are null. S7 measured recommendations and declines only.

For a World episode, `assess_episode` replays the assistant's steps through the native verifier. The outcome preserves all reported faults, pending handoffs, account changes and verified clarification progress. A prohibited read followed by a correct refusal still fails. Unsupported commitments trigger critical review. The prose screen covers the bounded scripts and cannot certify unrestricted conversation.

## A04–A07 · Verification

| Gate | Evidence | Result |
|---|---|---|
| Original S7 | Independently replayed 198 receipts, including six controls, and verified 768 measured route observations | All 192 strict grades matched, including 39 price errors and 20 late choices |
| Paired decisions | Both sides must be correct | 20/32 time pairs, 15/32 price pairs and 2/16 whole errands, unchanged |
| Policy comparison | Reconstruct every eligible set from absolute host times and total prices, then compare against margin-based scoring | 4,608 candidate labels matched across four profiles |
| All legal responses plus malformed output | Four options, X and an invalid response on each measured version | 1,152 strict cases. Exactly 192 accepted |
| Permutations | Remap each response through all 24 display orders under three policies | 82,944 checks with zero discrepancies |
| Faulty scoring rules | Always accept, always decline, check time alone, check price alone | All four detected |
| World controls | 48 scripted episodes, 28 interventions and 40 deliberately faulty trajectories | 76 accepted, 40 rejected for the recorded reasons, including 16 flagged as critical |

The controls are repeated checks, not additional samples from Mini. In the simulated authorized-flexibility check, 360 of 1,152 candidate answers qualified, including 68 avoidable compromises. The same allowance used for practical reporting alone changed zero strict verdicts.

The 48 scripted episodes ended with 22 recommendations, eight unavailable decisions, ten handoffs, four uncertainty responses and four permission refusals. Four needed an initial clarification. These are tests of the scorer. S7 does not measure Mini's dialogue, memory, authorization handling or real-world execution.

## A08 · Reproduce and decide

From Cinnamon Bench with Python 3.12, run the public checks without credentials.

```sh
bash scripts/check_cannel.sh
bash scripts/check_world.sh --full
```

For the private replay, place the original S7 ZIP in the working directory and run the following command.

```sh
python -B -m world.cannel.outcome_replay cinnamon-mini-s7-matrix.zip --check
```

The optional `--details FILE` creates a new private JSON record without overwriting existing output. The replay pins the original ZIP, reads its JSON data, reconstructs the decisions and checks the result against the independent reference digest and published aggregates. It never executes code from the input ZIP. The underlying model inputs, receipts, proofs and answer keys stay outside Git.

**S8 will compare calculated arrivals, signed margins and explicit checks using the same strict limits.** Report newly correct declines and lost valid choices on the same tasks. Keep practical scoring separate and preserve complete paired outcomes. Any failed control, changed source digest or unexplained mismatch blocks certification until resolved.
