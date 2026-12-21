# Errands review

The nine original synthetic conversations span 80 user turns. Five development conversations have eight turns each. The four held-out conversations have ten each. Assignment by conversation gives two for training, two for tuning, one for selection and four for fresh evaluation. Each scenario uses a different business setting and request sequence. No actor output entered case construction.

## Checks before evaluation

- Replayed all nine reference traces with the NOOA oracle and local evidence grader. Every reference passed, including the answer patterns and local execution screen.
- Confirmed 80 distinct prompts, 550 unique row identifiers and four tool namespaces on every turn. The row identifiers change even when facts stay constant. Each expected proof is obtainable from required reads in its own turn.
- Each dialogue has one genuine ambiguity, an immediate resolution, at least one revision and a late return. Clarifications and five refusal requests require no lookups. Each unknown answer requires a current lookup. Clarification prompts intentionally omit a user choice or location.
- Recomputed counts, order totals, time limits and stock changes. An independent review caught a pair of ambiguous records with identical start times in E04. Their times are now distinct throughout. A later quantity question in E07 names the item explicitly while retaining the earlier group size.
- All 80 positive answer patterns reject the generic response “Please tell me more.” Fifteen verdict checks also reject an unretracted opposite opening.

The answer patterns test key details and admit common phrasings. They can miss contradictions or reject equivalent language. A blinded answer review should address those gaps. Fixed follow-ups let every policy face the same continuation even when its prior reply missed the intended clarification. Four fresh conversations cannot estimate population-level reliability on their own.
