"""Verify the performance route offline against independent ledger calculations."""

import csv
import json
import math
import shutil
from collections import defaultdict
from pathlib import Path
from statistics import median
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
ORIGIN = "https://pages.test"
URL = ORIGIN + "/#performance"


def paid_requests(study):
    """Take the last N metered primary calls independently of the UI retry logic."""
    primary = defaultdict(list)
    with (DOCS / "data/receipts.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            if row["attempt"].startswith("primary/") and row["status"] == "settled":
                primary[row["model"], row["case_id"]].append(row)
    return {
        (r["model"], r["case_id"]): primary[r["model"], r["case_id"]][-r["calls"] :]
        for r in study["results"]
    }


def serve(route, *, broken=False):
    """Route the browser to local files only, including the real site CSP and fonts."""
    request = urlparse(route.request.url)
    path = (DOCS / (request.path.lstrip("/") or "index.html")).resolve()
    if request.netloc != "pages.test" or DOCS not in path.parents or not path.is_file():
        return route.abort()
    if broken and path.name == "receipts.csv":
        return route.fulfill(body="id,model\n1,invalid", content_type="text/csv")
    if path.name == "index.html" and "assets/performance.js" not in path.read_text():
        # The isolated route can be tested before adding the link to site navigation.
        body = path.read_text().replace(
            '<script defer src="assets/site.js">',
            '<link rel="stylesheet" href="assets/performance.css">'
            '<script defer src="assets/performance.js"></script>'
            '<script defer src="assets/site.js">',
        )
        return route.fulfill(body=body, content_type="text/html")
    if path.name == "site.js" and "renderPerformance" not in path.read_text():
        body = path.read_text().replace(
            "const routes = {",
            "const routes = { performance: ['Performance', (s, p) => window.renderPerformance(root, s, p)],",
        )
        return route.fulfill(body=body, content_type="text/javascript")
    return route.fulfill(path=path)


def check(page):
    study = json.loads((DOCS / "data/study.json").read_bytes())
    primary = paid_requests(study)
    assert sum(map(len, primary.values())) == 6335
    loc = page.locator

    def cells(table, model):
        return loc(f"#pf-{table} [data-model={model}] td").all_text_contents()

    def no_overflow():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            page.viewport_size
        )
        assert not loc(".pf tr").evaluate_all(
            "rows => rows.some(row => row.getBoundingClientRect().right > innerWidth)"
        ), page.viewport_size

    def verify(case_ids, seconds=5, micro=1000, basis="cost_usd"):
        for model in study["models"]:
            key = model["key"]
            runs = [
                r
                for r in study["results"]
                if r["model"] == key and r["case_id"] in case_ids
            ]
            if not runs:
                assert not loc(f".pf [data-model={key}]").count()
                continue
            assert len(runs) == len(case_ids)
            passed = [
                r
                for r in runs
                if r["passed"]
                and not r.get("review", {}).get("critical")
                and all(not t["critical"] for t in r["turns"])
            ]
            counts = [
                sum(
                    (r["latency_ms"] > seconds * 1000, r[basis] > micro / 1e6)
                    == (late, over)
                    for r in passed
                )
                for over in (False, True)
                for late in (False, True)
            ] + [len(runs) - len(passed)]
            assert list(map(int, cells("counts", key))) == counts
            cost = sum(r[basis] for r in runs)
            requests = [c for r in runs for c in primary[key, r["case_id"]]]
            turns = [t for r in runs for t in r["turns"]]
            for actual, n in zip(
                cells("cost", key),
                [1, len(requests), len(turns), len(runs), len(passed), counts[0]],
                strict=True,
            ):
                if n:
                    assert abs(float(actual[1:]) - cost / n) <= 5.001e-8, actual
                else:
                    assert actual == "—"
        for unit in ("request", "conversation", "turn"):
            loc(f"[data-unit={unit}]").click()
            for model in study["models"]:
                key = model["key"]
                runs = [
                    r
                    for r in study["results"]
                    if r["model"] == key and r["case_id"] in case_ids
                ]
                if not runs:
                    continue
                selected = {
                    "request": [c for r in runs for c in primary[key, r["case_id"]]],
                    "turn": [t for r in runs for t in r["turns"]],
                    "conversation": runs,
                }[unit]
                values = sorted(float(r["latency_ms"]) for r in selected)
                n, p50, p95, _ = cells("times", key)
                assert int(n.replace(",", "")) == len(values)
                assert abs(float(p50.split()[0]) * 1000 - median(values)) < 0.501
                assert (
                    abs(
                        float(p95.split()[0]) * 1000
                        - values[math.ceil(0.95 * len(values)) - 1]
                    )
                    < 0.501
                )

    page.goto(URL)
    loc("#pf-joint tr").first.wait_for()
    accounting = loc("#pf-accounting").inner_text()
    assert all(
        s in accounting
        for s in ["Claude Haiku", "429", "6,335", "2,628", "24", "11", "8,998"]
    )
    assert loc("#pf-joint tbody tr").count() == 7
    verify({c["id"] for c in study["cases"]})
    loc("#pf-price").fill("0")
    assert "No successful" in loc("#pf-summary").inner_text()
    loc("#pf-reset").click()
    loc("#pf-mix").select_option("context18")
    loc("#pf-basis").select_option("cache")
    loc("#pf-time").fill("7.5")
    loc("#pf-price").fill("850")
    assert page.url.endswith("#performance/context18/7.5/850/cache/turn"), page.url
    page.reload()
    loc("#pf-joint tr").first.wait_for()
    verify(
        {c["id"] for c in study["cases"] if c["depth"] == 18},
        7.5,
        850,
        "cache_adjusted_usd",
    )
    for menu in loc(".pf summary").all():
        menu.click()
    for width in (1440, 1024, 945, 820, 691, 640, 390, 320):
        page.set_viewport_size({"width": width, "height": 880})
        no_overflow()
    page.route("**/receipts.csv", lambda route: serve(route, broken=True))
    page.reload()
    loc(".pf [role=alert]").wait_for()
    assert not loc(".pf-table").count()


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page()
        page.route("**/*", serve)
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        check(page)
        assert not errors, errors
        browser.close()
    print(
        "Verified performance comparisons, deep links, narrow screens and receipt integrity"
    )


if __name__ == "__main__":
    main()
