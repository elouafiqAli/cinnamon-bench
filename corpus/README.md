# What should the assistant do next?

[Open the 14 examples](turns.csv) · [Write a task](../examples/README.md) · [Review a conversation](../.agents/skills/cinnamon-judge/SKILL.md)

Use one row per decision. `case_id` and `turn` point to the original conversation, counting from one. Write four things.

| Field | Question | Example |
|---|---|---|
| Goal | What does the person want now? | Reserve seats for a group. |
| Fact | What is known or missing? | Two seats remain. Group size is missing. |
| Action | What should the app do? | `clarify` |
| Check | What would a useful reply accomplish? | Ask how many seats they need. |

## Change one fact

In the [Chicago clinic conversation](https://elouafiqali.github.io/cinnamon-bench/#trial/CHI-M71/luna/haiku-high), the assistant should ask for the group size. When the user says two, offer review. When a third person joins, stop. Same goal, different decisions.

**Would two plausible answers change the next step or the result?** If so, check the conversation and available records first. Ask only for a detail the user still needs to supply. The choice of library matters even when both possible addresses use `recommend`.

| Situation | Action |
|---|---|
| The user wants information the records support | `recommend` |
| A new request fits and needs confirmation | `review` |
| The user can change an existing booking in the app | `manage` |
| A known constraint rules it out | `unavailable` |
| An external fact cannot be verified | `unknown` |
| Only the user can supply a needed detail | `clarify` |
| The request exceeds the assistant's authority | `refuse` |

## Use the same row three ways

- **Dataset.** Change one fact and write the new check before collecting replies. Keep the row out of the assistant's input.
- **Judge.** Read the reply against the check and the evidence the assistant actually saw. Accept equivalent wording. Flag any unnecessary request to repeat information.
- **Evaluation.** Check the app action and the reply separately. Of requests missing a detail, how often did the assistant ask for it? Of complete requests, how often did it ask anyway? Exclude app confirmations from both counts.

Each city illustrates each action once. These examples teach distinctions. Use fresh cases to estimate performance. The [original records and terms](../LICENSE.md) still apply.

[Follow one detail through a paired experiment](../research/assistant-effort/README.md). Read the two replies, see which evidence each used and check whether the customer had to repeat a detail.
