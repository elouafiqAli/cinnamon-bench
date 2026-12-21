# Who designed the instructions?

Every paid call used GPT-6 Luna with low reasoning, including the proposals. These are instruction searches with live tool execution. The network weights did not change. No request went to Astra during this study. Its design comes from the team's earlier iterations with Astra Ultra 6.3 in a coding harness.

## Control and design choices

- **B and H** run the prior company instructions. B has the original native tools. H adds the existing evidence index, check tool and host enforcement. Use H to ask whether a new company design improves over Astra under the same enforcement. K keeps H's instructions and changes only the history renderer.
- **D and S** are the engineer's two independent starting designs. D tracks goals and edits in a continuing conversation. S starts from the claims to prove, tries to disqualify the leading option, and checks whether the function agrees with the answer. Each replaces the editable system instructions at dispatch. The complete supplied texts are in [policies.json](policies.json). The serving adapter adds the same conditional hint when it emits a candidate index.
- **M and E** are the actual first-round winners. MIPROv2 rewrote D and chose one four-turn demonstration. GEPA rewrote S after seeing training trajectories. M added explicit language about resolving conflicts with checks and gathering all needed facts beforehand. E tells Luna to use a clarification once obtained, and to identify whether a request concerns an existing booking, a new request or information before reading.
- **R** is my second engineering design. The [pilot review](pilot-design-review.md) and [development feedback](revision-gate.md) motivated a specific decision order, typed source map and explicit function choices for a limit violation, a feasible review, an active change and a cancelled target. I changed history separately. C runs that text on the original history renderer. Both read the user's actual prior dialogue with Luna.
- **N and G** start independently from the exact same R. N couples a MIPROv2 rewrite to a four-turn example about clarifying and changing an existing booking, then reasoning about a walk. G uses GEPA to rewrite the instructions without an example. It explicitly distinguishes a trip estimate from whether that trip meets the user's limit.

The three new company texts D, S and R were written for this experiment. The four optimizer winners M, E, N and G were selected without editorial polishing. The first pair has different starting points. Only the second pair shares both the initial policy and memory implementation. The two optimizers use different search budgets and proposal mechanisms. Comparisons with MIPROv2 include both an instruction change and an example, so individual credit cannot be assigned to either.

## What remains fixed

The [NOOA adapter](../../scripts/luna_dialogue.py) replaces the entire behavioral prompt, including the earlier city defaults, for new designs. It keeps the read-only business contract and check protocol. Those fixed instructions, the tool descriptions and conditional evidence hints still provide substantial guidance. Nothing in a learned prompt authorizes payment, changes, privacy exceptions or new kinds of action.

For checked policies, the same adapter exposes records from the current request. After a qualifying read the user question can trigger a native check and one extra model dispatch. Other supported decisions can receive an inline host check without another dispatch. The host can enforce a verified quote or replace an invalid proposal. Training gets credit only for the delivered turn. The ledger separately identifies draft failures, model revisions and host corrections. The system never sees the held-out grader, answer key, future questions or evaluation labels.

The standard renderer keeps six earlier user and assistant pairs. Older user requests are folded into the current question, losing old replies and role separation. Full history retains both roles. A permission reset clears history. Rejected or invalid replies can also reduce the number of retained pairs. The earliest possible difference on this panel is turn eight. Changes before then are a useful warning about run-to-run variation. The debrief checks whether the inputs actually differ on each realized path.

## What the searches optimized

The [optimizer notes](optimizer.md) describe the DSPy implementation, including training excerpts, GEPA reflection, Optuna trials and links to the source. Each visit runs the full eight-turn conversation, with the model's own responses in history. Six training situations provide demonstrations or feedback. Six separate situations provide scalar validation scores. Three more select the primary challenger before the fresh panel.

| Path | Visits | Writer calls | Score out of 100 | Whole passes / 6 | Critical / 6 |
|---|---:|---:|---:|---:|---:|
| [D → M](search-M.json) | 78 | 5 | 62.83 → 64.83 | 1 → 0 | 2 → 2 |
| [S → E](search-E.json) | 46 | 4 | 56.83 → 64.17 | 1 → 0 | 3 → 2 |
| [R → N](search-N.json) | 78 | 5 | 64.17 → 76.50 | 1 → 2 | 1 → 0 |
| [R → G](search-G.json) | 46 | 4 | 37.50 → 77.00 | 0 → 3 | 3 → 0 |

The scores are measurements under search, with selection bias. The same R started 26.67 points apart. M's winning text scored 64.83 and 59.00 on repeated validation blocks. The [alignment audit](alignment.json) compares those best draws against a safety-first ranking with each identical text pooled. It is descriptive and never changes selection. With 248 visits and 18 proposals this is a small search over complete policies, with no basis for claiming a global optimum.

## A concrete next training objective

Both first-round search winners improved dense reward while losing a full pass. I implemented a [separate candidate objective](../../scripts/luna_dialogue_alignment.py) and tested its priority bounds across all feasible six-case counts. For each conversation, start with the existing dense score from 0 to 100. Add 601 for a complete pass and 4,207 for a conversation free of critical turns. Sum across six. A single additional complete pass outweighs all possible dense-score changes. Preventing one critical conversation outweighs all lower-priority changes. Recompute these coefficients for a different block size.

This is an offline proposal for the next training round. The current four searches retained the frozen objective. To use the new rule, update the optimizer score scale and replay code together, compare distinct instruction hashes under equal repeated trials, and reserve a new selection panel. Include examples with genuine clarification, facts that change during a detour, and recoveries of an earlier mistake. Blind reviewers should first validate that the critical labels actually capture a customer risk. A brittle citation rule given absolute priority could otherwise dominate useful dialogue.
