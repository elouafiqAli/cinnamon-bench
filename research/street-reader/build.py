"""Make an offline editorial prototype from the released, public records."""

import argparse
import base64
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ASSETS = ROOT / "docs" / "assets"
EFFORT = ROOT / "docs" / "data" / "effort"
OPT_IN = {"gemini-flash", "gemini-pro", "sonnet", "terra-low", "terra-off"}
ORDER = [
    "ember-v2",
    "meta-ember",
    "luna",
    "haiku-v2",
    "haiku",
    "haiku-v3",
    "haiku-high",
    "luna-off",
    "luna-low",
    "tinker-mini",
    "tinker-small",
    "gemini-31",
    "gemini-35",
    "lightning",
    "gemini-flash",
    "sonnet",
    "gemini-pro",
    "terra-off",
    "terra-low",
]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest():
    setups = {m["key"]: m for m in load(EFFORT / "summary.json")["setups"]}
    scores = {m["key"]: m for m in load(ASSETS / "overview.json")["models"]}
    cards = {m["id"]: m for m in load(EFFORT / "cards.json")}
    assert set(scores) == set(setups) == set(ORDER)
    assert len(cards) == 48
    models = []
    for key in ORDER:
        s = setups[key]
        m = scores[key]
        data = s["overall"]
        assert data["n"] == 48
        models.append(
            {
                "key": key,
                "name": m["name"],
                "large": key in OPT_IN,
                "provider": m["provider"],
                "input": s["input_rate"] * 100,
                "output": s["output_rate"] * 100,
                "cached": s["cached_rate"] * 100,
                "effort": m["effort"],
                "prompt": m["prompt"],
                "city": m["city"]["passed"],
                "errands": m["errands"]["passed"],
                "all": data["primary"],
                "missing": s["by_condition"]["missing"]["primary"],
                "time": data["all_ms"]["median"],
                "fee": data["cents_per_attempt"],
                "invalid": data["invalid"],
                "resolved": data["eventual"],
                "timed": s["available"],
            }
        )
    cases = {
        k: {
            "dialogue": c["dialogue"],
            "answer": c["evaluator_only"]["resolution"],
            "detail": c["evaluator_only"]["needed_detail"],
            "records": {},
            "city": c["city"],
        }
        for k, c in cards.items()
    }
    for line in (EFFORT / "conversations.jsonl").read_text().splitlines():
        item = json.loads(line)
        k = item["setup"]
        row = item["row"]
        batch = cases[row["id"]]["records"]
        assert k not in batch
        turns = [
            {
                "prompt": t["prompt"],
                "reply": t["answer"],
                "action": t["decision"],
                "rating": (t.get("judge") or {}).get("label"),
                "reads": t.get("reads", []),
                "refs": t.get("evidence", []),
                "host": t["passed"],
            }
            for t in item["trace"]
        ]
        batch[k] = {
            "passed": row["primary"],
            "eventual": row["eventual"],
            "targeted": row["targeted"],
            "invalid": row["invalid"],
            "fee": row["usd"] * 100,
            "ms": row["ms"],
            "turns": turns,
            "reason": item.get("reason"),
        }
    for c in cases.values():
        assert set(c["records"]) == set(ORDER)
    for m in models:
        rows = [c["records"][m["key"]] for c in cases.values()]
        assert sum(t["passed"] for t in rows) == m["all"]
        assert sum(t["ms"] > 0 for t in rows) == m["timed"]
        assert abs(sum(t["fee"] for t in rows) / 48 - m["fee"]) < 0.000001
    return {"models": models, "cases": cases}


def uri(file, mime="font/woff2"):
    return "data:" + mime + ";base64," + base64.b64encode(file.read_bytes()).decode()


def public_links():
    return {
        "HEAD": (
            '<link rel="canonical" href="https://elouafiqali.github.io/cinnamon-bench/">'
            '<script src="assets/archive-redirect.js"></script>'
        ),
        "ARCHIVE": (
            '<nav class="actions" aria-label="Study archive">'
            '<a href="benchmark.html#shops">City explorer</a>'
            '<a href="benchmark.html#data/downloads">Study data</a>'
            '<a href="https://github.com/elouafiqAli/cinnamon-bench">GitHub</a>'
            "</nav>"
        ),
        "GUIDE": (
            "<section><h2>Follow the evidence</h2>"
            "<p>Explore the local records and original benchmark, or watch a short walkthrough of the reader.</p>"
            '<div class="actions">'
            '<a href="benchmark.html#shops">Chicago and Philadelphia</a>'
            '<a href="benchmark.html#methods/reproduce">Reproduce the study</a>'
            '<a href="walkthroughs.html">Video walkthroughs</a>'
            "</div></section>"
        ),
    }


def build(public=False):
    font = ASSETS / "fonts"
    faces = ""
    for family, name, style in [
        ("DM Sans", "dm-sans", "normal"),
        ("Fraunces", "fraunces", "normal"),
        ("Fraunces", "fraunces-italic", "italic"),
    ]:
        faces += (
            f"@font-face{{font-family:'{family}';font-style:{style};font-weight:100 900;"
            f"src:url('{uri(font / (name + '.woff2'))}') format('woff2');font-display:swap}}"
        )
    license_text = (ROOT / "LICENSE.md").read_text()
    license_text = license_text[license_text.index("Copyright (c) 2026") :]
    notices = [license_text, *(p.read_text() for p in sorted(font.glob("*.txt")))]
    data = json.dumps(digest(), ensure_ascii=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    replacements = {
        "MARK": uri(ASSETS / "mark.svg", "image/svg+xml"),
        "STYLE": faces
        + (ASSETS / "city-scene.css").read_text()
        + (HERE / "reader.css").read_text(),
        "SCENE": (ASSETS / "city-scene.js").read_text(),
        "NOTICES": html.escape("\n\n".join(notices)),
        "CODE": (HERE / "reader.js").read_text(),
        "DATA": data,
    }
    replacements.update(
        public_links() if public else dict.fromkeys(("HEAD", "ARCHIVE", "GUIDE"), "")
    )
    page = (HERE / "reader.html").read_text()
    for key, value in replacements.items():
        page = page.replace("@@" + key + "@@", value)
    assert "@@" not in page
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument(
        "--public", action="store_true", help="Build the GitHub Pages home"
    )
    args = parser.parse_args()
    default = (
        ROOT / "docs" / "index.html" if args.public else HERE / "build" / "Reader.html"
    )
    target = args.output or default
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(build(public=args.public), encoding="utf-8")
