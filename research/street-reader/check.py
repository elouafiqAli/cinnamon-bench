"""Check the public reader, recorded metrics and older shared links."""

import argparse
import csv
import json
import math
import os
import shutil
from contextlib import contextmanager, nullcontext
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1] / "docs"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def local():
    handler = partial(Quiet, directory=str(DOCS))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()


def check_radar(page):
    """Check numerators against every script, including interrupted attempts."""
    records = [
        json.loads(line)
        for line in (DOCS / "data/effort/conversations.jsonl").read_text().splitlines()
    ]
    picker = page.locator('.rd-body select[data-side="0"]')
    keys = picker.locator("option").evaluate_all("rows => rows.map(row => row.value)")
    assert len(keys) == 19
    for key in keys:
        picker.select_option(key)
        subset = [record for record in records if record["setup"] == key]
        assert len(subset) == 48
        opening = [next(iter(r["trace"]), {}) for r in subset]
        counts = [
            sum((t.get("judge") or {}).get("label") == "useful" for t in opening),
            sum(bool(t.get("passed")) for t in opening),
            *(
                sum(
                    r["row"]["primary"]
                    for r in subset
                    if r["row"]["id"].endswith(condition)
                )
                for condition in ("stated", "remembered")
            ),
            sum(
                r["row"]["targeted"]
                for r in subset
                if r["row"]["id"].endswith("missing")
            ),
            sum(
                r["row"]["primary"]
                for r in subset
                if r["row"]["id"].endswith("missing")
            ),
        ]
        values = page.locator(
            ".rd-values tbody tr td:first-of-type"
        ).all_text_contents()
        assert values == [
            f"{count} / {total}"
            for count, total in zip(counts, [48, 48, 16, 16, 16, 16], strict=True)
        ], (key, values, counts)


def inspect(browser, width, height, url):
    page = browser.new_page(
        viewport={"width": width, "height": height},
        reduced_motion="reduce",
        has_touch=width < 500,
    )
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)

    def visit(route, selector):
        page.goto(url + route)
        page.locator(selector).first.wait_for(state="attached")
        page.locator("main:not([aria-busy])").wait_for()
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.documentElement.scrollWidth") == width, route
        assert not errors, errors

    visit("", ".lead-metrics a")
    assert not page.is_checked("#include-large")
    assert page.locator("[data-story]").count() == 6
    visit("#overview/scores/scripts/passed/all", ".cp-dot")
    assert "seconds per script" in page.locator(".cp-unit").inner_text()
    assert "Median script" in page.locator(".priority-pick").inner_text()
    assert "0.0340¢" in page.locator(".cp-stats").inner_text()
    assert page.locator(".cp-stats a").get_attribute("href").startswith("#compare/")
    for expanded, n in ((False, 14), (True, 19)):
        page.locator("#include-large").set_checked(expanded)
        page.wait_for_function(
            "n=>document.querySelectorAll('.cp-dot').length===n", arg=n
        )
        with page.expect_download() as download:
            page.locator(".ov-download").click()
        with download.value.path().open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == n
        assert {r["setup"] for r in rows} == set(
            page.locator(".cp-dot").evaluate_all("dots=>dots.map(d=>d.dataset.dot)")
        )
        study = json.loads((DOCS / "data/effort/summary.json").read_text())
        runs = {m["key"]: m for m in study["setups"]}
        for row in rows:
            setup = runs[row["setup"]]
            totals = setup["overall"]
            assert int(row["scripts_passed"]) == totals["primary"]
            assert float(row["scripts_median_script_ms"]) == totals["all_ms"]["median"]
            assert math.isclose(
                float(row["scripts_mean_cents"]),
                totals["cents_per_attempt"],
                abs_tol=1e-8,
            )
            assert math.isclose(
                float(row["input_cents_per_million"]), setup["input_rate"] * 100
            )
    page.locator("#include-large").uncheck()
    visit("#compare", ".rd-axis")
    assert page.locator(".rd-axis").count() == 6
    assert page.locator(".rd-model").first.locator("option").count() == 14
    page.locator('.rd-values button[data-axis="earlier"]').click()
    page.locator(".rd-script a").click()
    page.locator(".ef-question").wait_for()
    assert "-remembered/" in page.url
    visit("#compare/speed", ".pf-runs")
    for expanded, n in ((False, 14), (True, 19)):
        page.locator("#include-large").set_checked(expanded)
        page.wait_for_function(
            "n=>document.querySelectorAll('.pf-runs tbody tr').length===n", arg=n
        )
        assert (
            "0.0340¢" in page.locator('.pf-runs tr[data-brand="ember-v2"]').inner_text()
        )
    visit("#compare/ember-v2/haiku-v2", ".rd-values")
    if width == 1360:
        check_radar(page)
    page.locator("#include-large").uncheck()
    visit("#compare/sonnet/terra-low", "#scope-gate")
    page.locator("#scope-gate a").click()
    page.locator(".rd-axis").first.wait_for()
    assert page.url.endswith("#compare/ember-v2/haiku-v2")
    visit("#read/PHL-L4B-missing/meta-ember/haiku", ".ef-question")
    visit("#compare/rates", ".pf-runs")
    visit("#method", ".mg-example")
    visit("benchmark.html#trial/CHI-L1B/meta-ember/haiku", ".cv-turn")
    assert page.url == url + "#trial/CHI-L1B/meta-ember/haiku"
    visit("#data/scripts/PHL-L4B-missing", ".cat-rows-scripts tbody tr")
    page.close()
    print(f"Verified {width}px")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Deployed site directory, ending in a slash")
    args = parser.parse_args()
    site = nullcontext(args.url) if args.url else local()
    with site as url, sync_playwright() as x:
        browser = x.chromium.launch(
            executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium")
        )
        for width, height in ((390, 844), (320, 700), (768, 970), (1360, 820)):
            inspect(browser, width, height, url)
        browser.close()
