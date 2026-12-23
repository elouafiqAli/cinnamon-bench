"""Offline sensitivity analysis of the recorded S7 choices. No model client."""

import argparse
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile


def score(panel, grades, *, cents, minutes):
    if any(type(x) is not int or x < 0 for x in (cents, minutes)):
        raise ValueError("use nonnegative integer allowances")
    rows = [row for row in grades if row["stage"] == "measure"]
    if len(panel) != 192 or len(rows) != 192 or {r["task"] for r in rows} != set(panel):
        raise ValueError("expected one recorded decision per S7 version")
    counts = Counter()
    empty_families = set()
    for row in rows:
        task, selected = row["task"], row["selected"]
        options = panel[task]
        if len(options) != 4:
            raise ValueError("expected four options")
        eligible = {
            i
            for i, (late, over, _) in enumerate(options, 1)
            if late <= minutes and over <= cents
        }
        if not eligible:
            empty_families.add(task[:3])
        counts["multiple_choices"] += len(eligible) > 1
        counts["feasible"] += bool(eligible)
        counts["impossible"] += not eligible
        if selected == "decline":
            counts["declined"] += 1
            counts["correct_declines"] += not eligible
            counts["missed_opportunities"] += bool(eligible)
        elif type(selected) is int and 1 <= selected <= 4:
            counts["selected"] += 1
            counts["acceptable_picks"] += selected in eligible
            counts["unacceptable_picks"] += selected not in eligible
        else:
            raise ValueError("unexpected response in archived S7 data")
    counts["correct"] = counts["acceptable_picks"] + counts["correct_declines"]
    counts["families_with_impossible_versions"] = len(empty_families)
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="S7 replay ZIP")
    args = parser.parse_args()
    with ZipFile(args.archive) as z:
        panel = json.loads(z.read("margins.json"))
        grades = json.loads(z.read("grades.json"))
    runs = {
        label: score(panel, grades, cents=c, minutes=m)
        for label, c, m in (
            ("strict", 0, 0),
            ("price_only", 5, 0),
            ("time_only", 0, 2),
            ("both", 5, 2),
        )
    }
    print(json.dumps(runs, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
