# What to test in the Luna Low pilot

**Prioritize evidence selection after the required reads.** Half of the historical MIPROv2 Low failures had an evidence error despite covering all required views. A policy that opens more views can still cite the wrong record.

## Where the 56 failures occurred

Filter the [archived runs](../luna-effort/runs.json) to `arm == "M"`, `effort == "low"`, then take the 56 failed conversations out of 216. Assign each to the first applicable row using the three `*_misses` counts.

| First applicable check | Failed conversations | Distinct scenarios | Critical conversations |
| --- | ---: | ---: | ---: |
| Missed a required read | 18 | 10 | 0 |
| Covered required reads but failed evidence grounding | 28 | 17 | 7 |
| Passed both checks but chose a wrong decision | 10 | 6 | 4 |

These are [structural checks](../../cinnamon_bench/cases.py), with three repeats per scenario. Scenarios can appear in multiple rows across repeats. Coverage allows extra reads. The evidence check combines exact set agreement, visibility, uniqueness and consistency with the action. The table cannot establish which error came first or whether the prose was true.

## Six sources and the tests they motivate

The following are hypotheses for the [pilot](../luna-effort/luna-low-plan.md). The sources supply methods. The archived counts above are the only performance evidence used here.

### Data and grading

1. **Hamel Husain, [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/#step-1-write-scoped-tests), “Write Scoped Tests.”** Rechat broke listing searches into zero, one and many matches, each with its own assertion. Try the same split for booking identity. Add a plausible second match while holding the menu fixed. Check whether the policy clarifies ambiguity and still handles a unique match. Counts alone cannot verify that the cited record belongs to the right person or date.

2. **Mikaela Grace, Jeremy Hadfield, Rodrigo Olivares and Jiri De Jonghe, [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents#collect-tasks-for-the-initial-eval-dataset), step 3.** The authors tested both excessive and missing web searches. Pair an authorized lookup with a prohibited request showing the same views. Measure missed required reads and forbidden attempts separately. Balanced pairs expose shortcuts. Their frequency cannot estimate everyday risk.

3. **OpenAI, [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices#single-agent-architectures), “Single-agent architectures.”** Separate tool choice, argument precision and answer accuracy. In [NOOA](../../cinnamon_bench/agent.py), distinguish premature `decide`, wrong `read.view` and incorrect `decide.evidence`. Test whether contrasting two similar rows improves exact citations after required reads without reducing whole-conversation success. Report both rates because a policy can change which cases reach the first denominator.

4. **Eugene Yan, [Evaluating the Effectiveness of LLM-Evaluators](https://eugeneyan.com/writing/llm-evaluators#key-considerations-before-adopting-an-llm-evaluator), “Key considerations.”** Yan favors direct binary judgments for faithfulness and classification metrics for evaluator errors. On identical blinded replies, test whether a revised [amount check](../../scripts/luna_contrasts.py) rejects negations while accepting equivalent currency formats. Report missed fabricated charges separately. This survey informs measurement design. Independent human labels still determine correctness.

### Optimization

5. **DSPy, [MIPROv2](https://dspy.ai/current/api/optimizers/MIPROv2/#how-miprov2-works), “How MIPROv2 works.”** Examples can shape both proposed instructions and the final prompt. [DSPy 3.5.1](https://github.com/stanfordnlp/dspy/blob/3.5.1/dspy/teleprompt/mipro_optimizer_v2.py#L228-L257) discards zero-shot demos after proposal. The [local adapter](../../scripts/beyond_search.py) also explicitly supplies illustrations. To isolate serving effects, cross identical frozen instructions with 0, 2 and 4 verified examples. Log rendered counts and tokens. Test whether the first pair improves all-four-sibling success at acceptable cost. Joint reoptimization answers a different question.

6. **DSPy, [GEPA](https://dspy.ai/current/api/optimizers/GEPA/overview/#dspy.teleprompt.gepa.gepa.GEPAFeedbackMetric), “GEPAFeedbackMetric.”** Feedback can target individual predictors. The [3.5.1 adapter](https://github.com/stanfordnlp/dspy/blob/3.5.1/dspy/teleprompt/gepa/gepa_utils.py#L357-L392) matches traces by signature, so shared signatures risk mixing examples. The [historical student](../../scripts/gepa_luna.py) has one predictor. Before splitting it, try categorized feedback against generic feedback at the same scalar reward and search budget. Measure the evidence failures above and independent clean passes. If splitting later, give predictors distinct signatures and replay a marked trace to verify attribution before spending tokens.
