"""End-to-end browser checks for the local static site or a published copy."""

import argparse
import hashlib
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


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
        page.locator(".rank tbody tr").first.wait_for()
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
            page.goto(url + "#methods")
            page.locator(".process").wait_for()
            fits()
        browser.close()
        assert not errors, errors
        print(
            "Verified site bytes, charts, conversations, data, methods and four screen widths."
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
