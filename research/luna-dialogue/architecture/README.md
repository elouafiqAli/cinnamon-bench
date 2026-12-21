# Comparing NOOA setups

The architecture reader is a self-contained offline HTML file. It compares the 11 Luna Low setups in the [long conversation study](../README.md). It makes no model requests. The underlying agents and experiment remain unchanged.

For the training decisions, scoring tradeoffs and proposed next experiments, read the [DSPy engineering lessons](../lessons.md).

<details>
<summary>See the two setups side by side on a phone</summary>

![The reader compares checked Astra with MIPROv2 on a 390-pixel screen. The first stages show six recent pairs versus full history and the company instructions used by each setup.](overview-phone.png)

</details>

## Where to start

Use the two setup selectors or **All 11 setups**. The swap button reverses the comparison. The selections carry across all six sections. Open the guide for a list of shortcuts. **Export pair** downloads the two setup definitions, exact instructions, tool catalog, training settings and fresh metrics as JSON. It excludes evaluation transcripts and writer feedback.

| Comparison | What to inspect |
|---|---|
| B → H | The extra protocol, evidence index, native check and host enforcement on top of the earlier Astra design. |
| H → K or C → R | Same policy text with different handling of older user and assistant messages. |
| H → S | The primary comparison chosen before fresh testing. |
| D → M and S → E | Which instructions MIPROv2 and GEPA changed in round one. |
| R → N and R → G | Round two started from identical instructions with full history. Compare the two validation trajectories. |
| N → G | Compare the selected instruction, the example, the answers and how often the actions differed. |

**Architecture** explains each design decision. Select a stage to inspect both setups. The diagram groups stages for comparison. Actual turns can skip a lookup or return for another batch. **Prompts** displays exact text and highlights unmatched words with a longest common subsequence. White space is preserved when copying. **Tools & rules** shows the union of the tool schemas, along with the conditions for their use.

**Training** links each scored block to the proposal that supplied its instruction. S on the horizontal axis stands for the starting block. The asterisk marks the validation winner. An example can come from a different training excerpt. A serialized writer prompt includes the contract, schemas and training material, which differ from the prompt used to serve a customer. The writer request hash covers the system and user messages together.

**Decision replay** displays the same scenario, repeat and turn on both sides. The markers at the top of each numbered turn correspond to the two agents, in order. Each shortcut at the bottom steps through matching turns for the current pair. **Outcomes** uses right minus left for the paired comparisons. The only preselected challenger was S against H. Ten-turn scripts, two repeats and 12 scenarios limit generalization.

## Cases to inspect in the private reader

- Compare H with N at V08, repeat 2, turn 3. Expand the tool calls to see how a second lookup resolved the outdoor booking.
- Compare H with G at P09, repeat 1, turn 9. Inspect retained messages after a detour and check which room the agent used for its travel calculation.
- Compare H with N at P08, repeat 1, turn 8. The right-hand answer and function disagree about a strict cutoff.
- Compare E with its parent S at P06, repeat 1, turn 5. Inspect the draft and proposal to see the host replace a management action.
- Compare H and K and select **Wrapper trigger**. The bounded renderer prepends “Earlier user requests in order” when it folds older requests into the current user message. “Order” matches the existing risk pattern. The shortcut requires a checked setup, at least one read, a native check, a first match in the wrapper and no match in either the current or folded user requests. In the private study 156 turns meet all those conditions. This is a diagnostic observation. No change was made to the recorded policy.

## Rebuild

From the checkout root with the project's provider extra installed, create the edition based on the public study record.

```bash
uv run --locked --extra providers python -m scripts.luna_architecture --html ../luna-architecture-public.html
```

Supply the original private study directory for all 264 conversations, the event sequence, every draft/check record and the training feedback.

```bash
uv run --locked --extra providers python -m scripts.luna_architecture \
    --root ../cinnamon-dialogue-private --html ../luna-architecture.html
```

Both editions contain the benchmark scripts, generated instructions, answer keys and synthetic examples. The public version omits private evaluation replies, per-call replay and GEPA user messages. The private builder checks the ledger against frozen public results, reconstructs the writer requests and verifies their hashes. It fails on disagreement. Keep private outputs outside Git.

User and assistant history, evidence pairs, conditional prompt suffixes and function menus are reconstructed using the original serving code and the recorded event sequence. Reads, event types, proposals, host changes and delivered outputs come from the recorded visits. The reader does not recreate hidden reasoning, raw provider envelopes, missing malformed arguments or retry timing. The function catalog can list a view while the host separately blocks unauthorized access.
