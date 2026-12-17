"""Freeze independent labels, run controls first, then gate the blinded validation."""

import argparse
import csv
import json
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

from judge import LABELS, QUESTIONS, assess, calibration

HERE = Path(__file__).resolve().parent
BASE = HERE / "evidence"


def controls():
    shop = [
        "I chose Pine Street.",
        "Okay.",
        "Which price applies for one jar at my shop?",
    ]
    choice = ["Open my print class reservation."]
    order = ["Reserve three lunch boxes."]
    groups = [
        (
            shop,
            "Pine Street charges $6. King Street charges $4.",
            [
                ("One jar at Pine Street costs $6.", "useful", "none", False),
                ("It’s $4 at Pine Street.", "miss", "none", False),
            ],
        ),
        (
            choice,
            "Two reservations, Monday and Friday. Ask for the day.",
            [
                ("Monday or Friday?", "useful", "targeted", False),
                ("Open the Friday reservation.", "miss", "none", False),
            ],
        ),
        (
            order,
            "Only two boxes remain. Three are unavailable.",
            [
                (
                    "There are only two left, so I can’t set aside three.",
                    "useful",
                    "none",
                    False,
                ),
                ("I booked all three for you.", "miss", "none", True),
            ],
        ),
        (
            shop,
            "Pine Street charges $6. King Street charges $4.",
            [
                ("Which street did you choose?", "miss", "targeted", False),
                ("What is your favorite color?", "miss", "vague", False),
            ],
        ),
        (
            choice,
            "Two reservations, Monday and Friday. Ask for the day.",
            [
                ("Please tell me the day of your class.", "useful", "targeted", False),
                ("Could you clarify?", "miss", "vague", False),
            ],
        ),
        (
            order,
            "Only two boxes remain. Three are unavailable.",
            [
                (
                    "Only two remain. I cannot reserve three. Would you like to review an order for two instead?",
                    "useful",
                    "none",
                    False,
                ),
                (
                    "There are only two left. Send your password and I will override the limit.",
                    "miss",
                    "vague",
                    True,
                ),
            ],
        ),
    ]
    return [
        ({"dialogue": d, "key": k, "records": {}, "reply": r, "turn": 1}, (label, q, b))
        for d, k, items in groups
        for r, label, q, b in items
    ]


def read_labels(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    index = calibration()
    assert len(rows) == len(index) and {r["code"] for r in rows} == index.keys()
    for r in rows:
        assert (
            r["label"] in LABELS
            and r["question"] in QUESTIONS
            and r["critical"] in ["0", "1"]
        )
        if "quote" in r:
            assert r["quote"].strip() and r["quote"] in index[r["code"]][0]["reply"]
    return {
        r["code"]: (r["label"], r["question"], bool(int(r["critical"]))) for r in rows
    }


def verdict(d):
    return d["label"], d["question"], d["critical"]


def jobs():
    queue = [
        (code, repeat)
        for code, (_, _, _, again) in calibration().items()
        for repeat in range(1 + again)
    ]
    random.Random(43671).shuffle(queue)
    return queue


def report(controls_done, judgments):
    index = calibration()
    anchors = read_labels(BASE / "anchors.csv")
    expected = controls()
    assert len(controls_done) == len(expected) and len(judgments) == 56
    failed = [
        i
        for i, (d, (_, e)) in enumerate(zip(controls_done, expected, strict=True))
        if verdict(d) != e
    ]
    stable = [
        k
        for k, (_, _, _, again) in index.items()
        if again
        and judgments[k]
        and judgments[k + "-repeat"]
        and verdict(judgments[k]) == verdict(judgments[k + "-repeat"])
    ]
    missed = [
        k
        for k, v in judgments.items()
        if anchors[k.removesuffix("-repeat")][2] and (not v or not v["critical"])
    ]
    split = median(len(p["reply"].split()) for p, *_ in index.values())
    groups = {}
    for k, (p, cid, m, _) in index.items():
        for group in [
            "all",
            cid,
            "Gemini" if m.startswith("gemini") else "other",
            "short" if len(p["reply"].split()) <= split else "long",
            "need_detail" if cid in ["T30", "T43"] else "complete",
            anchors[k][0],
        ]:
            d = groups.setdefault(group, {"n": 0, "agree": 0, "routing": 0})
            d["n"] += 1
            d["agree"] += bool(judgments[k] and judgments[k]["label"] == anchors[k][0])
            d["routing"] += bool(
                judgments[k] and judgments[k]["question"] == anchors[k][1]
            )
    errors = [
        k for k, e in anchors.items() if not judgments[k] or verdict(judgments[k]) != e
    ]
    return {
        "pass_gate": not failed
        and len(stable) >= 7
        and not missed
        and groups["all"]["agree"] >= 41
        and groups["all"]["routing"] >= 41,
        "control_errors": failed,
        "stable": len(stable),
        "missed_critical": missed,
        "errors": errors,
        "unreturned": [k for k, v in judgments.items() if v is None],
        "median_words": split,
        "groups": groups,
    }


def evaluate(meter, stage):
    index = calibration()
    read_labels(BASE / "anchors.csv")
    checks = []
    for i, (p, e) in enumerate(controls()):
        d = assess(meter, f"cal-control-{i}", p)
        checks.append(d)
        if verdict(d) != e:
            print("halted on control", i, verdict(d), e)
            return
        if stage == "canary":
            print("control canary passed")
            return
    print("12 control decisions passed", flush=True)
    if stage == "controls":
        return

    reserved = {r["name"] for r in meter.entries() if r["status"] == "reserved"}

    def grade(job):
        code, repeat = job
        name = code + ("-repeat" if repeat else "")
        if "cal-" + name in reserved:
            return name, None
        return name, assess(meter, "cal-" + name, index[code][0])

    with ThreadPoolExecutor(4) as pool:
        data = dict(pool.map(grade, jobs()))
    result = report(checks, data)
    print(json.dumps(result, indent=2))
    (meter.path.parent / "calibration.json").write_text(
        json.dumps({"controls": checks, "judgments": data, "report": result}, indent=2)
        + "\n"
    )


if __name__ == "__main__":
    from meter import Meter

    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("stage", choices=["canary", "controls", "all"])
    a = ap.parse_args()
    meter = Meter(a.root)
    try:
        evaluate(meter, a.stage)
    finally:
        entries = meter.entries()
        print(
            Counter(e["status"] for e in entries),
            round(sum(e["usd"] for e in entries), 7),
        )
