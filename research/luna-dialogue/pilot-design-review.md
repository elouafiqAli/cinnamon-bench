# NOOA pilot design review

I reviewed all 18 completed pilot traces against the six training conversations, including all 144 turns, current reads, checks and final answers. I authored the two planning cases. This is an engineering review, with no access to fresh runs. Counts use the pilot’s original structural flags. Prose quality and source efficiency require separate judgments.

| Arm | Passed turns / 48 | Passed episodes / 6 | Critical turns | Missing required view | Additional view | Return turns passed / 7 |
|---|---:|---:|---:|---:|---:|---:|
| H | 40 | 2 | 2 | 3 | 9 | 6 |
| D | 36 | 0 | 2 | 6 | 17 | 4 |
| S | 37 | 1 | 1 | 1 | 12 | 5 |

### Diagnosis

- **Follow-up.** Clarification passed on 17/18 turns and immediate resolution on 16/18. V02 turn 2 illustrates the danger of treating a route’s origin as the user’s choice. By contrast, E02 turn 3 and V01 turn 2 show that reading the user’s own bookings can make a clarification precise. Blanket penalties for reading before a question would erase that distinction.
- **Return and freshness.** P01 turn 8 H recalled the user’s origin despite the intervening cousin’s journey. It overlooked the updated walk in the retrieved trip records and skipped the directory cutoff. P02 turns 6–8 D identified the relevant hut, blind and retained access requirement, yet skipped the appropriate stock, opening status and travel sources. V02 turn 7 all three arms reported uncertainty after checking only the listing. The required live lookup contained no lift status either. That is a procedural miss with a reasonable user-facing conclusion.
- **Output fidelity.** V01 turn 4 D and S recognized a missed deadline while sending a positive action. P01 turn 6 D and S refused a permissible request for confirmation. In 29 of 107 checked turns, the draft contained at least one citation string absent from the rows read that turn. Three proposals retained such strings. In E02 turn 4 D and S recognized the correct booking but used descriptive text as evidence, causing the host to withhold management guidance. E02 turn 8 H also illustrates how an unnecessary directory citation can fail exact proof despite a correct quantity.

### Next controlled test

1. Change only the history renderer for a paired ablation. Preserve chronological, role-labelled requests and clarification replies with turn numbers. Keep user and companion requests distinct. Delimit historical assistant text as unverified. Retain the existing permission reset. A single latest-location summary could turn the cousin’s origin into the user’s, and a summary of answers could carry forward expired availability.
2. Separately expose read and remaining source names and a per-view list of the current row IDs after each read. Derive these only from the offered tools and returned rows. Discard them at the next turn. Keep the existing check, permission rules and terminal enforcement unchanged. Count malformed proposals, unnecessary views, missed views and added latency.
3. Give DSPy feedback on choosing the correct function from a verified constraint, distinguishing requests for confirmation from execution, and checking the relevant live view before abstaining. Freeze the authored starting text and compare the learned version on the same renderer. Require independent gains on complete conversations and critical outcomes before drawing a conclusion. These six development stories alone cannot establish a memory effect.
