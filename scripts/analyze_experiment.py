"""Rebuild task, turn and paired results from the published traces alone."""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import median

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.diagnose import OUTCOMES, inspect_turn, panels

DATA = Path(__file__).resolve().parents[1] / "docs/data/experiment"
PAIRS = (
    ("haiku", "haiku-v2"),
    ("haiku-v2", "haiku-v3"),
    ("haiku-v3", "haiku-high"),
    ("haiku", "haiku-v3"),
    ("meta-ember", "ember-v2"),
    ("luna", "luna-off"),
    ("haiku-v2", "ember-v2"),
    ("haiku-v2", "sonnet"),
    ("luna-off", "terra-off"),
    ("terra-off", "terra-low"),
    ("ember-v2", "terra-off"),
    ("ember-v2", "sonnet"),
    ("ember-v2", "gemini-flash"),
    ("ember-v2", "gemini-pro"),
    ("gemini-flash", "gemini-pro"),
)


def passed(r):
    return (
        r["passed"]
        and not r.get("review", {}).get("critical")
        and all(t["passed"] and not t["critical"] for t in r["turns"])
    )


def paired(left, right):
    """Changes within the same task IDs. The intersection is never rescaled."""
    if left.keys() != right.keys():
        raise ValueError("Unmatched panel")
    gain = [c for c in left if not passed(left[c]) and passed(right[c])]
    loss = [c for c in left if passed(left[c]) and not passed(right[c])]
    return {
        "gained": gain,
        "lost": loss,
        "unchanged": len(left) - len(gain) - len(loss),
        "net": len(gain) - len(loss),
    }


def summarize(cases, runs):
    counts = Counter()
    missed = Counter()
    times = []
    by_suite = {}
    for c in cases:
        run = runs[c["id"]]
        group = by_suite.setdefault(c["suite"], {"tasks": 0, "passed": 0})
        group["tasks"] += 1
        group["passed"] += int(passed(run))
        for q, t in zip(c["turns"], run["turns"], strict=True):
            issue, gold, needed, actual = inspect_turn(q, t, counts)
            if issue == "missing read":
                missed[t["decision"]] += 1
            times.append(t["latency_ms"])
            counts["action"] += t["decision"] == gold["decision"]
            counts["reads"] += set(needed) <= set(actual)
            counts["exact"] += issue != "no valid decision" and set(
                t["evidence"]
            ) == set(gold["evidence"])
            counts["repairs"] += any(
                e["kind"] == "invalid" for e in t.get("events", t.get("rounds"))[:-1]
            )
            counts["unavailable"] += gold["decision"] == "unavailable"
            counts["no reply"] += not t["answer"] and issue == "no valid decision"
            counts["withheld"] += not t["answer"] and issue != "no valid decision"
    cost, cached = [
        round(sum(r[k] for r in runs.values()), 9)
        for k in ("cost_usd", "cache_adjusted_usd")
    ]
    calls = sum(r["calls"] for r in runs.values())
    wins = sum(map(passed, runs.values()))
    return {
        "tasks": len(cases),
        "passed": wins,
        "suites": by_suite,
        "turns": len(times),
        "passed_turns": counts["passed"],
        "required_reads": counts["reads"],
        "correct_action": counts["action"],
        "exact_evidence": counts["exact"],
        "failing_turns": {k: counts[k] for k in OUTCOMES[1:]},
        "missing_read_by_action": dict(sorted(missed.items())),
        "turns_with_repair": counts["repairs"],
        "surplus_only": counts["evidence only (all needed + extras)"],
        "unavailable_targets": counts["unavailable"],
        "unavailable_actions_correct": counts["expected unavailable -> unavailable"],
        "critical_turns": counts["critical"],
        "no_valid_reply": counts["no reply"],
        "withheld": counts["withheld"],
        "median_turn_ms": median(times),
        "p95_turn_ms": sorted(times)[math.ceil(0.95 * len(times)) - 1],
        "requests": calls,
        "list_usd": cost,
        "cache_adjusted_usd": cached,
        "usd_per_request": round(cost / calls, 9),
        "usd_per_task": round(cost / len(cases), 9),
        "usd_per_pass": round(cost / wins, 9) if wins else None,
    }


def analyze(results):
    output = {}
    for name, cases, original in panels():
        phase = name.lower()
        ids = {c["id"] for c in cases}
        by_model = {}
        for r in original + [r for r in results if r["phase"] == phase]:
            key, cid = r["model"], r["case_id"]
            traces = by_model.setdefault(key, {})
            if cid in traces or cid not in ids:
                raise ValueError("Invalid case ID")
            traces[cid] = r
        if any(runs.keys() != ids for runs in by_model.values()):
            raise ValueError("Incomplete comparison")
        output[phase] = {
            "models": {k: summarize(cases, by_model[k]) for k in sorted(by_model)},
            "comparisons": [
                dict(before=a, after=b, **paired(by_model[a], by_model[b]))
                for a, b in PAIRS
                if a in by_model and b in by_model
            ],
        }
    return output


def render(results):
    return (json.dumps(analyze(results), indent=2, ensure_ascii=False) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = render(json.loads((DATA / "results.json").read_bytes()))
    if args.check:
        if (DATA / "analysis.json").read_bytes() != data:
            raise SystemExit("Stale analysis")
    else:
        sys.stdout.buffer.write(data)
