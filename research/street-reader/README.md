# A reader for street-smart personal intelligence

**Seven minutes. One more stop?** A simulated nail salon visit takes eight minutes. Two assistants say the visit won’t fit. One still recommends the stop to the app. Try taking away the time limit. Now the assistant has to ask.

The public reader uses the records from [Cinnamon Bench 0.11.0](https://github.com/elouafiqAli/cinnamon-bench/tree/e790e188b1559fdaef3a562f6323c7a89f80be9a). It helps someone choosing an assistant see how a local fact, a personal constraint and an app action fit together. No provider calls, live offers or real bookings are involved.

## Follow the evidence

1. **Story** lets you supply the limit now, one message earlier or never. The salon illustrates a failure. The Chicago bakery gives a counterexample where omitting a detail barely changed the pass count.
2. **Results** keeps the 160 city tasks and 24 guided errands separate from the 48 scripts about when to ask. Each setup ran 16 missing-detail scripts within the 48. Time and cost belong to the script study. Token rates are historical US cents per million tokens.
3. **Conversations** shows the request, actual replies, app actions, lookups and checks. Open the comparison controls to change the city, errand, condition or either assistant.
4. **Method** explains invalid attempts, timing and price denominators. The five-page paper stays compact-only. Its source links lead to the complete release.

Eight compact models account for 14 setups. One setup combines instructions, tools, reasoning and a model. Each setup has the same weight. The story asks whether a supplied constraint helps. In the compact group, 320 of 448 attempts passed with the detail supplied and 83 of 224 passed without it. Thirty of 224 matched pairs switched outcomes between the two supplied conditions.

The switch adds five optional setups to the active comparison. It changes counts, selectors, commentary and CSV exports together. Fresh visits start with the compact group. The page embeds the full script archive so it can work locally. This is a presentation choice. The underlying release remains public.

## Rebuild the reader

Use a checkout that includes the release commit above and the unchanged 0.11.0 data and assets. Run from this directory. Python 3.12 was used to build the reader. The reader uses the standard library. The print and browser checks use separate development tools.

```sh
python build.py
python -m pip install reportlab==4.4.9 'fonttools[woff]==4.61.1' brotli playwright==1.62.0
python -m playwright install chromium
python paper.py
python check.py
python -m http.server 8122 --bind 127.0.0.1 --directory build
```

Open [Reader.html](http://127.0.0.1:8122/Reader.html) and [Companion.pdf](http://127.0.0.1:8122/Companion.pdf). Keep both files in the same directory. The PDF builder reads the pinned Git objects and checks the script manifest. The HTML builder uses the checkout’s public files and reconciles setup totals, costs and timed attempts against the script records. The examples and captions describe this edition only. Re-review them for any new data.

The checks start an ephemeral local server and exercise 320, 390, 768 and 1360 pixel widths. They test both scopes, deep links, CSV totals, keyboard switching, navigation and every recorded script reply. Set `CHROMIUM` to a local binary if needed. To record new walkthroughs, install FFmpeg with H.264 support and run the following commands.

```sh
python record.py phone
python record.py desktop
```

Recordings go into `build/`. The phone recording uses a simulated touch viewport. Both are scripted and silent. The colored circle marks a scripted input. Review before and after changes using the [editorial checklist](../../.agents/skills/seth-godin/SKILL.md). Do not infer reading time or preference from playback.

## Update the public edition

GitHub Pages serves `docs/index.html`. Build it and copy the companion paper after running the checks above.

```sh
python build.py --public
python paper.py
cp build/Companion.pdf ../../docs/Companion.pdf
python check.py --public
python record.py --public phone
python record.py --public desktop
cp build/Reader-*.mp4 ../../docs/videos/
```

Use `python check.py --url https://elouafiqali.github.io/cinnamon-bench/` to verify the deployment. The existing study app stays at `benchmark.html`. Older fragment URLs still open the same views there. The reader uses `#compare` so the archived `#results` links keep their meaning. Revert the site publication commit to restore the previous homepage.

## Future editorial checks

- **Test comprehension.** Ask five unfamiliar readers to find a reply, explain its fee and return unaided. Aim for four successes. Rework the explanation if anyone adds the two studies. Include one case where an extra citation broke a check despite a correct action.
- **Test naturalness separately.** Preselect two setups, hide their names and costs, and compare all 48 script pairs with two independent readers in reversed orders. Ask what to do next and which detail mattered before asking for a preference. Allow ties and neither. Report every app failure and give the eligible denominator for preferences where both actions passed.
- **Integrate shared scope.** Derive filtered views before building tables, plots, both axes of comparisons, receipts, maps, conversations, examples or cost estimates. Preserve record IDs. Keep original-only pages at eight models. Explicitly select the six compact revisions for estimates. Keep source downloads and hashes whole and label those archives separately from filtered exports.
- **Retain old links.** Offer opt-in for excluded peers and the size discussion. Keep the city, task and included peer. Test Back, Forward, reload, copied URLs, keyboard operation, reduced motion and saved filters across routes.
- **Release one edition.** Compare all paper tables to scoped exports. Review document accessibility, links, licenses and narrow screens. Re-record on the final site. Ship the reader and PDF under the same version only after those checks.

See [credits](../../SOURCES.md) and [reuse terms](../../LICENSE.md). The source data, third-party marks, generated replies and bundled fonts retain their respective terms.
