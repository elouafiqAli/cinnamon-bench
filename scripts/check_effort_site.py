"""Check the When to ask reader offline with Playwright and local Chromium.

Run alongside scripts/check_site.py. To test another checkout, pass --root PATH.
Use --screenshots DIRECTORY to capture the desktop and phone journeys for review.
"""

import argparse
import json
import re
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from itertools import product
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BAKERY = "#overview/examples/CHI-L1B"
LARGE = {"sonnet", "terra-off", "terra-low", "gemini-flash", "gemini-pro"}
SETUPS = "#effort-a", "#effort-b"
REPLIES = "#effort-replies article[data-setup]"


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def read_release(root):
    models = json.loads((root / "docs/assets/overview.json").read_bytes())["models"]
    keys = [model["key"] for model in models]
    assert len(set(keys)) == len(keys) == 19
    cards = {}
    source = root / "research/assistant-effort/cards.jsonl"
    for line in source.read_bytes().splitlines():
        card = json.loads(line)
        cards[card["id"]] = card
    assert len(cards) == 48
    results = {}
    path = root / "docs/data/effort/conversations.jsonl"
    for line in path.read_bytes().splitlines():
        result = json.loads(line)
        slot = result["setup"], result["row"]["id"]
        assert slot not in results, slot
        results[slot] = result
    assert results.keys() == set(product(keys, cards)), "Incomplete release grid"
    return models, cards, results


def fits(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
        page.viewport_size,
        page.url,
    )


def capture(page, directory, name, element=None):
    if directory:
        width = page.viewport_size["width"]
        path = directory / f"{name}-{width}.png"
        if element:
            # The sticky navigation can cover the first lines of a tall element.
            scroll = page.evaluate("scrollY")
            page.evaluate("window.scrollTo(0, 0)")
            box = page.locator(element).bounding_box()
            page.screenshot(path=path, full_page=True, clip=box)
            page.evaluate("y => window.scrollTo(0, y)", scroll)
        else:
            page.screenshot(path=path)


def keyboard_to(page, selector, reverse=False):
    for _ in range(20):
        page.keyboard.press("Shift+Tab" if reverse else "Tab")
        if page.locator(f"{selector}:focus-visible").count():
            return
    raise AssertionError(f"Tab did not reach {selector} on {page.url}")


def check_reader(page, case, a, b, cards, results):
    expected = f"#effort/{case}/{a}/{b}"
    assert page.url.removesuffix("/reader").endswith(expected), (page.url, expected)
    dialogue = " ".join(page.locator(".ef-dialogue").inner_text().split())
    for text in cards[case]["dialogue"]:
        assert " ".join(text.split()) in dialogue, (case, text)
    replies = page.locator(REPLIES)
    assert replies.count() == 2, page.url
    for index, key in enumerate((a, b)):
        reply = replies.nth(index)
        selector = page.locator(SETUPS[index])
        assert selector.input_value() == key
        assert reply.get_attribute("data-setup") == key
        result = results[key, case]
        trace = result["trace"]
        answers = reply.locator("blockquote:visible").all_text_contents()
        assert answers == [t["answer"] or "No public reply." for t in trace], (
            key,
            case,
        )
        actions = reply.locator(".ef-action code:visible").all_text_contents()
        assert actions == [t["decision"] for t in trace], (key, case)
        row = result["row"]
        grade = "Pass" if row["primary"] else "Miss"
        if row["invalid"]:
            grade = "Invalid" if trace else "Unavailable"
        if result.get("reason") == "service interruption":
            step = "next" if trace else "first"
            assert f"interruption prevented the {step} reply" in reply.inner_text()
        assert reply.locator(".ef-setup strong").text_content() == grade, (key, case)
    fits(page)


def check_controls(page, models):
    keys = {m["key"] for m in models}
    for selector in ("#effort-city", "#effort-errand", *SETUPS, "#effort-filter"):
        expect(page.locator(selector)).to_have_accessible_name(re.compile(r"\S"))
    for selector in SETUPS:
        options = page.locator(selector + " option")
        labels = options.evaluate_all(
            "list => Object.fromEntries(list.map(o => [o.value, o.label]))"
        )
        assert labels.keys() == keys
        assert len(set(labels.values())) == options.count() == len(keys)
    assert page.locator("button[data-condition]").count() == 3


def check_matrix(page, models, cards, results):
    catalog = {m["key"]: m for m in models}
    keys = list(catalog)
    # Keep one strictly different peer for the last setup in an odd-sized field.
    # Exercise each pair against every card through the same controls as a reader.
    loc = page.locator
    for index in range(0, len(keys), 2):
        a, b = keys[index], keys[(index + 1) % len(keys)]
        loc("#effort-a").select_option(a)
        loc("#effort-b").select_option(b)
        for key in (a, b):
            model = catalog[key]
            prompt = {
                "original": "Original",
                "shared": "Revised",
                "follow-up": "Second prompt",
            }[model["prompt"]]
            effort = "off" if model["effort"] == "none" else model["effort"].lower()
            settings = loc(f'{REPLIES}[data-setup="{key}"] .ef-settings').inner_text()
            assert prompt in settings and effort in settings, (key, settings)
        for case in cards:
            city, errand, condition = case.split("-")
            if loc("#effort-city").input_value() != city:
                loc("#effort-city").select_option(city)
            if loc("#effort-errand").input_value() != errand:
                loc("#effort-errand").select_option(errand)
            button = loc(f'button[data-condition="{condition}"]')
            button.press("Enter")
            assert button.get_attribute("aria-pressed") == "true"
            check_reader(page, case, a, b, cards, results)
            if index == 0 and condition == "missing":
                check_records(page, cards[case])


def check_records(page, card):
    page.locator(".ef-source summary").press("Enter")
    ids = page.locator(".ef-records code")
    expect(ids).to_have_text(card["source_records"])
    assert page.locator(".ef-records dd").first.is_visible()
    fits(page)


def check_results(page, release, a, b, screenshots):
    models, cards, results = release
    original = {m["key"] for m in models if m["prompt"] == "original"}
    keys = {m["key"] for m in models}
    expanded = LARGE.issubset(keys)
    filters = {
        "pair": {a, b},
        **({"large": LARGE} if expanded else {}),
        "original": original,
        "revised": keys - LARGE - original,
        "all": keys,
    }
    for key in (a, b):
        records = [results[key, case]["row"] for case in cards]
        missing = sum(r["primary"] for r in records if r["id"].endswith("-missing"))
        known = sum(r["primary"] for r in records) - missing
        bars = page.locator(f'.ef-rates tr[data-brand="{key}"] .ef-bar span')
        assert bars.all_inner_texts() == [f"{known} / 32", f"{missing} / 16"], key
    capture(page, screenshots, "pair", "#effort-pair")
    page.locator('.ef-hero a[data-jump="results"]').click()
    table = page.locator("#effort-results")
    expect(table).to_be_in_viewport()
    expect(table).to_be_focused()
    rows = table.locator("tbody tr[data-setup]")
    for name, expected in filters.items():
        page.locator("#effort-filter").select_option(name)
        actual = rows.evaluate_all("rows => rows.map(row => row.dataset.setup)")
        assert len(actual) == len(expected) and set(actual) == expected, name
        fits(page)
    # Derive denominators from individual slots, including ungraded attempts.
    for key in keys:
        row = table.locator(f'tbody tr[data-setup="{key}"]')
        records = [results[key, case]["row"] for case in cards]
        counts = []
        for condition in ("", "stated", "remembered", "missing"):
            subset = [r for r in records if r["id"].endswith(condition)]
            counts.append(f"{sum(r['primary'] for r in subset)} / {len(subset)}")
        assert row.locator(".ef-bar span").all_inner_texts() == counts, key
        invalid = sum(r["invalid"] for r in records)
        assert row.locator("td").last.inner_text().split()[-1] == str(invalid), key
        assert ("Historical control" in row.inner_text()) == (key == "haiku-v3"), key
    table.evaluate("el => el.scrollIntoView()")
    capture(page, screenshots, "scores")
    for view in ("questions", "cost", "passes", "script"):
        button = table.locator(f'button[data-view="{view}"]')
        button.press("Enter")
        assert button.get_attribute("aria-pressed") == "true"
        assert rows.count() == len(keys)
        if view == "questions":
            assert [
                text.split("/")[-1].strip()
                for text in rows.first.locator(".ef-bar span").all_inner_texts()
            ] == ["32", "32", "16", "16", "16"]
        if view == "cost":
            assert "¢" in rows.first.inner_text()
        assert not re.search(r"NaN|undefined|null", table.inner_text())
        fits(page)

    # Follow one row, then return to the same measure, filter and setup pair.
    group, target = ("large", "terra-low") if expanded else ("revised", "ember-v2")
    page.locator("#effort-filter").select_option(group)
    table.locator(f'[data-setup="{target}"] a').click()
    expect(page.locator("#effort-a")).to_have_value(target)
    page.go_back()
    expect(table).to_be_in_viewport()
    expect(page.locator("#effort-filter")).to_have_value(group)
    expect(table.locator('[data-view="script"]')).to_have_attribute(
        "aria-pressed", "true"
    )
    assert [page.locator(control).input_value() for control in SETUPS] == [a, b]


def check_links(page, url):
    methods = page.locator("#effort-methods")
    page.locator('.ef-hero a[data-jump="methods"]').click()
    expect(methods).to_be_in_viewport()
    files = methods.locator("a[download]")
    assert files.count() == 3
    for link in files.all():
        with page.expect_download() as transfer:
            link.click()
        assert transfer.value.failure() is None
    methods.locator('a[href="#methods/asking"]').click()
    page.locator('[id="methods/asking"]').wait_for()
    fits(page)
    links = {
        "methods": "CHI-L1B-stated/meta-ember/haiku",
        "methods/reproduce": "methods",
        "data/downloads": "CHI-L1B-missing/meta-ember/haiku",
        "lab/luna-low/luna-off/cost": "CHI-L1B-missing/luna-off/luna-low/reader",
        "trial/PHL-L1B/terra-low/terra-off": "PHL-L1B-missing/terra-low/terra-off",
        "conversations": "CHI-L1B-missing/haiku/meta-ember",
    }
    for path, destination in links.items():
        page.goto(url + "#" + path)
        if path == "data/downloads":
            page.locator(".cat-effort").wait_for()
            names = page.locator(".cat-effort a[download]").evaluate_all(
                "links => links.map(a => a.getAttribute('href'))"
            )
            expected = {
                "cards.json",
                "summary.json",
                "conversations.jsonl",
                "usage.jsonl",
                "audit.json",
                "manifest.json",
            }
            assert set(names) == {"data/effort/" + name for name in expected}
        page.locator(f'main a[href="#effort/{destination}"]').first.click()
        page.locator("#effort-replies").wait_for()
        if "/" in destination:
            assert page.url == url + "#effort/" + destination
        else:
            expect(page.locator(f"#effort-{destination}")).to_be_in_viewport()
        fits(page)
    page.locator(f'main a[href="{BAKERY}"]').first.click()
    page.locator(".ov-budget").wait_for()
    assert page.url == url + BAKERY
    page.locator('footer a[href="#effort"]').click()


def check_pilot(page):
    page.locator('#effort-methods a[href="effort/index.html"]').click()
    page.locator("#errand").select_option("CHI-L1B")
    page.locator('[data-mode="missing"]').press("Enter")
    assert page.locator("#replies article").count() == 2
    assert page.locator("#total td").all_inner_texts() == ["33 / 48", "33 / 48"]
    fits(page)


def check_journeys(page, url, width, release, screenshots):
    models, cards, results = release
    loc = page.locator
    page.goto(url)
    loc(".ov-button").wait_for()
    compact = [model for model in models if model["key"] not in LARGE]
    assert not loc("#include-large").is_checked()
    keyboard_to(page, '.mast nav a[href="#compare"]')
    page.keyboard.press("Enter")
    loc('.sections a[href="#effort"]').wait_for()
    keyboard_to(page, '.sections a[href="#effort"]', reverse=True)
    page.keyboard.press("Enter")
    loc("#effort-a").wait_for()
    expect(loc('.sections a[aria-current="page"]')).to_have_attribute("href", "#effort")
    check_controls(page, compact)
    if width < 400:
        assert not page.evaluate("document.getAnimations().length")
    fits(page)
    capture(page, screenshots, "reader")

    page.go_back()
    expect(page).to_have_url(url + "#compare")
    page.go_back()
    loc(".ov-button").click()
    expect(page).to_have_url(url + BAKERY)
    link = loc(".ov-budget-choice a")
    for condition in ("stated", "remembered", "missing"):
        bar = loc(f'.ov-ask-result [data-when="{condition}"] progress')
        values = [
            e["row"]["primary"]
            for (model, cid), e in results.items()
            if cid.endswith(condition) and model not in LARGE
        ]
        assert int(bar.get_attribute("value")) == sum(values)
        assert int(bar.get_attribute("max")) == len(values)
        button = loc(f'button[data-budget="{condition}"]')
        button.press("Enter")
        assert button.get_attribute("aria-pressed") == "true"
        assert (
            link.get_attribute("href")
            == f"#effort/CHI-L1B-{condition}/meta-ember/haiku"
        )
    landing = page.url
    assert landing.endswith("#overview/budget/missing")
    capture(page, screenshots, "landing", ".ov-budget")
    link.click()
    loc("#effort-replies").wait_for()
    keyboard_to(page, 'button[data-condition="remembered"]')
    page.keyboard.press("Enter")
    city = loc("#effort-city")
    city.select_option("PHL")
    case = "PHL-L1B-remembered"
    a, b = (loc(selector).input_value() for selector in SETUPS)
    check_reader(page, case, a, b, cards, results)
    page.go_back()
    expect(page).to_have_url(landing)
    loc(".ov-budget").wait_for()
    page.go_forward()
    loc("#effort-replies").wait_for()
    check_reader(page, case, a, b, cards, results)

    case, a, b = "CHI-L1B-missing", "haiku-v3", "haiku-high"
    direct = f"{url}#effort/{case}/{a}/{b}"
    page.goto(direct)
    page.reload()
    loc('#effort-replies article[data-setup="haiku-high"]').wait_for()
    check_reader(page, case, a, b, cards, results)
    expect(loc(".ef-settings")).to_contain_text(["low effort", "high effort"])
    detail = loc(REPLIES).first.locator("details").first
    detail.locator("summary").first.press("Enter")
    expect(detail).to_have_attribute("open", "")
    fits(page)
    expected = results[a, case]["trace"][0]
    for evidence in expected["evidence"]:
        assert evidence in detail.inner_text()
    capture(page, screenshots, "evidence", "#effort-replies")
    check_records(page, cards[case])
    links = loc("#effort-pair td a")
    assert links.count() == len(cards)
    hashes = links.evaluate_all("links => links.map(a => a.hash)")
    assert set(hashes) == {f"#effort/{cid}/{a}/{b}/reader" for cid in cards}
    paired = "PHL-M71-stated"
    loc(f'#effort-pair a[href="#effort/{paired}/{a}/{b}/reader"]').press("Enter")
    expect(loc("#effort-reader")).to_be_focused()
    check_reader(page, paired, a, b, cards, results)
    check_results(page, (compact, cards, results), a, b, screenshots)
    page.goto(url + f"#effort/{paired}/{a}/{b}/reader")
    loc("#effort-replies").wait_for()
    loc("#include-large").press("Space")
    expect(loc("#include-large")).to_be_checked()
    expect(loc("#effort-a option")).to_have_count(len(models))
    check_controls(page, models)
    check_reader(page, paired, a, b, cards, results)
    check_results(page, release, a, b, None)
    check_links(page, url)
    if width == 1360:
        check_matrix(page, models, cards, results)
    check_pilot(page)


def check(root, screenshots, url):
    release = read_release(root)
    errors = []

    def local_only(route):
        if route.request.url.startswith(url):
            route.continue_()
        else:
            errors.append("Off-site request")
            route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for width in (1360, 768, 390, 320):
            page = browser.new_page(
                viewport={"width": width, "height": 844},
                is_mobile=width < 400,
                has_touch=width < 400,
                reduced_motion="reduce" if width < 400 else "no-preference",
                service_workers="block",
            )
            page.set_default_timeout(7500)
            page.context.route("**/*", local_only)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on(
                "console",
                lambda msg: errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on(
                "response",
                lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None,
            )
            try:
                check_journeys(page, url, width, release, screenshots)
            except Exception as failure:
                failure.add_note(f"{width} px, {page.url}, browser errors: {errors}")
                raise
            finally:
                page.close()
            assert not errors, errors
            print(f"Verified When to ask and the paired pilot at {width} px.")
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root")
    parser.add_argument(
        "--screenshots", type=Path, help="Optional screenshot directory"
    )
    args = parser.parse_args()
    handler = partial(QuietServer, directory=args.root / "docs")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(
                args.root, args.screenshots, f"http://127.0.0.1:{server.server_port}/"
            )
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
