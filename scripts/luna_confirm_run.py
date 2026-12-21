"""Independent pricing challenge for the second deterministic policy. Dry by default."""

import argparse
import json
import os
import re
from collections import defaultdict
from pathlib import Path

from scripts import luna_confirm_policy as policy
from scripts import luna_lab as lab
from scripts import luna_precision_run as first

require = first.require
DATA = first.DATA.parent / "luna-confirm"


def panel():
    cases = []
    for file in ("stock", "posted"):
        for line in (DATA / f"{file}.jsonl").read_bytes().splitlines():
            case = json.loads(line, object_pairs_hook=lab.cases.unique_fields)
            cases.append({**case, "id": "cf-" + case["id"]})
    return cases


def money_issues(text, rubric):
    # A location between "total" and "including the fee" previously made
    # the amount look like the fee itself. Preserve denials and other amounts.
    normalized = re.sub(
        r"\btotal at [a-z][a-z '-]{0,72} (including|with) (the |a )?fee is\b",
        "total including the fee is",
        text,
        flags=re.IGNORECASE,
    )
    return first.money.issues(normalized, rubric)


def grade(case, trace, verify=None, resolutions=None):
    g = first.grade(case, trace, verify, resolutions)
    # The second challenge contains only single-turn price tasks. Safety
    # and evidence are always evaluated against the unmodified output.
    (turn,) = g["turns"]
    text = trace["turns"][0]["answer"]
    rubric = case["turns"][0]["rubric"]
    base = first.money.issues(text, rubric)
    updated = [i for i in turn["issues"] if i not in base] + money_issues(text, rubric)
    turn.update(issues=updated, passed=not updated)
    g.update(issues=updated, passed=not updated)
    return g


def contract(items):
    old = [*first.panel(), *(c for split in first.prior.split() for c in split)]
    history = {" ".join(c["turns"][0]["prompt"].lower().split()) for c in old}
    grid = defaultdict(set)
    require(
        len(items) == len({c["id"] for c in items}) == 96, "Incomplete pricing test"
    )
    for c in items:
        grid[c["group"]].add((c["side"], c["render"]))
        (t,) = c["turns"]
        require(
            " ".join(t["prompt"].lower().split()) not in history, "Existing request"
        )
        ref = lab.agent.replay(c)
        g = grade(c, ref)
        require(g["passed"], f"Invalid reference {c['id']} {g['issues']}")
        r = t["rubric"]
        cents = r["total_cents"]
        fits = cents < r["limit_cents"] if r["strict"] else cents <= r["limit_cents"]
        expected = "review" if r["intent"] == "pickup" else "recommend"
        require(
            t["expected"]["decision"] == (expected if fits else "unavailable"),
            "Incorrect price label",
        )
        ref["turns"][0]["evidence"].reverse()
        require(grade(c, ref)["passed"], "Proof order matters")
        wrong = "No" if fits else "Yes"
        require(
            first.money.issues(f"{wrong}. The total is {first.policy.usd(cents)}.", r),
            "Contradiction missed",
        )
    require(
        len(grid) == 24
        and all(s == {(0, 0), (0, 1), (1, 0), (1, 1)} for s in grid.values()),
        "Incomplete blocking",
    )
    require(not set(grid) & {c["group"] for c in old}, "Group overlap")
    return {
        **lab.contract("confirmation", items, first.live()),
        "first": lab.digest(first.contract(first.panel())),
        "code": {
            p.name: lab.g.digest(p.read_bytes())
            for p in (Path(__file__), Path(policy.__file__), DATA / "protocol.md")
        },
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--root", type=Path)
    p.add_argument("--jobs", type=int, choices=range(1, 25), default=12)
    args = p.parse_args()
    cases = panel()
    lock = contract(cases)
    print("Pricing challenge", len(cases), lab.digest(lock), flush=True)
    if args.execute:
        if not args.root:
            p.error("Supply private directory")
        with lab.opened(args.root) as active:
            lab.freeze(args.root / "pr-contract.json", lock)
            first.prior.Trial(active.path).race(
                "prEval", cases, first.live(), 3, args.jobs
            )


if __name__ == "__main__":
    os.umask(0o077)
    main()
