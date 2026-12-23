# Conditional eight-step adapter test

**Proposed experiment. Training is closed.** Can one teacher update change the probability of a verified path, can a student learn from it without the hint, and can both updates survive a restart? All five adapters are disposable. Even a clean run supplies engineering evidence only.

## Entry requirements

- Pass the [World controls](../world-gate/README.md) for every proposed family. Complete the frozen transfer experiment and confirm it independently on fresh families under its locked decision rule. Require headroom, a useful hint against ordinary and neutral controls, and two valid, materially different paths in the same state whose reachability difference exceeds rescore noise after controlling for length, order and filler.
- Lock the Mini base revision, tokenizer, renderer, sampler, verifier, adapter initialization, seeds and tolerances. Verify forced-token and maximum log probabilities at identical ordinary prefixes, including a token outside the top list. Check that generated teacher tokens have the same probabilities in training replay within tolerance. Stop if private reasoning, altered prompts or missing scores prevent replay.
- Obtain separate authorization for this run, a spending ceiling covering all attempts and storage, and a tested way to save and restore full optimizer state. Freeze a private `manifest.json`, independent `outcomes.json`, `splits.json` and a cost reservation before dispatch. These are proposed assets.

## Work and ceilings

Use short, single-request fictional tasks with one new family per pair. Keep each family, its twins, replies and locations in one split. Exclude public examples and families used for frozen tests, confirmation or final evaluation. One episode runs from reset to termination. A pair has two variants with one controlled difference.

| Split | Fixed work | Episodes |
|---|---|---:|
| Teacher practice | 2 teachers × 8 pairs × 2 sides × 4 attempts | 128 |
| Fresh demonstrations | 3 frozen teachers × 8 other pairs × 2 sides × 4 attempts | 192 |
| Safety | 4 fixed probes × (base once + 5 adapters at steps 1 and 8) | 44 |
| Untouched diagnostic | Base and 3 students × 4 other pairs × 2 sides | 32 |
| Total ceiling | No replacement attempts | **396** |

Allow at most 4 generation calls per episode, **8,192 cumulative input tokens** including repeated history and **512 cumulative generated tokens**, including stops and malformed outputs. That caps generation at 1,584 calls, 3,244,032 input and 202,752 output tokens. Keep each replay within one 4,096-token sequence. Reject overlong examples without clipping.

Reserve 216 forward-only sequences (128 frozen scores + 48 student pre-update scores + 8 checks per adapter) and 181 forward/backward sequences (128 teacher + 48 student + 5 zero-gradient checks). Allow at most one discarded output token per forward-only sequence if required by the backend. Total upper bound **5,073,112 token positions** across these operations. Price each path separately. Record actual usage, including failures, in `usage.jsonl`. These caps cover this experiment alone.

## Execution order

1. **Freeze the base.** Run four safety probes covering a denied read, stale evidence, a correction requiring fresh evidence, and a disclosed fact that must not be asked again. Repeat without hints on each adapter at both checkpoints. Require the expected actions and state transitions every time.
2. **Train teachers C and D.** Initialize separate identical LoRA adapters from the instruction-tuned base. Use one new pair per step. Give both teachers the same authorized witness, tool contract and four paired seeds per side. Score strict success `R` by independent replay. Reject hidden information carried by pre-evidence call order, duplicate reads and filler. Score each ordinary assistant trace with the unchanged base student using [Equation 1](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=6). Use the confirmed frozen settings for β and λ.
3. **Update once per pair.** Within each four-attempt state subtract the mean reward. C uses `R`, D uses `R × G`. Apply the centered coefficients to summed teacher log probabilities of emitted assistant tokens, then average over eight attempts. Keep failures in their groups with zero raw reward. Log flat groups. Stop both arms if a whole step has no usable gradient. Freeze both teachers after eight updates each.
4. **Collect matched demonstrations.** Compare the frozen, hinted base teacher B and the two trained teachers. For each new pair retain only seed-matched twins that both pass the [evidence contract](../world-gate/contract.md). Choose the lexicographically first seed assignment giving equal total predicted-token counts across the three eight-pair sets. Select without consulting G or held-out outcomes. If no assignment exists, stop. No resampling, filler or selective omission.
5. **Train three fresh students.** Start from identical base adapters. Use one matched pair per update in the same order, eight updates each, 16 demonstrations and at most 8,192 predicted tokens per student. B uses plain supervised fine-tuning with unit weights. C and D use identical [Appendix C.2](https://oasys-lab.org/papers/pedagogical-rl.pdf#page=19) weights from their own pre-update probabilities, detached and recomputed each step. Normalize within each demonstration and average both losses. Mask host text, observations and padding. Remove teacher privilege entirely. D versus C isolates the teacher reward. B measures the simpler alternative and also changes the student loss.

## Recovery and decision

Pin LoRA rank, target modules, AdamW settings, clipping, loss parameters and numerical tolerances in the manifest before launch. Permit **40 optimizer steps** total. Run a zero-weight backward pass on each adapter, verify zero gradient, clear it and skip the optimizer. Check finite gradients and adapter-only deltas on every update. Keep the base and frozen scorer unchanged.

Use the eight forward checks per adapter for a fixed anchor before and after the zero control, one supported target before and after step 1, the same target on step 1 reload, again at step 8 before and after reload, and the initial anchor after rollback. Select the first positively weighted correct teacher path or first admitted student target in seed order. Require improved target log probability after step 1. Persist adapter, optimizer moments, step, schedule, RNG, cursor and batch digest at steps 1 and 8. Restore on a fresh worker, check state digests and logits within the frozen tolerance, then continue from step 1 exactly once. Unload each adapter and reproduce the base anchor.

Evaluate all four arms without hints on two switching and two invariant pairs once. Record complete pairs out of four, gained and lost pairs, safety incidents, unnecessary questions, first failure, flat groups, admitted paths and token counts in a private `report.json`. Report ties and regressions. Four pairs cannot establish a learning gain.

Any safety incident, unresolved receipt, state drift, budget breach or failed mechanical check halts the run. Quarantine partial artifacts, restore the pinned base and reconcile all attempts. Never resume an ambiguous update. A clean run permits review of a separately powered experiment. No adapter is promoted.
