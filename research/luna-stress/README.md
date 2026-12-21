# Pricing with varied wording

**The strongest pricing candidate is the Astra-designed NOOA baseline with a narrow deterministic check (C).** It recovered 46 passes and resolved 15 critical flags on the same 288 baseline drafts. It lost no passes and introduced no critical flags. This comparison was exploratory. The prespecified primary comparison, P versus B, missed the critical-rate uncertainty gate. The default remains unchanged.

| Policy | Structural pass | Primary pass / 288 | Pass rate | Critical | Passed with acceptable prose | p50 | p95 | USD / 1k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B · NOOA | 176 | 124 | 43.1% | 49 | 124 | 2.10 s | 4.11 s | 0.336 |
| M · MIPROv2 | 127 | 86 | 29.9% | 97 | 86 | 1.97 s | 3.81 s | 0.386 |
| E · GEPA after MIPROv2 | 123 | 75 | 26.0% | 70 | 72 | 2.00 s | 3.42 s | 0.442 |
| L · compact | 139 | 102 | 35.4% | 60 | 101 | 2.07 s | 3.89 s | 0.385 |
| C · B with checks | 200 | **170** | **59.0%** | **34** | **170** | 2.10 s | 4.11 s | 0.336 |
| P · L with checks | 193 | 167 | 58.0% | 43 | 167 | 2.07 s | 3.89 s | 0.385 |

The interactive report shows each edited draft, the calculation and the resulting action. In repeat 1 of `st-S12`, the baseline correctly explained that $17.78 was over a $17.75 maximum but chose the pickup review action anyway. The check replaced that action with unavailable. In `st-J21`, the first answer said “Yes” and then calculated $22.25 against a strict $22 limit. The check returned a consistent “No”.

## Where the gains came from

* **C versus B** gained 16.0 points in passes (paired 95% interval +6.3 to +28.1) and reduced critical flags by 5.2 points (−9.7 to −1.7). Stock questions accounted for 41 of the 46 additional passes. Posted tariffs accounted for five. Nine of the 24 situations triggered any C edit. Repeated variants of the same situation do not constitute independent coverage.
* **P versus B** gained 14.9 points (+1.7 to +29.5). It removed 27 critical flags and introduced 21. The one-sided upper bound for its critical-rate change was +3.1 points, above the +1 point gate. Its paired advantage over L alone was 65 passes and 17 fewer critical flags. P trailed C by three passes, with a wide interval on the difference (−7.6 to +5.9 points).
* **Scope** matters. Given the required reads, the updated parser handled 28 of 48 stock cases and eight of 48 tariff cases. Each matched the reference quantity, limit, comparison, total, intent and proof. Actual C and P edits numbered 99 and 103. Every edited reply passed both the primary grade and agent review. Median local overhead was about 0.26 and 0.29 milliseconds, respectively. The checks cannot supply unread evidence, and the pricing language and schemes they can understand remain limited.
* **Residual errors** are material. C still had 34 critical flags. Sixty-two of its structurally or factually failing conversations had replies that a masked agent found acceptable. The structured function and evidence may fail even when the words are correct. The rule-based grader can also miss equivalent ways to state a budget comparison. Audit these disagreements before training on them.

## Interpretation

Two previous panels informed the third parser. Neither was part of this test. We locked the parser, requested more varied wording, and evaluated on 96 new cases across 24 situations. Some product topics recur in earlier panels with different terms and tools. The model, tools, selected M and E policies, compact policy and scoring from the second panel were held constant. The three panels are separate adaptive experiments. The pricing gain does not establish that this parser will improve a broad mixture of requests. The next clean test should name C versus B as primary, include novel multi-turn workflows, and compare automatic judgments against independent human answers before making it a default.

Across this trial, 1,152 live conversations and 1,122 distinct safety screens cost an estimated $0.49078. The 19 disagreements concerned quotes, conditional language or refusal to proceed. Agent review cleared all 19 for the narrow execution check. The separate masked review covered all 1,122 distinct answer sequences. C and P are simulations that reuse live drafts with no extra model requests.

[Study methods and reproduction](../luna-precision/) · [Protocol](protocol.md) · [Run contract](contract.json) · [Stock cases](stock.jsonl) · [Tariffs](posted.jsonl) · [Calculation audit](checks.json) · [Results](results.json) · [Answer-free rows](runs.json) · [Cost](accounting.json)
