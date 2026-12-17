"""Verify the editorial prototype with a local Chromium and public data only."""

import argparse
import csv
import os
import re
import shutil
from contextlib import contextmanager, nullcontext
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from build import HERE, OPT_IN, build, digest
from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def local(public=False):
    folder = HERE.parents[1] / "docs" if public else HERE / "build"
    if not public:
        folder.mkdir(exist_ok=True)
        (folder / "Reader.html").write_text(build())
    entry = "" if public else "Reader.html"
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(Quiet, directory=str(folder))
    )
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/{entry}"
    finally:
        server.shutdown()
        server.server_close()


def inspect(browser, width, height, url):
    p = browser.new_page(
        viewport={"width": width, "height": height},
        reduced_motion="reduce",
        has_touch=width < 500,
    )
    p.set_default_timeout(4800)
    errors = []
    p.on("pageerror", lambda error: errors.append(str(error)))
    p.goto(url)
    p.evaluate("document.fonts.ready")

    def check(active, large=False):
        p.wait_for_selector("#" + active + ":visible")
        assert p.evaluate("document.documentElement.scrollWidth") == width
        if not large:
            seen = p.locator("body").inner_text()
            assert not re.search("3.8 Flash|3.1 Pro|Sonnet|Terra", seen)
        assert not errors, errors

    check("home")
    assert "160 / 224" in p.inner_text("#finding") and "83 / 224" in p.inner_text(
        "#finding"
    )
    assert "7 minutes" in p.inner_text("#demo")
    p.click('a[href="#try"]')
    for mode in ("stated", "remembered", "missing"):
        p.click("[data-cond=" + mode + "]")
        assert mode in p.get_attribute("#demo a", "href")
    p.click("#demo a")
    check("read")
    assert not p.locator("#inputs").is_visible()
    assert "How much time" in p.inner_text(".transcript")
    p.go_back()
    check("home")
    assert p.get_attribute("[data-cond=missing]", "aria-pressed") == "true"
    p.focus("#large")
    p.keyboard.press("Space")
    assert "125 / 304" in p.inner_text("#finding")
    assert "Gemini 3.8 Flash" in p.inner_text("#snapshot")
    p.click("#large")
    check("home")
    p.click('nav a[href="#compare"]')
    check("results")
    for count in (14, 19):
        large = count == 19
        if large:
            p.click("#large")
        for panel in ("tasks", "speed", "rates"):
            p.click("[data-view=" + panel + "]")
            p.wait_for_selector("#compare ." + panel)
            check("results", large)
            assert p.locator("#compare tbody tr").count() == count
        p.select_option("#sorter", "input")
        with p.expect_download() as response:
            p.click("#csv")
        with Path(response.value.path()).open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == count
        assert ({r["key"] for r in rows} & OPT_IN) == (OPT_IN if large else set())
        assert sum(int(r["scripts_48"]) for r in rows) == (587 if large else 403)
        assert float(rows[0]["input_cents_per_M"]) == 5
    p.click("#large")
    check("results")
    p.goto(url + "#read/CHI-L1B-missing/gemini-flash/haiku")
    p.wait_for_selector("#status:not(:empty)")
    check("read")
    assert p.input_value("#first") == "meta-ember"
    p.click("#large")
    assert p.input_value("#first") == "gemini-flash"
    p.click("#large")
    check("read")
    p.click("#change summary")
    assert p.locator("#first option").count() == 14
    for sel, val in [
        ("city", "PHL"),
        ("case", "M71"),
        ("detail", "remembered"),
        ("second", "luna"),
    ]:
        p.select_option("#" + sel, val)
        check("read")
    assert "PHL-M71-remembered/meta-ember/luna" in p.url
    p.go_back()
    p.wait_for_url("**/PHL-M71-remembered/meta-ember/haiku")
    p.go_forward()
    p.wait_for_url("**/PHL-M71-remembered/meta-ember/luna")
    p.click('nav a[href="#method"]')
    check("method")
    assert "130 of 550" in p.inner_text("#explain")
    p.click("#large")
    check("method", True)
    assert "912" in p.inner_text("#explain")
    p.click("#large")
    check("method")
    if width == 1360:
        assert (
            p.evaluate("""() => {
          expanded=true;
          let count=0;
          for(const id of Object.keys(cases)){
            for(const m of models){
              comparison=[id,m.key,m.key==='meta-ember'?'haiku':'meta-ember'];
              conversation();
              const r=cases[id].records[m.key];
              const card=document.querySelector('.transcript article');
              if (card.querySelectorAll('.reply').length!==r.turns.length)throw Error(id);
              for(const [j,t] of r.turns.entries()){
                if(t.reply && card.querySelectorAll('.reply')[j].textContent!==t.reply)throw Error(m.key+id);
              }
              count++;
            }
          }
          return count;
        }""")
            == 912
        )
    assert not errors, errors
    print(width, "OK")
    p.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    server = parser.add_mutually_exclusive_group()
    server.add_argument(
        "--public", action="store_true", help="Serve the GitHub Pages build"
    )
    server.add_argument("--url", help="Test an already deployed site")
    args = parser.parse_args()
    assert len(digest()["models"]) == 19
    site = nullcontext(args.url) if args.url else local(args.public)
    with site as url, sync_playwright() as x:
        browser = x.chromium.launch(
            executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium")
        )
        for w, h in [(390, 844), (320, 700), (768, 970), (1360, 820)]:
            inspect(browser, w, h, url)
        if args.public or args.url:
            page = browser.new_page()
            page.goto(url + "#results/tinker-small/tinker-mini")
            page.wait_for_url("**/benchmark.html#results/tinker-small/tinker-mini")
            page.locator('body[data-page="results"]').wait_for()
            page.locator('a[href="./#home"]').first.click()
            page.locator("#demo a").wait_for()
            page.goto(url + "#method")
            for name in ("Companion.pdf", "walkthroughs.html", "benchmark.html"):
                response = page.request.get(url + name)
                assert response.ok, (name, response.status)
            print("Public links and legacy redirect OK")
        browser.close()
