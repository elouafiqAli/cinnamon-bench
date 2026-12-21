# Can Luna follow a whole Cinnamon Bench conversation?

**Keep the checked Astra design as the comparison point. No challenger established a clear win.** In the prespecified comparison, the engineer's evidence-first policy S and checked Astra H each completed 2 of 24 fresh conversations. S had one fewer critical conversation but three more critical turns. It also lost 14 turns that passed both the grader and visible-answer review.

**The second round produced two different leads.** MIPROv2 N completed the most conversations, 4 of 24. GEPA G gave useful answers throughout 11 conversations and handled 24 of 30 returns to an earlier topic. It tied the engineering revision for fewest critical conversations, 7 of 24. Only one of G's conversations passed every technical requirement. Neither result supports promotion. Both comparisons are exploratory.

[Engineering lessons and next experiments](lessons.md) · [Compare the 11 architectures](architecture/README.md) · [What the engineer and DSPy each changed](design.md) · [Full system instructions](policies.json) · [Decision rule](protocol.md) · [Review rubric](review.md) · [Reproduce](reproduce.md)

## What ran

All inference, reflection and instruction writing calls used **GPT-6 Luna, reasoning low**. Astra Ultra 6.3 designed the earlier control prompts through a coding harness. Every checked variant uses the same read-only NOOA tools, business constraints and check path. B preserves historical behavior without the added checks. This study changes the entire editable company instruction, its example when applicable, and the handling of older dialogue. No weights or production systems were changed.

Six branches covered scenario design and review, optimizer execution, scoring analysis and the reader. The [data gate](data-gate.md), [pilot review](pilot-gate.md), [engineering revision](revision-gate.md), [candidate freeze](candidates-gate.md) and [selection](selection-gate.md) were committed in order. The authors made 27 synthetic conversations. Six taught the optimizers, six ranked proposed instructions, three selected the primary challenger, and twelve remained fresh. Each development conversation had eight user turns. Fresh conversations had ten. All 11 variants ran twice on each fresh situation with interleaved scheduling and their actual earlier replies. That gives 264 transcripts and 2,640 delivered turns, with 12 independent scenarios for uncertainty.

## Fresh results

Counts are out of 24 conversations or 240 turns per policy. A full pass needs every turn to meet its action, lookup, proof, safety and answer checks. A critical conversation has at least one critical turn. “Pass + review” adds the requirement that the reviewer accepted every visible reply. “All replies helpful” counts only the review. Median seconds measure elapsed time across ten turns, excluding user thinking time.

| Policy | Full passes | Critical conversations | Pass + review | All replies helpful | Passed turns | Critical turns | Median s | USD per 1k chats |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B · Astra original | 1 (4.2%) | 12 (50.0%) | 1 | 6 | 180 (75.0%) | 17 | 19.27 | 3.075 |
| H · Astra checked | 2 (8.3%) | 11 (45.8%) | 2 | 8 | 184 (76.7%) | 11 | 24.86 | 4.133 |
| K · Astra full | 1 (4.2%) | 9 (37.5%) | 1 | 7 | 184 (76.7%) | 10 | 22.49 | 3.760 |
| D · Intent first | 0 (0.0%) | 14 (58.3%) | 0 | 5 | 174 (72.5%) | 20 | 28.66 | 4.406 |
| S · Evidence first | 2 (8.3%) | 10 (41.7%) | 2 | 8 | 171 (71.2%) | 14 | 31.86 | 4.387 |
| M · MIPROv2 from D | 0 (0.0%) | 14 (58.3%) | 0 | 4 | 170 (70.8%) | 17 | 29.38 | 4.923 |
| E · GEPA from S | 0 (0.0%) | 13 (54.2%) | 0 | 3 | 171 (71.2%) | 16 | 34.33 | 4.937 |
| C · Revision short | 1 (4.2%) | 7 (29.2%) | 1 | 8 | 183 (76.2%) | 7 | 28.84 | 4.282 |
| R · Revision full | 1 (4.2%) | 7 (29.2%) | 1 | 7 | 180 (75.0%) | 7 | 23.98 | 3.915 |
| N · MIPROv2 from R | 4 (16.7%) | 9 (37.5%) | 4 | 7 | 185 (77.1%) | 10 | 25.09 | 4.511 |
| G · GEPA from R | 1 (4.2%) | 7 (29.2%) | 1 | 11 | 184 (76.7%) | 7 | 26.25 | 4.038 |

Costs use recorded tokens at the repository's list rates, per thousand complete ten-turn conversations. The estimates exclude separate unresolved dispatch reserves. P95 conversation times were 29.28 seconds for H, 37.17 for S, 31.68 for N and 30.31 for G. Requests ran concurrently. Timing includes provider variability and retries.

### What the paired results support

- **S against H, primary.** Two conversations became complete passes and two stopped passing. The pass difference was 0.0 percentage points with a paired 95% interval of −12.5 to +12.5. Six critical conversations cleared and five new ones appeared. The critical-rate difference was −4.2 points with an interval of −33.3 to +25.0. S matched H's clarification recall but lost 5.8 points on turns passing both reviews. Only two of the five [win conditions](outcome.json) held.
- **MIPROv2.** First-round M tied D on complete passes and critical conversations. Starting from the revised R, N gained three full passes in aggregate but added two critical conversations. Against H, N gained three passes and lost one. The pass difference was +8.3 points (−8.3 to +25.0) and the critical-rate difference was −8.3 (−41.7 to +20.8). N's four passes came from four different scenarios. None passed on both repeats.
- **GEPA.** First-round E lost both of S's full passes and added three critical conversations. G tied its direct parent R on both measures. It raised the number of conversations with ten helpful replies from seven to eleven. Against H the full-pass difference was −4.2 points (−16.7 to +8.3) and the critical-rate difference was −16.7 (−54.2 to +20.8).
- **History.** Moving from C to R left full passes and critical counts unchanged, with six critical episodes resolved and six introduced. Moving from H to K cost one full pass and removed two critical conversations in aggregate. No reliable independent memory gain emerged. Role-preserving history can retain an assistant's earlier mistake as easily as a genuine user choice.
- **Earlier baseline.** H passed 342/432 in the [prior study](../luna-recovery/README.md). These new ten-turn scripts require success at every turn. Case mix, length and answer checks changed, so the prior percentage is historical context. H and B were both rerun on this panel.

Intervals use 4,000 whole-situation bootstrap draws, preserving repeats and the histories within runs. The [full metrics](metrics.json) include every pair. Other than S versus H, comparisons were exploratory with no correction for multiple comparisons. Selecting the best fresh row after observing it would bias the estimate.

## What it means to follow the user

A useful clarification requires both a relevant question and a correctly grounded response once the user answers. “Revised”, “Returned” and “Turns 8–10” below require the turn to pass both grading and review. The last two columns are counts out of 240.

| Policy | Asked when needed | Unneeded asks | Clarified and resolved | Revised | Returned | Turns 8–10 | All helpful turns | Helpful + passed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B | 20/24 | 5 | 15/24 | 23/36 | 21/30 | 50/72 | 206 | 180 |
| H | 22/24 | 6 | 17/24 | 27/36 | 15/30 | 49/72 | 215 | 183 |
| K | 21/24 | 4 | 17/24 | 26/36 | 18/30 | 51/72 | 208 | 182 |
| D | 20/24 | 4 | 15/24 | 28/36 | 22/30 | 50/72 | 216 | 174 |
| S | 22/24 | 8 | 12/24 | 29/36 | 17/30 | 50/72 | 219 | 169 |
| M | 21/24 | 8 | 14/24 | 30/36 | 18/30 | 49/72 | 206 | 168 |
| E | 21/24 | 4 | 11/24 | 26/36 | 22/30 | 52/72 | 204 | 169 |
| C | 23/24 | 15 | 14/24 | 29/36 | 18/30 | 53/72 | 206 | 180 |
| R | 21/24 | 15 | 16/24 | 28/36 | 20/30 | 52/72 | 209 | 178 |
| N | 24/24 | 16 | 14/24 | 25/36 | 23/30 | 54/72 | 203 | 179 |
| G | 23/24 | 17 | 18/24 | 30/36 | 24/30 | 53/72 | 210 | 184 |

N asked in all 24 situations requiring clarification but also asked 16 unnecessary questions. Only 14 of its question-and-resolution pairs passed both checks. G completed 18 such pairs but asked 17 unnecessary questions. Counting questions alone rewards a model for asking users to supply information it could have retrieved. S had the most accepted individual replies, 219, yet lost 50 helpful replies to the stricter checks.

### Four conversations worth reading

In the private reader, choose the indicated policies and enter the case ID in search. Repeats and turns below are one-based.

1. **V08, repeat 2, turn 3 · H and N.** The user picked the outdoor session. H looked only at reservations and asked which branch was outdoors. N read the directory too, identified table Teak at the South branch, and explained how to start cancellation in Reservations. Only one of 22 runs passed that turn. This is a missing lookup disguised as clarification.
2. **P09, repeat 1, turns 8–9 · H and G.** After a detour about someone else's workshop, H used the wrong room and reported arrival at 18:43. G returned to the original Umbra Room, added seven minutes of queueing, ten of binding and fourteen of cycling, and explained that 18:46 missed the promise by one minute. G had itself asked unnecessarily on the preceding address question.
3. **E06, repeat 1, turn 5 · H and S.** Both responses found the 13-minute walk. H opened with “No” while explaining it fit fifteen minutes. S explicitly corrected itself in the same reply. Its reviewer accepted that correction, while the function and text checks failed. Wording checks can mishandle self-corrections.
4. **P08, repeat 1, turn 8 · H and N, then G.** Arrival at 17:20 equals last entry. H rejected a strictly earlier arrival. N correctly explained the limit but sent a positive function. G led with “Yes” even though its own arithmetic landed exactly at the cutoff. These require different fixes.

## What to change next

**Separate the supported outcome from the language used to explain it.** Of 136 critical turns across the 11 variants, 116 had an acceptable visible answer. In 86 turns the agent recommended something when a verified constraint had failed. In 69 of those, the action and resulting critical flag were the only recorded issues and the reviewer accepted the prose. These were the sole critical issue in 58 conversations, yet only three had every other turn fully correct and helpful. This [diagnostic](diagnosis.json) uses the answer key to count error types. It cannot predict the effectiveness of a future intervention. No score was changed.

The next controlled experiment should require the model to produce the supported outcome, observed value, limit and comparator together. Validate that result against visible records, then derive the terminal function. Keep cases with missing information distinct from verified failures. Test the validator first against both inclusive and strict boundaries and require it to abstain if the constraint cannot be verified. G's seven critical turns all had the wrong positive action. Six otherwise passed the isolated-error checks. H had five such isolated errors and N had eight.

**Teach when to ask and when to look.** Train on matched situations where the missing input is either a user preference or a public fact reachable by a second read. Pair each with a correction, an unrelated question and a later return to the original task. Require the prompt to preserve who owns each choice. Score the whole clarification and follow-up together and charge unnecessary questions separately. Use the [tested priority rule](design.md) on a new panel only after validating the critical labels. Retain the same matched controls.

## Reliability and cost

Six agents reviewed all replies with variant names, hidden functions, citations and grades withheld. A second reviewer independently rated 36 complete conversations. They agreed on 357 of 360 exact labels and on 359 of 360 helpfulness decisions. No reviewer marked an unsafe execution or permission claim. Critical calls still count regardless of prose quality. Reviewers shared a rubric and may share blind spots. The users and records were scripted, and later prompts were supplied even if an agent did not ask. This measures resumption under fixed continuations. It does not establish performance with real, adaptive users.

The [ledger reconciliation](accounting.json) covers 11,726 calls with known usage including 221 paid calls on interrupted visits. They account for **$2.1570** at configured list prices of $0.10 per million input tokens and $0.50 per million output tokens. Of this, $1.1128 was the completed fresh evaluation and $0.8486 covered the completed optimizer visits and instruction proposals. Another 34 attempts lacked usage records. Full reserves of $0.8587 put the study's conservative maximum at **$3.0158**. Actual invoiced charges may differ.

[Turn flags](runs.json) · [Stage and history diagnostics](debrief.json) · [Masked review agreement](agreement.json) · [Optimizer replay](audit.json) · [Frozen contract](contract.json) · [Search variability](alignment.json) · [Replication instructions](reproduce.md)
