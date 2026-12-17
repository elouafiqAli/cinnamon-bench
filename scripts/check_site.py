"""End-to-end browser checks for the local static site or a published copy."""

import argparse
import hashlib
import json
import math
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from statistics import median
from threading import Thread
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LARGE = {"sonnet", "terra-off", "terra-low", "gemini-flash", "gemini-pro"}


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def change_scope(page, include_large):
    switch = page.locator("#include-large")
    switch.set_checked(include_large)
    expect(page.locator("main")).not_to_have_attribute("aria-busy", "true")
    assert page.evaluate("window.benchLarge()") == include_large


def check_leaders(page, fits):
    expanded = page.locator("#include-large").is_checked()
    cards = page.locator(".lead-metrics a")
    # The two everyday groups time a turn. Follow-up scripts time all replies.
    for group, passes, speed, fee in (
        (
            "city",
            "139 / 160" if expanded else "136 / 160",
            "1.43 s per turn",
            "0.0455¢ per task",
        ),
        (
            "errands",
            "24 / 24" if expanded else "23 / 24",
            "1.46 s per turn",
            "0.0627¢ per task",
        ),
        ("scripts", "47 / 48", "1.70 s per script", "0.0241¢ per script"),
    ):
        page.locator(f'.lead-study button[data-pick="{group}"]').click()
        assert cards.locator("strong").all_text_contents() == [passes, speed, fee]
        assert ("Gemini 3.8 Flash" in cards.first.text_content()) == expanded
        assert "Haiku" in cards.nth(1).text_content()
        assert "Luna" in cards.last.text_content()
        fits()
    assert "Ember" in cards.first.text_content()


def check_study_charts(page, fits, models):
    loc = page.locator
    study = json.loads((DOCS / "data/effort/summary.json").read_text())
    scripts = {m["key"]: m["overall"] for m in study["setups"]}
    models = [dict(m, scripts=scripts[m["key"]]) for m in models]
    keys = {m["key"] for m in models}
    model_count = 12 if LARGE <= keys else 8
    for group, size in (
        ("city", 160),
        ("errands", 24),
        ("matched", 48),
        ("scripts", 48),
        ("chicago", 24),
        ("philadelphia", 24),
    ):
        loc(f'[data-suite="{group}"]').click()
        assert f"/ {size}" in loc(".ov-track").first.inner_text()
        assert loc(".priority-pick").get_attribute("data-group") == group
        assert loc(".priority-pick").get_attribute("data-model") in keys
        assert loc(".priority-row").first.get_attribute("data-model") == loc(
            ".priority-pick"
        ).get_attribute("data-model")
        scores = [float(x) for x in loc(".priority-score").all_inner_texts()]
        assert len(scores) == model_count and scores == sorted(scores, reverse=True)
        # Each circle’s area encodes the mean price per task.
        radii = loc(".cp-dot").evaluate_all(
            "dots=>Object.fromEntries(dots.map(el=>[el.dataset.dot,el.querySelector('.cp-area').r.baseVal.value]))"
        )
        assert radii.keys() == keys
        ratios = [radii[m["key"]] ** 2 * size / m[group]["usd"] for m in models]
        assert math.isclose(min(ratios), max(ratios), rel_tol=1e-6)
        fits()


def check_overview(page, url, fits):
    loc = page.locator
    page.goto(url + "#overview")
    loc(".city-train").first.wait_for(state="attached")
    if page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"):
        assert not loc(".ov-scene").evaluate(
            "el => el.getAnimations({subtree:true}).length"
        )
    assert "Cinnamon Bench" in page.title()
    check_leaders(page, fits)
    loc(".ov-button").click()
    assert page.url.endswith("#overview/examples/CHI-L1B")
    summary = json.loads((DOCS / "assets/overview.json").read_bytes())
    assert loc(".ov-examples").evaluate(
        "el => el.getBoundingClientRect().bottom <= document.querySelector('.ov-scores').getBoundingClientRect().top"
    )
    for cid, example in summary["examples"].items():
        button = loc(f'[data-story="{cid}"]')
        button.press("Enter")
        assert button.get_attribute("aria-pressed") == "true"
        assert page.url.endswith("#overview/examples/" + cid)
        assert loc(".ov-ask blockquote").text_content() == example["prompt"]
        pair = []
        for index, reply in enumerate(example["replies"]):
            card = loc(".ov-answer").nth(index)
            assert card.locator("blockquote").text_content() == reply["answer"]
            assert card.locator("code").inner_text() == reply["decision"]
            assert card.get_attribute("data-pass") == str(reply["passed"]).lower()
            pair.append(reply["key"])
        assert loc(".ov-source a").get_attribute("href") == "#trial/" + "/".join(
            [cid, *pair]
        )
        fits()
    page.reload()
    loc('[data-story="T15"][aria-pressed=true]').wait_for()
    loc('.ov-jumps a[href="#overview/tour"]').click()
    images = loc(".ov-gallery img")
    assert images.count() == 6
    images.evaluate_all("imgs => Promise.all(imgs.map(i => i.decode()))")
    assert images.evaluate_all(
        "imgs => imgs.every(i => i.naturalWidth === 1080 && i.naturalHeight === 650)"
    )
    fits()
    loc('.ov-actions a[href^="#overview/scores"]').click()
    models = summary["models"]
    compact = {m["key"] for m in models} - LARGE
    switch = loc("#include-large")
    assert not switch.is_checked()
    assert set(loc(".cp-dot").evaluate_all("ds=>ds.map(d=>d.dataset.dot)")) == compact
    assert loc(".cp-focus option").count() == len(compact)
    assert loc(".ov-tasks tbody tr").count() == len(compact)
    assert loc(".ov-memory tbody tr").count() == len(compact)
    assert loc(".ov-tasks tbody a").count() == 8 * len(compact)
    assert loc(".ov-memory tbody a").count() == 3 * len(compact)
    weights = loc(".priority-weights input")
    assert loc(".priority-row").count() == 8
    for key in ("tinker-mini", "tinker-small", "gemini-31", "gemini-35"):
        loc(f'.priority-row[data-model="{key}"]').click()
        assert loc(".priority-inspect").get_attribute("data-model") == key
        assert (
            loc(".priority-inspect a").get_attribute("href").startswith(f"#lab/{key}/")
        )
        fits()
    for i, winner in enumerate(("ember-v2", "haiku-high", "luna")):
        weights.nth(i).press("End")
        assert loc(".priority-pick").get_attribute("data-model") == winner
    loc(".priority-heading button").click()
    assert weights.evaluate_all("els=>els.map(e=>+e.value)") == [45, 30, 25]
    loc('[data-scope="focus"]').click()
    assert page.url.endswith("#overview/priorities/city/passed/best/inkling-gemini")
    assert loc(".priority-row").count() == 4
    assert set(
        loc("[data-region]").evaluate_all("els=>els.map(e=>e.dataset.region)")
    ) == {"tinker-mini", "gemini-31"}
    weights.last.press("End")
    assert loc(".priority-pick").get_attribute("data-model") == "tinker-mini"
    assert loc(".ov-table tbody tr").count() == 8
    assert loc(".cp-dot").count() == len(compact)
    fits()
    loc('[data-scope="core"]').click()
    loc(".priority-heading button").click()
    assert loc(".priority-row").count() == 8
    change_scope(page, True)
    check_leaders(page, fits)
    assert loc(".cp-area").count() == len(models)
    assert loc(".ov-table tbody tr").count() == 12
    assert loc(".priority-row").count() == 12
    for selector in (".ov-tasks", ".ov-memory"):
        assert loc(selector + " tbody tr").count() == len(models)
    loc(".ov-expand").click()
    assert loc(".ov-table tbody tr").count() == len(models)
    loc(".ov-expand").click()
    fits()
    loc(".cp-focus select").select_option("sonnet")
    change_scope(page, False)
    assert loc(".cp-focus select").input_value() in compact
    change_scope(page, True)
    loc('[data-dot="sonnet"]').hover()
    loc(".cp-tip").wait_for()
    assert (
        "Sonnet" in loc(".cp-tip").inner_text()
        and "3.3556¢" in loc(".cp-tip").inner_text()
    )
    loc('[data-dot="gemini-flash"]').focus()
    assert "86.9%" in loc(".cp-tip").inner_text()
    page.keyboard.press("Escape")
    assert loc(".cp-tip").is_hidden()
    loc('[data-dot="haiku-v2"]').evaluate(
        "el => el.dispatchEvent(new MouseEvent('click',{bubbles:true}))"
    )
    assert loc(".cp-focus select").input_value() == "haiku-v2"
    loc(".cp-focus select").select_option("luna-low")
    assert "low effort" in loc(".cp-stats").inner_text()
    assert loc(".cp-stats a").get_attribute("href") == "#lab/luna-low/luna-off/latency"
    loc(".cp-focus select").select_option("ember-v2")
    assert "0.0966¢" in loc(".cp-stats").inner_text()
    assert loc(".cp-focus option").count() == len(models)
    check_study_charts(page, fits, models)
    loc('[data-suite="city"]').click()
    change_scope(page, False)
    assert loc(".ov-table tbody tr").count() == 8
    for key in ("tinker-mini", "tinker-small", "gemini-31", "gemini-35"):
        assert loc(f'.ov-table a[href^="#lab/{key}/"]').count() == 1
    assert "136" in loc(".ov-table tbody tr").first.inner_text()
    loc(".ov-expand").click()
    assert loc(".ov-table tbody tr").count() == len(compact)
    assert (
        set(
            loc(".ov-table th a").evaluate_all(
                "links=>links.map(a=>a.hash.split('/')[1])"
            )
        )
        == compact
    )
    check_study_charts(page, fits, [m for m in models if m["key"] in compact])
    loc(".ov-rank select").select_option("price")
    assert page.url.endswith("#overview/scores/philadelphia/price/all")
    loc(".ov-table th a").first.click()
    loc(".lab-bars").wait_for()
    assert page.url.endswith("/cost")
    assert not loc('.sections a[href="#lab/size"]').is_visible()
    page.goto(url + "#lab/sonnet/terra-low/success")
    loc("#scope-gate a").click()
    loc(".lab-bars").wait_for()
    first, second = loc(".lab-select select").evaluate_all(
        "selects => selects.map(select => select.value)"
    )
    assert first != second and {first, second} <= compact
    assert page.url.endswith(f"#lab/{second}/{first}/success")
    page.goto(url + "#lab/size")
    loc("#scope-gate button").click()
    expect(switch).to_be_checked()
    loc('.sections a[href="#lab/size"][aria-current]').wait_for()
    loc("#size-title").wait_for()
    fits()
    loc('.mast a[href="#conversations"]').click()
    loc(".cv-toolbar").wait_for()
    assert loc("#cv-second option").count() >= 19
    assert loc(".cv-turn").count() == 3
    change_scope(page, False)
    loc(".cv-toolbar").wait_for()
    assert loc("#cv-second option").count() == len(compact)
    fits()


def check_methods(page, url, fits):
    loc = page.locator
    page.goto(url + "#methods")
    loc(".process").wait_for()
    loc('.mg-example [data-model="meta-ember"]').click()
    assert "Pass all three turns" in loc(".process").inner_text()
    loc('.mg-example [data-model="haiku"]').click()
    assert "Miss the last turn" in loc(".process").inner_text()
    fits()
    for chapter in ("grading", "datasets", "reproduce", "cost"):
        loc(f'.mg-jumps a[href="#methods/{chapter}"]').click()
        loc(f'[id="methods/{chapter}"]').wait_for()
        fits()
    assert "18.4663¢" in loc(".est-price").inner_text()
    loc(".est-choice select").select_option("all")
    models = json.loads((DOCS / "assets/overview.json").read_bytes())["models"]
    plans = [m["plan"] for m in models if "plan" in m]
    assert len(plans) == 11
    for stage in ("full", "probe", "pilot"):
        price = f"{sum(p[stage]['usd'] for p in plans) * 100:,.4f}¢"
        loc(f'[data-stage="{stage}"]').click()
        assert price in loc(".est-price").inner_text()
    loc(".est-check input").check()
    loc(".estimate summary").click()
    assert "--estimate all" in loc(".estimate code").inner_text()
    fits()
    change_scope(page, False)
    loc(".est-choice select").select_option("all")
    revised = [m for m in models if "plan" in m and m["key"] not in LARGE]
    assert len(revised) == 6
    compact_cost = sum(m["plan"]["full"]["usd"] for m in revised)
    assert f"{100 * compact_cost:,.4f}¢" in loc(".est-price").inner_text()
    loc(".estimate summary").click()
    command = loc(".estimate code").inner_text()
    assert "--estimate all" not in command
    assert all(m["key"] in command for m in revised)
    fits()


def check_chart(page, fits):
    loc = page.locator
    loc(".xp-row").first.wait_for()
    assert loc(".xp-row").count() == 8
    assert loc(".xp-row img.model-mark").count() == 6
    loc(".xp-row img").evaluate_all("imgs => Promise.all(imgs.map(i => i.decode()))")
    assert loc(".xp-row img").evaluate_all(
        "imgs => imgs.every(i => i.naturalWidth && i.alt === '')"
    )
    haiku = loc(".xp-row").filter(has_text="Haiku")
    haiku.press("Enter")
    assert page.url.endswith("#errands/chart/guided/haiku/latency/all")
    assert "7 / 24" in loc(".xp-details").inner_text()
    assert "143 API requests" in loc(".xp-details").inner_text()
    loc(".xp [data-axis='task']").click()
    loc(".xp [data-axis='request']").click()
    loc(".xp select").last.select_option("Philadelphia")
    assert "4 / 12" in loc(".xp-details").inner_text()
    assert page.url.endswith("/haiku/request/philadelphia")
    fits()
    loc(".xp select").first.select_option("control")
    assert loc(".xp-row").count() == 7
    loc(".xp select").first.select_option("matched")
    assert "4 / 24" in loc(".xp-details").inner_text()
    loc(".xp select").first.select_option("city")
    loc(".xp select").last.select_option("")
    assert "56 / 160" in loc(".xp-details").inner_text()
    assert loc(".xp svg g[data-index]").count() == 8
    fits()
    loc("[data-example='meta-ember']").click()
    assert loc(".mismatch .verdict b").first.inner_text() == "recommend"
    loc("[data-example='haiku']").click()
    assert loc(".mismatch .verdict b").first.inner_text() == "review"
    assert (
        loc(".mismatch .to").get_attribute("href").endswith("CHI-L1B/haiku/meta-ember")
    )
    fits()


def check_errands(page, fits):
    loc = page.locator
    loc(".lr-chart tbody tr").first.wait_for()
    assert loc(".lr-chart tbody tr").count() == 8
    assert loc(".lr-chart tbody tr").first.locator("td").first.inner_text() == "23 / 24"
    diagram = loc('.how-flow img[src="assets/agent-map.svg"]')
    diagram.evaluate("img => img.decode()")
    assert diagram.evaluate("img => img.naturalWidth > 0 && img.clientWidth >= 700")
    fits()
    loc('.lr [data-view="checks"]').click()
    assert "/ 72" in loc(".lr-chart").inner_text()
    loc('.lr [data-view="speed"]').click()
    data = json.loads((DOCS / "data/local/results.json").read_bytes())
    ember = [r for r in data if r["model"] == "meta-ember"]
    times = sorted(t["latency_ms"] for r in ember for t in r["turns"])
    cells = loc(".lr-chart tr").filter(has_text="Muse Ember").locator("td")
    for button, key in (("list", "cost_usd"), ("cache", "cache_adjusted_usd")):
        loc(f'.lr [data-price="{button}"]').click()
        p50, p95, calls, request, success = cells.all_text_contents()
        assert abs(float(p50.split()[0]) * 1000 - median(times)) <= 0.501
        assert (
            abs(float(p95.split()[0]) * 1000 - times[math.ceil(0.95 * len(times)) - 1])
            <= 0.501
        )
        assert int(calls) == sum(r["calls"] for r in ember)
        cost = sum(r[key] for r in ember)
        assert request.endswith("¢") and success.endswith("¢")
        assert abs(float(request[:-1]) - 100 * cost / int(calls)) < 5.01e-6
        assert abs(float(success[:-1]) - 100 * cost / 23) < 5.01e-6
        fits()
    loc('.lr [data-arm="control"]').click()
    assert "11 / 24" in loc(".lr-missing").inner_text()
    loc('.lr [data-arm="compare"]').click()
    assert loc(".lr-chart tbody tr").count() == 7
    assert cells.last.text_content().strip() == "+5"
    fits()


def check_shops(page, fits):
    loc = page.locator
    loc('.mast a[href="#shops"]').click()
    loc('.shop-choices button[data-store="laundry"]').click()
    for city, code in (("Chicago", "CHI"), ("Philadelphia", "PHL")):
        loc(".shop-switch button").filter(has_text=city).click()
        loc(f'.shop-list[aria-label="Storefronts in {city}"]').wait_for()
        shops = loc(".shop-list button")
        assert shops.count() == 5
        loc(
            f'.shop-plot .shop-credit a[href="assets/maps/{city.lower()}.json"][download]'
        ).wait_for()
        loc(".shop-geometry path").first.wait_for(state="attached")
        assert loc(".shop-geometry path").count() == 5
        assert loc(".shop-pin").count() == shops.count()
        loc(".shop-zoom button").first.click()
        loc('.shop-canvas[data-zoom="2"]').wait_for()
        loc(".shop-zoom button").last.click()
        loc('.shop-canvas[data-zoom="1"]').wait_for()
        loc(".shop-pin-picker select").select_option(index=1)
        shops.last.click()
        assert (
            shops.last.locator("strong").inner_text()
            == loc(".shop-detail h3").inner_text()
        )
        loc(".shop-evidence summary").click()
        assert loc(f'.shop-questions a[href^="#conversations/{code}-L5"]').count() == 2
        fits()
    loc('.shop-questions a[href*="PHL-L5A"]').click()
    for other, expected in (("control", "recommend"), ("conversations", "unknown")):
        switch = loc(f'.cv-toolbar a[href="#{other}/PHL-L5A/meta-ember/tinker-small"]')
        switch.wait_for()
        assert loc(".cv-turn").count() == 3 and loc(".cv-answer").count() == 6
        turn = loc(".cv-turn").nth(1)
        turn.locator(".cv-details summary").first.click()
        assert f"({expected})" in turn.inner_text()
        assert "SQL" in turn.locator(".cv-lookup").first.inner_text()
        fits()
        switch.click()
    loc('body[data-page="conversations"] .cv-toolbar').wait_for()


def check_lab(page, url, fits):
    loc = page.locator
    change_scope(page, False)
    page.goto(url + "#lab")
    loc(".lab-bars").wait_for()
    assert loc(".lab-select select").first.locator("option").count() == 14
    assert loc(".lab-settings tbody tr").count() == 6
    assert loc(".lab-large-table").count() == 0
    loc(".lab-caption input").check()
    assert loc(".lab-bars tbody tr").count() == 14
    assert "31" in loc(".lab-ticket").inner_text()
    assert loc(".lab-tuned").count() == 2
    assert loc(".lab-city [data-outcome='0'] strong").inner_text() == "63"
    assert loc(".lab-guided [data-outcome='1'] strong").inner_text() == "0"
    fits()

    def preset(first):
        choice = loc(f'.lab-presets button[data-a="{first}"]').first
        if choice.is_visible():
            choice.click()
        else:
            loc(".lab-presets select").select_option(label=choice.text_content())

    preset("tinker-mini")
    assert (
        loc(".lab-radar").get_attribute("href") == "#compare/tinker-mini/tinker-small"
    )
    loc(".lab-swap").press("Enter")
    assert (
        loc(".lab-radar").get_attribute("href") == "#compare/tinker-small/tinker-mini"
    )
    assert page.url.endswith("#lab/tinker-mini/tinker-small/success")
    loc(".lab-city .lab-extra summary").click()
    assert "¢" in loc(".lab-city .lab-extra").inner_text()
    fits()
    preset("haiku")
    for metric in ("request", "value", "latency", "cost"):
        loc(f"[data-measure='{metric}']").click()
        assert loc(".lab-bars").get_attribute("data-chart") == metric
        assert "NaN" not in loc(".lab-bars").inner_text()
        fits()
    change_scope(page, True)
    loc(".lab-bars").wait_for()
    assert loc(".lab-settings tbody tr").count() == 11
    assert "claude-sonnet-5-5" in loc(".lab-settings").inner_text()
    assert "gemini-3.1-pro-preview" in loc(".lab-settings").inner_text()
    loc("[data-profile=original]").click()
    assert loc(".lab-settings tbody tr").count() == 8
    loc(".lab-caption input").check()
    assert loc(".lab-bars tbody tr").count() == 19
    assert loc(".lab-large-table tbody tr").count() == 5
    assert loc(".lab-select select").first.locator("option").count() == 19
    loc(".lab-select select").first.select_option("luna-off")
    loc(".lab-select select").last.select_option("luna-low")
    assert page.url.endswith("#lab/luna-low/luna-off/cost")
    assert (
        "reasoning low"
        in loc(".lab-select select").last.locator("option:checked").text_content()
    )
    assert (
        "reasoning off"
        in loc(".lab-select select").first.locator("option:checked").text_content()
    )
    loc(".lab-select select").first.select_option("terra-off")
    loc(".lab-select select").last.select_option("terra-low")
    assert page.url.endswith("#lab/terra-low/terra-off/cost")
    assert loc(".lab-city [data-outcome='0'] strong").inner_text() == "12"
    assert loc(".lab-city [data-outcome='1'] strong").inner_text() == "10"
    loc(".lab-city [data-outcome='1']").click()
    loc(".lab-city .lab-links a").first.click()
    loc(".cv-toolbar").wait_for()
    assert "#trial/" in page.url and page.url.endswith("/terra-off/terra-low")
    assert loc(".cv-turn").count() * 2 == loc(".cv-answer").count()
    fits()
    loc(".cv-toolbar a[href^='#lab/']").click()
    loc(".lab-bars").wait_for()
    assert page.url.endswith("#lab/terra-low/terra-off/success")
    page.goto(url + "#trial/CHI-L1B/luna-low/luna-off")
    loc(".cv-meta").filter(has_text="CHI-L1B").wait_for()
    assert loc(".cv-answer").count() == 6
    assert "low effort" in loc(".cv-reader").inner_text()
    fits()
    for cid, count in (("T13", 1), ("CHI-L1B", 3)):
        page.goto(url + f"#trial/{cid}/haiku-v3/sonnet")
        loc(".cv-meta").filter(has_text=cid).wait_for()
        assert loc(".cv-turn").count() == count
        loc(".cv-details summary").first.click()
        assert "Final tool" in loc(".cv-details").first.inner_text()
        fits()
        loc(".cv-toolbar a[href^='#lab/']").click()
        loc(".lab-bars").wait_for()


def check(url):
    study = json.loads((DOCS / "data/study.json").read_bytes())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "console",
            lambda msg: errors.append(msg.text) if msg.type == "error" else None,
        )
        page.set_default_timeout(15000)
        page.goto(url)
        page.locator('body[data-page="overview"] .ov-table').wait_for()
        page.goto(url + "#data/downloads")
        page.locator('a.cat-archive[href="data/experiment.zip"]').first.wait_for()
        assert page.evaluate(
            """performance.getEntriesByType('resource').every(entry => {
                const path = new URL(entry.name).pathname;
                return !path.includes('/data/') || path.endsWith('/data/effort/summary.json');
            })"""
        )
        for path in DOCS.rglob("*"):
            if not path.is_file() or path.name.startswith("."):
                continue
            address = url + path.relative_to(DOCS).as_posix()
            digest = hashlib.sha256(path.read_bytes()).digest()
            with urlopen(address, timeout=25) as response:
                assert hashlib.sha256(response.read()).digest() == digest, address
        for width in (1360, 768, 390, 320):
            page.set_viewport_size({"width": width, "height": 830})

            def fits(width=width):
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), (width, page.url)

            page.emulate_media(
                reduced_motion="reduce" if width < 400 else "no-preference"
            )
            check_overview(page, url, fits)
            page.goto(url + "#errands")
            check_chart(page, fits)
            check_errands(page, fits)
            check_shops(page, fits)
            page.goto(url + "#errands/chart/guided/haiku/request/all")
            page.locator(".xp-row[aria-pressed=true]").first.wait_for()
            assert "Haiku" in page.locator(".xp-row[aria-pressed=true]").inner_text()
            assert "0.02482¢" in page.locator(".xp-details").inner_text()
            fits()
            page.goto(url + "#results")
            for metric in ("matched", "overall", "speed", "cost"):
                page.locator(f'[data-option="{metric}"]').click()
                assert page.locator(".rank tbody tr").count() == sum(
                    bool(m["overall"]["completed"])
                    for m in study["metrics"]["models"].values()
                )
                fits()
            page.goto(url + "#results/tinker-small/tinker-mini")
            picks = page.locator(".pick-pair select")
            page.locator(".pair-groups").wait_for()
            assert picks.first.input_value() == "tinker-small"
            assert "7 more tasks" in page.locator(".pair-summary").inner_text()
            assert page.locator(".pair-groups a").count() == 48
            picks.first.select_option("meta-ember")
            picks.last.select_option("luna")
            assert "13 more tasks" in page.locator(".pair-summary").inner_text()
            page.locator(".pair-groups summary").first.click()
            fits()
            page.locator(".solid").click()
            page.locator("#cv-second").wait_for()
            assert page.locator(".cv-turn").count() == 4
            assert page.locator(".cv-answer").count() == 8
            assert "Unverified citation" in page.locator(".cv-reader").text_content()
            page.locator(".cv-details summary").first.click()
            fits()
            page.goto(url + "#conversations/CHI-C1-18/meta-ember")
            page.locator(".cv-aside").first.wait_for(state="attached")
            assert page.locator(".cv-aside").count() == 18
            for tab in ("cases", "responses", "observations", "sources", "receipts"):
                page.goto(url + "#data/" + tab)
                page.locator(f".cat-rows-{tab} tbody tr").first.wait_for()
                page.locator(f".cat-rows-{tab} tbody button").first.click()
                fits()
            filt = page.locator(".cat-filters select").filter(has_text="All providers")
            filt.select_option(label="Anthropic")
            assert "1,506" in page.locator(".cat-bar").inner_text()
            filt.select_option(index=0)
            for route, expected, expanded in (
                ("scores/trial", "1,104 scores", "2,024 scores"),
                ("responses/CHI-L1B/trial", "18 of 3,030 turns", "33 of 5,555 turns"),
                ("receipts/trial", "5,971 requests", "10,906 requests"),
                ("receipts/control", "1,303 requests", "1,303 requests"),
                ("scripts/CHI-L1B-missing", "14 of 672", "19 of 912"),
            ):
                page.goto(url + "#data/" + route)
                page.locator(".cat-bar").filter(has_text=expected).wait_for()
                fits()
                change_scope(page, True)
                page.locator(".cat-bar").filter(has_text=expanded).wait_for()
                fits()
                change_scope(page, False)
                page.locator(".cat-bar").filter(has_text=expected).wait_for()
            check_lab(page, url, fits)
            check_methods(page, url, fits)
        browser.close()
        assert not errors, errors
        print(
            "Verified site bytes, overview, errands, maps, comparisons, conversations, data, methods, cost estimates and four screen widths."
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Public URL including the site directory")
    args = parser.parse_args()
    if args.url:
        check(args.url.rstrip("/") + "/")
        return
    handler = partial(QuietServer, directory=DOCS)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
