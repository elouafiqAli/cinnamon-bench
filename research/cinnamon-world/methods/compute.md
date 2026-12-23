# Workload and cost worksheet

The offline methods checks used local CPU and no paid model calls. The following is a future planning envelope, with no inference or fitting performed.

| Phase | Arithmetic | Trajectories |
|---|---|---:|
| Paired privilege diagnostic | 96 episodes × 2 conditions | 192 |
| Teacher learning | 192 episodes × 4 samples × 2 teachers | 1,536 |
| Demonstration selection | 384 episodes × 4 samples × 3 teachers | 4,608 |
| Development | 192 episodes × 4 students | 768 |
| Sealed comparison | 288 episodes × 4 students | 1,152 |
| **Total before retries or replication** | **192 + 1,536 + 4,608 + 1,920** | **8,256** |

The 16 early plain slots count once inside the 192 paired diagnostic trajectories. Two initial backend controls, disposable optimizer and recovery checks, extra diagnostic forwards, shadow work and independent human review fall outside the 8,256 and need their own reserves. One trajectory can involve several calls. Student rescoring, optimizer steps, capability checks, failures, retries and replication require separate accounting. Counts can be reproduced with [the offline fixture](checks.json). No provider price or speed is assumed.

## Measure separately before scale approval

Record one line per phase, arm and service in the private ledger. Dashes indicate unmeasured quantities.

| Phase | Calls | Billed input / cached / output tokens | Rescored tokens | Optimizer tokens | Peak context / memory | Tokens per second / GPUs | Wall seconds | Reserved / settled / unknown USD |
|---|---:|---|---:|---:|---|---|---:|---|
| Capability check and probe | — | — | — | — | — | — | — | — |
| Teacher sampling and updates | — | — | — | — | — | — | — | — |
| Frozen student scoring | — | — | — | — | — | — | — | — |
| Fresh demonstrations | — | — | — | — | — | — | — | — |
| Gated imitation | — | — | — | — | — | — | — | — |
| Development and evaluation | — | — | — | — | — | — | — | — |

For hosted inference, sum each disjoint billed token category multiplied by its dated USD price per million and divide by 1,000,000. Add per-request, tool and training charges. Subtract cached input from the full-price input count if it is included there. Keep the actual invoice amount separate from estimates.

For accelerators, divide each phase's projected tokens by measured aggregate tokens per second at the target batch and context distribution. Multiply the resulting seconds by the number of GPUs and divide by 3,600. Add initialization, validation and checkpoint time measured separately. Multiply GPU-hours by the applicable hourly rate. Include storage and any other charges without counting the same compute twice.

Before dispatch, reserve a worst-case amount for **each** attempt. Enforce `settled + outstanding + proposed reserve ≤ authorized ceiling`. Use a unique attempt ID, record the stage, arm, scheduled slot, rate revision and status before sending, and reconcile against receipts. Keep ambiguous charges reserved and stop until reconciled. Never retry an uncertain charge. Keep credentials, detailed logs, model locations, live ledgers and provider traces outside this package. Report aggregate sanitized counts only.
