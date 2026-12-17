# When should an assistant ask?

[Cinnamon Bench 0.11](https://github.com/elouafiqAli/cinnamon-bench/issues/27) · Planning record · 17 December 2026

A customer orders two rolls if they fit a budget. Can the assistant use a limit stated earlier, ask if the number is missing, and avoid offering an order until it knows? Compare the 19 released setups on one decision at a time. Preserve the original 184-task results and the separate paired Haiku experiment. The project owner requested execution and a public guide. The earlier $50 ceiling, provider permissions and read-only simulations still apply.

## Delivery matrix

Each row belongs to milestone 0.11 and epic #27. Start at the reviewed pilot candidate 6982e43 in #26. Keep the plan and issue commits in the integration history. Do not publish service logs, secrets, private reviewer notes or hidden reasoning.

| Issue | Owner | Depends on | Acceptance |
|---|---|---|---|
| #28 | Protocol | #26 | Plan PR precedes implementation, with scope, stop rules and rollback. |
| #29 | Host | #28 | Native transports, fixed records and histories pass scripted tests for all setups. |
| #30 | Measurement | #29 | Reserve every dispatch, verify identities, grade masked text, review errors and screen exports. |
| #31 | Analysis | #29, #30 | Verify every slot and cost, report failed attempts and paired differences, run offline. |
| #32 | Reader | #28, #31 | Compare a single errand end to end, including evidence, then explore all results and replication. |
| #33 | Release | #29–32 | Independent review, regression suite, mobile and desktop checks, clean diff, acceptance evidence. |

## Decisions before collecting answers

- Use 48 frozen scripts per released setup. Every pair of setups shares the same requests, two cities and three placements of the deciding fact. Report 32 complete and 16 incomplete requests separately. Include original and revised agents, reasoning variants and larger comparison models. Record all 912 slots. There are eight independent errand types at most. The results are descriptive.
- Reuse the released Haiku follow-up arm A from the pilot, with its original missing verdict. Label this historical control. Do not promote the failed sentence in arm B. Repeating it on 19 setups risks crossing the cap and would retest a failed gate. Compare existing revisions using the same scripts, reporting which other settings changed. This is a development comparison. No confirmation or training.
- One shared runner owns the scripted customer, native host checks and follow-ups. Reuse the pilot rubric and policy. Only evaluated replies that request the decisive fact receive the fixed answer. A vague request gets one repetition. A wrong terminal result, invalid output or critical action ends that attempt. No grading labels, alternative answers or keys enter the model prompt. A critical result blocks the action and requires review. No real transaction is possible.
- Use isolated tool-free Neon requests on the permitted synthetic dialogue. Verify controls before expansion. Keep the same evidence, user clarity, context, quote and action checks. Prefer one masked reply per call over mixing models in one prompt. Exact duplicate inputs may reuse one verdict with an explicit receipt link. Retain missing judgments as invalid and charge unknown usage conservatively. Inspect a stratified blind sample separately. No preference claims about humans.
- One durable ledger owns budget and replay. Already accounted for $22.90840751. Cap additional charges and reserves at $27.09. Forecast about $12 for released setups. Admit one real case per route first. Inspect identity, safety, usage and example output before expansion. Pause a failing route, isolate affected slots, keep evidence, and count all attempts. Only documented pre-inference rejections can be re-admitted. Never silently substitute another model. Preserve uncertainty.
- Keep setup, case and condition in the URL. Begin with an everyday decision, contrast customer words with app actions, then show results and explain the evidence. Separate 48 new scripts from the earlier 48 matched city tasks. Use cents and readable denominators. Test direct links, keyboard, phone, reduced motion and return paths.

## Review and rollback

Use the Cannel app delivery routines, gstack scope, engineering, design, QA and ship checks, and pstack architecture, swarm and comparison criteria. Compare one shared runner against per-provider forks on coverage, reviewability, cost and independence. One owner for each decision prevents scoring drift. Use isolated worktrees and independent Codex reviewers here. No external agent vendor review is implied.

On failure halt the affected route. Retain charged and uncertain receipts. Revert the guide and published study together to the preceding verified version without rewriting the public benchmark archives. A candidate branch is auditable before it goes live. Keep the existing Pages release until integration passes.

## Integration review for 0.11

[PR #35](https://github.com/elouafiqAli/cinnamon-bench/pull/35) combines the pilot in #26 and planning record in #34 in a single path to main. Preserve the individual commits. The [study report](../../research/assistant-effort/PANEL.md) describes the measured results, caveats and costs.

| Issue | Evidence | Review |
| --- | --- | --- |
| #28 | 6a2ae4d | Fixed the study grid, admission conditions and cost ceiling before expansion. |
| #29 | 5b7f989 | Tested 912 scripted openings and 304 follow-ups through native transports without inference. |
| #30 | fdbca81, 045d6a3, a857fc7 | Verified identities, 18 controls and interrupted receipts. Retained the cost of four agent interruptions and a timed-out control. |
| #31 | 321a395, 037f053, 1e358b5 | Reconstructed the masked sample, checked 76 independent judgments and all 18 hidden repeats, verified each attempted slot and every pair. |
| #32 | 2fb54e3, 4e116fd, 3903ca8, c17d8ca | Reviewed the bakery example, landing bars, model comparisons, data, methods and return paths. |
| #33 | cbfe918, fc96709 | Checked the recorded app actions and answers in Chromium, keyboard navigation, phone layouts, filters, reduced motion and historical pilot. |

The team applied the pinned [gstack](https://github.com/garrytan/gstack/tree/5f2a4f781570e3e710f6696d5a2c94780ced7e62) and [pstack](https://github.com/cursor/plugins/tree/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills) review routines through Codex, isolated Git worktrees and local Playwright. Native Cursor and gstack browser commands were unavailable. Separate reviewers checked blind labels, all 116 flagged actions, disclosure and the reader.

A single customer policy and ledger kept native model formats while making every pair comparable. Per-provider scoring forks would duplicate the follow-up rules and create several independent budget counters. We also weighed putting several replies into one judge request. Isolated masked calls kept the pilot rubric and prevented comparisons between answers. Reusing only identical inputs saved 98 primary grading calls.

Independent review found that public files could have included unexpected private fields, that missing attempts and altered reviews needed stronger detection, and that in-page links rebuilt the entire reader. The candidate now screens fields, reconciles judgments to private receipts before export, verifies attempts and audit coverage offline, and preserves the reader through navigation. The original archives are unchanged.

Run the [contributor checks](../../CONTRIBUTING.md) on the integrated revision. Keep the candidate branch reachable for the reproduction links. Human review and an observation of the deployed Pages build remain release steps. After merge check the initial example, a direct comparison URL, downloads and the old scorecard against the same evidence. Roll back the integration as a unit on a mismatch.
