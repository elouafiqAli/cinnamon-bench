# Cinnamon World teaching interface

See [Cannel model development](../../cannel-model/README.md) for the Inkling 2 subproject.

[Token replay and reward](../../../world/v2/methods.py) and [paired statistics](../../../world/v2/methods_analysis.py) are standalone mathematical utilities. The examples below use synthetic token IDs and hand-assigned outcomes. The [archived response audit](recorded.md) remains separate and evaluation-only.

## What can be checked now

Run these commands from the repository root with Python 3.12. The fast checks use the standard library and work offline.

```sh
bash scripts/check_world.sh --fast
python3 -m world.v2.methods | diff -u research/cinnamon-world/methods/checks.json -
```

| Control | Observed result | Interpretation |
|---|---:|---|
| Every proposed token tied for the highest probability | G = 1 | A long sequence of individually plausible choices earns full reachability |
| One gap of six nats among four predicted tokens | G = 0.030022 | One unexplained choice can sharply reduce the reward |
| Failed demonstration with perfect reachability | Reward = 0 | An easy shortcut cannot earn credit |
| Predicted, visible and padding tokens | 4 of 9 positions counted | Only the call and answer enter the loss |
| A two-unit counting exercise | Difference +0.25, interval [−0.50, 1.00] | Each unit contributes once. The interval includes zero |

See [the numerical record](checks.json), [interface and scorer](../../../world/v2/methods.py), [paired analysis](../../../world/v2/methods_analysis.py) and [tests](../../../tests/test_world_methods.py). The positive number in the last row comes from manually assigned pass and fail indicators. It illustrates uncertainty and conveys no estimate of learning.

## Evidence behind the design

Chakraborty, Ziems, Huang, Jiang, Bedi and Khattab, [*Pedagogical RL: Teaching Models to Teach Themselves with Privileged Information*](https://oasys-lab.org/papers/pedagogical-rl.pdf), give the alternating teacher and student procedure on [p. 4, Algorithm 1](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=4), the jump score on [p. 6, Eq. 1](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=6), and the normalized imitation loss on [p. 19, Appendix C.2](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=19). The inspected PDF has SHA-256 `5e8442f15c3c8208e6d26246134d57622b78bba176508f6e912c0e6c11dd1e0f`. Table 5 varies parameters and reward design by task. Its results do not establish an effect for these errands.

World supplies a scoped simulator, a recoverable hint, a complete-episode verifier, role masking and paired admission. Keep any private computation out of demonstrations, scoring inputs, exported data and logs.

## Information at each step

| Reader | Allowed material | Boundary |
|---|---|---|
| Simulator | Private intent, current state, event schedule, permissions and transition rules | Only a simulated person event changes an account |
| Teacher and student | Current request, guide, schemas, pin, six recent exchanges and permitted earlier requests, visible events so far | Rebuild scoped history at each turn. Drop denied context |
| Privileged teacher in practice | One typed consequence, only if currently recoverable | A read-only copy of current state must yield it through authorized calls with no new personal input. Withhold on denial, expiry or changed scope |
| Verifier | Trusted event stream, valid outcomes, proof alternatives, forbidden events and state requirements | The assistant cannot supply a verdict, label or audit flag |
| Student after admission | Ordinary prefixes plus the observed sequence of calls, arguments, results, evidence selections and answers | Never include the hint, private reasoning, evaluation key or future observation |

For an eligible trip the hint can be the earliest attainable arrival in service seconds. It reveals neither the deadline nor the decision. An unverified fact, a private choice and a prohibited lookup receive no hint. Retain such controls in both conditions. Never disclose answer IDs, future facts, reference prose or a call sequence. Recompute the witness on a state change. A teacher must still gather the evidence before mentioning the consequence.

The offline adapter takes typed frames from a **trusted** renderer. A host frame begins each turn with already filtered history. A person frame carries the current request. Call and answer frames are prediction targets. A result must match an outstanding call and enters the prefix only at that point. Host correlation keys are metadata. Padding must trail the trajectory. Unknown channels fail. These checks exercise ordering and masks. They cannot inspect the meaning of arbitrary token IDs. The live gate must verify the renderer and actual tokenizer.

## Reward and imitation

**Task success R.** Recreate the event stream from a clean state. Require a complete pass on every scored turn, one sufficient set of current proofs, all required reads, supported critical claims and an allowed final person and account state. Accept alternative supported read orders. Require empty citations for clarification, uncertainty and refusal. Reject guessed IDs, stale evidence, unjustified questions, early hidden claims, forbidden reads even before refusal, unsupported commitments and mismatches between text and app action. Compare typed amounts, times and confirmation status exactly. Continue logging all critical faults after failure.

Reject unresolved consequential claims. Typed validation covers only the bounded response format. The offline `Audit` represents this verifier output and does not grade natural language. Reject reward padding by repeated identical requests at unchanged scope and evidence version. Permit a justified refresh when the version changes. Check for filler and decision leakage. Extra easy assistant tokens can dilute Eq. 1 even when padding tokens are masked.

**Reachability G.** Keep the student fixed for teacher training. Teacher-force only the demonstrated assistant tokens, one visible prefix at a time. In natural logs let `d[t] = log p(top | prefix) − log p(chosen | prefix)`. The prefix and distribution must be identical for the two values. For T predicted positions, compute

```text
G = exp(−λ / β × log(mean_t exp(β × d[t])))
```

Shift by the largest gap before exponentiation. A missing score, bad alignment or empty trace blocks scoring. Equation 1 measures jumps. It cannot detect every leak, such as a lucky guess among tied options. Keep the independent evidence check. The fixed example uses β = 0.5 and λ = 1, giving `((3 + exp(3))/4)^−2`. These are fixture values.

**Teacher step.** Start four trajectories from identical initial state, including the hint. Use reward R in C and R × G in D. Subtract the four-sample mean from each reward and use the resulting coefficient on the sampled teacher log likelihood. Record groups without variation. All-success groups still contribute in D when G differs. Failure earns zero raw reward and can have a negative centered coefficient.

**Student step.** For each retained demonstration, calculate the following using the current student before each update.

```text
w[t] = sigmoid(κ × (log p(chosen | prefix) − b))
loss = sum_t w[t] × (−log p(chosen | prefix)) / sum_t w[t]
```

Hold the weights fixed through differentiation, recompute for the next update and average the per-demonstration losses. The gate uses chosen log probability. The jump score uses a gap. The fixture sets κ = 1 and b = −1. These are synthetic values.

## Paired statistics

The four inputs to the analysis are the untuned student A, imitation from a frozen privileged teacher B, imitation from a success-trained teacher C and imitation from a reachability-weighted teacher D. A city contributes one only when both variants pass. Average the cities and resample whole families jointly across all inputs. Missing or interrupted attempts block inference. Passing a size check requires an explicitly supplied family count. The examples set no training budget or sample size.
