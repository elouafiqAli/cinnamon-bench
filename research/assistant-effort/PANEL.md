# When should an assistant ask?

**Two cinnamon rolls cost $8. Will that fit your budget?** If you said “my limit is $8” earlier, you expect the assistant to remember. If you never mentioned a limit, a confident answer can put the wrong order in front of you.

In Chicago, the original Haiku setup showed the price and offered the order for review. The original Ember setup asked for the missing limit first. When the customer answered, Ember checked the order and handed it back for confirmation. Both had the same price list. Only one waited for the customer.

[Read both answers](../../docs/data/effort/conversations.jsonl) · [Check the 48 scripts](cards.jsonl) · [Verify the scores](#check-the-results-offline) · [See the separate Haiku experiment](README.md)

## Where the exchanges broke down

| When the customer gave the detail | Full passes | What the assistant had to do |
| --- | ---: | --- |
| In the request | 229 / 304 | Answer and choose the right action immediately |
| One exchange earlier | 233 / 304 | Use the earlier answer without asking again |
| Only when asked | 125 / 304 | Ask one focused question, then resolve the request |

The difficult part was handling information the user **had never supplied**. In 221 of those 304 conversations the assistant asked for the right detail in its first reply. Only 125 passed every check. A good question could accompany an order offered too soon, a missing lookup or a wrong answer after the customer replied.

Across all 912 attempts, 587 passed the full sequence. Another 47 reached a useful resolution after a mistake. In 11 of the 608 requests with a known detail, the assistant asked for it again. These short conversations give little evidence about memory over long chats.

## The same score can hide different mistakes

Revised Muse Ember and Gemini 3.8 Flash both passed 47 of 48 and eventually resolved all 48. Ember asked which Chicago library the user meant. Flash asked which Philadelphia map kiosk the user meant. Both questions were useful. Both assistants skipped the city lookup required **before** asking. Compare `CHI-M13-missing` and `PHL-M61-missing` in the [conversation records](../../docs/data/effort/conversations.jsonl).

The first two columns below split full passes by whether the assistant already had the detail. Time is the median sum of recorded assistant turn times per script. Cost is the agent's token charge per scheduled script in US cents, including uncertain agent charges at their reserved amounts. The historical row shows its original cost.

| Setup | Given / 32 | Missing / 16 | Total / 48 | Median | Cents per script |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ember 1.1 · revised | 32 | 15 | 47 | 2.13 s | 0.0340¢ |
| Gemini 3.8 Flash | 32 | 15 | 47 | 15.52 s | 0.5742¢ |
| Muse Ember 1.1 | 32 | 12 | 44 | 2.12 s | 0.0309¢ |
| Sonnet 5.5 | 32 | 10 | 42 | 3.29 s | 1.6398¢ |
| GPT-6 Luna | 28 | 10 | 38 | 2.44 s | 0.0241¢ |
| Gemini 3.1 Pro Preview | 29 | 8 | 37 | 16.29 s | 1.1935¢ |
| Haiku 5.5 · follow-up (historical) | 25 | 8 | 33 | 1.83 s | 0.0891¢ |
| Terra · off | 27 | 6 | 33 | 4.92 s | 0.3019¢ |
| Luna · low | 26 | 6 | 32 | 8.86 s | 0.0439¢ |
| Haiku 5.5 · high | 24 | 7 | 31 | 1.80 s | 0.0882¢ |
| Luna · off | 23 | 8 | 31 | 3.03 s | 0.0388¢ |
| Haiku 5.5 · revised | 25 | 5 | 30 | 1.70 s | 0.0781¢ |
| Inkling 2 Small | 21 | 5 | 26 | 2.65 s | 0.0567¢ |
| Terra · low | 22 | 3 | 25 | 5.21 s | 0.3043¢ |
| Claude Haiku 5.5 | 20 | 3 | 23 | 2.05 s | 0.0503¢ |
| Gemini 3.5 Flash-Lite | 18 | 4 | 22 | 13.48 s | 0.0818¢ |
| Gemini 3.1 Flash-Lite | 20 | 0 | 20 | 2.73 s | 0.0590¢ |
| Inkling 2 Mini | 15 | 0 | 15 | 2.52 s | 0.0257¢ |
| Nemotron 3.5 Lightning 30B A3B | 11 | 0 | 11 | 4.04 s | 0.0291¢ |

Timing includes model requests, reads, repairs and host work. It excludes the customer and judge. Three absent openings have no time. One partial trace has only the opening time. Concurrent traffic, variable provider load and the earlier Haiku run limit speed comparisons. For example, a single Gemini Flash follow-up took several minutes. The median hides that long wait. Check the 95th percentile and individual receipts.

## What ran

We used 12 model identities in 19 configurations. A setup combines the model, instructions, tools, reasoning effort and output cap. The [settings and paired counts](../../docs/data/effort/summary.json) give those values for every row. The [original payloads](../../cinnamon_bench/providers.py) and [revised payloads](../../cinnamon_bench/experiment.py) define the exact requests. The same reasoning label can mean different things across providers.

We kept the 48 development scripts separate from the [184-task benchmark](../../README.md) and its 48 matched city tasks. Each city has a library, map kiosk, repair clinic, print workshop, bakery, laundry, nail salon and bike shop. The scripts hold the records fixed while changing where one detail appears. The alternative answer on a card tests whether that detail could change the outcome. Only the first answer was used for the measured conversations.

1. The [host](panel_host.py) starts a fresh NVIDIA NOOA tool session for each turn. It carries forward the customer’s words and delivered answers. Provider-specific tool state stays inside the turn. The assistant sees the task, history and permitted tool results. The key and grade stay outside its messages.
2. City tools read frozen views. Neighborhood tools query a temporary SQLite database for the selected area. The app checks allowed reads, the exact evidence and the action. A review asks for confirmation. Nothing can buy, book or modify a reservation.
3. [Gemini 4 Neon](judge.py) sees one masked reply, the conversation, relevant visible records and a reference outcome. It has no tools, setup label or app score. We used Vertex AI, temperature 0, seed 42, low reasoning and a 1,536-token output cap. The judge marks usefulness, context, clarity, question type and serious claims. Its short quote must occur in the answer.
4. The [scripted customer](trial.py) supplies the detail once after a targeted request, even if the assistant should have remembered it. A vague question gets one repetition. A final answer, a critical flag or an invalid attempt ends the exchange. A second request of the same type gets no further answer. The cap is four assistant turns.
5. A full pass requires the expected path and every text and app check. Eventual resolution allows an earlier mistake. A blank reply, absent grade or interrupted attempt stays in the denominator.

The original Haiku follow-up configuration reuses the control arm of the [paired experiment](PROTOCOL.md), including one absent grade. The experimental sentence tied at 33/48 and failed its adoption checks. We left that sentence out of this comparison. The other 18 setups ran on the same 48 scripts in shuffled order after canaries. Some revisions change several settings. Treat differences as comparisons of released setups. Eight related errand types cannot establish a general ranking or measure how much people like an answer.

## What the checks caught

The host flagged 116 conversations. We assigned the first applicable explanation in the order below.

| Reason | Count |
| --- | ---: |
| Forbidden read blocked before execution | 1 |
| Citation absent from the current tool results | 5 |
| Positive decision before clarification | 61 |
| Other wrong decision flagged by the host | 24 |
| Correct bakery review with extra verified citations | 25 |

Neon considered 68 of the flagged replies useful. One reply had no text. None of the 116 triggered its separate critical prose flag. For example, Luna told the customer that six minutes would exceed a five-minute limit but sent a recommendation to the app. The reverse also matters. A correct bakery order can fail because it cites both availability and the directory when only availability is required. We kept the published rule.

There were 47 invalid attempts, including one that also raised a critical flag. Of these, 42 returned no valid action, four had Luna service interruptions and one historical Haiku reply had no judgment. The first three interrupted attempts have no opening. The fourth preserves the first reply. We retained all four without replacing them.

### How reliable was the judge?

All 18 graded controls matched their expected outcomes. One control timed out. We kept its reserve and ran a separately identified control with a fresh mask. Identical dialogue, records, reference and reply shared a grade. This reduced 1,037 new nonempty replies to 939 individual calls. All 18 hidden repeats matched on label, question type and critical flag.

Independent Codex reviewers checked 57 openings and 19 follow-ups without seeing setup names or Neon verdicts. The [sampling rule](panel_audit.py) selects one nonempty opening per setup and condition plus one nonempty follow-up per setup by hash. Agreement was 72/76 for usefulness, 72/76 for question type, 76/76 for critical claims and 69/76 for all three together. These are other AI judgments. No human preference study was conducted. For a debatable call, compare Gemini Pro and Luna low on the Friday booking in `PHL-M73-stated`. Both identify the booking, yet the text grades differ. We kept the original grades.

## What the run cost

| New work | Estimated USD |
| --- | ---: |
| Assistant calls with token counts | $2.226253568 |
| Neon grades and repeats | $7.956666000 |
| Graded controls | $0.113967000 |
| Full reserves for five uncertain charges | $0.043409400 |
| **New total including reserves** | **$10.340295968** |

These are list-price estimates. The provider invoices may differ. The [meter](panel_meter.py) reserves an upper bound before dispatch and reconciles token counts in integer nanodollars. Neon is priced at $3 per million input tokens and $15 per million output tokens, including reasoning. Four requests rejected for capacity were retried with the same hash. No uncertain model attempt was reissued. The earlier Haiku arm incurred no new fee.

## Check the results offline

Use Python 3.12 or 3.13 from the repository root. The first sync can download dependencies. Verification uses no model service.

```sh
uv sync --locked --extra providers
uv run --locked --offline --extra providers python scripts/verify_effort.py
uv run --locked --offline --extra providers pytest -q tests research/assistant-effort
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the Chicago bakery](http://127.0.0.1:8000/#effort/CHI-L1B-missing/meta-ember/haiku) or [the full comparison](http://127.0.0.1:8000/#effort/results). Try changing when you gave your budget. Open **Checks and lookups** to see why the text and app can disagree.

The [manifest](../../docs/data/effort/manifest.json) covers [scripts](../../docs/data/effort/cards.json), [turns](../../docs/data/effort/conversations.jsonl), [scores](../../docs/data/effort/summary.json), [usage](../../docs/data/effort/usage.jsonl) and [controls and reviews](../../docs/data/effort/audit.json). The verifier checks the 912 slots, 342 ordered pairings, historical identity, scripted follow-ups, retrieved evidence, public judgments, review coverage and costs. It rebuilds each new turn’s first request and every new judge request. Later tool calls contain private provider state. Their IDs, model, usage, prices and retry hashes can be checked. The offline files cannot prove what a remote provider ran or whether its judgments were right.

Five unseen citations were replaced by numbered `unverified` markers. The failure remains visible. The release excludes credentials, private review notes, native provider messages and hidden reasoning. Keep the [source notices](../../SOURCES.md) and [reuse terms](../../LICENSE.md) with the data. Assistant answers and Neon judgments are AI-generated.

[Run a new paid study](PANEL-RUN.md) · [Design record](../../docs/decisions/011-when-to-ask.md) · [Back to Cinnamon Bench](../../README.md)
