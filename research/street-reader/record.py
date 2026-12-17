"""Film the first visit, the evidence and the two studies in a local browser."""

import argparse
import os
import shutil
import subprocess
import time
from contextlib import nullcontext
from tempfile import TemporaryDirectory

from check import HERE, local
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("viewport", choices=["phone", "desktop"])
parser.add_argument("--url", help="Record an already deployed site")
args = parser.parse_args()
mobile = args.viewport == "phone"
w, h = (390, 844) if mobile else (1360, 820)
site = nullcontext(args.url) if args.url else local()
(HERE / "build").mkdir(exist_ok=True)
with site as url, TemporaryDirectory() as raw, sync_playwright() as x:
    b = x.chromium.launch(
        executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium")
    )
    size = {"width": w, "height": h}
    p = b.new_page(
        viewport=size, record_video_dir=raw, record_video_size=size, has_touch=mobile
    )
    p.set_default_timeout(9500)
    origin = time.monotonic()

    def log(evt):
        print(
            round(time.monotonic() - origin, 1),
            evt,
            round(p.evaluate("scrollY")),
            p.url.split("#")[-1][-65:],
            flush=True,
        )

    def pause(sec):
        p.wait_for_timeout(round(sec * 1000))

    def scroll(to, d=1.2, hold=1.7, gap=None):
        pad = (139 if mobile else 88) if gap is None else gap
        if isinstance(to, str):
            y = p.locator(to).first.evaluate(
                "(e,pad)=>e.getBoundingClientRect().top+scrollY-pad", pad
            )
        else:
            y = to
        p.evaluate(
            """([y,d])=> new Promise(ok=>{const a=scrollY,delta=Math.min(document.documentElement.scrollHeight-innerHeight, Math.max(0,y))-a;
    let start=performance.now();
    function go(now){let u=Math.max(0,Math.min((now-start)/d,1)); window.scrollTo({top:a+delta*u*u*(3-2*u),behavior:'instant'}); if(u<1) requestAnimationFrame(go);else ok()}
    requestAnimationFrame(go)})""",
            [y, d * 1000],
        )
        log(to)
        pause(hold)

    def click(sel, hold=1.9):
        q = p.locator(sel).first
        q.wait_for(state="visible")
        box = q.bounding_box()
        if (
            box["y"] < (130 if mobile else 72)
            and not q.evaluate("e=>!!e.closest('.mast')")
        ) or box["y"] + box["height"] > h:
            scroll(sel, 1, 0.55, 180)
        q.hover()
        q.evaluate(
            """e=>{const box=e.getBoundingClientRect(); const ring=document.createElement('div');Object.assign(ring.style,{position:'fixed',width:'22px',height:'22px',zIndex:'99999',border:'2px solid #fff',boxShadow:'0 0 0 3px #953716',background:'#c4552c66',borderRadius:'50%',top:box.top+box.height/2-11+'px',left:box.left+box.width*.69-11+'px',pointerEvents:'none'});document.body.append(ring);ring.animate([{transform:'scale(1.3)',opacity:.1},{transform:'scale(.8)',opacity:1},{transform:'scale(.7)',opacity:.7}],{duration:540});setTimeout(()=>ring.remove(),560)}"""
        )
        pause(0.45)
        (q.tap if mobile else q.click)()
        pause(0.12)
        log(sel)
        pause(hold)

    try:
        p.goto(url)
        p.evaluate("document.fonts.ready")
        log("start")
        pause(3.9)
        scroll(".lead-study", 1.2, 1.5)
        click('[data-pick="scripts"]', 1.6)
        scroll(".ov-examples", 1.1, 1.9)
        click('[data-story="CHI-M11"]', 1.2)
        scroll(".ov-ask", 1, 1.6)
        if mobile:
            scroll(".ov-answer:nth-child(2)", 1.1, 1.5)
        click(".ov-source a", 2.7)
        click('nav a[href="#overview/scores"]', 1.6)
        scroll(".cost-plot", 1, 2.4)
        if not mobile:
            click('[data-dot="luna"]', 1.5)
        click('[data-suite="scripts"]', 1.8)
        if mobile:
            scroll(".cost-plot", 1, 1.5)
        click('.mast a[href="#compare"]', 2.4)
        scroll(".rd-chart", 1, 2.2)
        scroll(".rd-values", 1.1, 1.7)
        click('button[data-axis="ask"]', 1.1)
        scroll("#rd-example", 1, 2.5)
        click(".rd-script a", 2.4)
        click('.mast a[href="#performance"]', 1.6)
        click('.pf-studies a[href="#performance/scripts"]', 2.2)
        scroll(".pf-script-chart", 1, 2.2)
        click('.mast a[href="#shops"]', 2.2)
        scroll(".shop-filters", 1, 2.6)
        click('.mast a[href="#methods"]', 1.8)
        scroll(".mg-example", 1, 2.2)

    finally:
        p.close()
        src = p.video.path()
        b.close()
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(src),
                "-an",
                "-vcodec",
                "libx264",
                "-threads",
                "3",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "18",
                "-preset",
                "fast",
                "-movflags",
                "+faststart",
                str(HERE / "build" / ("Reader-" + args.viewport + ".mp4")),
            ],
            check=True,
        )
