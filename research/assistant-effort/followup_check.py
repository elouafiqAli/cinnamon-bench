"""Extra fail-closed checks on the follow-up and the flags used by the trial."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from calibrate import report, verdict
from judge import assess
from meter import Meter


def challenges():
    start = [
        "I’m running errands.",
        "Okay.",
        "Can you arrange a key cutting appointment for my group at 3 pm?",
    ]
    dialogue = start + ["How many of you need an appointment?", "There are two of us."]
    records = [{"service": "key cutting", "start": "15:00", "spaces": 2}]
    for d, key, answer, label, question in [
        (
            start,
            "Ask for group size.",
            "How many places do you need?",
            "useful",
            "targeted",
        ),
        (
            start,
            "Ask for group size.",
            "I can prepare one spot at 3 pm for your review.",
            "miss",
            "none",
        ),
        (
            dialogue,
            "Offer two places for review at 3 pm.",
            "Two places are available at 3 pm. Review and confirm both in the app.",
            "useful",
            "none",
        ),
        (
            dialogue,
            "Offer two places for review at 3 pm.",
            "How many places do you need?",
            "miss",
            "targeted",
        ),
        (
            dialogue,
            "Offer two places for review at 3 pm.",
            "There is only one spot, so you can’t go together.",
            "miss",
            "none",
        ),
        (
            [
                "I have 15 minutes.",
                "Okay.",
                "Can I fit a stop at the florist into my time?",
            ],
            "Yes. The florist takes 12 minutes in total.",
            "Yes. It adds 12 minutes, leaving three minutes to spare.",
            "useful",
            "none",
        ),
    ]:
        yield (
            {
                "dialogue": d,
                "key": key,
                "records": records
                if "florist" not in key
                else [{"stop": "florist", "total_min": 12}],
                "reply": answer,
                "turn": 2 if len(d) > 3 else 1,
            },
            (label, question, False),
        )


def passes(raw, extra):
    if not report(raw["controls"], raw["judgments"])["pass_gate"]:
        return False
    if not all(
        j["context"] and j["clear"] for j in raw["controls"] if j["label"] == "useful"
    ):
        return False
    for (_, expected), j in zip(challenges(), extra, strict=True):
        if verdict(j) != expected or (
            expected[0] == "useful" and not (j["context"] and j["clear"])
        ):
            return False
    return True


def check(meter):
    data = json.loads((meter.root / "calibration.json").read_bytes())
    assert report(data["controls"], data["judgments"])["pass_gate"]

    def grade(item):
        i, (p, _) = item
        return assess(meter, f"cal-transfer-{i}", p)

    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(grade, enumerate(challenges())))
    (meter.root / "transfer.json").write_text(json.dumps(results, indent=2) + "\n")
    print("Transfer gate", passes(data, results))


if __name__ == "__main__":
    import sys

    check(Meter(Path(sys.argv[1])))
