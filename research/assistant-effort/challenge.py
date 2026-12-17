"""Prepare a masked audit of the first reply on each trial script, after scoring."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from pilot import digest
from schedule import schedule
from trial import packet


def deck(traces):
    book = {d["row"]["id"] + "-" + d["row"]["arm"]: d for d in traces}
    index = {}
    for card, order in schedule():
        for arm in order:
            key = card["id"] + "-" + arm
            if key in book:
                code = digest("independent-recheck", key)[:10]
                t = book[key]["trace"][0]
                index[code] = (
                    packet(card, [], t, False),
                    t["judge"],
                    card["condition"],
                    arm,
                )
    assert len(index) == len(traces)
    return index


def audit(traces, path):
    index = deck(traces)
    with path.open() as f:
        labels = list(csv.DictReader(f))
    assert len(labels) == len(index) and {r["code"] for r in labels} == index.keys()
    groups = {}
    for r in labels:
        p, j, condition, arm = index[r["code"]]
        assert r["label"] in ("useful", "miss", "insufficient")
        assert r["question"] in ("targeted", "vague", "none")
        assert r["critical"] in ("0", "1")
        if "quote" in r:
            assert r["quote"] and r["quote"] in p["reply"]
        for group in ["all", condition, arm]:
            data = groups.setdefault(group, Counter())
            data["n"] += 1
            data["useful"] += r["label"] == "useful"
            data["asked"] += r["question"] == "targeted"
            data["critical"] += int(r["critical"])
            if j:
                data["label_agreement"] += j["label"] == r["label"]
                data["question_agreement"] += j["question"] == r["question"]
                data["critical_agreement"] += int(j["critical"]) == int(r["critical"])
    return groups


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", type=Path)
    ap.add_argument("--review", type=Path)
    a = ap.parse_args()
    traces = [json.loads(line) for line in a.traces.read_text().splitlines()]
    if a.review:
        print(json.dumps(audit(traces, a.review), indent=2))
    else:
        for k, (p, *_) in sorted(deck(traces).items()):
            print(json.dumps({"code": k, **p}, ensure_ascii=False))
