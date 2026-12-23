# Frozen Mini workload ceilings

These are reserved slots under the [sprint rules](README.md). No work has been dispatched by the inventory. A slot holds one generation, one forced score or one complete dialogue. The first four rows are the first decision.

| Stage | Slots | Generation calls | Forced sequences | Input positions | Output positions |
|---|---:|---:|---:|---:|---:|
| Interface and sentries | 12 | 4 | 8 | 40,960 | 264 |
| Source draws | 96 | 96 | 0 | 196,608 | 6,144 |
| Eligible source rescoring | 64 | 0 | 64 | 262,144 | 64 |
| Paired transfer | 64 | 48 | 0 | 98,304 | 3,072 |
| **First decision subtotal** | **236** | **148** | **72** | **598,016** | **9,544** |
| Long conversations | 40 | 1,144 | 0 | 9,371,648 | 219,648 |
| New sources for E07 | 96 | 96 | 0 | 196,608 | 6,144 |
| E07 rescoring | 64 | 0 | 64 | 262,144 | 64 |
| E07 crossed targets | 128 | 128 | 0 | 262,144 | 8,192 |
| **All stages** | **564** | **1,516** | **136** | **10,690,560** | **243,592** |

The 64 paired transfer slots require at most 48 generations. On each eligible side R already uses H or L. The two ranked slots share one extra generation allowance for the other example. Count a nonempty `shared_allowance` only once in the CSV. All four arms keep their logical slots.

Cap each short generation at 2,048 input and 64 output tokens. Allow 4,096 input positions and at most one discarded output per forced sequence. The four interface probes use two scoring paths each. Reserve 8,192 input and 192 output tokens per dialogue generation, counting every repeated prefix. Count stops and failed attempts. Stop before exceeding a limit. Never clip a prompt.

Run the four dialogue families in fixed order. Each adds at most 286 generation calls. The two possible verified responses per source each have four scoring views. Duplicate demonstrations, missing contrasts and early stops reduce usage. Retain the original slot IDs and reasons for every unused slot.

Before any dispatch, price generation inputs, outputs, scoring and local compute separately at the locked rates. Add storage and tool costs. Reserve the worst case for the approved stage and reconcile actual receipts before continuing. No allowance for retries, independent confirmation, training or the [adapter test](canary.md) is included.

Regenerate with `python -m world.cannel.sprint`. Export the blank, anonymous inventory with `python -m world.cannel.sprint --slots`. These commands have no execution mode.
