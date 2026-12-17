"""Capture the real pages for the landing page and README with Chromium.

Run from the checkout with Playwright for Python, Chromium and ffmpeg.
Use --chart-only to refresh just the README figure without ffmpeg.
The temporary server binds only to loopback. No inference requests are made.
"""

import argparse
import shutil
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
TOUR = DOCS / "assets/tour"


class LocalFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def capture_chart(browser, url):
    """Render all city bubbles at print resolution with a label for every setup."""
    page = browser.new_page(
        viewport={"width": 1380, "height": 1200},
        device_scale_factor=2,
        reduced_motion="reduce",
        locale="en-US",
    )
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url + "#overview/scores/city")
    chart = page.locator(".cost-plot")
    chart.locator(".cp-area").first.wait_for()
    page.evaluate("document.fonts.ready")
    # Expanding the plot to the full column triggers its normal resize handler.
    chart.evaluate("el => el.classList.add('cp-snapshot')")
    chart.locator(".cp-caption").first.wait_for()
    labels = chart.locator(".cp-caption text")
    if labels.count() != chart.locator(".cp-area").count():
        raise RuntimeError("The README chart needs one label per setup.")
    # This is the only view without a tooltip. Flag any label that needs moving
    # when a new setup enters the chart or a measurement changes.
    if labels.evaluate_all(
        """labels => {
          const boxes = labels.map(el => el.getBoundingClientRect());
          const chart = labels[0].ownerSVGElement.getBoundingClientRect();
          return boxes.some((a,i) => a.left < chart.left || a.right > chart.right ||
            a.top < chart.top || a.bottom > chart.bottom || boxes.some((b,j) =>
            i !== j && a.left < b.right && a.right > b.left &&
            a.top < b.bottom && a.bottom > b.top));
        }"""
    ):
        raise RuntimeError("README chart labels overlap or exceed the chart bounds.")
    if errors:
        raise RuntimeError(errors)
    chart.screenshot(path=TOUR / "chart.png", animations="disabled")
    page.close()


def capture(url, chart_only=False):
    TOUR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        capture_chart(browser, url)
        if chart_only:
            browser.close()
            return
        page = browser.new_page(reduced_motion="reduce", locale="en-US")
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def visit(route, width=1080, height=1250):
            page.set_viewport_size({"width": width, "height": height})
            page.goto(url + "#" + route)
            page.locator("main:not([aria-busy])").wait_for()
            page.evaluate("document.fonts.ready")
            page.mouse.move(1, 1)

        def top(selector):
            return round(page.locator(selector).first.bounding_box()["y"])

        def photo(name, y, x=0):
            raw = page.screenshot(
                clip={"x": x, "y": y, "width": 1080, "height": 650},
                animations="disabled",
            )
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-i",
                    "pipe:0",
                    "-c:v",
                    "libwebp",
                    "-quality",
                    "92",
                    str(TOUR / (name + ".webp")),
                ],
                input=raw,
                check=True,
            )

        visit("compare/ember-v2/haiku-v2/finish")
        radar = page.locator(".rd-chart > svg")
        radar.wait_for()
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                "pipe:0",
                "-quality",
                "95",
                str(TOUR / "radar.webp"),
            ],
            input=radar.screenshot(animations="disabled"),
            check=True,
        )
        visit("lab")
        page.locator(".lab-pair").first.wait_for()
        page.locator(".lab-pair").evaluate("el => el.scrollIntoView()")
        photo("compare", top(".lab-pair") - 14)
        visit("performance")
        page.locator("#pf-joint tbody tr").first.wait_for()
        page.locator(".pf-target").evaluate("el => el.scrollIntoView()")
        photo("performance", top(".pf-target"))
        visit("shops")
        page.locator(".shop-geometry path").first.wait_for(state="attached")
        photo("cities", top(".shop-filters") - 14)
        visit("conversations", 1480, 722)
        page.locator(".cv-jump").click()
        page.locator(".cv-turn").last.wait_for()
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(180)
        photo("chat", 72, 400)
        visit("methods")
        photo("method", top(".mg-example") - 24)
        visit("data/receipts/CHI-L1B")
        page.locator(".cat-rows-receipts tbody tr").first.wait_for()
        photo("data", 72)
        browser.close()
        if errors:
            raise RuntimeError(errors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--chart-only", action="store_true", help="Only update chart.png"
    )
    args = parser.parse_args()
    handler = partial(LocalFiles, directory=DOCS)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            capture(f"http://127.0.0.1:{server.server_port}/", args.chart_only)
        finally:
            server.shutdown()
