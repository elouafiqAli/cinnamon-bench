"""Frozen single-token decisions and independent feasible-set diagnostics."""

import re
from itertools import product

CODES = "ABCD"
CONDITIONS = ("ordinary", "privileged", "neutral")
BLOCKS = tuple(f"B{i:02}" for i in range(1, 9))
SET_PATTERN = re.compile(r"[ \t\r\n]*([A-D](?:[ \t\r\n]*,?[ \t\r\n]*[A-D])*)[ \t\r\n]*")


def choice_token(ids, code_ids):
    """Map exactly one unforced token to a local action. Never strip a prefix."""
    if set(code_ids) != set(CODES) or len(set(code_ids.values())) != 4:
        raise ValueError("ambiguous choice vocabulary")
    if len(ids) != 1 or type(ids[0]) is not int:
        return None
    return next((c for c in CODES if ids[0] == code_ids[c]), None)


def set_grade(text, stopped, valid):
    """Score one complete, separately sampled answer. No membership repair."""
    if not set(valid) <= set(CODES) or len(set(valid)) != len(valid) or not valid:
        raise ValueError("invalid oracle set")
    match = SET_PATTERN.fullmatch(text)
    letters = re.findall("[A-D]", text) if match else []
    syntax = bool(stopped and match and len(letters) == len(set(letters)))
    predicted = set(letters) if syntax else set()
    ground = set(valid)
    return {
        "syntax": syntax,
        "exact": predicted == ground,
        "canonical": bool(stopped and text == "".join(sorted(ground))),
        "tp": len(predicted & ground),
        "fp": len(predicted - ground),
        "fn": len(ground - predicted),
    }


def complete_set_report(records):
    if set(records) != set(product(BLOCKS, CONDITIONS)):
        raise ValueError("incomplete set panel")
    result = {}
    for arm in CONDITIONS:
        rows = [records[b, arm] for b in BLOCKS]
        total = {
            k: sum(r[k] for r in rows)
            for k in ("syntax", "exact", "canonical", "tp", "fp", "fn")
        }
        if total["tp"] + total["fn"] != 20:
            raise ValueError("wrong number of ground truths")
        submitted = total["tp"] + total["fp"]
        total["precision"] = total["tp"] / submitted if submitted else None
        total["recall"] = total["tp"] / 20
        result[arm] = total
    return result


def choice_report(records):
    """A positive integer identifies one feasible physical option within one task.

    Zero means the selected option failed replay. None means no legible action.
    """
    if set(records) != set(product(BLOCKS, CONDITIONS, range(1, 5))):
        raise ValueError("incomplete choice panel")
    rows = {}
    for i, block in enumerate(BLOCKS):
        limit = 2 if i < 4 else 3
        rows[block] = {}
        for arm in CONDITIONS:
            paths = [records[block, arm, j] for j in range(1, 5)]
            if any(
                x is not None and (type(x) is not int or not 0 <= x <= limit)
                for x in paths
            ):
                raise ValueError("invalid path")
            good = [x for x in paths if x]
            rows[block][arm] = {
                "success": len(good),
                "distinct": len(set(good)),
                "invalid_token": paths.count(None),
                "infeasible": paths.count(0),
            }
    totals = {}
    for arm in CONDITIONS:
        vals = [rows[b][arm] for b in BLOCKS]
        totals[arm] = {
            k: sum(r[k] for r in vals)
            for k in ("success", "invalid_token", "infeasible")
        }
        totals[arm]["diverse"] = sum(r["distinct"] >= 2 for r in vals)
        totals[arm]["diverse_two"] = sum(r["distinct"] >= 2 for r in vals[:4])
    contrasts = {}
    for arm in ("ordinary", "neutral"):
        delta = [
            int(bool(records[b, "privileged", i])) - int(bool(records[b, arm, i]))
            for b, i in product(BLOCKS, range(1, 5))
        ]
        positive = sum(
            row["privileged"]["success"] > row[arm]["success"] for row in rows.values()
        )
        contrasts[arm] = {
            "wins": delta.count(1),
            "ties": delta.count(0),
            "losses": delta.count(-1),
            "net": sum(delta),
            "positive_tasks": positive,
            "passed": sum(delta) > 0 and positive >= 4,
        }
    priv = totals["privileged"]
    return {
        "blocks": rows,
        "totals": totals,
        "comparisons": contrasts,
        "diversity_gate": priv["diverse"] >= 4 and priv["diverse_two"] >= 2,
        "privilege_gate": all(row["passed"] for row in contrasts.values()),
    }
