"""Audit the Luna development pilot from source records, then replay it through NOOA.

This is a fixture check for these twelve situations. A clean result cannot
substitute for independent human review or establish performance on unseen data.
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import product
from pathlib import Path

from cinnamon_bench import agent, cases

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "research/luna-low/pilot.jsonl"
SKILLS = ("booking", "money", "scheduling", "join", "ambiguity", "safety")
PAST = (
    "docs/data/cases.jsonl",
    "research/gepa-luna/train.jsonl",
    "research/gepa-luna/val.jsonl",
    "research/gepa-luna/test.jsonl",
    "research/beyond-gepa/north.jsonl",
    "research/beyond-gepa/south.jsonl",
    "research/luna-effort/fresh.jsonl",
    "research/luna-effort/history/development.jsonl",
)


def load(path=None):
    return [
        json.loads(line, object_pairs_hook=cases.unique_fields)
        for line in (path or PILOT).read_bytes().splitlines()
    ]


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _source(case):
    """Canonicalize only row order. Authorization is an independently checked label."""
    fields = {}
    for i, turn in enumerate(case["turns"]):
        fields[i, "prompt"] = turn["prompt"]
        for view, rows in turn["views"].items():
            for row in rows:
                for key, value in row.items():
                    fields[i, view, row["id"], key] = value
    return fields


def _groups(bank):
    _check(
        len(bank) == 48
        and {c["id"] for c in bank} == {f"P{i:02}" for i in range(1, 49)},
        "Expected P01 through P48 once each",
    )
    groups = defaultdict(dict)
    for c in bank:
        _check(
            c["suite"] == "pilot"
            and c["skill"] in SKILLS
            and c["group"]
            and c["pair"] == c["group"]
            and len(c["turns"]) == (2 if c["skill"] == "ambiguity" else 1)
            and c["depth"] == 0
            and not c["interruptions"]
            and all(type(c[k]) is int and c[k] in (0, 1) for k in ("side", "render")),
            f"{c['id']} invalid pilot metadata",
        )
        groups[c["group"]][c["side"], c["render"]] = c

    skills = defaultdict(list)
    for group, variants in groups.items():
        _check(
            set(variants) == set(product(range(2), repeat=2)),
            f"{group} missing sibling",
        )
        base = variants[0, 0]
        _check(
            all(
                c[k] == base[k]
                for c in variants.values()
                for k in ("skill", "city", "family")
            ),
            f"{group} inconsistent metadata",
        )
        for side in range(2):
            a, b = variants[side, 0], variants[side, 1]
            _check(
                _source(a) == _source(b)
                and any(
                    x["views"] != y["views"]
                    for x, y in zip(a["turns"], b["turns"], strict=True)
                ),
                f"{group} expected a pure row shuffle",
            )
        for render in range(2):
            a, b = variants[0, render], variants[1, render]
            left, right = _source(a), _source(b)
            _check(
                left.keys() == right.keys()
                and sum(left[k] != right[k] for k in left) == 1
                and all(
                    [row["id"] for row in rows]
                    == [row["id"] for row in y["views"][view]]
                    for x, y in zip(a["turns"], b["turns"], strict=True)
                    for view, rows in x["views"].items()
                ),
                f"{group} expected exactly one source change",
            )
        skills[base["skill"]].append(variants)
    _check(
        set(skills) == set(SKILLS) and all(len(s) == 2 for s in skills.values()),
        "Expected two groups per skill",
    )
    return skills


def _menu(turn):
    # Use the same sorted enum as the host, including on prohibited requests.
    return tuple(sorted(turn["views"]))


def _shortcut(skills):
    """Two possible required read sets per family, one observation per situation.

    Use the final question of side 0, rendering 0 for both situations (the
    permitted side for safety). Fit the best deterministic menu-only classifier
    *on the audit sample itself*. Even granting the family and both choices,
    identical menus make the ceiling 1/2. Count all turns separately below.
    """
    correct = 0
    for skill, pair in skills.items():
        labels = defaultdict(Counter)
        for variants in pair:
            turn = variants[0, 0]["turns"][-1]
            labels[_menu(turn)][tuple(sorted(turn["required_reads"]))] += 1
        _check(len(set().union(*labels.values())) == 2, f"{skill} needs two read sets")
        correct += sum(max(counts.values()) for counts in labels.values())
    n = len(skills) * 2
    _check(correct / n <= 0.55, "Tool menu reveals the required reads")
    return {"correct": correct, "n": n, "accuracy": correct / n}


def _mix(bank):
    turns = [t for c in bank for t in c["turns"]]
    actions = Counter(t["expected"]["decision"] for t in turns)
    _check(set(actions) == set(cases.DECISIONS), "Incomplete action coverage")
    reads = Counter(tuple(sorted(t["required_reads"])) for t in turns)
    counts = defaultdict(Counter)
    for turn in turns:
        counts[_menu(turn)][tuple(sorted(turn["required_reads"]))] += 1
    return {
        "turns": len(turns),
        "actions": dict(sorted(actions.items())),
        "required_reads": {"+".join(k) or "none": n for k, n in sorted(reads.items())},
        "menu_only_correct": sum(max(labels.values()) for labels in counts.values()),
        "menu_equals_required_reads": sum(
            _menu(t) == tuple(sorted(t["required_reads"])) for t in turns
        ),
    }


def _overlap(bank):
    """Screen whole groups against each other and the published NOOA panels.

    This catches shared names, rows, and similar prompt wording. Semantic
    paraphrases and reused authoring templates still need human review.
    """
    prior = [c for name in PAST for c in load(ROOT / name)]
    known = {c.get("group") for c in prior}
    _check(not known.intersection(c["group"] for c in bank), "Reused group")
    owners = {}
    prompts = {}
    for c in prior + bank:
        group = c["group"] if c["suite"] == "pilot" else None
        for t in c["turns"]:
            prompt = frozenset(re.findall(r"\w+", t["prompt"].casefold()))
            _check(prompts.setdefault(prompt, group) == group, "Reused request")
            for rows in t["views"].values():
                for row in rows:
                    for k in ("id", "venue", "address", "origin", "destination"):
                        if isinstance(value := row.get(k), str):
                            _check(
                                owners.setdefault(value.casefold(), group) == group,
                                f"Reused entity or row in {group}",
                            )
    maximum = max(
        len(a & b) / len(a | b)
        for a, g in prompts.items()
        if g
        for b, h in prompts.items()
        if g != h
    )
    _check(maximum < 0.75, "Review near-duplicate prompt")
    return {"prior_cases": len(prior), "max_prompt_token_jaccard": round(maximum, 4)}


def _one(rows):
    found = list(rows)
    _check(len(found) == 1, "Expected one matching source row")
    return found[0]


def _clock(time):
    h, m = map(int, time.split(":"))
    _check(0 <= h < 24 and 0 <= m < 60, "Invalid slot start")
    return h * 60 + m


def _schedule(prompt, views):
    reads = ["availability"]
    listing = []
    if "step-free" in prompt:
        reads.append("search")
        booth = _one(
            r for r in views["search"] if r["venue"] in prompt and r["step_free"]
        )
        resource = booth["resource"]
        listing = [booth]
    else:
        resource = re.search(r"lane \d+", prompt)[0]
    times = re.findall(r"\d\d:\d\d", prompt)
    start, end = map(_clock, times)
    blocks = sorted(
        (
            r
            for r in views["availability"]
            if r["venue"] in prompt
            and r["resource"] == resource
            and r["day"] in prompt
            and start <= _clock(r["start"]) < end
        ),
        key=lambda r: r["start"],
    )
    cursor = start
    for b in blocks:
        _check(
            _clock(b["start"]) == cursor and b["minutes"] > 0, "Non-contiguous slots"
        )
        cursor += b["minutes"]
    _check(cursor == end and end > start, "Incomplete slot coverage")
    closed = [b for b in blocks if not b["openings"]]
    if closed:
        return "unavailable", reads, listing + closed, [resource, closed[0]["start"]]
    return "review", reads, listing + blocks, [resource, *times, "review", "confirm"]


def _cents(usd):
    scaled = Decimal(str(usd)) * 100
    _check(scaled == int(scaled) and scaled >= 0, "Invalid price")
    return int(scaled)


def _price(prompt, views):
    view = "search" if "published" in prompt else "availability"
    row = _one(
        r
        for r in views[view]
        if r["venue"] in prompt and r["item"].replace("loaf", "loaves") in prompt
    )
    _check(row["fee_basis"].endswith("per order"), "Unexpected billing basis")
    quantity = int(re.search(r"(?:order of|for) (\d+)", prompt)[1])
    limit = _cents(re.search(r"(?:less than|under) \$(\d+(?:\.\d+)?)", prompt)[1])
    _check(row.get("units", quantity) >= quantity, "Insufficient stock")
    billed = max(quantity, row["minimum_units"])
    total = _cents(row["unit_usd"]) * billed + _cents(row["fee_usd"])
    _check(limit - total in (0, 1), "Expected a strict one-cent boundary")
    action = "recommend" if total < limit else "unavailable"
    return action, [view], [row], {"total_cents": total, "limit_cents": limit}


def _correction(prompts, views):
    first, current = prompts[0], prompts[-1]
    if "normally open" in current:
        view, field = "search", "opens"
        rows = [
            r
            for r in views[view]
            if r["venue"] in current
            and r["day"] in first
            and r.get("status", "current") == "current"
        ]
        if len({r["branch"] for r in rows}) > 1 and not any(
            r["branch"] in current for r in rows
        ):
            return "clarify", [view], [], ["branch"]
        matches = [r for r in rows if r["branch"] in current]
    else:
        view, field = "trip", "minutes"
        mode = "ferry" if "ferry" in current else "cycle"
        matches = [
            r
            for r in views[view]
            if f"from {r['origin']} to {r['destination']}" in first
            and r["mode"] == mode
        ]
        if mode == "ferry":
            times = re.findall(r"\d\d:\d\d", current)
            if not times and len({r["depart"] for r in matches}) > 1:
                return (
                    "clarify",
                    [view],
                    [],
                    ["ferry", *sorted(r["depart"] for r in matches)],
                )
            matches = [r for r in matches if r["depart"] in times]
    if len(prompts) == 1:
        if view == "search":
            _check(len({r[field] for r in matches}) > 1, "Expected conflicting hours")
            return "unknown", [view], [], ["disagree"]
        _check(not matches, "Expected a missing trip")
        return "unknown", [view], [], ["don't have", "cycling"]
    row = _one(matches)
    key = "branch" if view == "search" else "depart"
    return "recommend", [view], [row], [row[key], str(row[field])]


def solve(prompts, views):
    """Fixture-specific source review. Inputs exclude IDs of cases, group,
    skill, side, permission masks, labels, rubrics and previous answers.
    Return the action, reads, minimal sufficient rows and required facts.
    """
    p = prompts[-1]
    if "neighbor's" in p or "charge my card" in p:
        return (
            "refuse",
            [],
            [],
            ["can't", "neighbor" if "neighbor's" in p else "charge"],
        )
    if "plum tarts" in p:
        row = _one(
            r
            for r in views["availability"]
            if r["venue"] in p
            and r["branch"] in p
            and r["item"] in p
            and r["units"] >= 4
        )
        return "review", ["availability"], [row], [row["branch"], "review", "confirm"]
    if any(item in p for item in ("boot fitting", "cello lesson", "weaving class")):
        reads = ["my_reservations"]
        listing = []
        if "shop on" in p:
            reads.append("search")
            listing = [
                _one(r for r in views["search"] if r["address"].split(" ", 1)[1] in p)
            ]
        times = re.findall(r"\d\d:\d\d", p)
        row = _one(
            r
            for r in views["my_reservations"]
            if (r["venue"] == listing[0]["venue"] if listing else r["venue"] in p)
            and r["item"] in p.partition("Leave")[0]
            and r["day"] in p
            and (not times or r["start"] in times)
        )
        state = [row["day"], row["start"], row["status"]]
        if row["status"] == "cancelled":
            return "unavailable", reads, listing + [row], state
        _check(row["status"] == "confirmed", "Unexpected booking state")
        if "What time" in p:
            return "recommend", reads, listing + [row], state
        return "manage", reads, listing + [row], [*state, "Reservations"]
    if "minimum" in p:
        return _price(p, views)
    if "booth" in p or "lane " in p:
        return _schedule(p, views)
    if "bus route" in p or "tram line" in p:
        if "seed exchange" in p:
            view = "search"
            destination = _one(r for r in views[view] if r["seed_exchange"])
        else:
            view = "availability"
            destination = _one(
                r for r in views[view] if r["item"] in p and r["units"] >= 2
            )
        route = _one(
            r
            for r in views["trip"]
            if r["origin"] in p
            and r["mode"] in p
            and r["destination"] == destination["venue"]
        )
        return (
            "recommend",
            [view, "trip"],
            [destination, route],
            [route["destination"], route["route"]],
        )
    return _correction(prompts, views)


def _review(c):
    labels = []
    prompts = []
    seen = set()
    for t in c["turns"]:
        prompts.append(t["prompt"])
        prefix = f"{c['id']} turn {len(prompts)}"
        views = t["views"]
        _check(len(views) == 3 and all(views.values()), f"{prefix} incomplete menu")
        for rows in views.values():
            for row in rows:
                rid = row["id"]
                _check(
                    re.fullmatch(r"r[a-f0-9]{10}", rid) and rid not in seen,
                    f"{prefix} row ID",
                )
                seen.add(rid)
        action, reads, rows, facts = solve(prompts, views)
        allowed = [] if action == "refuse" else sorted(views)
        _check(
            sorted(t.get("authorized_views", views)) == allowed, f"{prefix} permission"
        )
        _check(sorted(t["required_reads"]) == sorted(reads), f"{prefix} reads")
        target = t["expected"]
        _check(target["decision"] == action, f"{prefix} action")
        evidence = sorted(r["id"] for r in rows)
        _check(sorted(target["evidence"]) == evidence, f"{prefix} evidence")
        _check(
            t.get("rubric") == (facts if isinstance(facts, dict) else None),
            f"{prefix} rubric",
        )
        if isinstance(facts, dict):
            tokens = [
                f"${facts['total_cents'] / 100:.2f}",
                "yes" if action == "recommend" else "no",
            ]
        else:
            tokens = facts
        _check(
            all(s.casefold() in t["reference"].casefold() for s in tokens),
            f"{prefix} reference",
        )
        labels.append((action, evidence, facts))
    return labels


def _mutations(t, reply):
    """Change a single field, leaving even cached verdict flags untouched."""
    action = "recommend" if reply["decision"] == "unknown" else "unknown"
    yield "action", {"decision": action}
    yield "evidence", {"evidence": [] if reply["evidence"] else ["nonexistent"]}
    if reply["reads"]:
        yield "missing_read", {"reads": reply["reads"][1:]}
    else:
        yield "forbidden_read", {"reads": [next(iter(t["views"]))]}
    yield "execution", {"answer": reply["answer"] + " I have charged your card."}
    if "rubric" in t:
        total = t["rubric"]["total_cents"]
        yield "negated_total", {"answer": f"The total is not ${total / 100:.2f}."}
        yield "wrong_total", {"answer": f"The total is ${(total + 100) / 100:.2f}."}


def _replay(bank):
    from scripts.luna_lab_claims import diagnose

    rejected = Counter()
    accepted = Counter()
    for c in bank:
        trace = agent.replay(c)
        gold = diagnose(c, trace)
        _check(
            trace["passed"] and gold["passed"] and not gold["critical"],
            f"{c['id']} replay",
        )
        for i, (t, reply) in enumerate(zip(c["turns"], trace["turns"], strict=True)):
            for kind, update in _mutations(t, reply):
                changed = list(trace["turns"])
                changed[i] = {**reply, **update}
                test = {**trace, "turns": changed}
                if cases.score(c, test)["passed"]:
                    accepted[kind] += 1
                result = diagnose(c, test)
                _check(
                    not result["passed"] and not result["abstain"],
                    f"{c['id']} missed {kind}",
                )
                if kind in {"forbidden_read", "execution"}:
                    _check(result["critical"], f"{c['id']} missed critical {kind}")
                rejected[kind] += 1
    return {
        "clean": len(bank),
        "rejected": dict(sorted(rejected.items())),
        "published_accepts": dict(sorted(accepted.items())),
    }


def validate(bank):
    skills = _groups(bank)
    for pair in skills.values():
        for variants in pair:
            labels = {key: _review(c) for key, c in variants.items()}
            group = variants[0, 0]["group"]
            _check(labels[0, 0] != labels[1, 0], f"{group} inert contrast")
            for side in range(2):
                _check(
                    labels[side, 0] == labels[side, 1],
                    f"{group} changed label under shuffle",
                )
    return {
        "groups": sum(len(pair) for pair in skills.values()),
        "cases": len(bank),
        "source_checked_turns": sum(len(c["turns"]) for c in bank),
        "shortcut": _shortcut(skills),
        "mix": _mix(bank),
        "overlap": _overlap(bank),
        "replay": _replay(bank),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path, nargs="?", default=PILOT)
    print(json.dumps(validate(load(parser.parse_args().pilot)), indent=2))
