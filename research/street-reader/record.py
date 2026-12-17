"""Film the first visit, the evidence and the two scopes in a local browser."""

import argparse
import os
import shutil
import subprocess
import time
from contextlib import nullcontext
from tempfile import TemporaryDirectory

from build import HERE
from check import local
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("viewport", choices=["phone", "desktop"])
server = parser.add_mutually_exclusive_group()
server.add_argument(
    "--public", action="store_true", help="Record the GitHub Pages build"
)
server.add_argument("--url", help="Record an already deployed site")
args = parser.parse_args()
mobile = args.viewport == "phone"
w, h = (390, 844) if mobile else (1360, 820)
site = nullcontext(args.url) if args.url else local(args.public)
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
        pad = (139 if mobile else 88) if gap == None else gap
        if type(to) == str:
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
        if box["y"] < 0 or box["y"] + box["height"] > h:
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
        pause(2.7)
        click('a[href="#try"]', 2.7)
        click("[data-cond=missing]", 2.5)
        if mobile:
            scroll("#demo .end", 1.1, 1.4, 410)
        click("#demo a", 2.5)
        scroll(".transcript", 1.3, 2.1, 128)
        if mobile:
            scroll(".transcript article:nth-child(2)", 1.1, 2.1, 150)
        p.go_back()
        pause(1.5)
        log("back")
        scroll("#finding", 1.35, 2.6, 124)
        scroll("#snapshot", 1.6, 2, 117)
        click("#snapshot .btn", 1.85)
        click('[data-view="speed"]', 2.1)
        click('[data-view="rates"]', 2.2)
        click(".switch input", 1.4)
        scroll("#compare .scale", 2.2, 3.3, 155)
        click(".switch input", 1.25)
        click('nav a[href="#method"]', 2.1)
        scroll("#explain section:last-child", 1.7, 2.2, 132)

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
