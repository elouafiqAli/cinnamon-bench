# How should Cinnamon Bench present its work?

**Status · Design exploration, 27 December 2026.** The [gallery](index.html) preserves the alternatives. The public site, grading rules and release data are unchanged. We have yet to choose a home page.

## Decisions for this exploration

| Decision | Why it matters |
| --- | --- |
| Compare different ways of presenting the research before choosing a layout. | A paper starts with a claim. A search engine starts with a question. A blind review starts with a judgment. The choice changes what the visitor learns first. |
| Keep the Agent Atlas style of browsable research workspace as one option. | It works well when a reader already knows which case, setup or result to inspect. A first-time reader may need a finding to start from. |
| Let World, Conversations, Architecture and Prompts open independently. | Readers can keep a transcript visible while checking the city, a tool call or an instruction. A link should carry the selected case, turn and relevant setup into the next view. |
| Keep the assistant’s words, submitted action, cited record and grade separately inspectable. | A convincing answer can accompany the wrong action. A passing action can accompany a wrong price. |
| Give scenario families and missing information their own views. | Overall scores can hide opposite trends. Choosing `unknown` can be right even when the lookup or citation fails. |
| Keep recorded runs, reconstructed inputs and hypothetical changes visibly distinct. | Each supports different conclusions. The lab replays released evidence and never calls a model. |

**Set aside for now** — Parallel universes and an architecture family tree. Architecture remains in scope through the decisions behind the host, tools, retries and prompts, alongside the actual trace.

## The leading proposal

Start with an **interactive scientific paper** and make **Memory X-ray** the way to inspect a finding. This pairing is a candidate for the next comparison.

For example, the paper can say that the backup kiosk became the original. Select that sentence to see the two earlier requests, the current question and the cited kiosk. Change from 0 to 6 to 18 interruptions. Which messages reached the model? Which kiosk did it choose? The reader can check the claim before seeing a leaderboard.

![Memory X-ray separates recapped requests, retained exchanges and omissions](assets/previews/memory-x-ray.png)

### What the six mockups test

| Start from | Question for the reader | Evidence and limits |
| --- | --- | --- |
| [Interactive paper](assets/previews/interactive-paper.png) | Can I check a claim without losing my place in the argument? | In `CHI-C6-00`, revised Haiku 5.5 chose Marquette Park. In `CHI-C6-06` and `CHI-C6-18`, it chose Portage Park, the backup. These are three recorded runs. |
| [Memory X-ray](assets/previews/memory-x-ray.png) | What did the host send on the final turn? | With 18 interruptions, the first two user requests survive in a recap. The two assistant replies and interruptions 1–12 drop out. Interruptions 13–18 remain verbatim. The view reconstructs the [bounded context rule](../cinnamon_bench/agent.py). It cannot reveal internal memory or establish why the answer changed. |
| [Scenario dashboard](assets/previews/scenario-dashboard.png) | Which errands get harder as the conversation grows? | Eight families × two cities × 19 setups × three depths give 912 final turns. From 0 to 18 interruptions, transfers fall from 26 to 17 passes out of 38. Appointments rise from 24 to 34. Keep the denominator and the actual request visible. |
| [Behavioral search](assets/previews/behavioral-search.png) | Who recognized that a fact was missing and still failed? | Five guided questions require `unknown`. Of 95 setup answers, 79 chose it and 62 passed. The other 17 let readers inspect missing lookups or evidence. A missing access field leaves access unresolved. |
| [Counterfactual playground](assets/previews/what-if-lab.png) | What changes if I need one more set? | Marquette has three sets at $4 each. Portage has five at $6. Quantity changes recompute feasibility and price from those records. The hypothetical provides no evidence about how a model would respond. |
| [Blind evaluation theatre](assets/previews/blind-theatre.png) | Which reply would I send before seeing the model name or grade? | In `CHI-C6-18`, two Luna replies passed. One quoted $16 and the other $8 for two $4 sets. Reveal the calculation, the automated grade and the reader’s choice separately. |

The dashboard and search are strong candidates for repeat visits. The theatre may be a better entrance for a live demonstration. The playground teaches the rules of a simulated errand. Each can stand alone while we test which entrance makes the most sense.

## What the workspace adds

**Follow one turn.** In [the bakery conversation](cinnamon-lab.html#chat?c=CHI-L1B&i=2&a=meta-ember&b=haiku), a customer asks for two rolls after someone takes one. [World](cinnamon-lab.html#world?c=CHI-L1B&i=2&row=r9b056b405) shows one left. All 19 setups read and cited `r9b056b405`. Eighteen submitted `unavailable`. Original Haiku submitted `review` even though its reply recognized the shortage. A reader should be able to start from that record and find every setup that cited it.

**Inspect the architecture.** [Architecture](cinnamon-lab.html#trace?c=CHI-L1B&i=1&a=haiku-v2&b=haiku) pairs host design decisions with the sequence of recorded calls. [Prompts](cinnamon-lab.html#rules?c=CHI-L1B&i=1&a=haiku&b=haiku-v2) lets the reader compare instructions, tools and outcomes. Several settings changed together, so a different outcome cannot be attributed to a single edit.

**Choose how to manage context.** Links encode the case in `c`, the zero-based turn in `i` and the compared setups in `a` and `b`. Browser tabs remain independent. The [virtual desktop](assets/previews/desk.png) tests a different workflow within one tab. Change the turn across linked windows or freeze World on turn two while Conversations advances to turn three. That also tests a **time machine** idea using successive snapshots of a real run. A full timeline remains exploratory.

## Why keep the paired-turn study?

![Original and revised Haiku pass different turns of the same errand](assets/previews/moved.png)

In `CHI-L1B`, original Haiku passed turns one and two and failed turn three. Revised Haiku passed one and three and failed two after an invalid submission and repair attempt. Both earned 2/3. A single score would hide the change.

[Where the miss moved](where-the-miss-moved.html) selects every guided errand where those two setups both passed exactly two turns and missed different ones. Five of 24 qualify — `CHI-L1B`, `PHL-L2B`, `PHL-L4B`, `CHI-L5B` and `CHI-L6B`. This is a way to inspect paired outcomes. It does not estimate the overall effect of the revision.

## Questions before choosing a direction

1. Can a first-time reader explain the kiosk mistake and identify the evidence after starting from the paper, the X-ray or the dashboard?
2. Can a returning investigator find the 17 failed `unknown` answers and open a relevant trace without rebuilding the query?
3. Do independent tabs or a linked desktop make it easier to compare stock across turns without mixing up the records?
4. After the blind reveal, can the reader explain how a reply passed with the wrong price?

[Gallery and reproduction notes](README.md) · [Interactive gallery](index.html)
