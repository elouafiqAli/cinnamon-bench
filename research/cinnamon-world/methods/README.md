# Pedagogical RL for a pickup that fits the trip

**The product promise is one reliable answer before checkout.** A commuter tells the app when they have to be home. The assistant uses that deadline, asks once if it is missing, checks the current shop and trip, then hands control back. A one-minute queue change can turn an 18:10 arrival into 18:25. The person needs to know before paying.

[Product and buyer](product.md) · [Recorded Mini failures](recorded.md) · [Implementation gates](engineering.md) · [PERT and slack](schedule.md) · [Backend tests](backend.md) · [Experiment](protocol.md) · [Budget](compute.md)

## The first experiment to fund

**Can the untuned model finish after one question?** On 16 historical scripts with a missing detail, Mini had 11 invalid openings, asked five targeted questions and passed zero complete scripts. This motivates checking the native interface and fresh follow-up evidence first. A corrected interface can itself account for a gain.

1. **Prove the transport.** Force an ordinary token outside the top choice. Demand both log probabilities on the identical visible prefix, exact call boundaries and zero leakage. Stop if the backend cannot supply them.
2. **Prove a complete task.** Use the first 16 ordinary slots in the planned independent probe. Target at least six of eight matched known/missing pairs, at least seven of eight known-detail passes and zero invalid responses, critical incidents or unnecessary questions.
3. **Prove that teaching helps.** Only after privilege, optimizer and data-coverage checks, compare students with matched training budgets. Aim for ten additional complete city pairs out of 96 at development for the reachability teacher over the success-only teacher. Keep the independent sealed decision separate.
4. **Prove a reason to buy.** Compare with a deadline field and a conventional assistant using the same deterministic planner. Test verified resolutions and safety in shadow mode before any commercial rollout.

These are proposed gates. This repository contains a replay of prior Mini outputs, scripted world tests, a dependency schedule and mathematical fixtures. No new Mini inference, training, sealed comparison or customer trial occurred. The 48 open examples stay out of fitting and model selection.

## Learning hypothesis

**Proposed comparison.** Give two copies of Inkling 2 Mini the same practice opportunities. One teacher earns credit for solving the entire errand. The other earns more credit for solutions the frozen student can follow. After imitation, test each student alone. Success requires getting both sides of a changed fact right in the same city. Track unsafe actions and needless questions alongside success.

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

The proposed adaptations are a scoped simulator, a recoverable hint, a complete-episode verifier, role masking and paired admission. Use one teacher phase and one imitation phase. Omit the optional student RL step. Keep any private computation out of demonstrations, scoring inputs, exported data and logs.

The pinned Cannel [boundaries](https://github.com/elouafiqAli/cannel-bench/blob/14bb2a0cfc3938fe91590d7bdad7e54a22622be8/AGENTS.md) and [curriculum conventions](https://github.com/elouafiqAli/cannel-bench/blob/14bb2a0cfc3938fe91590d7bdad7e54a22622be8/curriculum/README.md) were read at revision `14bb2a0cfc3938fe91590d7bdad7e54a22622be8`. The former names Small. Mini is the proposed target here. No equivalence between them is assumed. Keep the existing Mini E study untouched. Follow the convention of paired worlds, host-mediated visibility, local generation, independent checks and bounded history. This proposal changes the host balance and requires an independent custodian to keep the sealed panel inaccessible.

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

Keep structural and independently reviewed decisions separate. Route consequential language that typed rules cannot settle to masked review. An unresolved consequential claim blocks admission. The offline `Audit` represents this verifier output and does not grade natural language. Reject reward padding by repeated identical requests at unchanged scope and evidence version. Permit a justified refresh when the version changes. Check for filler and decision leakage during review. Extra easy assistant tokens can dilute Eq. 1 even when padding tokens are masked.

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

Hold the weights fixed through differentiation, recompute for the next update and average the per-demonstration losses. The gate uses chosen log probability. The jump score uses a gap. The fixture sets κ = 1 and b = −1. A proposed practice-only calibration fixes β = 0.5, λ = 1 and κ = 1, then sets b to the pooled tenth percentile of chosen log probabilities on verified eligible probe successes, with linear interpolation. Inspect the resulting score spread and weight distribution. Stop on no usable data or numerical degeneracy. Record and freeze these choices before fitting. No threshold was fitted here.

## Further gates

1. [Population isolation, probe and four-arm design](protocol.md) specifies the comparison, admission policy, analysis and stop rules.
2. [Compute and cost worksheet](compute.md) separates future trajectory counts from billable work. No live step is authorized by these documents.
