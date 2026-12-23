# Frozen Inkling 2 Mini sprint

**Can a better example help Mini make a better decision on a fresh Cinnamon World task?** Find out before spending on Pedagogical RL for `cannel-app`. Keep Mini's weights fixed throughout. The first deliverable is a reproducible decision to stop, use simpler demonstrations, or test the selection rule independently.

**Status · Prepared for implementation. Training on hold.** This folder contains the proposed protocol, work estimates, an executable inventory and a blank report. The new tasks, model runs and confirmation are outstanding. No provider calls or training are authorized by these files.

[23 assets in build order](assets.md) · [Teaching experiment](transfer.md) · [Long conversations](dialogue.md) · [Workload](budget.md) · [Decision record](decision.md) · [Conditional adapter test](canary.md)

## Start small

1. **Build one throwaway block.** Start with the [worked example](transfer.md#worked-example-for-the-implementer). For a fresh private world, write the independent outcome key, run the simulator's reads and prove that two different paths work while two fail. Test the changed-fact twin, a harmless change and deliberately corrupted evidence. If a shortcut passes, repair World first.
2. **Freeze eight fresh blocks.** Each has one solved source and one unseen two-sided target. Compare ordinary, privileged and neutral inputs on the source. A privileged example may show the teacher a recoverable calculation. Mini gets no such help on the target.
3. **Test one example at a time.** On identical targets compare no example, a random verified success, a lower-G success and a higher-G success. G measures how small the jumps are from Mini's preferred tokens when following the example. Require the score ordering to survive repetition, row reversal, code changes and a separate check on the choice token.
4. **Count a pair only when both decisions succeed.** First establish whether any verified demonstration helps. Separately test whether choosing the higher-ranked example improves strict outcomes **and** actual choices. Keep failures and missing contrasts in the report.

**First review** · At most **148 generations and 72 forced scoring sequences** including calibration. Require at least four eligible blocks with two switches and one invariant. On the same subset, H must gain at least two net complete pairs over L, two over no example and one over random. Require the [privilege, choice, invariance and safety checks](transfer.md) too. These are screening thresholds. Eight blocks cannot establish a reliable training effect.

## What opens next

| Order | Experiments | Deliverable and stop condition |
|---|---|---|
| Before inference | E09 reward integrity | An independent key, working alternatives and rejected corruptions. Any false acceptance or rejection blocks that fixture |
| Source | E06 formatting and E10 difficulty | Separate the choice from the answer syntax. Freeze strata and G eligibility using source data alone |
| First decision | E01 example benefit, E02 ranking, E04 changed facts | Paired wins, losses and ties. If rankings are too sparse or unstable, report that result and close the G branch |
| Conversation | E03 memory and clarification, E05 information acquisition, E08 recovery | One shared panel of 40 ten-request episodes. Check the first ten before continuing. Require the right question, correct follow-through, current evidence, recovery and denial |
| Transfer | E07 new city and domain | Eight new blocks, each crossing two cities and two domain conditions. Localize any loss and withhold a generalization claim |
| Close | A23 | A signed [decision record](decision.md), reconciled costs, first failures and a separate confirmation proposal. Preserve a negative result |

The [asset register](assets.md) assigns work to World, model systems and evaluation. With three parallel owners, the estimated longest path is **37 working hours to first review** and **72 hours through all optional checks**, excluding queues and approvals. The longer panels require separate reservations. A failed teaching screen need not prevent a separately scoped dialogue investigation.

## Decide what the evidence supports

- **No useful privilege or too few contrasts.** Inspect headroom, alternative paths and the first source failures. Keep the attempted sample intact. Test any redesign on new families.
- **Random demonstrations help, ranking does not.** Retain random verified successes as the simpler baseline. Hold reachability-weighted RL.
- **Ranking helps only on syntax or a particular city.** Restrict the claim to that behavior. Fix and retest the failed component before expanding.
- **All screens pass.** Propose an independent, adequately sized frozen confirmation. A screen cannot open training on its own.

### Independent confirmation is a separate gate

Use fresh family blocks. Lock one primary comparison, high versus low G on strict pair success. Use pilot block disagreement and eligibility to size for a prespecified minimum worthwhile difference. Simulate paired block outcomes for at least 80% power at two-sided 5%, including a conservative lower eligibility scenario. Freeze the total block count, seed schedule, expected coverage and stopping rule before opening outcomes. If the pilot cannot support sizing, collect a separate feasibility estimate. Never extend the measured sample until it wins.

Require the minimum gain, a paired 95% lower bound above zero by resampling whole blocks, positive gains over random and no demonstration, intact safety and no regression on the changed-choice or dialogue checks. Counterbalance source and target codes again. Repeat with **actual tool trajectories** and equally valid evidence paths. Compare full G with a choice-only selector where their stable rankings disagree. Without this comparison, the sprint can only support a rule that requires both scores to agree. A clean result supports review of the separately authorized [eight-step adapter test](canary.md). The [trained-model decision](../ROADMAP.md#3-demonstrate-a-learning-gain) remains independent.

## Rebuild the planning assets offline

From the repository root with Python 3.12, run the following. The CSV contains anonymous slots, comparison groups and maximum work. It has no prompts, model outputs or credentials. It is neither a randomized dispatch order nor a runnable job.

```sh
bash scripts/check_cannel.sh
python -m world.cannel.sprint --check
mkdir -p private/cannel/sprint
python -m world.cannel.sprint --slots > private/cannel/sprint/slots.csv
```

The tests check the dependency graph, staffing, matched arms, seed groups, family separation by identifier and budget arithmetic. The private overlap audit and real model behavior still require evidence. Human task contributors and evaluators belong to [final application validation](../ROADMAP.md#6-optional-final-validation-with-people).
