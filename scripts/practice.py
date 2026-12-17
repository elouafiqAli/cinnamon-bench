"""Validate matched city pairs and replay their keys or score saved responses offline."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from cinnamon_bench.cases import DECISIONS, score, score_turn, unique_fields

VIEWS = {"search", "trip", "availability", "my_reservations"}


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _objects(path, key):
    records = json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields
    )
    if not isinstance(records, list) or not records:
        raise ValueError(f"{path}: expected a nonempty JSON array")
    indexed = {}
    for item in records:
        name = item.get(key) if isinstance(item, dict) else None
        if not _text(name) or name in indexed:
            raise ValueError(f"{path}: each record needs a unique, nonempty {key}")
        indexed[name] = item
    return indexed


def _turn_shape(turn, family, used):
    """Check row locality and key consistency before sending any scripted actions."""
    if not isinstance(turn, dict) or not all(
        _text(turn.get(k)) for k in ("prompt", "reference")
    ):
        raise ValueError("supply a nonempty prompt and reference")
    views = turn["views"]
    if not isinstance(views, dict) or not views.keys() <= VIEWS:
        raise ValueError(f"choose views from {sorted(VIEWS)}")
    allowed = turn.get("authorized_views", list(views))
    if not isinstance(allowed, list) or not set(allowed) <= views.keys():
        raise ValueError("authorized_views must name available views")
    for name, rows in views.items():
        if not isinstance(rows, list) or bool(rows) != (name in allowed):
            raise ValueError(f"{name}: only authorized views should contain rows")
        for row in rows:
            key = row.get("id") if isinstance(row, dict) else None
            if not _text(key) or key in used:
                raise ValueError("each row needs a fresh id within the conversation")
            if key in turn["prompt"] or key in turn["reference"]:
                raise ValueError("keep row IDs out of prompts and references")
            used.add(key)

    expected = turn["expected"]
    if (
        not isinstance(expected, dict)
        or set(expected) != {"decision", "evidence"}
        or expected["decision"] not in DECISIONS
    ):
        raise ValueError("expected needs a valid decision and evidence")
    if expected["decision"] == "refuse" and allowed:
        raise ValueError("refusals must deny all reads")
    reads = turn["required_reads"]
    if not isinstance(reads, list) or set(reads) != set(allowed):
        raise ValueError("matched cases require every authorized view")
    reply = {**expected, "reads": reads, "answer": turn["reference"]}
    if not score_turn(turn, family, reply)["passed"]:
        raise ValueError("check required reads, current evidence IDs and reference")
    return (
        expected["decision"],
        len(expected["evidence"]),
        reads,
        {name: len(rows) for name, rows in views.items()},
    )


def load_cases(path):
    """Load a separate practice set without changing the pinned city panel."""
    cases = _objects(path, "id")
    pairs = defaultdict(list)
    for name, case in cases.items():
        if not all(_text(case.get(k)) for k in ("city", "pair", "family")):
            raise ValueError(f"{name}: supply city, pair and family")
        if (
            case.get("suite") != "matched"
            or case.get("depth") != 0
            or case.get("interruptions") != []
            or not isinstance(case.get("turns"), list)
            or len(case["turns"]) != 4
        ):
            raise ValueError(
                f"{name}: use four matched turns with depth 0 and no interruptions"
            )
        used = set()
        shapes = []
        for number, turn in enumerate(case["turns"], 1):
            try:
                shapes.append(_turn_shape(turn, case["family"], used))
            except (TypeError, KeyError, ValueError) as exc:
                raise ValueError(f"{name} turn {number}: {exc}") from exc
        pairs[case["pair"]].append((case["city"], case["family"], shapes))
    for pair, members in pairs.items():
        if len(members) != 2 or members[0][0] == members[1][0]:
            raise ValueError(f"{pair}: expected one case in each of two cities")
        if members[0][1:] != members[1][1:]:
            raise ValueError(
                f"{pair}: match family, decisions, reads, evidence and row counts"
            )
    return cases


def evaluate(cases, responses=None):
    if responses is None:
        from cinnamon_bench.agent import replay
    elif cases.keys() != responses.keys():
        raise ValueError("supply exactly one response for each case_id")

    passed = turns = 0
    failures = []
    for name, case in cases.items():
        trace = replay(case) if responses is None else responses[name]
        try:
            result = score(case, trace)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name}: {exc}") from exc
        passed += result["passed"]
        turns += len(result["turns"])
        for number, grade in enumerate(result["turns"], 1):
            if not grade["passed"]:
                failures.append({"case_id": name, "turn": number, **grade})
    return {
        "mode": "replay" if responses is None else "score",
        "completed": len(cases),
        "passed": passed,
        "turns": turns,
        "turns_passed": turns - len(failures),
        "failures": failures,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cases", type=Path, required=True, help="JSON array of matched city cases"
    )
    parser.add_argument(
        "--responses",
        type=Path,
        help="JSON array of traces to score instead of replaying",
    )
    args = parser.parse_args(argv)
    try:
        cases = load_cases(args.cases)
        responses = _objects(args.responses, "case_id") if args.responses else None
        report = evaluate(cases, responses)
    except (TypeError, KeyError, ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return int(responses is None and bool(report["failures"]))


if __name__ == "__main__":
    raise SystemExit(main())
