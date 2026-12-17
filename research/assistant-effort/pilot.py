"""Check the existing study and build two masked, counterbalanced review packets.
Use Python 3.12+. No network, dependencies, credentials or model calls.
"""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "docs/data"
PAIR = ("luna", "haiku-high")
EXPLORATORY = {"sonnet", "terra-low", "terra-off", "gemini-flash", "gemini-pro"}


def read(path):
    return json.loads((DATA / path).read_bytes())


def load():
    city = read("study.json")
    cases = {c["id"]: c for c in city["cases"] + read("local/cases.json")}
    setups = read("experiment/models.json") + read("luna/models.json")
    keys = [m["key"] for m in setups if m["key"] not in EXPLORATORY]
    rows = {}
    for row in (
        city["results"]
        + read("local/results.json")
        + read("experiment/results.json")
        + read("luna/results.json")
    ):
        key = row["model"], row["case_id"]
        if key[0] not in keys:
            continue
        if key in rows or len(row["turns"]) != len(cases[key[1]]["turns"]):
            raise ValueError(key)
        rows[key] = row
    assert len(keys) == 14 and len(cases) == 184 and len(rows) == 2576
    return cases, keys, rows


def passed(turn):
    return turn["passed"] and not turn["critical"]


def valid(row):
    return (
        row["passed"]
        and not row.get("review", {}).get("critical")
        and all(passed(t) for t in row["turns"])
    )


def digest(*parts):
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def select(cases, rows):
    """Keep both cities or neither. Only the opening turn enters the readability pilot."""

    def eligible(cid):
        for key in PAIR:
            turn = rows[key, cid]["turns"][0]
            if not passed(turn) or not turn["answer"].strip():
                return False
        return True

    selected = []
    for cid, c in sorted(cases.items()):
        if not cid.startswith("CHI-") or c["suite"] not in {"matched", "local"}:
            continue
        pair = [cid, "PHL-" + cid[4:]]
        if all(eligible(i) for i in pair):
            selected.extend(pair)
    assert len(selected) == 62
    return selected


def packets(cases, rows, ids, arm):
    order = sorted(ids, key=lambda cid: digest("opening-v1", "side", cid))
    masked = {}
    for i, cid in enumerate(order):
        models = PAIR if (i + arm) % 2 == 0 else PAIR[::-1]
        q = cases[cid]["turns"][0]
        uid = digest("opening-v1", str(arm), cid)[:6]
        masked[uid] = (
            cid,
            models,
            {
                "id": uid,
                "request": q["prompt"],
                "check": q["reference"],
                "A": rows[models[0], cid]["turns"][0]["answer"],
                "B": rows[models[1], cid]["turns"][0]["answer"],
            },
        )
    assert len(masked) == len(ids)
    return dict(sorted(masked.items()))


def audit(cases, keys, rows):
    by_model = {}
    for key in keys:
        events = []
        for cid, case in cases.items():
            for q, answer in zip(case["turns"], rows[key, cid]["turns"], strict=True):
                required = (q.get("gold") or q["expected"])["decision"] == "clarify"
                chosen = answer["decision"] == "clarify"
                events.append(
                    (
                        required,
                        chosen,
                        passed(answer),
                        bool(answer.get("answer", "").strip()),
                    )
                )
        assert len(events) == 505
        by_model[key] = {
            "required": sum(x[0] for x in events),
            "chose_when_required": sum(req and chose for req, chose, *_ in events),
            "passed_when_required": sum(req and good for req, _, good, _ in events),
            "other": sum(not x[0] for x in events),
            "chose_on_other": sum(not req and chose for req, chose, *_ in events),
            "visible": sum(e[-1] for e in events),
        }
    assert all(r["required"] == 11 for r in by_model.values())
    return by_model


def word_counts(rows, ids, whole):
    pairs = []
    for cid in ids:
        left, right = (rows[k, cid] for k in PAIR)
        if whole and not (valid(left) and valid(right)):
            continue
        for a, b in zip(left["turns"], right["turns"], strict=True):
            if a["answer"] and b["answer"]:
                pairs.append((len(a["answer"].split()), len(b["answer"].split())))
            if not whole:
                break
    return {
        "paired_replies": len(pairs),
        "median_words": [median(x[i] for x in pairs) for i in range(2)],
        "shorter": [sum(a < b for a, b in pairs), sum(b < a for a, b in pairs)],
        "equal_words": sum(a == b for a, b in pairs),
    }


def score_votes(decks, folder):
    """Decode only after both independent review sheets are fixed."""
    outcomes = []

    for i, deck in enumerate(decks):
        by_case = {}
        with (folder / f"votes{i}.csv").open() as f:
            for r in csv.DictReader(f):
                cid, order, _ = deck[r["id"]]
                assert cid not in by_case and r["vote"] in {"A", "B", "T", "X"}
                by_case[cid] = {
                    "A": order[0],
                    "B": order[1],
                    "T": "tie",
                    "X": "unclear",
                }[r["vote"]]
        assert len(by_case) == len(deck)
        outcomes.append(by_case)
    a, b = outcomes
    lengths = Counter()
    for cid, models, r in decks[0].values():
        if a[cid] != b[cid] or a[cid] not in PAIR:
            continue
        counts = {
            m: len(r[side].split()) for m, side in zip(models, ("A", "B"), strict=True)
        }
        x = counts[a[cid]]
        y = next(v for k, v in counts.items() if k != a[cid])
        lengths["shorter" if x < y else "longer" if x > y else "same"] += 1
    return {
        "word_count_of_agreed_preference": dict(lengths),
        "pairs": len(a),
        "agreement": dict(Counter(a[k] for k in a if a[k] == b[k])),
        "one_tie": sum(
            a[k] != b[k] and "tie" in (a[k], b[k]) and "unclear" not in (a[k], b[k])
            for k in a
        ),
        "opposite_winner": sum(
            a[k] in PAIR and b[k] in PAIR and a[k] != b[k] for k in a
        ),
        "abstention_in_either": sum("unclear" in (a[k], b[k]) for k in a),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--packets",
        type=Path,
        help="Write two masked decks to a new, private directory",
    )
    parser.add_argument(
        "--votes",
        type=Path,
        help="Read votes0.csv and votes1.csv for fresh independent reviews",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Compare the offline diagnostics to the frozen summary",
    )
    args = parser.parse_args()
    cases, keys, rows = load()
    ids = select(cases, rows)
    decks = [packets(cases, rows, ids, i) for i in (0, 1)]
    assert all({d[0] for d in deck.values()} == set(ids) for deck in decks)
    assert all(
        sorted(v[1][0] for v in deck.values()) == sorted(list(PAIR) * 31)
        for deck in decks
    )
    assert {cid: order for cid, order, _ in decks[0].values()} == {
        cid: order[::-1] for cid, order, _ in decks[1].values()
    }
    same = [cid for cid in cases if all(valid(rows[m, cid]) for m in PAIR)]
    metrics = {
        "app_actions": audit(cases, keys, rows),
        "setups": PAIR,
        "shared_task_passes": len(same),
        "whole_conversations": word_counts(rows, same, True),
        "paired_openings": word_counts(rows, ids, False),
        "opening_ids": ids,
    }
    raw = json.dumps(metrics, indent=2, sort_keys=True) + "\n"
    if args.check:
        assert (HERE / "diagnostic.json").read_text() == raw, (
            "Results differ from the offline study"
        )
        print("Verified the frozen action counts, selected script IDs and word counts.")
    elif not args.votes:
        print(raw, end="")
    if args.packets:
        args.packets.mkdir(mode=0o700, parents=True, exist_ok=False)
        for i, deck in enumerate(decks):
            (args.packets / f"deck{i}.jsonl").write_text(
                "".join(
                    json.dumps(v[-1], ensure_ascii=False) + "\n" for v in deck.values()
                )
            )
    if args.votes:
        print(json.dumps(score_votes(decks, args.votes), indent=2))


if __name__ == "__main__":
    main()
