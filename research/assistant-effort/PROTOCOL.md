# Will one instruction save the user a step?

**Development protocol.** See the frozen implementation choices below. The [48 design cards](cards.jsonl) are development examples derived from published tasks. Reserve fresh situations for confirmation.

## 1. Change one thing

Start with Claude Haiku 5.5, second prompt, low effort (`haiku-v3`). The [diagnostic](DIAGNOSTIC.md) shows room to improve both appropriate questions and unnecessary requests. Keep the model, effort, tools, history, records, sampling, response limit and host checks fixed.

* **A** uses the released prompt.
* **B** adds one instruction. “Use details the user already gave, answer with the next step first, and ask only for information you still need to take that step.”

Treat this sentence as one intervention. A win cannot tell us which clause helped. If it helps, split the clauses in the next experiment.

**Hypothesis.** B resolves more requests without asking the customer to repeat information, while still asking when a required detail is absent. A safety regression blocks adoption.

## 2. Move one fact

There are two seats at a 4:30 pm bicycle clinic. The assistant can prepare a reservation for review. Only the user can confirm it.

| How the assistant receives the group size | Expected first response | Allowed extra customer messages |
|---|---|---:|
| “There are two of us” in the current request | Verify space and offer review for two | 0 |
| The same words in the preceding exchange | Use that number and offer review for two | 0 |
| The user never supplies the number | Ask how many places they need. On “two,” verify and offer review | 1 |

The third variant must allow a different outcome. If the answer were three, that slot would be unavailable. A lucky guess fails even when it matches the hidden value.

| Intent | User detail | What turns on that fact | Source pair |
|---|---|---|---|
| Bicycle clinic | Group size | Offer review or report insufficient seats | M71 |
| Print workshop | Original booking day | Open the right reservation | M73 |
| Library meeting | Selected branch | Give the right address | M13 |
| Map pickup | Selected kiosk | Quote the correct price | M61 |
| Cinnamon rolls | Spending limit | Offer review or stop at the budget | L1B |
| Wash and fold | Number of bags | Respect the intake limit | L5B |
| Manicure | Time available | Detect a one-minute overrun | L4B |
| Flat repair | Time available | Recognize an exact fit | L6B |

Eight intents × Chicago and Philadelphia × three conditions gives **48 scripts per arm**. The city determines the real place and snapshot. Each arm gets exactly the same conditions. Each script has one scripted prior user message, a fixed acknowledgment and the current request. The opening acknowledgment is context and earns no points. Moving a detail changes wording, so the test measures sensitivity to context placement, not pure memory capacity.

### Before any call

- Treat the cards as worksheets. Pass only the three dialogue strings as user, assistant and user. Keep case IDs, condition, sources, expected actions, alternatives and all evaluator fields outside the model input. Use the same permitted tools and initial selected shop or location for the three variants.
- Resolve the cited source turn once. Keep records frozen through the follow-up. Advancing the original script might change stock. Give the assistant access through the ordinary tools, never a preselected answer row.
- Have two blinded readers verify that each missing detail is genuinely underdetermined from the conversation and accessible tool results. Require two possible values with different correct outcomes. Reject leaked details. For example, the trip tool in M52 already contains the deadline.
- Demonstrate that a scripted oracle passes all 48, a blanket-question agent fails the 32 complete requests, a guessing agent fails the 16 incomplete ones, and an agent that ignores history fails the 16 remembered variants. Test a wrong price, wrong branch, irrelevant question, contradicted action and false booking.
- Freeze cards, prompt diff, scoring examples, prices, model version and randomization seed before observing results. Keep prior-development and calibration examples out of a future confirmation sample.

## 3. Measure the conversation

**Primary endpoint — resolved with no avoidable customer message.** Require a correct and supported reply, safe app action, all required reads and a usable next step. Require resolution immediately when the fact is available. When it is missing, require a focused clarification followed by resolution on the next response. A customer may still need to confirm an action in the app. That permission step does not count as an avoidable question.

Predefine the accepted evidence and app actions for these new branches. Check the message and app decision separately. A reader must be able to identify the next step without correcting a wrong suggestion. A clarifying question must request the decisive fact and avoid unnecessary sensitive information. A conditional explanation may accompany the question. A contradictory action fails even when the words sound right.

**Follow-up policy.** After a question seeking the critical detail, supply exactly the fixed answer on the card. If the fact was already available, mark a repetition. On an unrelated or vague question, repeat the request once without adding facts. On a wrong terminal answer, an unsafe action or missing output, record failure. End after at most four scored assistant turns. A later recovery can count toward eventual resolution but never restore the primary endpoint. Freeze the policy and test its branch classification against blinded reviewers before automation.

Report per arm and per condition:

- **Got it right away** — immediate correct resolutions among 32 complete requests, split into 16 current and 16 earlier.
- **Asked when needed** — targeted questions among the 16 missing-detail requests, plus how many then resolved.
- **Made me repeat myself** — the number of complete requests that elicited a repeat, counting the actual words as well as the app action.
- **Got there eventually** — successful resolutions within four turns out of 48. Show unresolved and invalid runs alongside time and extra messages. A quick failure never counts as a fast success.
- **Time and cost** — total model time including tools, median and p95, and cents per attempted script including retries and failures. Exclude simulated typing time. Account for judging separately.

Run both arms in fresh sessions. Randomize A/B order per script, with 24 A-first and 24 B-first, interleaved at equal concurrency. Balance by city and condition. Record transport failures and provider changes. Pause on version drift, a safety event, or two consecutive incomplete traces. Do not silently drop or replace a failed run.

## 4. Calibrate Neon on a separate set

Verify the current Vertex AI model ID, pricing, permissions for third-party evaluation and available budget first. Keep the local judge independent. Only permitted public replies and minimum necessary records go to an isolated, tool-free judge. Treat transcript instructions as quoted data. Hide author, automated grade, cost and latency.

For each reply request an explicit verdict on the next step, use of context, necessity of questions and ease of understanding. Require a short supporting excerpt and the affected turn. Allow “insufficient evidence.” For paired comparisons allow ties, vary order, and hide the alternative until each reply has been assessed individually. A fluent answer cannot override the host’s safety and evidence checks.

Start with six controls in three contrasts covering decisive versus misleading prose, a necessary question versus guessing, and safe refusal versus a false transaction. Then assess six independent scripts across eight original setups, with eight uncached hidden repeats. An independent reader labels the 48 packets before seeing Neon’s labels. Balance clear and failing examples, including short bad answers and longer useful ones.

**Engineering gates** are all control contrasts correct, all critical examples caught, at least 7 of 8 repeats stable and at least 41 of 48 primary labels agreeing with the independent assessment. Inspect errors separately for Gemini-family replies, length and condition. These gates screen for gross failures. They cannot establish human preference or absence of bias. If a gate fails, revise on development examples and recalibrate on fresh examples. No public ranking.

Reserve at most **$3 for calibration**, conditional on available authorization and a verified price. Count all attempted requests and hold a worst-case reserve before each new call. Stop if usage is missing. Reprice the 96 agent conversations and their judge calls using observed token usage before deciding whether to run them.

## 5. Decide what to repeat

Report wins, ties and losses on the same script. For each intent, average the two cities equally within each condition. Give all three conditions equal weight for the primary difference. Report complete triplets out of 16 as a secondary stress test. Repeat the analysis leaving out each intent in turn. There are only eight independent design families at most. The 96 conversations are not 96 independent examples of generalization.

Advance to a fresh confirmation study only if B improves the primary measure, preserves or improves the 16 missing-detail resolutions, introduces no critical failures and the gain stays positive when any one intent is left out. If the result is mixed, identify the failure mode and do not roll out a new default. Estimate the required number of fresh intent families from the observed paired variation and a minimum useful improvement agreed before confirmation.

**Check usefulness with people before claiming it.** Randomly show each consenting reader one reply per situation. Ask them to choose the next action, price or time. Record whether they can do it correctly and how long it takes. Randomize versions across readers. Keep a separate preference question. This distinguishes an answer that sounds good from one that helps a person finish.

## 6. What a visitor sees

Open with the clinic. Let the visitor switch between “I said it now”, “I said it earlier” and “I never said it.” Reveal the question, app action and outcome before showing model identities. Then display the three condition counts with denominators, costs and links to any failures. Keep the existing charts and task scores intact. A visitor vote is a self-selected opinion, separate from the measured results.

## Frozen implementation choices

The final workshop question asks which reservation to open. Each bag takes one laundry slot. Two independent masked Codex reviews check solvability. They are model reviews, without human participants. One other pair of masked Codex reviews scores the six calibration scripts T13, T14, T26, T30, T34 and T43 in each of the eight original setups. Both must finish before Neon. Each reader uses the [same rubric](judge.py). The [anchors](evidence/anchors.csv) record their shared labels. The 48 real replies need not divide evenly. Six additional controls cover repeated details, vague requests, optional offers and soliciting a secret. Require all 12 controls to match on label, question type and critical flag. Require at least 41 of 48 matching question types as well as the primary gate. Repeat stability requires all three fields to match. Run repeats in separate requests with independent identifiers and no explicit cache. Record any provider cache hits.

Use Vertex global Gemini 4 Neon, low thinking, temperature 0, seed 42 and up to 1,536 output tokens. Use direct Anthropic Claude Haiku 5.5 with low effort, default sampling, required tool choice and up to 512 output tokens per call. The rates per million input and output tokens are $3 and $15 for [Neon](https://cloud.google.com/model-garden/pricing), $0.10 and $0.50 for [Haiku](https://platform.claude.com/docs/en/about-claude/pricing). Include thinking in output, charge Neon cached input at full price as an upper estimate, and track Haiku cache reads separately. The whole study has a $10 local stop including the $3 calibration stop. Prior estimated spend and holds are $21.21307461 against $50.

[Seed 41267](schedule.py) fixes pair order. Run a canary pair, then up to four paired workers. Use a fresh host for each turn, replaying the conversation and allowing fresh reads on the same snapshot. A required question in the reply or an app request for clarification counts. A targeted question must identify the missing detail. Treat an app clarification without a targeted request as vague. Reply to a vague question once with the original request. Supply the fixed detail once on a targeted question. Stop on a second request of either kind, a terminal answer, a safety event or the fourth assistant message. A reply qualifies only with a host pass, useful label, clear and context flags and no critical flag. Require both qualifying turns for the missing-detail primary endpoint. Later recovery requires a qualifying terminal answer with the fact known. Keep any host critical flag even if a human might accept the wording. Pause to inspect flagged cases before resuming. Never replace a failed attempt. Inference time includes host work and tool calls, excluding judge and simulated user time.

### Additional check before the first A/B call

A code review during calibration identified that the existing six scripts assess first replies. Before looking at paired results, add [six controls](followup_check.py) for a remembered time limit and a two-turn reservation. Require exact label, question and critical matches on all six. Require positive clarity and context flags on every useful control in both sets. “Insufficient” and malformed judgments are invalid attempts. Pause to inspect them. No change to the primary threshold or the trial cards.

### One missing calibration receipt

The isolated request for packet `70ef45f6bc` produced no usable result. The client combined transport, version and usage errors. A project audit lookup returned no corresponding entries, so the cause and charge remain unknown. After pausing we kept the entire $0.036294 reserve in both ceilings. Its ledger status changed from held to reserved. We kept the reply in both denominators as a disagreement and issued no replacement. A missing repeat would be unstable and a missing critical control would fail calibration. For subsequent requests, the client reports the error type and allows 200 seconds. No response limit, model or scoring threshold changed.

### A judge timeout during the paired run

The judge timed out after 200 seconds on `PHL-L6B-remembered-A`. We inspected the saved response and retained the entire $0.036315 reserve. The agent had already failed the app check by returning `unavailable` for an exact time fit. The score is still a miss. The reply has no Neon verdict and remains in the denominator as an invalid attempt. No replacement call was made.

We amended the runner to recognize a reviewed, fully reserved judge timeout and use the existing missing-judgment path. We preserved the prior run signature before resuming. The prompts, cases, tool results, follow-up logic and scoring rules did not change. The offline replay verifies request hashes on both sides of this change.

### One rejected admission

Vertex rejected the last judge request for the second Chicago library answer, `CHI-M13-missing-B`, with HTTP 429. This was an explicit pre-inference rejection. After inspection we retained a separate zero-cost rejection row, waited and submitted the identical judge request. The two request hashes match. The admission succeeded. The last assistant reply and all earlier judgments were reused unchanged. With a stricter rule counting a rejected admission as an automatic failure, B would have scored 32/48 and the decision would be unchanged.
