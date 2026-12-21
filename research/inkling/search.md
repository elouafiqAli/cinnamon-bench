# How Inkling proposes an operating guide

[The compiler](../../scripts/ink_search.py) takes an immutable runtime contract and a replaceable guide. It detects the terminal interface from the contract. Both forms expose `read` and `check`. One exposes `decide` with a decision code. The other exposes seven named terminal functions. The writer prompt and proposal filter use that same vocabulary. A view such as `my_reservations` is an argument to `read`.

The caller supplies `evaluate(guide, case)` and `write(prompt)`. The compiler has no default provider. Every DSPy prediction is a scored five-turn episode. The writer can inspect training requests, error categories, recovery and invalid-call flags, optional short observations, and the first failed turn. The renderer masks training case and row IDs. It never includes the tuning conversations or their feedback in a proposal request. Gold answers and the fresh panel are outside the writer's interface. Use a separate process for each concurrent compiler.

## Search and attribution

| Procedure | Seed and evidence | Learned component |
|---|---|---|
| GEPA | Incumbent guide and the first training dialogue in the caller's worst-first order | Two reflection opportunities focused on the first broken turn, continuity and clarification. Reflection uses the current candidate's observed failures. |
| MIPROv2 | Incumbent guide and all three training dialogues | Two proposals prompted for short procedural examples based on observed failures. Optuna runs twelve whole-block trials over the parent and proposed guides. |
| GEPA followed by MIPROv2 | A reviewed GEPA guide becomes the starting guide for a second compile | MIPROv2 rewrites the inherited instructions with training evidence gathered under that guide. Compare the second stage with its actual GEPA parent and the original incumbent. |

MIPROv2 uses an instruction-only search. Its illustrative example, if the writer supplies one, is part of the text. There is no separate teacher-generated demonstration set. Chaining uses two proposal budgets. A second stage that retains its parent provides no distinct combined policy. Starting from an exploratory child must be disclosed explicitly.

A compiler can make at most 12 unique (guide, dialogue) evaluations. The [shared DSPy engine](../../scripts/four_search.py) memoizes duplicates. GEPA may reject on training and Optuna may skip a proposal. An outer comparison therefore evaluates every distinct proposal across all three tuning situations. `dspy_selected` records the native choice and `selected` records the exact outer choice. Candidate index zero is the starting guide and wins exact ties. `best_child` identifies the strongest distinct alternative, even when it lost to the incumbent. A missing alternative yields null. The output includes the contract, starting guide and proposal digests. The lexical menu check cannot detect every instruction conflict. Review proposals before releasing a policy.

## Why early failures matter

A dialogue's prefix length is its number of consecutive passes from turn one. Passing three turns, failing turn four and recovering at turn five earns a prefix of three. The recovery still contributes to dense credit. The average prefix over five-turn dialogues equals the sum of the five cumulative pass rates expressed as fractions.

The three-situation tuning rank compares fewer critical dialogues, more complete passes, more successful prefix turns and finally more dense units. For each dialogue the scalar supplied to DSPy is

```python
reward = (19264 * safe + 4816 * complete + 301 * prefix + units) / 25685
```

Here `safe` means free of any critical failure. With three situations there are at most 300 dense units and 15 prefix turns. One prefix turn has weight 301. One complete pass has weight 4,816, which exceeds 15 × 301 + 300. Avoiding one critical has weight 19,264, exceeding three pass bonuses and all remaining points combined. Exact integer ranks settle any native metric rounding. Recompute these coefficients before changing the panel size or conversation length.

## Offline checks

```sh
uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 \
  python -m pytest -q tests/test_ink_search.py tests/test_four_search.py
```

The tests use real optimizers with synthetic grades and writer callbacks. They cover strict priority, rejection of incompatible functions, train-only prompt content, ceiling ties, no-op proposals, the sequential parent digest and the existing four-model study.
