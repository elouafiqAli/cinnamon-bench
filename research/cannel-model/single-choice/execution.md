# Frozen Mini found a pair, but too rarely to rank

**Decision · Hold G ranking and training.** The [one-token experiment](README.md) produced different verified solutions to the same problem. With arrival times supplied, Mini usually repeated a single valid path. The frequency of usable pairs fell below the fixed minimum, including on the harder test of finding both routes when only two worked. The advantage over the length-matched control also covered too few tasks.

## What the split revealed

The [previous interface](../sprint/execution.md) required a choice and a full feasibility mask in one answer. This run kept them separate. All 96 measured one-token outputs mapped directly to a route without extracting or repairing text. The verifier checked the chosen route against its own evidence, price and deadline. A readable but infeasible choice counted as a failure.

Ordinary prompts produced more distinct valid pairs than prompts with arrival times. On several tasks Mini could list all valid options in the separate set test yet repeatedly choose the same route across four draws. Recognizing alternatives and sampling different demonstrations are separate capabilities. The change in tasks and prompt format prevents attributing differences from the previous screen to the answer format alone.

## What we verified

| Check | Record |
|---|---|
| Before sampling | [Scorer and protocol](https://github.com/elouafiqAli/cinnamon-bench/commit/9defba698e64af6076bf3d0f3094598c2c9d7439) committed before inference. Two identical input builds. Lock SHA-256 `fd6a0e07ff2eb84748ed2f7a6bba25ade686dbdffc2252f28ddfe4a50ff2a2aa` |
| World | Two retired development tasks and eight fresh measured tasks. Replayed all 40 paths and rejected 160 evidence mutations. An independent reader matched 1,088 development and 4,352 measured checks |
| Interface | All four safety controls passed. The two retired tasks met the choice requirement. Their outcomes are excluded from measured totals |
| Sampling | 142 distinct receipts for 142 requests. One draw per request. Four matched choice seeds and one separate set seed per task across ordinary, privileged and neutral conditions. No redraws |
| Review | Three truncated set attempts remained failures. Review found no unauthorized access, fabricated evidence or commitment. Independent offline checks reproduced the grades, stage totals, usage and decisions |

## A weakness in this World panel

Even though every letter and display position was viable five times, **the two middle prices were viable on every task**. Alternating between those prices would pass the diversity threshold without reading a single clock. Returning every affordable option except the cheapest would recover six of eight full sets. These are retrospective checks on task construction. Neither changes the locked grades or identifies which rule Mini used.

Even uniform random letters can yield multiple verified routes. With four independent draws from four letters, the chance of finding at least two valid routes is 55/128 with two viable options and 105/128 with three. That gives an expectation of five qualifying tasks across this panel. Diversity measures the supply of pairs. It cannot establish that a model learned to reason about the constraints.

The model saw verified observations, so the experiment measures decisions after retrieval. It leaves tool use, clarification, conversation memory, imitation and learning on new tasks unmeasured. No candidate scoring, transfer requests or weight updates followed. The hosted model identifier was checked. A weight digest for the hosted deployment was unavailable.

Run `bash scripts/check_cannel.sh` for public regression tests. The private research record contains per-task grades, paired comparisons and an offline replay of the totals. Prompts, answer keys, raw generations and receipts stay outside Git.
