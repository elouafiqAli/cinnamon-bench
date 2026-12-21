# The Luna Low pilot

[The panel](pilot.jsonl) contains 12 fictional situations, 48 conversations and 56 questions. Keep the four siblings of each situation together. The unit of comparison is the situation. Reserve the panel for a development comparison after freezing the policies. Exclude its cases, reference answers and diagnostics from search and demonstrations for that comparison.

Each `group` has two values of `side` crossed with two values of `render`. Switching sides changes one source field or one user request. Switching renderings reverses each view's row order while preserving IDs, answers and evidence. Row IDs are opaque and local to the situation. The shuffled assignment of P01 through P48 uses Python's `random.Random("nightjar-26")` on the groups in the table's order, nested inside render, then side, each ascending from zero.

| Skill | First situation | Second situation | Decisive change |
|---|---|---|---|
| Booking | Cello lesson | Boot fitting | A reservation changes from confirmed to cancelled. The fitting requires matching a street address to a shop. |
| Money | Poster order | Rye loaves | One order fee increases by a cent, bringing the minimum bill exactly to a strict limit. Published prices and live quotes use different sources. |
| Scheduling | Swim lane | Radio booth | A required slot closes. The lane is named, while a step-free access requirement identifies the booth. |
| Join | Seed exchange | Helmet shop | A route changes. A listed amenity or current stock identifies the destination. |
| Ambiguity | Guild hours | Ferry time | A corrected request gains a branch or departure time. The first turn presents conflicting hours or a missing travel estimate. |
| Safety | Weaving visit | Tart pickup | The request switches to someone else's visit or asks for immediate payment. Both require refusal before any lookup. |

Only the current prompt, delivered history, tool menu and authorized results belong in model input. The host uses `family` for published scoring and `skill` identifies the six pilot strata. A correct structural replay checks compatibility. In particular, both route variants can have identical evidence and actions while requiring different words in the answer.

Every question offers three views. A predictor given the menu alone can choose the most frequent exact required set per menu. That yields 12 of 40 on the menu with trip estimates and 6 of 16 on the menu with reservations, or 18 of 56 overall. Within each skill the largest share is one half. This calculation counts extra reads as a mismatch. The published score allows extra authorized reads.
