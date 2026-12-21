# First search review and engineering decision

The independent replay reproduced the proposal inputs, all 124 scored visits and both selected texts. Only scalar outcomes were used from the tuning conversations.

| Path | Full validation blocks | Distinct texts | Reward, first → selected | Complete passes / 6 | Critical / 6 |
|---|---:|---:|---:|---:|---:|
| D → M | 13 | 11 | 62.83 → 64.83 | 1 → 0 | 2 → 2 |
| S → E | 5 | 5 | 56.83 → 64.17 | 1 → 0 | 3 → 2 |

MIPROv2 changed both the instruction and a two-turn demonstration. It made gathering evidence before the check explicit, and kept unrelated plans intact. GEPA rewrote the policy to resume after clarification, classify the user's intent before reading, and separate the sources for identity and live data. Both warned against relying on a check to fix missing evidence. The optimizer scores went up while complete passes went down. Keep these policies for independent measurement. Neither earns a win yet.

## Revision R

I wrote R as a fresh synthesis. It inherits the two learned approaches to clarification and finishing reads, without importing either demonstration or a prior policy. The training feedback from GEPA still shows a positive function for an infeasible walk (V01), choosing a route's origin without asking (V02), and refusal to prepare an allowed review (P01). I therefore connect a failed constraint directly to the named negative function, distinguish intent to prepare from execution, and require the user's origin when needed. I kept a source map and added a literal instruction to copy the id field because the pilot showed citation failures. This decision order takes inspiration from Astra's engineering. Exact texts are retained for attribution.

I also switched from folding old requests into the current question to preserving chronological user and assistant roles, within this short panel. The old renderer omits prior assistant replies after the sixth retained pair and can make an old price or booking look like part of the current question. Historical replies are fallible. The existing permission reset still applies. C isolates the same behavior with the original renderer. K applies only the memory change to H. The first seven turns have equivalent windows, so examine turns eight to ten separately. No tool, business rule or scoring change is authorized for this comparison.

Run N and G independently from R under the same search budgets. Keep the selection rule and fresh comparison fixed. Use any further discrepancy between reward and clean conversations to inform the next objective after this study.
