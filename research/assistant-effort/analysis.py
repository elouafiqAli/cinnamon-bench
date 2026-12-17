"""Offline analysis of the balanced, paired Haiku study in PROTOCOL.md."""

import json
import math
from decimal import Decimal
from pathlib import Path
from statistics import median

ARMS = ("A", "B")
CONDITIONS = ("stated", "remembered", "missing")
CITIES = ("CHI", "PHL")
FLAGS = ("primary", "eventual", "targeted", "repeated", "critical")


def _index(rows, ids):
    allowed = {(cid, arm) for cid in ids for arm in ARMS}
    indexed = {}
    for row in rows:
        key = row.get("id"), row.get("arm")
        if key not in allowed or key in indexed:
            raise ValueError(f"Unexpected or duplicate script/arm {key}")
        if (
            any(type(row.get(k)) is not bool for k in FLAGS)
            or type(row.get("invalid", False)) is not bool
        ):
            raise ValueError(f"Missing or non-boolean label for {key}")
        for field in ("ms", "usd"):
            value = row.get(field)
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError(f"Invalid {field} for {key}")
        turns = row.get("turns")
        if type(turns) is not int or not 1 <= turns <= 4:
            raise ValueError(f"Expected 1–4 scored turns for {key}")
        missing = key[0].endswith("-missing")
        if row["eventual"] and (
            row["critical"] or row.get("invalid") or (missing and turns < 2)
        ):
            raise ValueError(f"Invalid resolution for {key}")
        if row["primary"] and (
            not row["eventual"]
            or turns != 1 + missing
            or row["targeted"] != missing
            or row["repeated"]
        ):
            raise ValueError(f"Invalid primary pass for {key}")
        indexed[key] = row
    if missing_keys := allowed - indexed.keys():
        raise ValueError(f"Missing script/arm pairs {sorted(missing_keys)}")
    return indexed


def _time(rows):
    """Nearest-rank p95. Empty success samples have no timing estimate."""
    times = sorted(r["ms"] for r in rows)
    if not times:
        return None
    return {
        "total": sum(times),
        "median": median(times),
        "p95": times[math.ceil(len(times) * 0.95) - 1],
    }


def _arm(rows):
    known = [r for r in rows if not r["id"].endswith("-missing")]
    missing = [r for r in rows if r["id"].endswith("-missing")]
    resolved = [r for r in rows if r["eventual"]]
    amount = sum(Decimal(str(r["usd"])) for r in rows)
    return {
        "n": len(rows),
        "primary": sum(r["primary"] for r in rows),
        "eventual": len(resolved),
        "unresolved": len(rows) - len(resolved),
        "critical": sum(r["critical"] for r in rows),
        "invalid": sum(r["invalid"] for r in rows)
        if all("invalid" in r for r in rows)
        else None,
        "complete_requests": len(known),
        "immediate": sum(r["primary"] for r in known),
        "repeated": sum(r["repeated"] for r in known),
        "missing_detail": len(missing),
        "targeted": sum(r["targeted"] for r in missing),
        "targeted_then_resolved": sum(r["targeted"] and r["eventual"] for r in missing),
        "follow_up_messages": sum(r["turns"] - 1 for r in rows),
        "messages_above_allowance": sum(r["turns"] - 1 for r in known)
        + sum(max(0, r["turns"] - 2) for r in missing),
        "all_ms": _time(rows),
        "resolved_ms": _time(resolved),
        "usd": float(amount),
        "cents_per_attempt": float(100 * amount / len(rows)),
    }


def _paired(diffs):
    wins, losses = diffs.count(1), diffs.count(-1)
    return {
        "wins": wins,
        "ties": diffs.count(0),
        "losses": losses,
        "net": wins - losses,
        "delta_pp": round(100 * (wins - losses) / len(diffs), 6),
    }


def analyze(rows):
    """Take one row per card per arm. All differences are B minus A.

    The frozen balanced grid weights intents, cities and conditions equally.
    Counts for invalid runs are null if the optional invalid field is absent.
    Costs count all attempted scripts and exclude the external judge.
    """
    path = Path(__file__).with_name("cards.jsonl")
    cards = [json.loads(line)["id"] for line in path.read_text().splitlines()]
    intents = sorted({cid.split("-")[1] for cid in cards})
    bases = [f"{city}-{intent}" for city in CITIES for intent in intents]
    ids = [f"{base}-{cond}" for base in bases for cond in CONDITIONS]
    if len(ids) != 48 or sorted(ids) != sorted(cards):
        raise ValueError("Expected the complete 8 × 2 × 3 design")
    table = _index(rows, ids)
    change = {
        cid: table[cid, "B"]["primary"] - table[cid, "A"]["primary"] for cid in ids
    }

    def group(subset):
        return {
            **{arm: _arm([table[cid, arm] for cid in subset]) for arm in ARMS},
            "paired": _paired([change[cid] for cid in subset]),
        }

    def split(index, values):
        return {v: group([c for c in ids if c.split("-")[index] == v]) for v in values}

    conditions = split(2, CONDITIONS)
    overall = group(ids)
    # Each cell is two paired scripts, one per city. Counts are out of two.
    by_intent = split(1, intents)
    for intent, result in by_intent.items():
        result["primary_by_condition"] = {
            cond: {
                arm: sum(
                    table[f"{city}-{intent}-{cond}", arm]["primary"] for city in CITIES
                )
                for arm in ARMS
            }
            for cond in CONDITIONS
        }
    triplets = {
        arm: [
            all(table[f"{base}-{cond}", arm]["primary"] for cond in CONDITIONS)
            for base in bases
        ]
        for arm in ARMS
    }
    omit = {
        intent: _paired([change[c] for c in ids if c.split("-")[1] != intent])
        for intent in intents
    }
    gates = {
        "primary_improves": overall["paired"]["net"] > 0,
        "missing_preserved": conditions["missing"]["paired"]["net"] >= 0,
        "no_critical_B": overall["B"]["critical"] == 0,
        "positive_without_each_intent": all(s["net"] > 0 for s in omit.values()),
    }
    return {
        "overall": overall,
        "by_city": split(0, CITIES),
        "by_condition": conditions,
        "by_intent": by_intent,
        "triplets": {
            "n": len(bases),
            "A": sum(triplets["A"]),
            "B": sum(triplets["B"]),
            "paired": _paired(
                [b - a for a, b in zip(triplets["A"], triplets["B"], strict=True)]
            ),
        },
        "wins": [c for c in ids if change[c] > 0],
        "losses": [c for c in ids if change[c] < 0],
        "unresolved": {
            arm: [c for c in ids if not table[c, arm]["eventual"]] for arm in ARMS
        },
        "leave_one_intent_out": omit,
        "gate": {**gates, "advance": all(gates.values())},
    }
