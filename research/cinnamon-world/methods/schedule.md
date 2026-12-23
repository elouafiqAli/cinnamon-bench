# What determines time to a decision?

These are planning assumptions in working days from a separately authorized start. They include implementation and review. They assume independent staffing for parallel work, available compute and immediate approvals. No work after the offline checks has been dispatched.

**Critical path** · A → B → F → G → H → T → K → V → L → M → N → P → S. The first 16-slot result is at day 16.5, the first full student comparison at day 120.7 and the combined decision at day 134.3.

Each mean uses (optimistic + 4 × most likely + pessimistic) / 6. Start at the latest predecessor finish. Work backward from S for slack, the delay a task can absorb without moving S. An early failure stops dependent work. Slack never waives a test.

| ID | Work | After | Low / likely / high | Mean | Start | Finish | Slack |
|---|---|---|---:|---:|---:|---:|---:|
| A | Ratify scope and evaluator custody | — | 1 / 2 / 4 | 2.2 | 0.0 | 2.2 | 0.0 |
| B | Lock independent splits and probe inputs | A | 6 / 12 / 24 | 13.0 | 2.2 | 15.2 | 0.0 |
| C | Implement native replay and spend ledger | A | 2 / 4 / 9 | 4.5 | 2.2 | 6.7 | 6.0 |
| D | Validate demand and data rights | A | 7 / 10 / 10 | 9.5 | 2.2 | 11.7 | 8.2 |
| E | Force tokens on the real backend | C | 1 / 2 / 6 | 2.5 | 6.7 | 9.2 | 6.0 |
| F | Run 16 ordinary clarification slots | B, E | 1 / 1 / 3 | 1.3 | 15.2 | 16.5 | 0.0 |
| G | Finish 96 paired privilege trials | F | 1 / 3 / 7 | 3.3 | 16.5 | 19.8 | 0.0 |
| H | Compare simpler options and price the run | G, D | 1 / 2 / 5 | 2.3 | 19.8 | 22.2 | 0.0 |
| I | Prove one teacher update and restore | H | 1 / 3 / 6 | 3.2 | 22.2 | 25.3 | 22.8 |
| J | Prove one student update and restore | H | 1 / 2 / 6 | 2.5 | 22.2 | 24.7 | 23.5 |
| T | Build and audit 48 teacher families | H | 12 / 24 / 48 | 26.0 | 22.2 | 48.2 | 0.0 |
| W | Build and audit 48 development families | H | 12 / 24 / 48 | 26.0 | 22.2 | 48.2 | 39.7 |
| X | Seal and audit 72 holdout families | W | 18 / 36 / 72 | 39.0 | 48.2 | 87.2 | 39.7 |
| K | Fit matched C and D teachers | I, J, T | 2 / 5 / 12 | 5.7 | 48.2 | 53.8 | 0.0 |
| V | Build and audit 96 fresh demonstration families | K | 24 / 48 / 96 | 52.0 | 53.8 | 105.8 | 0.0 |
| L | Verify and match fresh B–D demonstrations | V | 3 / 6 / 14 | 6.8 | 105.8 | 112.7 | 0.0 |
| M | Fit B–D students against one manifest | L | 1 / 3 / 8 | 3.5 | 112.7 | 116.2 | 0.0 |
| N | Measure development and freeze methods | M, W | 2 / 4 / 9 | 4.5 | 116.2 | 120.7 | 0.0 |
| P | Run a read-only shadow comparison | N | 4 / 10 / 25 | 11.5 | 120.7 | 132.2 | 0.0 |
| Q | Evaluate sealed pairs once | N, X | 2 / 5 / 10 | 5.3 | 120.7 | 126.0 | 6.2 |
| S | Decide on replication and a customer trial | Q, P | 1 / 2 / 4 | 2.2 | 132.2 | 134.3 | 0.0 |

All-low, all-most-likely and all-high scenarios finish in 59, 122 and 259 working days. They are stress scenarios. The mean-duration path is neither a confidence interval nor a delivery commitment. Update durations from observed throughput, rework and staffing before committing compute. Keep external holds explicit.

The largest uncertainty is authoring capacity. B, T, V, W and X assume four, two or one signed families per working day per team, including correction and review. One practice team handles B, T and V. A separate evaluator team handles W then X. Both need independent reviewers. These rates are assumptions. Re-estimate after the first four probe families and after every batch. If reviews or collision checks queue, include that delay before committing to a date.

## Can the demonstration budget fill every cell?

Each of 24 skill × host × city cells has eight offered pairs and needs four common pairs. For illustration assume a uniform independent chance p that a candidate is admissible. Each side gets four draws for each of three teachers. A common pair survives with probability `q = (1 − (1 − p)^4)^6`. Under these assumptions all cells fill with probability `P[Binomial(8, q) ≥ 4]^24`, before enforcing exact token counts.

| Candidate acceptance p | One common pair survives | All 24 cells fill |
|---:|---:|---:|
| 30% | 19.3% | <0.0001% |
| 40% | 43.5% | <0.0001% |
| 50% | 67.9% | 15.0197% |
| 60% | 85.6% | 94.4549% |
| 70% | 95.2% | 99.9708% |

Use this calculation to test sensitivity to the assumed acceptance rate. Shared difficulty can correlate all six outcomes. At H, use whole-family stress tests and actual practice lengths. At L, solve exact coverage and token equality using the realized candidates. If infeasible, report the deficient cells and stop before student fitting. See the [gate instructions](engineering.md).

Recompute with `python -m world.v2.planning`. Use `--check` to detect drift in this report.
