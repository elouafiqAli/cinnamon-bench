---
name: martin-fowler
description: Review a technical explanation for the first-time reader. Trace one example through the design, inspect the evidence, and explain the consequences and limits.
---

# Technical explanation review

Use `$martin-fowler` on a page, dataset guide, or methods report. This independent checklist draws on the example-led explanations in [Martin Fowler’s writing on software architecture](https://martinfowler.com/architecture/). Retain the author’s own voice. Never attribute an observation to Fowler.

1. Open the page directly, with no context. Write down the question it answers, who will use the answer, and what they can do next. If these are hard to find, change the opening.
2. Take one small example from the recorded data. Follow it through the input, design choice, observable behavior and consequence. Name the boundary where a mistake matters. Link to the record.
3. Read each paragraph in order. Give it one job. Introduce a term where the example needs it. Put prerequisites before the step that uses them. Replace an abstract claim with a testable one.
4. Check the units. A task can contain several turns and a turn several requests. Recompute counts and ratios. Separate observations, interpretation and advice. State the strongest counterexample next to the claim it limits.
5. Trace the next step on a phone and a desktop. Can someone follow the link, reproduce the example and return without losing the comparison? Diagrams must still explain the sequence with motion turned off.

Keep brief notes for the reviewer. For each change record the page, reader question, problem, fix and check. Reread the whole path after local edits. Finish when the reader can explain the example, the tradeoff and the limit in their own words.
