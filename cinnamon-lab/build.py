"""Generate the portable Cinnamon Lab studies from the repository."""

import argparse
import base64
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def data_uri(name, mime="image/svg+xml"):
    raw = (DOCS / "assets" / name).read_bytes()
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def inline(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )


def load():
    cases = {c["id"]: c for c in read(DOCS / "data/local/cases.json")}
    models = {}
    runs = {case: {} for case in cases}
    for group in ("experiment", "luna"):
        for m in read(DOCS / f"data/{group}/models.json"):
            models[m["key"]] = dict(m, system=m["prompt"], repair="repair")

    for group in ("local", "experiment", "luna"):
        for r in read(DOCS / f"data/{group}/results.json"):
            if r["case_id"] not in cases:
                continue
            group_runs = runs[r["case_id"]]
            assert r["model"] not in group_runs
            assert r["passed"] == all(t["passed"] for t in r["turns"])
            group_runs[r["model"]] = r["turns"]

    assert len(cases) == 24 and len(models) == 19
    records = read(DOCS / "data/local/records.json")
    for case, group in runs.items():
        assert group.keys() == models.keys()
        assert all(len(ts) == 3 for ts in group.values())
        for i, turn in enumerate(cases[case]["turns"]):
            rows = records[cases[case]["city"]][turn["anchor_id"]]
            ids = {r["id"] for v in rows.values() for r in v}
            assert set(turn["expected"]["evidence"]) <= ids
            assert all(
                set(tool["result_ids"]) <= ids
                for r in group.values()
                for tool in r[i]["tools"]
            )
    cities = ["Chicago", "Philadelphia"]
    return dict(
        cases=cases,
        runs=runs,
        models=models,
        records=records,
        pins=read(DOCS / "data/local/pins.json"),
        places={c: read(DOCS / f"data/local/{c.lower()}.json") for c in cities},
        maps={c: read(DOCS / f"assets/maps/{c.lower()}.json") for c in cities},
        **read(HERE / "assets/guided-prompts.json"),
    )


def moved(db):
    def answer(turn):
        return {
            "pass": turn["passed"],
            "action": turn["decision"],
            "reply": turn["answer"],
            "miss": (
                "No action"
                if turn["decision"] == "invalid"
                else "Action failed"
                if not turn["decision_correct"]
                else "Evidence failed"
            ),
        }

    examples = []
    for key, case in db["cases"].items():
        a, b = (db["runs"][key][m] for m in ("haiku", "haiku-v2"))
        left, right = ([t["passed"] for t in ts] for ts in (a, b))
        if sum(left) == sum(right) == 2 and left != right:
            turns = [
                {
                    "ask": t["prompt"],
                    "expected": t["expected"]["decision"],
                    "answers": [answer(a[i]), answer(b[i])],
                }
                for i, t in enumerate(case["turns"])
            ]
            examples.append({"id": key, "title": case["title"], "turns": turns})
    assert len(examples) == 5
    return examples


def unknowns(db):
    places = {
        p["id"]: p["name"] for city in db["places"].values() for p in city["places"]
    }
    hits = []
    for case in db["cases"].values():
        for i, t in enumerate(case["turns"]):
            if t["expected"]["decision"] != "unknown":
                continue
            name = places[t["required_reads"][0]["args"]["place_id"]]
            for model in sorted(db["models"], key=lambda k: k != "luna"):
                r = db["runs"][case["id"]][model][i]
                hits.append(
                    {
                        "id": f"{case['id']} · T{i + 1}",
                        "name": db["models"][model]["name"],
                        "city": case["city"],
                        "user": t["prompt"],
                        "answer": r["answer"],
                        "place": name,
                        "filter": "pass"
                        if r["passed"]
                        else "miss"
                        if r["decision"] == "unknown"
                        else "wrong",
                        "act": r["decision"],
                        "refs": len(r["evidence"]),
                        "grounded": r["evidence_grounded"],
                        "lookup": r["required_reads"],
                        "pass": r["passed"],
                        "gap": {
                            "barber": "step-free access",
                            "laundry": "self-service details",
                            "bikes": "loaner bike details",
                        }[case["family"]],
                    }
                )
    assert len(hits) == 95 and sum(h["filter"] == "miss" for h in hits) == 17
    return hits


def directions(db):
    def rows(name):
        return map(
            json.loads,
            (DOCS / f"data/{name}.jsonl").read_text(encoding="utf-8").splitlines(),
        )

    cases = {c["id"]: c for c in rows("cases") if c["suite"] == "context"}
    runs = {cid: {} for cid in cases}
    for t in rows("turns"):
        if t["case_id"] in runs:
            runs[t["case_id"]].setdefault(t["model"], {})[t["turn"]] = t
    for group in ("experiment", "luna"):
        for r in read(DOCS / f"data/{group}/results.json"):
            if r["case_id"] in runs:
                runs[r["case_id"]][r["model"]] = dict(enumerate(r["turns"], 1))
    assert len(cases) == 48 and all(
        r.keys() == db["models"].keys() for r in runs.values()
    )
    depths = (0, 6, 18)
    examples = {}
    for depth in depths:
        key = f"CHI-C6-{depth:02d}"
        case = cases[key]
        ts = runs[key]["haiku-v2"]
        history = [[case["turns"][i - 1]["prompt"], ts[i]["answer"]] for i in (1, 2)]
        history.extend([x["prompt"], x["answer"]] for x in case["interruptions"])
        offers = case["turns"][2]["views"]["availability"]
        assert {
            (r["kiosk_near"], r["unit_price_cents"], r["units_in_stock"])
            for r in offers
        } == {("Marquette Park", 400, 3), ("Portage Park", 600, 5)}
        row = next(r for r in offers if [r["id"]] == ts[3]["evidence"])
        assert row["kiosk_near"] == ("Portage Park" if depth else "Marquette Park")
        assert ts[3]["decision"] == "review" and ts[3]["passed"] == (depth == 0)
        examples[depth] = {
            "history": history,
            "reply": ts[3]["answer"],
            "kiosk": row["kiosk_near"],
        }

    families = []
    for i in range(1, 9):
        example = cases[f"CHI-C{i}-18"]
        scores = [
            sum(
                run[3]["passed"]
                for cid, c in cases.items()
                if c["pair"] == example["pair"] and c["depth"] == depth
                for run in runs[cid].values()
            )
            for depth in depths
        ]
        families.append(
            [example["family"].capitalize(), scores, example["turns"][2]["prompt"]]
        )

    review = []
    for model, total in (("luna-low", "$16 total"), ("luna-off", "$8 total")):
        t = runs["CHI-C6-18"][model][3]
        assert t["passed"] and total in t["answer"]
        review.append([db["models"][model]["name"], t["answer"]])
    return {
        "runs": examples,
        "families": families,
        "review": review,
        "silent": unknowns(db),
        "ask": cases["CHI-C6-18"]["turns"][2]["prompt"],
    }


def page(template, data, **parts):
    s = (HERE / "src" / template).read_text(encoding="utf-8")
    for k, v in parts.items():
        s = s.replace(f"%%{k}%%", v)
    assert s.count("%%DATA%%") == 1
    return s.replace("%%DATA%%", inline(data))


def workspace(db):
    fonts = [
        ("dm-sans", "DM", "normal"),
        ("fraunces", "Fraunces", "normal"),
        ("fraunces-italic", "Fraunces", "italic"),
    ]
    css = "".join(
        "@font-face{font-family:"
        + family
        + ";src:url("
        + data_uri(f"fonts/{key}.woff2", "font/woff2")
        + ") format('woff2');font-weight:100 900;font-style:"
        + style
        + ";font-display:swap}"
        for key, family, style in fonts
    )
    notices = [
        HERE.parent / "LICENSE.md",
        DOCS / "assets/fonts/dm-sans-LICENSE.txt",
        DOCS / "assets/fonts/fraunces-LICENSE.txt",
    ]
    return page(
        "workspace.html.in",
        db,
        STYLE=css + (HERE / "src/workspace.css").read_text(encoding="utf-8"),
        ART=data_uri("high-street.svg"),
        MARK=data_uri("mark.svg"),
        LICENSE=html.escape(
            "\n\n".join(p.read_text(encoding="utf-8") for p in notices)
        ),
        CODE=(HERE / "src/workspace.js").read_text(encoding="utf-8"),
    )


def atlas():
    """Package the working atlas as a single offline file for the lab gallery."""
    folder = DOCS / "nooa"
    document = (folder / "index.html").read_text(encoding="utf-8")
    css = (folder / "atlas.css").read_text(encoding="utf-8")
    css = re.sub(
        r"\.\./assets/(fonts/[\w-]+\.woff2)",
        lambda match: data_uri(match[1], "font/woff2"),
        css,
    )
    assert "../assets/" not in css
    document = document.replace("../assets/mark.svg", data_uri("mark.svg"))
    document = document.replace(
        '<link rel="stylesheet" href="atlas.css">', f"<style>\n{css}</style>"
    )
    marks = {
        path.name: data_uri(
            "marks/" + path.name,
            "image/png" if path.suffix == ".png" else "image/svg+xml",
        )
        for path in sorted((DOCS / "assets/marks").iterdir())
        if path.suffix in (".png", ".svg")
    }
    # Inline scripts run immediately, so preserve their order after the DOM.
    pattern = r'<script defer src="([\w-]+\.js)"></script>'
    files = re.findall(pattern, document)
    assert files and files[-1] == "compare.js"
    document = re.sub(pattern, "", document)
    scripts = [f"window.NOOA_MARKS={inline(marks)};"]
    scripts.extend((folder / name).read_text(encoding="utf-8") for name in files)
    assert all("</script" not in s.lower() for s in scripts)
    bundle = "".join(f"<script>\n{s}\n</script>\n" for s in scripts)
    notices = [
        HERE.parent / "LICENSE.md",
        HERE.parent / "MARKS.md",
        DOCS / "assets/fonts/dm-sans-LICENSE.txt",
        DOCS / "assets/fonts/fraunces-LICENSE.txt",
    ]
    credits = html.escape("\n\n".join(p.read_text(encoding="utf-8") for p in notices))
    return document.replace(
        "</body>", f'<template id="credits">{credits}</template>\n{bundle}</body>'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify the committed pages without writing",
    )
    args = parser.parse_args()
    db = load()
    pages = {
        "cinnamon-lab": workspace(db),
        "cinnamon-directions": page("directions.html.in", directions(db)),
        "where-the-miss-moved": page("moved.html.in", moved(db)),
        "nooa-atlas": atlas(),
    }
    for name, output in pages.items():
        path = HERE / f"{name}.html"
        if args.check:
            if path.read_bytes() != output.encode():
                raise SystemExit(
                    f"Stale {path.name}. Run python3 cinnamon-lab/build.py"
                )
        else:
            path.write_bytes(output.encode())
        print("Checked" if args.check else "Built", path.name)


if __name__ == "__main__":
    main()
