"""Capture the real pages for the landing page and README with Chromium.

Run from the checkout with Playwright for Python, Chromium and ffmpeg.
The temporary server binds only to loopback. No inference requests are made.
"""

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


def capture(url):
    TOUR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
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

        visit("lab")
        page.locator(".lab-links a").first.wait_for()
        page.locator(".lab-pair").evaluate("el => el.scrollIntoView()")
        photo("compare", top(".lab-pair") + 36)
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
        visit("overview", 1380, 1400)
        page.locator(".cp-area").first.wait_for()
        page.locator(".ov-scores").scroll_into_view_if_needed()
        page.mouse.move(1, 1)
        first = page.locator(".ov-top").first.bounding_box()
        y = round(first["y"]) - 20
        end = page.locator(".ov-help").bounding_box()
        height = round(end["y"] + end["height"]) + 18 - y
        page.screenshot(
            path=TOUR / "chart.png",
            clip={
                "x": round(first["x"]) - 20,
                "y": y,
                "width": round(first["width"]) + 40,
                "height": height,
            },
            animations="disabled",
        )
        browser.close()
        if errors:
            raise RuntimeError(errors)


if __name__ == "__main__":
    handler = partial(LocalFiles, directory=DOCS)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            capture(f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()
