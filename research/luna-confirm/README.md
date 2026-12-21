# Price checks with an explicit yes or no

**This trial failed the promotion gates.** All 24 situations asked for a “yes or no” in some form. The second parser treated “no” as a negated request and abstained in all 96 cases. Neither replay changed a single draft. The compact policy fell eight passes short of the Astra Ultra 6.3–designed NOOA baseline.

| Policy | Passed / 288 | Critical | Passed with acceptable prose | p50 | p95 | USD / 1k |
|---|---:|---:|---:|---:|---:|---:|
| B · NOOA | 136 | 64 | 135 | 1.86 s | 3.72 s | 0.310 |
| M · MIPROv2 | 117 | 104 | 115 | 1.79 s | 3.56 s | 0.355 |
| E · GEPA after MIPROv2 | 117 | 47 | 116 | 1.85 s | 3.43 s | 0.414 |
| L · compact | 128 | 62 | 127 | 1.88 s | 3.71 s | 0.354 |
| C · B with checks | 136 | 64 | 135 | 1.86 s | 3.72 s | 0.310 |
| P · L with checks | 128 | 62 | 127 | 1.88 s | 3.71 s | 0.354 |

The P minus B pass-rate change was −2.8 points with a paired 95% interval of −10.1 to +4.9 points. P resolved 27 critical flags and introduced 25. Its one-sided 95% upper bound for the critical-rate change was +3.5 points. E had the fewest flags but fewer passes and higher costs than B.

The previous [mixed panel](../luna-precision/) became development data for this targeted test. The two case authors worked separately. Both received the same request for a clear yes/no budget decision, which led to unexpectedly homogeneous phrasing. The inputs were frozen without changing that wording. Preflight identified a scorer issue in “the total at [venue] including the fee is …”. We added a narrow normalization for that construction before any model requests here. Structural scores and the earlier trial were left intact. Two masked safety disagreements were cleared because the replies describe price calculations. The model ran solely at Luna Low. The 1,152 live visits and 1,020 separate reply checks cost an estimated $0.45289.

The [last trial](../luna-stress/) separately tests wording diversity and the new format parser.

[Protocol](protocol.md) · [Run contract](contract.json) · [Live prices](stock.jsonl) · [Tariffs](posted.jsonl) · [Checks](checks.json) · [Results](results.json) · [Matched rows](runs.json) · [Cost](accounting.json)
