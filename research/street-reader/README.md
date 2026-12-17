# Explore Cinnamon Bench

The [website](https://elouafiqali.github.io/cinnamon-bench/) combines the 184 everyday tasks and 48 clarification scripts. Pick a task set to see its leaders for passes, speed and cost. Open a model pair to compare actual turns, app decisions and fees.

| Question | Evidence |
| --- | --- |
| Which setups are fast, affordable and accurate? | [Bubble plot](https://elouafiqali.github.io/cinnamon-bench/#overview/scores) and [priority triangle](https://elouafiqali.github.io/cinnamon-bench/#overview/priorities) |
| When did the assistant ask for a missing detail? | [Behavior radar](https://elouafiqali.github.io/cinnamon-bench/#compare) and [48 scripts](https://elouafiqali.github.io/cinnamon-bench/#effort) |
| Did the app act on the reply? | [Conversations](https://elouafiqali.github.io/cinnamon-bench/#conversations) and [app checks](https://elouafiqali.github.io/cinnamon-bench/#methods/grading) |
| What does a script cost? | [Timing and fees](https://elouafiqali.github.io/cinnamon-bench/#performance/scripts), [token rates](https://elouafiqali.github.io/cinnamon-bench/#performance/rates) and [attempts](https://elouafiqali.github.io/cinnamon-bench/#data/scripts) |

The header starts with eight compact models and 14 setups. The switch adds four models across five more setups where those runs exist. The original experiments on eight models keep their original coverage. Model prices use the rates recorded for the study. The site makes no model requests.

## Verify the site

From the repository root, follow [the replication guide](../../REPLICATION.md) to install dependencies and verify the public records. Serve the static files with `python -m http.server 8122 --bind 127.0.0.1 --directory docs`. With Playwright and Chromium installed, run these checks from the root.

```sh
python scripts/check_site.py
python scripts/check_effort_site.py
python scripts/check_performance.py
python research/street-reader/check.py
```

The reader check verifies the six radar measurements against every recorded attempt, both model groups, the result links and redirects from old shared URLs. Pass `--url https://elouafiqali.github.io/cinnamon-bench/` to check the deployed site.

## Review the recorded navigation

Use the [editorial checklist](../../.agents/skills/seth-godin/SKILL.md) to review desktop and phone visits. The videos use scripted input in Chromium. Their pacing describes the walkthrough. The study’s timing comes from the recorded model and tool calls.

With FFmpeg installed, run these commands from the repository root.

```sh
python scripts/capture_tour.py
python research/street-reader/record.py phone
python research/street-reader/record.py desktop
```

Review the MP4s in `research/street-reader/build/` before copying them to `docs/videos/`. Check that each tour follows the current navigation and that the site never displays a private browser surface. See [credits](../../SOURCES.md) and [reuse terms](../../LICENSE.md).
