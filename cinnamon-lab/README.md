# Cinnamon Lab

**The bakery has one cinnamon roll left. Why is the app still offering to confirm two?**

The assistant had the right stock count. It even told the customer the order would fall short. Then it sent the app an instruction to offer confirmation. The mistake is easy to miss if you read only the conversation. It is just as easy to miss if you read only the score.

Start with [the bakery](#2-follow-a-turn-through-the-research-workspace), [compare two versions of the same agent](#4-compare-nooa-agents), or jump to [the model guide](#what-the-model-cards-can-tell-us) and [the prompt experiments](#how-do-you-improve-a-prompt-without-teaching-the-test). The [design record](DECISIONS.md) explains what each view is meant to test.

One customer message starts a **turn**. The **host** runs the conversation. It asks the model what to do, runs any permitted lookups and sends the results back. That second trip to the model counts as another **request** in the same turn. A **task** can take several turns. One failed turn costs the whole task.

**Open [index.html](index.html) in a browser from a local checkout.** GitHub displays the HTML source. To browse on GitHub, use the screenshots below. The gallery and all four studies work offline without a server, API key or build step.

![Cinnamon Lab gallery with the six design directions](assets/previews/gallery.png)

## 1. Compare six ways into the benchmark

A commuter picks the Marquette Park kiosk and asks about Portage Park as a backup. Later they refer to the original choice. Revised Haiku selects Marquette Park with no interruptions. With six interruptions, it selects the backup. With eighteen, it does so again. Look for `CHI-C6-00`, `CHI-C6-06` and `CHI-C6-18` in the [city cases](../docs/data/cases.jsonl#L82).

Open [the interactive paper](cinnamon-directions.html#interactive-paper) to read that finding, then [Memory X-ray](cinnamon-directions.html#memory-x-ray) to check a tempting explanation. Did the opening request disappear? At eighteen interruptions the first two user requests survive in a recap. The assistant’s replies to them have dropped out. We can reconstruct what the host sent. We cannot infer which part the model relied on from these three runs.

Use the arrows or menu to try the other designs. Each starts from a different question. The last column links to screenshots.

| Direction | Try this | Preview |
| --- | --- | --- |
| [Interactive scientific paper](cinnamon-directions.html#interactive-paper) | Start with a finding, then inspect the evidence for the sentence. | [Paper](assets/previews/interactive-paper.png) |
| [Memory X-ray](cinnamon-directions.html#memory-x-ray) | Change the number of interruptions. Select an exchange to see what the host retained. | [X-ray](assets/previews/memory-x-ray.png) |
| [Scenario dashboard](cinnamon-directions.html#scenario-dashboard) | Compare final-turn passes across eight errand families at three depths. | [Dashboard](assets/previews/scenario-dashboard.png) |
| [Behavioral search](cinnamon-directions.html#behavioral-search) | Find replies that chose `unknown` and still failed a check. | [Search](assets/previews/behavioral-search.png) |
| [Counterfactual playground](cinnamon-directions.html#what-if-lab) | Change the order quantity and check which kiosk could fill it. | [What-if lab](assets/previews/what-if-lab.png) |
| [Blind evaluation theatre](cinnamon-directions.html#blind-theatre) | Choose a reply before revealing the setups and scores. | [Theatre](assets/previews/blind-theatre.png) |

## 2. Follow a turn through the research workspace

[Launch the workspace](cinnamon-lab.html) and open **Conversations**. On the third bakery turn, follow the cited record into **World**. Compare the observed action with the answer, then open **Architecture** to inspect the calls that produced it. Each tool can open in a separate browser tab.

| Tool | Desktop | Narrow screen |
| --- | --- | --- |
| [Conversations](cinnamon-lab.html#chat) | [Compare replies](assets/previews/chat.png) · [Phone view](assets/previews/phone.png) | [Preview](assets/previews/chat-n.png) |
| [World](cinnamon-lab.html#world) | [City data](assets/previews/world.png) · [One record across setups](assets/previews/fork.png) | [Preview](assets/previews/world-n.png) |
| [Architecture and trace](cinnamon-lab.html#trace) | [Recorded calls](assets/previews/trace.png) · [Architecture decisions](assets/previews/system.png) | [Preview](assets/previews/trace-n.png) |
| [Prompts](cinnamon-lab.html#rules?a=haiku&b=haiku-v2) | [Compare instructions and tools](assets/previews/rules.png) | [Preview](assets/previews/rules-n.png) |
| [Results](cinnamon-lab.html#grid) | [Inspect a check](assets/previews/grid.png) | [Preview](assets/previews/grid-n.png) |
| [Play a turn](cinnamon-lab.html#play) | [Make a call](assets/previews/play.png) | [Preview](assets/previews/play-n.png) |
| [Desktop](cinnamon-lab.html#desk) | [Pin a window to a turn](assets/previews/desk.png) | [Preview](assets/previews/desk-n.png) |

On the first turn of `CHI-L1B`, two rolls are available at $4 each. On the second, the customer wants a practice pickup only if $8 covers both and the stop adds no more than six minutes. The agent needs both `availability` and `trip`. The price tells you nothing about the detour.

Then someone takes a roll. The deadline and the budget still hold. The stock count has changed. Original Ember and original Haiku both fetch the new count and cite the same row, `r9b056b405`. Ember returns `unavailable`. Haiku returns `review`. In **Play a turn**, decide which action you would let the app display before looking at the grade.

Use **Desktop** to pin the stock record beside the reply, then advance the conversation. The customer can refer to an earlier plan. A claim about stock needs a fresh read. That is why the host keeps the conversation and discards old tool results.

The workspace covers 24 guided errands × 19 setups × 3 scored turns, or **1,368 turn results**. World contains 30 Chicago listings and 33 Philadelphia listings. The benchmark simulates the service records. Inventory, prices and availability here do not describe live businesses.

## 3. Compare cases where the score stayed the same

[Where the miss moved](where-the-miss-moved.html) isolates five errands where both Haiku setups passed two of three turns and missed different turns. [See the comparison](assets/previews/moved.png).

Stay with the bakery. The original Haiku gets the first two turns right and offers confirmation on the third. The revision correctly stops the order on the third turn. What happened on the second?

The revised agent requested both required lookups together. Its next response was invalid. The host allowed one repair. That response was invalid too. The app received no action. The [request sequence](nooa-atlas.html#agent=haiku&view=Traffic&case=CHI-L1B&turn=1&b_agent=haiku-v2&b_view=Traffic&b_case=CHI-L1B&b_turn=1) tells us where the turn stopped. The public export omits the malformed response, so its precise cause remains unknown.

Both versions scored two out of three and both failed the conversation. Yet one left a confirmation button available for an impossible order, while the other left a feasible pickup unanswered. The first calls for checking agreement between text and action. The second calls for inspecting the rejected call and repair.

## 4. Compare NOOA agents

The [city host](../cinnamon_bench/agent.py) and [guided errand host](../cinnamon_bench/local_agent.py) use NVIDIA’s NeMo Object-Oriented Agents framework (NOOA). The city host can ask for a whole view of the available records. The guided host usually needs to find a place first, then ask about that place. This extra step changes the work a model must do to answer the same question about stock.

Open [the standalone atlas](nooa-atlas.html) or save just that file to use it offline. Select **Compare** to put two configurations side by side. Choose **Prompts** to highlight instruction changes or **Traffic** to replay a recorded turn. The [agent catalog](../NOOA.md) documents how the atlas distinguishes released results, research examples and the unscored Inkling 2 Mini v2 proposal.

Try [Haiku v2 beside v3](nooa-atlas.html#agent=haiku-v2&view=Prompts&b_agent=haiku-v3&b_view=Prompts). Select **First difference**. The follow-up checklist asks the model to distinguish the original choice from a backup and to carry forward a correction. The city instructions also ask it to inspect the relevant source again. Now put v3 beside High. The system text is identical. The effort setting changed.

A model name alone would hide both experiments. The atlas has 19 released setups, one proposal and 110 configurations from separate studies and controls. Only the released setups have recorded traffic for the full 184-task panel. Private additions and missing historical text are marked in **Prompts**.

![Original Inkling 2 Mini compared with the proposed seven-function version](assets/previews/nooa-atlas.png)

## What the model cards can tell us

Start with a question you could get wrong by reading a leaderboard. Would you change models to fix the bakery order? The two original agents saw the same stock record. Changing Haiku’s instructions and functions also changed its answer. To choose between those remedies, you need to know what stayed fixed.

A provider’s model card describes the model and how the provider evaluated it. An independent evaluation puts the model to work under another set of rules. Cinnamon Bench adds a third setting. Here the host limits requests, checks each lookup and requires an app action supported by the right records. A ranking from one setting cannot predict the number of errands that will pass in another.

The guide covers the **12 models in the released comparison**. Read the [setup table](../NOOA.md#released-setups) for all 19 configurations and the [clarification results](../research/assistant-effort/PANEL.md) for the separate 48-script test. Counts below refer to complete conversations unless we say “turns” or “scripts.” The links to interactive views work in the local copy. On GitHub, follow the links to the underlying records.

[Inkling](#inkling-2-mini) · [Claude](#claude-haiku-55) · [Muse Ember](#muse-ember-11) · [GPT](#gpt-6-luna) · [Gemini](#gemini-31-flash-lite) · [Nemotron](#nemotron-35-lightning) · [Research models](#who-else-took-part)

### Inkling 2 Mini

A loop can mean two quite different things here. The [Thinking Machines model card](https://huggingface.co/thinkingmachines/Inkling-2-Mini) describes a network that runs its middle twelve layers three times with shared weights. [VentureBeat’s account](https://venturebeat.com/ai/thinking-machines-wows-with-inkling-2-mini-looped-transformer-model-that-runs-locally-on-laptops) explains why that design interests people running models on laptops. The loop you see in **Traffic** happens outside the model. Each trip back to the Tinker endpoint is another request.

In [T01](nooa-atlas.html#agent=tinker-mini&view=Traffic&case=T01&turn=0), Mini searched for the cheapest vegetarian sandwich in Ardmore. Its next response was invalid. On the third request it returned a valid call recommending the $11 bean pita. The turn still failed because Mini cited the $12 runner-up too. On **86 of its 92 city turns where only the citations failed**, Mini included every required record plus at least one extra.

That makes a specific test worth running. [Mini v2](../NOOA.md#inkling-2-mini-v2-proposal) asks the model to cite only the winning option, names seven final functions and changes repair feedback. Compare it with the original. Do extra citations fall? Does necessary proof disappear? How often does a repair cost another request? A scripted replay checks that the host can grade the new calls. **There is no live v2 score.**

### Inkling 2 Small

[Small’s card](https://huggingface.co/thinkingmachines/Inkling-2-Small) describes 48 decoder layers and a router that selects eight experts per token. [VentureBeat highlighted its enterprise task results](https://venturebeat.com/ai/thinking-machines-launches-inkling-2-small-with-near-frontier-performance-on-enterprise-benchmarks). Would using Small solve the lunch problem without changing the agent?

[Replay the two lunch conversations side by side](nooa-atlas.html#agent=tinker-mini&view=Traffic&case=T01&turn=0&b_agent=tinker-small&b_view=Traffic&b_case=T01&b_turn=0). Small went straight from search to a valid final call. It cited exactly the same two rows. Across all 160 city tasks, Small passed 60 and Mini passed 49. Yet **all 84** of Small’s citation-only misses included extra records. A better overall score can leave a specific product problem intact.

### Claude Haiku 5.5

[Anthropic’s system card](https://www.anthropic.com/claude-haiku-5-5-system-card) reports results at different reasoning efforts and, for some tasks, with and without tools. [Artificial Analysis identified effort control as a new choice for Haiku users](https://artificialanalysis.ai/articles/claude-haiku-5-5). The difficult part is deciding which change deserves credit.

Follow [the four Haiku configurations](nooa-atlas.html#agent=haiku&view=Evolution) in order. Version 2 changes the instructions and replaces one final function with a choice of seven. The model still calls just one to finish the turn. City passes rise from 56 to 87. The v3 checklist lifts that count to 101. High keeps the checklist and raises effort. It fixes 17 city tasks that v3 missed and loses eight that v3 passed, reaching 110.

On the guided errands, the same effort change fixes one and loses four. For a directory app, look at those four regressions before paying for more reasoning. For a prompt author, [the separate clarification trial](../research/assistant-effort/README.md) is a useful warning. One added sentence fixed three scripts and broke three. Both versions passed 33 of 48.

### Claude Sonnet 5.5

[Sonnet’s system card](https://www.anthropic.com/claude-sonnet-5-5-system-card) distinguishes results by effort. [Artificial Analysis reported unusually high output-token use at maximum effort](https://artificialanalysis.ai/articles/claude-sonnet-5-5/). Our [Sonnet setup](nooa-atlas.html#agent=sonnet&view=Architecture) ran at low effort with a 1,024-token limit per request. Those settings matter before you estimate a bill.

Sonnet passed all 32 scripts where the customer had supplied the essential detail and 10 of 16 where it was missing. That is 42 passes at a mean 1.6398 US cents per scheduled script. Revised Ember also passed all 32 supplied-detail scripts. It passed 15 of the other 16 at 0.0340 cents per script overall. The five-pass difference came entirely from conversations where someone had to ask a question.

### Muse Ember 1.1

[Meta describes Ember](https://dev.meta.ai/docs/muse-ember) as a model for repeated tasks such as routing and tool calls. Its [published evaluation](https://research.meta.ai/static/muse-ember-1-1-evaluation-methodology) uses maximum reasoning effort. [Artificial Analysis found a lower cost per task than the previous Ember release](https://artificialanalysis.ai/articles/muse-ember-1-1). Our comparison keeps **Ember 1.1** and minimal effort fixed. The change is in the agent around it.

The [two Ember setups](nooa-atlas.html#agent=meta-ember&view=Evolution) tell different stories depending on which calls an app exposes. With city views, the revision gains 34 passes and loses 14. With place-specific lookups, it gains one and loses six. The original handled 23 of 24 guided errands. The revision handled 18. If your app serves both kinds of request, replay examples from both before choosing one shared prompt.

### GPT-6 Luna

[OpenAI’s Luna documentation](https://developers.openai.com/api/docs/models/gpt-6-luna) describes the available reasoning settings and function-calling interfaces. The [system card update](https://deploymentsafety.openai.com/gpt-6-luna-october-28-2026-addendum) also illustrates why a model name needs a date. [Artificial Analysis evaluates a maximum-effort configuration](https://artificialanalysis.ai/models/gpt-6-luna/). Here you can separate two changes at the lower end of that range.

Original Luna passed 79 city tasks. Keep reasoning off, change the instructions and final calls, and the count reaches 104. Keep those instructions and enable low effort, and the count reaches 111. The [timing study](../LUNA.md) puts a price on those last seven net passes. Median turn time went from 1.97 to 4.80 seconds. The runs happened at different times, so load could account for some of that delay.

The separate clarification test reverses the order. Original Luna passed 38 of 48 scripts, shared rules with reasoning off passed 31, and low effort passed 32. Pick the conversation you need to handle before picking the setting.

### GPT-6.1 Terra

[OpenAI’s Terra card](https://deploymentsafety.openai.com/gpt-6-1-terra) explains how the evaluation environment, system prompt, tools and effort can affect results. [Artificial Analysis found low and medium effort attractive on its cost and capability comparison](https://artificialanalysis.ai/articles/gpt-6-1-terra-pushes-the-cost-efficiency-frontier). For a commuter app, the question is whether low effort rescues the tasks that failed with reasoning off.

[Compare Off and Low](nooa-atlas.html#agent=terra-off&view=Evolution). They passed the same 23 guided errands. On the city panel, Low gained 12 passes and lost ten. On the 48 scripts, passes fell from 33 to 25. A two-pass city improvement hides 22 conversations whose outcomes changed.

### Gemini 3.1 Flash-Lite

[Google’s model card](https://deepmind.google/models/model-cards/gemini-3-1-flash-lite/) emphasizes speed for frequent tasks such as classification. [Artificial Analysis lists a one-million-token context window](https://artificialanalysis.ai/models/gemini-3-1-flash-lite). Consider the salon errand. The decisive piece of information fits in two words, “seven minutes.” What should an assistant do when those words are missing?

The [original setup](nooa-atlas.html#agent=gemini-31&view=Architecture) passed 80 of 160 city tasks. On the scripts it passed 20 of 32 with the essential detail supplied and **zero of 16** when that detail was missing. A failed script can include a useful question. The score also requires the right lookups, action, citations and follow-through.

### Gemini 3.5 Flash-Lite

[Google’s 3.5 card](https://deepmind.google/models/model-cards/gemini-3-5-flash-lite/) describes the same high-volume use case. [Artificial Analysis measured shorter task times than its predecessor](https://artificialanalysis.ai/articles/gemini-3-6-flash-3-5-flash-lite-halving-time). Our [script timings](../research/assistant-effort/PANEL.md) ran in the other direction. The median full exchange took 13.48 seconds for 3.5 and 2.73 for 3.1. We timed the host, reads and repairs with real service load. These figures cannot isolate model speed.

There is a reason to keep both results. The newer setup passed four missing-detail scripts, up from zero. It passed two fewer when the detail was known. That is a much more useful starting point for a retest than the net gain of two.

### Gemini 3.1 Pro Preview

[DeepMind’s card](https://deepmind.google/models/model-cards/gemini-3-1-pro/) includes complex reasoning and agentic tool use. [Artificial Analysis reported that the preview led its index at launch](https://artificialanalysis.ai/articles/gemini-3-1-pro-preview-new-leader-in-ai). The [exact route in this study](../docs/data/experiment/models.json) was `gemini-3.1-pro-preview`, with low thinking and a 1,024-token output limit.

Pro passed 125 city tasks and 22 guided errands. To see a limit of the grading process, look up `PHL-M73-stated` in the [script transcripts](../docs/data/effort/conversations.jsonl). Pro and Luna Low both identify the Friday booking. The masked judge grades their prose differently. The [audit](../research/assistant-effort/PANEL.md#how-reliable-was-the-judge) keeps the disputed example visible.

### Gemini 3.8 Flash

[The 3.8 card](https://deepmind.google/models/model-cards/gemini-3-8-flash/) describes adjustable reasoning effort and work with tools. [Artificial Analysis highlighted its combination of score and cost per task](https://artificialanalysis.ai/articles/gemini-3-8-flash). In the released panel it passed 139 city conversations and all 24 guided errands. The clarification scripts reveal a tie.

Flash and revised Ember each passed 47 of 48 clarification scripts. Both eventually resolved all 48. Flash asked which Philadelphia map kiosk the customer meant. Ember asked which Chicago library. Both questions helped, but each assistant skipped a required lookup before asking. [The two scripts](../research/assistant-effort/PANEL.md) show why a customer who got an answer and an engineer checking the procedure can give the same exchange different grades.

### Nemotron 3.5 Lightning

[NVIDIA’s model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16) documents a reasoning switch in the chat template. [Artificial Analysis singled out the capability of a small open-weight model](https://artificialanalysis.ai/articles/nemotron-3-5-lightning-launch/). The [recorded route](../NOOA.md#released-setups) used CoreWeave through Hugging Face, automatic tool choice, the default reasoning setting and a 512-token response cap.

Of 433 city turns, 187 needed a repair and 109 ended without a valid decision. The counts overlap. A turn can use its repair and still fail. Before rewriting the recommendation policy, inspect whether a complete native call reached the host. The public events locate an invalid round. They do not identify the cause of every rejection.

### Who else took part?

Two additional actors appear in the [four-route study](../research/four-models/). The team kept fitted guides and results private. The published method tells you how to repeat the experiment. It supplies no public winner.

- **Muse Glimmer 1.5 30B.** [Meta’s card](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) describes a model for coding and agent workflows. [Artificial Analysis saw particular gains in agentic coding](https://artificialanalysis.ai/articles/meta-muse-glimmer-1-5). The study uses DeepInfra through Hugging Face. The question here is whether a guide written by that route can improve its own errands.
- **NemoChonk Nano Preview.** [Mistral’s model card](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) identifies the checkpoint as Mistral 5 Nano Preview. That is the name in [Artificial Analysis’s comparison](https://artificialanalysis.ai/articles/mistral-5-flash-and-nano). The [route table](../scripts/four_routes.py) connects the two names. Counting them twice would invent a second competitor.

**Gemini 4 Neon** served as a judge. Its [model card](https://deepmind.google/models/model-cards/gemini-4-neon/) and [independent evaluation](https://artificialanalysis.ai/articles/gemini-4-neon-intelligence-gain) describe broad reasoning ability. A judge needs a more specific check. In a [masked audit](../research/assistant-effort/PANEL.md#how-reliable-was-the-judge), independent Codex reviewers agreed with Neon on all three judgments in 69 of 76 replies. This measures agreement between AI reviewers. We have no human preference result.

The [Luna study](../research/luna-low/) credits **Astra Ultra 6.3** with helping the team develop baseline B. Luna answered the test questions. We keep the study’s name for the development assistant because the public record does not establish an exact serving ID for it.

## How do you improve a prompt without teaching the test?

Consider a parent asking which district day pass applies to their child. The agent can ask for the child’s age straight away. It can also check the rules first. The [pass table in X14](../research/gepa-luna/test.jsonl#L14) makes the difference clear. Eligibility depends on age **on the travel date**. A child who turns twelve before the trip can change tiers.

### What belongs in the harness?

The harness is the software that prepares a request, offers tools, runs permitted calls and handles the result. [Birgitta Böckeler’s guide to harness engineering](https://www.martinfowler.com/articles/harness-engineering.html) separates guidance before an action from feedback afterwards. [OpenAI’s experience with coding agents](https://openai.com/index/harness-engineering/) shows why a recurring mistake can justify an executable check. Here is how that distinction plays out in the bakery.

1. **Before the call**, the instructions tell the model to check live stock. The host offers the views it may use. A forbidden lookup stops before the host returns any rows.
2. **At the call**, the host validates the entire batch. A lookup mixed with a final answer cannot execute the lookup first and silently discard the answer. A malformed call may earn one repair. If the menu contains seven final functions, a hint telling the model to call a hidden `decide` is itself a bug. [Mini v2 changes that hint](../scripts/ink_mini_v2.py).
3. **After the call**, the grader compares the action and citations with the task. A valid `offer_confirmation` call would still be wrong with one roll left. The [seven-function menu](../cinnamon_bench/experiment.py#L161) gives the model `no_feasible_option` for this case. The adapter translates it to `unavailable` so the same grader can compare both versions. The benchmark records the failure. A live product needs its own stock check before it offers confirmation.

[Anthropic’s guide to agent evaluations](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) separates the path an agent took from the state it reached. Cinnamon Bench can inspect the proposed app action and the records behind it. There is no real order to check. Giving the agent the grader’s answer key would erase the very failure we want to measure.

### What did GEPA learn?

[DSPy](https://dspy.ai/current/api/optimizers/GEPA/overview/) lets a developer describe an evaluation and search for better instructions. [GEPA (Genetic-Pareto)](https://arxiv.org/abs/2507.19457) uses a model to inspect the steps of a run, read feedback and propose a revision. Its Pareto selection keeps track of which instructions work best on individual examples. A candidate that solves one stubborn case can influence the next revision even if it trails on total score.

In [the Luna experiment](../research/gepa-luna/#search), one training example ran an entire conversation. Luna wrote the first draft and proposed revisions. It received the current instructions, tool definitions, training requests and structured feedback on lookups, decisions and citations. The feedback excluded assistant prose. The team used 24 training scenarios to propose changes, 12 validation scenarios to choose them and 36 fresh scenarios to test the frozen policies twice each.

Look at the first paragraph of [the selected replacement](../research/gepa-luna/policies.json). It narrows when to ask a question before looking anything up. Missing identity, location or booking details can justify asking immediately. For other uncertainty the instruction says “otherwise read to resolve uncertainty.” That distinction matters when the customer knows the child’s birthday and the transit agency sets the cutoff.

X14 was one of those **held-out** cases. The replacement checked the fare table and passed twice. It also passed both runs of [X05](../research/gepa-luna/test.jsonl#L5), where the live report for a parcel locker had expired. Those four runs explain the entire net gain. Remove the two scenarios after the fact and the baseline and replacement each pass 42 of 68. That sensitivity check tells us how concentrated the gain was.

| Luna with reasoning off | Clean passes out of 72 | Runs with critical flags |
|---|---:|---:|
| B · Refined baseline | 42 | 6 |
| C · GEPA replaces decision guidance | 46 | 9 |
| D · Baseline plus Luna’s first supplement | 46 | 8 |

In [X08](../research/gepa-luna/test.jsonl#L8), a shopper wanted the fee and time window. C offered confirmation on one of its two runs. That counted as a critical error. Against B, C introduced five flagged runs and cleared two. The team kept B.

How much credit belongs to the search? D tied C with the first supplement Luna wrote. No revision beat that draft on validation. The team never tested C’s first draft separately on fresh scenarios, so we cannot isolate the value of revising it. [Optimization and reflection](../research/gepa-luna/) cost $0.086442 for 614 requests. Testing all four policies, including the original agent, cost $0.088448 for 708 more.

### Would examples help more than a rule?

[MIPROv2](https://dspy.ai/current/api/optimizers/MIPROv2/) proposes instructions and candidate demonstrations, then uses Bayesian optimization to choose promising combinations to evaluate. A demonstration can show how to match two records. A rule can tell the agent when it needs both. The [Luna Low pilot](../research/luna-low/#fresh-development-pilot) tested a policy that started with MIPROv2 and then used GEPA to refine it.

First try adding examples by hand. B passed 91 of 144 conversations. Adding one active booking and one cancelled booking raised that to 92. Adding two price examples as well brought it down to 87. That last change cost 24% more per conversation than the two-example version. The subject, length and number of examples all changed together.

The best score came from a [tuned policy](../research/luna-low/selected.json) with **no examples**. It passed 98 of 144 conversations. Against B it gained 20 passes and lost 13, introduced seven critical flags and cleared three. Those 144 conversations came from 12 situations, each with two versions of the facts, two record orders and three repeats.

Now inspect [the swimming-pool case](../research/luna-low/pilot.jsonl#L7). Is lane 5 open from 07:00 to 08:00? Both agents spotted a gap. B cited three consecutive records. The tuned agent cited only the closure at 07:20. If both sets of records prove the answer, accepting both cuts the seven-pass lead to two.

**Keep the baseline and study the disagreement.** First decide whether both proofs support the answer. Freeze that grading rule. Then try the revised policy on new situations with the same effort setting and compare the failures it adds as carefully as the ones it removes.

## Maintain the archive

A reader should be able to open the same example next year and see the same stock count, decision and grade. The standalone files contain a snapshot. The editable sources and the frozen results are what make that snapshot checkable. Change the source and regenerate the page so the next build preserves the edit.

- Edit the gallery in [index.html](index.html). Its images live in [assets/previews](assets/previews/).
- Edit the first three studies in [src](src/) and the agent atlas in [docs/nooa](../docs/nooa/). [build.py](build.py) embeds scripts, styles and data into each standalone HTML file. To update the atlas data and prompts, follow [the export instructions](../NOOA.md#interactive-agent-atlas) before rebuilding the lab. See [model image credits](../MARKS.md) for the atlas artwork.
- Inputs come from the released [guided cases and records](../docs/data/local/), [experiment](../docs/data/experiment/), [Luna results](../docs/data/luna/), [cases](../docs/data/cases.jsonl) and [turns](../docs/data/turns.jsonl). [guided-prompts.json](assets/guided-prompts.json) preserves the public prompt and tool definitions used by the workspace. The lab can rebuild without a separate Agent Atlas checkout.
- The builder checks the study populations and selected examples. If a release changes them, review the examples and their captions together.

Run from the repository root with Python 3 and its standard library. The first command verifies the committed pages byte for byte. The second regenerates them after edits.

```sh
python3 cinnamon-lab/build.py --check
python3 cinnamon-lab/build.py
```

For the optional offline browser checks, install Playwright in a temporary directory. The install requires network access. If Chrome or Chromium is already installed, set `CHROMIUM_PATH` to its executable and skip the browser download.

```sh
tools_dir="$(mktemp -d)"
npm install --prefix "$tools_dir" --no-save playwright@1.61.1
"$tools_dir/node_modules/.bin/playwright" install chromium
NODE_PATH="$tools_dir/node_modules" node cinnamon-lab/check.cjs
```

Append `--previews` to the last command to refresh screenshots. [check.cjs](check.cjs) exercises navigation, evidence links, comparison controls and narrow layouts with the browser offline.

## Credits and reuse

A map pin tells you where a listed business is. The practice offer tells you what the test needs the assistant to reason about. If you reuse a screenshot, keep the simulated offer visibly identified and retain the credits for the underlying directory and map.

Adapted from [Cinnamon Bench](https://github.com/elouafiqAli/cinnamon-bench), © 2026 Ali Elouafiq and contributors. The lab reorganizes the released data into interactive comparisons. See the [repository license](../LICENSE.md) for the original material (CC BY 4.0), software (MIT), third-party records and model output terms.

[Street maps](../docs/assets/maps/README.md) and the [Philadelphia directory](../PHILADELPHIA.md) use data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See the [Chicago business license source and notice](../CHICAGO.md) for the Chicago listings. [DM Sans](../docs/assets/fonts/dm-sans-LICENSE.txt) and [Fraunces](../docs/assets/fonts/fraunces-LICENSE.txt) use the SIL Open Font License 1.1.
