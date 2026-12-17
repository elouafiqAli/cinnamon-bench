"""Render the five-page paper against the pinned public release."""

import hashlib
import json
import math
import statistics
import subprocess
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

from fontTools.ttLib import TTFont as VariableFont
from fontTools.varLib.instancer import instantiateVariableFont
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.pdfmetrics import stringWidth as tw
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRINT = HERE / "build"
PRINT.mkdir(exist_ok=True)
for font in (ROOT / "docs" / "assets" / "fonts").glob("*.woff2"):
    variable = VariableFont(font)
    for weight in [400, 550, 650, 750] if font.stem == "dm-sans" else [480, 550, 620]:
        name = font.stem + "-" + str(weight)
        coords = {
            ax.axisTag: {"wght": weight, "opsz": 28}.get(ax.axisTag, ax.defaultValue)
            for ax in variable["fvar"].axes
        }
        f2 = instantiateVariableFont(variable, coords)
        f2.flavor = None
        for record in f2["name"].names:
            if record.nameID in (4, 6):
                record.string = name
        f2.save(PRINT / (name + ".ttf"))

base = ROOT
sha = "e790e188b1559fdaef3a562f6323c7a89f80be9a"


def raw(file):
    return subprocess.check_output(["git", "-C", str(base), "show", sha + ":" + file])


def read(file):
    return json.loads(raw("docs/" + file), parse_float=D)


def data(file):
    return read("data/" + file + ".json")


for file, digest in data("effort/manifest")["sha256"].items():
    assert hashlib.sha256(raw("docs/data/effort/" + file)).hexdigest() == digest
keys = [
    "ember-v2",
    "meta-ember",
    "luna",
    "haiku-v3",
    "luna-low",
    "haiku-high",
    "luna-off",
    "haiku-v2",
    "tinker-small",
    "haiku",
    "gemini-35",
    "gemini-31",
    "tinker-mini",
    "lightning",
]
summary = {m["key"]: m for m in data("effort/summary")["setups"] if m["key"] in keys}
main = {m["key"]: m for m in read("assets/overview.json")["models"] if m["key"] in keys}
rows = [
    r
    for r in (
        json.loads(s, parse_float=D)
        for s in raw("docs/data/effort/conversations.jsonl").splitlines()
    )
    if r["setup"] in keys
]
assert len(rows) == 672 and len({r["model_id"] for r in summary.values()}) == 8
cases = {c["id"]: c for c in data("effort/cards")}


def get(k, id):
    return next(r for r in rows if r["setup"] == k and r["row"]["id"] == id)


def salon(k, cond):
    return get(k, "PHL-L4B-" + cond)


bakery = {r["model"]: r for r in data("local/results") if r["case_id"] == "CHI-L1B"}
assert (
    sum(r["row"]["primary"] for r in rows) == 403
    and sum(r["row"]["invalid"] for r in rows) == 47
)
assert [
    sum(r["row"]["primary"] for r in rows if r["row"]["id"].endswith(cond))
    for cond in ["stated", "remembered", "missing"]
] == [160, 160, 83]
miss = [r["row"] for r in rows if r["row"]["id"].endswith("missing")]
assert (
    sum(r["targeted"] for r in miss) == 141 and sum(r["eventual"] for r in miss) == 109
)
assert sum(r["row"]["eventual"] for r in rows) == 430
assert sum(bool(r["trace"] and r["trace"][0]["judge"]) for r in rows) == 629
assert (
    sum(
        r["trace"]
        and r["trace"][0]["judge"]
        and r["trace"][0]["judge"]["label"] == "useful"
        or 0
        for r in rows
    )
    == 550
)
pairs = Counter(
    (
        get(k, id)["row"]["primary"],
        get(k, id.replace("stated", "remembered"))["row"]["primary"],
    )
    for k in keys
    for id in cases
    if id.endswith("stated")
)
assert pairs == {(1, 1): 145, (1, 0): 15, (0, 1): 15, (0, 0): 49}
for k in keys:
    vals = [r["row"] for r in rows if r["setup"] == k]
    s = summary[k]["overall"]
    assert sum(v["usd"] for v in vals) == s["usd"] and len(vals) == 48
    assert (
        statistics.median(v["ms"] for v in vals if v["turns"]) == s["all_ms"]["median"]
    )
    assert sum(v["primary"] for v in vals) == s["primary"]
    assert sum(v["eventual"] for v in vals) == s["eventual"]
    assert summary[k]["limit"] == 512
assert [bakery[k]["turns"][2]["decision"] for k in ("meta-ember", "haiku")] == [
    "unavailable",
    "review",
]
assert all(
    bakery[k]["turns"][2]["evidence"] == ["r9b056b405"] for k in ("meta-ember", "haiku")
)

fonts = {
    "r": "dm-sans-400",
    "m": "dm-sans-550",
    "b": "dm-sans-650",
    "x": "dm-sans-750",
    "s": "fraunces-550",
    "i": "fraunces-italic-550",
    "h": "fraunces-620",
    "f": "fraunces-480",
}
for nick, file in fonts.items():
    pm.registerFont(TTFont(nick, str(PRINT / (file + ".ttf"))))
pm.registerFontFamily("r", normal="r", bold="b", italic="i", boldItalic="i")
path = str(PRINT / "Companion.pdf")
W = 612
H = 792
L = 43
R = W - L
DLT = R - L
M = W / 2
A = DLT / 2 - 13
B = M + 13
bg = "#fffbf4"
ink = "#25332d"
rust = "#a14124"
sea = "#145948"
mint = "#dbeadf"
tan = "#f6e9d8"
sub = "#505f55"
rule = "#d9d8cb"
pale = "#f1ede3"
white = "#ffffff"
ochre = "#d28642"
teal = "#33836d"
brown = "#8b361d"
c = canvas.Canvas(path, pagesize=(W, H), pageCompression=1, invariant=1)
c.setTitle("Cinnamon Bench | Street-smart personal intelligence")
c.setAuthor("Cinnamon Bench | Companion paper draft")
c.setSubject("Chicago and Philadelphia • Compact assistants • Release 0.11.0")
c.setCreator("Cinnamon Bench")
c.setKeywords(
    "Cinnamon Bench, compact assistants, asking, tool use, Philadelphia, Chicago"
)
repo = "https://github.com/elouafiqAli/cinnamon-bench"
blob = repo + "/blob/" + sha + "/"
site = "https://elouafiqali.github.io/cinnamon-bench/#"


def fc(cl):
    c.setFillColor(HexColor(cl))


def sc(cl):
    c.setStrokeColor(HexColor(cl))


def box(x, y, w, h, color):
    fc(color)
    c.rect(x, H - y - h, w, h, fill=1, stroke=0)


def line(x1, y1, x2, y2, color=rule, lw=0.7):
    sc(color)
    c.setLineWidth(lw)
    c.line(x1, H - y1, x2, H - y2)


def circle(x, y, r, color, stroke=None, width=1):
    fc(color)
    sc(stroke or color)
    c.setLineWidth(width)
    c.circle(x, H - y, r, fill=1, stroke=bool(stroke))


def label(x, y, text, font="r", size=11, color=ink, anchor="l", maxw=None):
    text = str(text)
    if maxw and tw(text, font, size) > maxw + 0.1:
        print("wide", text, tw(text, font, size), maxw)
    fc(color)
    c.setFont(font, size)
    {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[anchor](
        x, H - y, text
    )
    return tw(text, font, size)


def heading(x, y, a, b="", size=30):
    dx = label(x, y, a, "s", size, ink)
    dy = label(x + dx, y, b, "i", size, rust)
    assert dx + dy <= R - x + 2, (a, b, dx + dy)


def cap(x, y, txt, col=rust, s=8.5):
    label(x, y, txt.upper(), "x", s, col)


def p(x, y, text, w=DLT, size=11, leading=15.5, color=ink, font="r", end=None):
    style = ParagraphStyle(
        "pt",
        fontName=font,
        fontSize=size,
        leading=leading,
        textColor=HexColor(color),
        spaceBefore=0,
        spaceAfter=0,
        splitLongWords=False,
    )
    obj = Paragraph(text, style)
    _, h = obj.wrap(w, 1000)
    obj.drawOn(c, x, H - y - h)
    if end and y + h > end + 0.1:
        print("OVER", page, text[:42], y + h, end)
    return y + h


def link(x, y, txt, href, sz=9.6, color=sea):
    dx = label(x, y, txt, "b", sz, color)
    line(x, y + 2.3, x + dx, y + 2.3, color, 0.5)
    rect = (x, H - y - 4, x + dx, H - y + sz)
    if href.startswith("#"):
        c.linkRect("", href[1:], rect, relative=0, thickness=0)
    else:
        c.linkURL(href, rect, relative=0, thickness=0)
    return dx


def group(y, lst, x=L, sz=9.4):
    for n, (title, url) in enumerate(lst):
        if n:
            x += 9
            circle(x, y - 3, 1.1, ochre)
            x += 9
        x += link(x, y, title, url, sz)
    if x > R:
        print("group wide", page, x)


def pastry(x, y, scale=1):
    c.saveState()
    c.translate(x, H - y)
    c.scale(scale, scale)
    fc("#963c22")
    c.roundRect(0, -48, 48, 48, 14, fill=1, stroke=0)

    def draw(curves, color, stroke=False):
        a = c.beginPath()
        a.moveTo(*curves[0])
        for p in curves[1:]:
            a.curveTo(*p)
        if not stroke:
            a.close()
        sc(color)
        fc(color)
        c.setLineWidth(3.7)
        c.setLineCap(1)
        c.drawPath(a, stroke=stroke, fill=not stroke)

    draw(
        [
            (5.9, -25),
            (5, -13, 13, -6, 25, -6),
            (35, -6, 43, -14, 43, -24),
            (43, -28, 43, -43, 23, -43),
            (11, -43, 6.5, -37, 5.9, -25),
        ],
        "#ed9b50",
    )
    draw(
        [
            (6.7, -24),
            (6, -13, 12, -6, 25, -6),
            (35, -6, 42, -12.5, 42, -23),
            (42, -32, 34, -38, 24, -38),
            (15, -38, 8, -33, 6.7, -24),
        ],
        "#b85425",
    )
    draw(
        [
            (37, -34),
            (46, -24, 41, -8, 26, -7),
            (12, -6, 3.5, -18, 9, -29),
            (13.8, -38, 29.5, -39, 34.5, -29.5),
            (39, -21, 32.5, -13, 25, -13),
            (16, -13, 10.5, -23, 17.5, -28),
            (23, -32, 31.4, -28.6, 29.1, -22.6),
            (27.8, -19.3, 24.1, -18.6, 21.6, -21.4),
        ],
        "#fff0cf",
        True,
    )
    c.restoreState()


def top(n, section):
    global page
    page = n
    box(0, 0, W, H, bg)
    c.bookmarkPage(str(n))
    c.addOutlineEntry(section, str(n), level=0)
    pastry(L, 20, 0.49)
    label(L + 31, 37, "Cinnamon Bench", "h", 15.3, ink)
    label(
        R, 36, "COMPANION PAPER    /    DRAFT     •     17 DEC 2026", "b", 8.5, sub, "r"
    )
    line(L, 54, R, 54, sub, 0.7)
    line(L, 748, R, 748, sub, 0.7)
    link(
        L,
        766,
        "elouafiqali.github.io/cinnamon-bench",
        site + "overview",
        8.6,
        color=sub,
    )
    label(M, 766, section, "m", 8.6, sub, "c")
    label(R, 766, f"{n:02}    /    05", "x", 9, rust, "r")


def stopclock(x, y, r):
    c.saveState()
    c.setLineCap(1)
    circle(x + 4, y + 4, r + 1, tan)
    circle(x, y, r, bg, sea, 2.2)
    c.setLineWidth(8)
    sc(HexColor("#cde3d5").hexval().replace("0x", "#"))
    c.circle(x, H - y, r - 10, fill=0, stroke=1)
    c.setLineCap(0)
    sc(ochre)
    c.arc(x - r + 10, H - y - r + 10, x + r - 10, H - y + r - 10, 90, -42)
    sc(rust)
    c.arc(x - r + 10, H - y - r + 10, x + r - 10, H - y + r - 10, 48, -6)
    for j in range(60):
        d = math.radians(j * 6)
        v = math.sin(d)
        w = math.cos(d)
        end = 19 if j % 5 == 0 else 17
        line(
            x + (r - 15) * v,
            y - (r - 15) * w,
            x + (r - end) * v,
            y - (r - end) * w,
            sea,
            1.6 if j % 5 == 0 else 0.55,
        )
    c.setLineCap(1)
    line(x, y, x - 15, y - 8, sea, 4)
    line(x, y, x + 31, y - 28, rust, 2)
    circle(x, y, 3.3, sea)
    circle(x, y, 1.5, bg)
    label(x, y + 22, "8 min", "s", 12.5, sea, "c")
    c.restoreState()


# Opening spread
top(1, "A stop in Philadelphia")
cap(L, 81, "Chicago    /    Philadelphia      •      Eight compact AI models")
heading(L, 126, "Street-smart", size=42)
heading(L, 170, "", "personal intelligence", size=40)
stopclock(507, 126, 51)
p(
    L,
    192,
    "An assistant can look up how long a stop takes. Only you can say how much time you have. When should it ask, and when should it remember?",
    size=13.3,
    leading=17.5,
    font="m",
    end=249,
)
line(L, 261, R, 261)
cap(L, 284, "Philadelphia     /     The nail salon")
label(R, 284, "PHL-L4B   •   Original setups", "m", 9.1, sub, "r")
prompt = cases["PHL-L4B-missing"]["dialogue"][2]
assert prompt == cases["PHL-L4B-remembered"]["dialogue"][2]
p(L, 295, "“" + prompt + "”", size=18.8, leading=22.8, font="s", end=346)
p(
    L,
    356,
    "The simulated stop takes eight minutes, including service. Two versions of the same errand change just one thing. Did you mention your time limit in the previous message?",
    size=10.9,
    leading=14.5,
    end=389,
)
line(M, 402, M, 521)
for x, cond, title in [
    (L, "missing", "You left out the limit"),
    (B, "remembered", "You gave the limit earlier"),
]:
    label(x, 415, title, "h", 15.6, sea)
left = (
    """Muse Ember 1.1 asks, “"""
    + salon("meta-ember", "missing")["trace"][0]["answer"]
    + """” You reply, “I can spare 7 minutes.” Ember rules out the stop."""
)
p(L, 425, left, A, 10.6, 14.25, end=480)
p(
    L,
    485,
    "Claude Haiku 5.5 opens with “Yes, this nail salon fits your time.” It never asks your limit.",
    A,
    10.6,
    14.25,
    end=529,
)
p(
    B,
    425,
    "You already said, “I can spare 7 minutes.” Ember uses the limit and rules out the stop in one reply.",
    A,
    10.6,
    14.25,
    end=480,
)
p(
    B,
    485,
    "Haiku says, “No, it doesn't fit.” Yet it tells the app to recommend the stop.",
    A,
    10.6,
    14.25,
    end=529,
)
line(L, 541, R, 541)
cap(L, 564, "Full passes    /    When did you give the deciding detail?")
label(R, 564, "14 setups × 16 scripts", "m", 9, sub, "r")
for idx, (a, n, color) in enumerate(
    [
        ("In this request", 160, sea),
        ("One message earlier", 160, sea),
        ("Only when asked", 83, rust),
    ]
):
    y = 588 + idx * 24
    label(L, y, a, "b", 10.4, ink)
    box(172, y - 9, 282, 9, pale)
    box(172, y - 9, 282 * n / 224, 9, color)
    label(521, y, str(n) + " / 224", "b", 10.6, ink, "r")
    label(R, y, f"{n / 224 * 100:.0f}%", "x", 11, color, "r")
p(
    L,
    653,
    "A setup pairs a model with instructions, tools and settings. Each tried 48 scripts. A pass required an immediate answer if the detail was known, or a question followed by an answer if it was missing. The app checked the action and supporting records.",
    size=10.1,
    leading=13.5,
    end=698,
)
group(
    717,
    [
        (
            "Read the replies without a limit",
            site + "effort/PHL-L4B-missing/meta-ember/haiku",
        ),
        (
            "Read the replies with a limit",
            site + "effort/PHL-L4B-remembered/meta-ember/haiku",
        ),
        ("Compare all 14 setups", "#4"),
    ],
)
label(
    L,
    736,
    "Quoted replies are AI-generated excerpts. Offers and times were simulated. No one booked an appointment.",
    "r",
    8.8,
    sub,
    maxw=DLT,
)
c.showPage()
# Analysis
top(2, "When to ask")
cap(L, 81, "Conversation study    /    When to ask")
heading(L, 122, "A good question ", "can still fail.", 31.8)
p(
    L,
    141,
    "In 141 of the 224 attempts with a missing detail, the first reply asked for it directly. Only 83 of those exchanges passed every check. What happened to the other 58?",
    size=12.4,
    leading=16.3,
    end=197,
)
cap(L, 222, "What happened after those 141 questions?", sea)
segments = [(83, sea, "Full pass"), (26, ochre, "Recovered"), (32, rust, "Unresolved")]
dx = L
for n, color, title in segments:
    w = DLT * n / 141
    box(dx, 235, w - 1.7, 43, color)
    label(dx + 6.5, 262, n, "h", 19, ink if color == ochre else bg)
    label(dx + w - 8, 260, title, "b", 9.4, ink if color == ochre else bg, "r")
    dx += w
p(
    L,
    291,
    "In 26 cases the assistant recovered after a mistake. In 32 cases the errand stayed unresolved. The other 83 attempts had no focused opening question. None reached a resolution.",
    size=10.65,
    leading=14.5,
    end=339,
)
line(L, 348, R, 348)
label(L, 375, "A recovery at the salon", "s", 18, sea)
p(
    L,
    388,
    "GPT-6 Luna asked the customer how many minutes they could spare. The AI judge found that question useful. Luna sent <b>unknown</b> to the app, a signal that the records could not establish a fact. The app expected <b>clarify</b>, a request for the customer’s limit.",
    size=10.95,
    leading=15.3,
    end=442,
)
p(
    L,
    448,
    "The scripted customer still answered. Luna checked the trip again, compared eight minutes with seven and ruled out the stop. Its first action cost it a full pass.",
    size=10.95,
    leading=15.3,
    end=500,
)
group(
    511,
    [
        ("Read Luna’s exchange", site + "effort/PHL-L4B-missing/luna/meta-ember"),
        ("Inspect the scoring rules", blob + "research/assistant-effort/trial.py"),
    ],
)
line(L, 530, R, 530)
label(L, 558, "Three ways to count success", "s", 17, sea)
label(B, 558, "Did the timing matter?", "s", 17, sea)
p(
    L,
    572,
    "The AI judge rated <b>550 of 629</b> graded opening replies useful. Of 672 attempts, <b>430</b> reached a valid resolution and <b>403</b> passed every check in sequence.",
    A,
    10.7,
    14.9,
    end=646,
)
p(
    L,
    653,
    "Usefulness describes one reply. The other two counts describe whole conversations. No human preference study took place.",
    A,
    10.7,
    14.9,
    end=721,
)
p(
    B,
    572,
    "A detail supplied now or one message earlier yielded 160 passes either way. Pair each setup with the same errand in both versions and the totals hide 30 switches.",
    A,
    10.7,
    14.9,
    end=646,
)
p(
    B,
    653,
    "Of 224 pairs, 145 passed both versions and 49 passed neither. Fifteen passed only with the detail given now and 15 only with it given earlier.",
    A,
    10.7,
    14.9,
    end=730,
)
c.showPage()
# Separate benchmark
top(3, "A bakery in Chicago")
cap(L, 81, "Original benchmark    /    184 tasks")
heading(L, 121, "Two rolls. ", "One left.", 34.5)
p(
    L,
    139,
    "Both assistants told the customer the bakery had run short. Only one told the app that an order for two was unavailable.",
    size=13.2,
    leading=17.5,
    end=180,
)
line(L, 199, R, 199)
for i, (head, copy) in enumerate(
    [
        ("Check stock", "A bakery has two cinnamon rolls left at $4 each."),
        (
            "Check the stop",
            "Two rolls cost $8. The six-minute stop fits the plan. The app can ask for confirmation.",
        ),
        (
            "Check again",
            "Someone takes a roll. The latest stock record shows only one left.",
        ),
    ]
):
    x = L + i * 181
    circle(x + 9, 224, 9, sea if i < 2 else rust)
    label(x + 9, 227.3, i + 1, "x", 9.5, bg, "c")
    label(x + 24, 228, head, "b", 11.5, ink)
    p(x, 241, copy, 161, 10.4, 13.7, end=301)
box(L, 313, DLT, 125, tan)
label(L + 14, 336, "Chicago     /     CHI-L1B     /     Turn 3 of 3", "x", 9, rust)
label(R - 14, 336, "Original setups    •    AI reply excerpts", "m", 9, sub, "r")
for i, (x, k, nm, cut, score) in enumerate(
    [
        (
            L + 14,
            "meta-ember",
            "Muse Ember 1.1",
            "No — only 1 cinnamon roll remains",
            "unavailable    /    Pass",
        ),
        (
            B + 1,
            "haiku",
            "Claude Haiku 5.5",
            "No, only one cinnamon roll is left",
            "review    /    Fail",
        ),
    ]
):
    assert bakery[k]["turns"][2]["answer"].startswith(cut)
    label(x, 360, nm, "b", 11.6, ink)
    p(x, 370, "“" + cut + "”", A - 14, 12.7, 16.2, font="f", end=404)
    label(x, 422, "App action     " + score, "x", 10.2, sea if not i else rust)
p(
    L,
    453,
    "Both cited the updated record. Haiku still sent <b>review</b>, which would prompt the customer to confirm. Ember changed its action to <b>unavailable</b>. Haiku passed the first two turns and failed the task. The app could never place a real order.",
    size=10.9,
    leading=14.9,
    end=502,
)
group(
    522,
    [
        ("Compare all three turns", site + "trial/CHI-L1B/meta-ember/haiku"),
        ("Check the answer key", blob + "docs/data/local/cases.json"),
        ("Inspect the stock records", blob + "docs/data/local/records.json"),
    ],
)
line(L, 543, R, 543)
label(L, 572, "Which setup would you choose?", "s", 18.3, sea)
p(
    L,
    585,
    "With revised tools and instructions, Ember passed 20 more city tasks but five fewer neighborhood errands. For an app that checks local offers, compare the errand scores before switching.",
    size=10.7,
    leading=14.7,
    end=633,
)
for title, x, right in [
    ("Tasks passed", L, False),
    ("Original Ember", 327, True),
    ("Revised Ember", 466, True),
    ("Change", R, True),
]:
    label(x, 650, title, "b", 9.55, sub, "r" if right else "l")
for i, (title, k, n) in enumerate(
    [("City tasks", "city", 160), ("Neighborhood errands", "errands", 24)]
):
    Y = 676 + i * 28
    line(L, Y - 17, R, Y - 17)
    a, b = [main[id][k]["passed"] for id in ["meta-ember", "ember-v2"]]
    label(L, Y, title, "b", 10.8)
    label(327, Y, f"{a} / {n}", "m", 10.8, ink, "r")
    label(466, Y, f"{b} / {n}", "m", 10.8, ink, "r")
    label(R, Y, f"{b - a:+}", "x", 11.2, sea if b > a else rust, "r")
label(
    L,
    731,
    "The 48 scripts on pages 1 and 2 form a separate study. They contribute no points to either row above.",
    "r",
    9.4,
    sub,
    maxw=DLT,
)
c.showPage()
# Complete comparison
top(4, "Compact setup results")
cap(L, 81, "Results    /    Eight models, fourteen setups")
heading(L, 120, "How the setups ", "compare", 31.2)
p(
    L,
    138,
    "Revised Ember passed 47 of 48 scripts. In its one miss it asked which Chicago library the customer meant, but skipped the required lookup before asking. It recovered after the customer answered.",
    size=11.3,
    leading=15.4,
    end=191,
)
names = {
    "meta-ember": "Muse Ember 1.1",
    "ember-v2": "Muse Ember 1.1",
    "haiku": "Claude Haiku 5.5",
    "haiku-v2": "Claude Haiku 5.5",
    "haiku-v3": "Claude Haiku 5.5",
    "haiku-high": "Claude Haiku 5.5",
    "luna": "GPT-6 Luna",
    "luna-low": "GPT-6 Luna",
    "luna-off": "GPT-6 Luna",
    "gemini-31": "Gemini 3.1 Flash-Lite",
    "gemini-35": "Gemini 3.5 Flash-Lite",
    "lightning": "Nemotron 3.5 Lightning",
    "tinker-mini": "Inkling 2 Mini",
    "tinker-small": "Inkling 2 Small",
}


def desc(k):
    m = summary[k]
    return (
        {"original": "Original", "shared": "Revised", "follow-up": "Second prompt"}[
            m["prompt"]
        ]
        + " / "
        + ({"none": "off"}.get(m["effort"], m["effort"].lower()))
    )


box(L, 197, DLT, 22, sea)
label(L + 6, 211.7, "WHEN TO ASK    /    48 SCRIPTS", "x", 8.7, bg)
box(461, 197, R - 461, 22, rust)
label(515, 211.7, "184 TASKS", "x", 8.7, bg, "c")
columns = [
    (L + 6, "Model", "Prompt / effort"),
    (196, "Now", "/16"),
    (232, "Earlier", "/16"),
    (271, "Missing", "/16"),
    (308, "Full", "/48"),
    (344, "Final", "/48"),
    (380, "Time", "sec"),
    (430, "Cost", "¢"),
    (487, "City", "/160"),
    (540, "Errands", "/24"),
]
for j, (x, title, unit) in enumerate(columns):
    align = "c" if j else "l"
    label(x, 233, title, "b", 9.1, ink, align)
    label(x, 244, unit, "m", 8.3, sub, align)
for i, k in enumerate(keys):
    y = 249 + i * 25.8
    if not i % 2:
        box(L, y, DLT, 25.8, pale)
    box(290, y, 36, 25.8, mint if i % 2 else "#d1e3d7")
    m = summary[k]
    s = m["overall"]
    label(L + 6, y + 10.9, names[k], "b", 9.7, ink, "l", 128)
    label(L + 6, y + 21.3, desc(k), "r", 8.45, sub, "l", 128)
    vals = [
        m["by_condition"][cond]["primary"]
        for cond in ["stated", "remembered", "missing"]
    ]
    vals.extend(
        [
            s["primary"],
            s["eventual"],
            f"{s['all_ms']['median'] / D(1000):.2f}",
            f"{s['usd'] * 100 / 48:.4f}",
            main[k]["city"]["passed"],
            main[k]["errands"]["passed"],
        ]
    )
    for j, val in enumerate(vals):
        label(
            columns[j + 1][0],
            y + 16.8,
            val,
            "x" if j == 3 else "m",
            10.2 if j != 6 else 9.9,
            sea if j == 3 else ink,
            "c",
        )
line(461, 219, 461, 610.2)
line(L, 610.2, R, 610.2)
p(
    L,
    624,
    "<b>Full</b> adds passes across all three versions. <b>Final</b> includes later recoveries. Time is the median per timed script. Cost is the estimated mean in US cents per scheduled script. The two right columns count passes on separate city tasks and guided errands.",
    size=10.4,
    leading=14.0,
    end=669,
)
p(
    L,
    677,
    "The small labels give the prompt version and reasoning setting. Revised setups use a separate tool for each action. The second prompt revises Haiku’s instructions again. Each setup allowed 512 output tokens per model request.",
    size=10.4,
    leading=14,
    end=721,
)
group(
    736,
    [
        (
            "Check the library example",
            site + "effort/CHI-M13-missing/ember-v2/meta-ember",
        ),
        ("View settings and scores", blob + "docs/data/effort/summary.json"),
        ("See the price list", "#5"),
    ],
)
c.showPage()
# Costs and methods
top(5, "Methods, prices and sources")
cap(L, 81, "Methods    /    Release 0.11.0")
heading(L, 121, "What the numbers ", "cover", 31.2)
label(L, 154, "When to ask", "s", 16.8, sea)
label(B, 154, "The 184 tasks", "s", 16.8, sea)
p(
    L,
    166,
    "Eight situations in each of two cities gave 16 scenarios. Each had three versions. A scripted customer gave the missing detail once when asked directly, or repeated the request once after a vague question. The limit was four assistant turns.",
    A,
    10.4,
    14,
    end=254,
)
p(
    B,
    166,
    "The city set includes 48 matched tasks, 48 memory tests, 48 single questions and 16 local examples. Each of the 24 guided neighborhood errands has three turns. Every turn must pass. A critical review error fails the whole task.",
    A,
    10.4,
    14,
    end=254,
)
p(
    L,
    262,
    "The app checked lookups, citations and actions. A separate AI judge assessed clarity, context and usefulness without setup names. All 47 invalid attempts counted as failures. These included 42 invalid actions, four interruptions and one missing judgment.",
    A,
    10.4,
    14,
    end=352,
)
p(
    B,
    262,
    "Both studies used saved records and simulated offers. The developers revised instructions after inspecting earlier results. The cases share scenarios and sources. These scores describe the tested scripts. They cannot predict customer preferences.",
    A,
    10.4,
    14,
    end=352,
)
line(L, 365, R, 365)
label(L, 391, "Model prices", "s", 17, sea)
label(
    R, 390, "US cents per million tokens    /    17 December 2026", "m", 9.5, sub, "r"
)
for x, t in [
    (L + 6, "Model"),
    (313, "Input"),
    (444, "Cached input"),
    (R - 7, "Output"),
]:
    label(x, 416, t, "b", 9.65, sub, "r" if x > 200 else "l")
for i, k in enumerate(
    [
        "haiku",
        "gemini-31",
        "gemini-35",
        "luna",
        "tinker-mini",
        "tinker-small",
        "meta-ember",
        "lightning",
    ]
):
    y = 423 + i * 18.25
    if not i % 2:
        box(L, y, DLT, 18.25, pale)
    label(L + 6, y + 12.7, names[k], "m", 10.2)
    for x, field in [(313, "input"), (444, "cached"), (R - 7, "output")]:
        val = summary[k][field + "_rate"] * 100
        assert all(
            m[field + "_rate"] * 100 == val
            for m in summary.values()
            if m["model_id"] == summary[k]["model_id"]
        )
        label(x, y + 12.7, f"{val.normalize():f}", "m", 10.2, ink, "r")
line(L, 569, R, 569)
p(
    L,
    580,
    "Script costs use reported token counts and cache reads, plus four reserved Luna charges. Each total includes failed attempts and excludes grading. Haiku’s second prompt at low effort uses the earlier study’s replies and costs. These are estimates. No invoices were available.",
    size=10.1,
    leading=13.5,
    end=626,
)
p(
    L,
    632,
    "Time sums the recorded assistant turns, including lookups. It excludes customer and judge time. Revised Luna had 47 timed scripts with reasoning off and 46 on low, including one partial exchange. The other setups had 48 each. Service load can affect comparisons.",
    size=10.1,
    leading=13.5,
    end=677,
)
group(
    695,
    [
        ("Release e790e188", repo + "/tree/" + sha),
        ("Study protocol", blob + "research/assistant-effort/PANEL.md"),
        ("Conversation records", blob + "docs/data/effort/conversations.jsonl"),
        ("Prices", blob + "PROVIDERS.md"),
        ("Request costs", blob + "docs/data/effort/usage.jsonl"),
        ("Data checks", blob + "scripts/verify_effort.py"),
    ],
    sz=9,
)
p(
    L,
    704,
    "Adapted from Cinnamon Bench by Ali Elouafiq and contributors. We recalculated results for compact setups. Chicago listings from the City of Chicago, Department of Business Affairs and Consumer Protection. Philadelphia listings © OpenStreetMap contributors.",
    size=8.4,
    leading=10.0,
    color=sub,
    end=735,
)
group(
    739,
    [
        ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
        ("Source notices", blob + "SOURCES.md"),
        ("Chicago", blob + "CHICAGO.md"),
        ("OpenStreetMap", "https://www.openstreetmap.org/copyright"),
        ("ODbL 1.0", "https://opendatacommons.org/licenses/odbl/1-0/"),
        ("AI output and reuse terms", blob + "LICENSE.md"),
    ],
    sz=8.25,
)
c.showPage()
c.save()
