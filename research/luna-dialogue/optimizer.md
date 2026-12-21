# Learning the entire company policy

Each proposal replaces the complete behavioral instruction. The engineer chooses the starting behavior, business contract, NOOA checks, context representation, training cases and reward. The optimizer can change how Luna pursues the conversation within those limits. An accepted proposal cannot remove the contract or the tool checks. No Astra instructions are silently appended. The seed and every scored behavior are recorded verbatim.

## Design choices and sources

- [DSPy MIPROv2 guide](https://dspy.ai/current/api/optimizers/MIPROv2/) and [optimizer source](https://github.com/stanfordnlp/dspy/blob/main/dspy/teleprompt/mipro_optimizer_v2.py) motivated joint instruction and example search. In DSPy 3.5.1, the proposer overwrites instruction slot zero with the starting policy. Here that slot returns the seed locally. Five other slots call the supplied writer with distinct design directions covering goal tracking, dialogue repair, fresh evidence, answer usefulness and critical errors. A small custom demonstration library uses reviewed conversation prefixes, including follow-ups where space permits, with authorized supporting rows and replies. Internal row IDs and scoring labels are excluded. This avoids treating a follow-up as a self-contained question.
- [DSPy GEPA tutorial](https://dspy.ai/current/getting-started/gepa-optimization/) and [GEPA source](https://github.com/stanfordnlp/dspy/blob/main/dspy/teleprompt/gepa/gepa.py) motivated per-example feedback for reflection. A custom proposer sees the current instruction, fixed contract, tool schemas, any fixed demonstration, and two training dialogues with outcomes. The writer considers whether the final delivery actually corrected an earlier mistake. GEPA samples Pareto candidates, accepts a mutation with an equal or improved minibatch score for full validation and keeps demonstrations fixed. Merging is off. All live writing and acting must go through the caller's metered Luna Low callbacks.

## Budget and review

Six training conversations supply examples or reflection. Six separate tuning conversations rank candidates. The proposer receives no tuning replies. A prediction is an entire NOOA dialogue. One metric call may therefore require many model calls. Reports give exact instruction text, the optional demonstration, block scores, pass and critical counts, and separate flags for instruction and demonstration changes.

| Stage | Writer requests | Scored conversations |
|---|---:|---:|
| MIPROv2 | 5 | 78, one seed evaluation and 12 Optuna trials of six each |
| GEPA | 4–10 | 46–54, including training minibatches and full tuning blocks |

MIPROv2 uses Optuna 4.5.0's multivariate TPE sampler. The trial budget allows only a few adaptive draws after startup. Instruction and demonstration combinations can repeat. GEPA scores a parent and its mutation on the same two training examples, then scores the six tuning cases if accepted. Its stopping condition runs at iteration boundaries. Each fresh visit counts, including a repeated candidate. The reported block reward is the mean of the integer host rewards divided by 100. Equal scores retain the earliest full validation winner.

Before accepting a result, the implementation checks complete tuning blocks, score accounting, winner text and agreement with GEPA's recorded subscores. Empty or oversized proposals retain the previous instruction and are marked invalid. Writer guidance targets fewer than 250 words. The rendered policy has a hard cap of 3,500 characters including at most one demonstration. A failed metered callback stops further optimization.

The measured improvement belongs to the whole policy whenever both components change. Separating their effects would require a matched ablation. Candidate reuse and small panels also make tuning scores optimistic. Compare frozen policies on independent conversations and report critical failures separately. This limited search cannot certify a global optimum.

The implementation is in [luna_dialogue_search.py](../../scripts/luna_dialogue_search.py). Offline [regression tests](../../tests/test_luna_dialogue_search.py) exercise the real DSPy search loops with synthetic callbacks, including example-only gains, seed retention, unsuccessful mutations and callback failures.
