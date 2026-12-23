# What will a safe completion cost Cannel App?

Count every attempt the app pays for. Divide by the number of tasks the model completes correctly and safely. A model that spends less per request can still cost more per completion if it fails often or needs a costly refresh.

## Freeze the comparison before collecting responses

Use fresh, withheld Cinnamon World tasks. Lock the candidate and at least one approved reference by exact revision. Include the strongest eligible alternative and the incumbent where available. Give each the same starting states, permissions, user replies, deadlines, available tools, output limits, retry policy and traffic pattern. Interleave runs to reduce time-of-day effects.

Record the common workload digest and unique task keys in `Limits`. Freeze the minimum number of strict passes, maximum p95 task latency, cost ceiling per safe completion, total test spending cap and plausible request volumes over one refresh interval. Use Cannel App constraints for these values. No defaults are supplied.

## Account for a whole refresh interval

| Input to the [offline check](../../world/cannel/economics.py) | What to record |
|---|---|
| `Receipt` | One per task. Mark `pass` only when every required step succeeds. Otherwise use `fail` or `invalid`. Preserve any critical incident and the number of avoidable questions. Include queueing, tools, repairs and all retries in elapsed milliseconds. |
| `attempts_nusd` | One settled amount per attempt, including failures. Include variable inference, tool, network and fallback charges. Never replace a failed model output with a fresh success. |
| `Run.settled_nusd` | Independently reconciled total variable test cost for this revision. The sum across all models must fit `max_test_nusd`. Reserve spending before dispatch separately. |
| `Run` fixed costs | Allocate training, including data generation and failed experiments, over the declared useful life. Add interval maintenance, refresh and validation costs, plus fixed serving capacity, storage and idle time. Count each expense once. |

Use integer billionths of a US dollar for all monetary inputs. Apply one accounting policy to every revision. Record a zero only for a verified zero charge. Stop on unsettled charges, missing measurements or infrastructure failures.

For **N** scheduled tasks, **S** strict passes, **C** total variable test cost, **F** fixed costs per interval and **V** forecast requests per interval, use

```text
cost per safe completion = (C / N + F / V) / (S / N)
```

The projection holds task mix, per-request costs and capacity fixed. If traffic requires another replica or changes queueing, repeat the measurement at that load with the new capacity cost. Report measured spend and projected unit costs separately.

## Read the decision

Call `compare(limits, runs)` with a tuple of runs. A `ValueError` means the comparison needs repair. The checker validates the supplied keys and totals. The evaluator must verify the source receipts and workload digest before import.

`meets_limits` requires the candidate to meet the pass floor, record zero critical incidents and invalid outputs, and stay within the p95 limit across all tasks using nearest rank. It must match or exceed each reference’s strict pass count without adding avoidable questions. Its cost per safe completion must meet the app ceiling and cost no more than every reference at **each** declared volume. Zero successes in any run leave the comparison unresolved. Inspect `blockers` and per-revision `models` for the reason. This is a decision on the measured workload. Independent replication and deployment control still require their own evidence.

Run the [synthetic accounting tests](../../tests/test_cannel_economics.py) from the repository root. They use no model service.

```sh
python -m unittest discover -s tests -p test_cannel_economics.py
```
