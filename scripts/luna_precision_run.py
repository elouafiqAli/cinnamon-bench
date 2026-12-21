"""Freeze a larger confirmation panel and run four live Luna Low policies."""

import argparse
import json
import os
from collections import defaultdict
from pathlib import Path

from scripts import luna_evidence_run as prior
from scripts import luna_lab as lab
from scripts import luna_precision_calc as calc
from scripts import luna_precision_money as money
from scripts import luna_precision_policy as policy

DATA = lab.DATA.parent / "luna-precision"
require = prior.gates.require
NAMES = ("prices", "tariffs", "bookings", "transfer")
ARMS = ("B", "M", "E", "L", "C", "P")
DERIVED = {"B": "C", "L": "P"}


def panel():
    return [
        {**case, "id": "pr-" + case["id"]}
        for name in NAMES
        for line in (DATA / f"{name}.jsonl").read_bytes().splitlines()
        for case in [json.loads(line, object_pairs_hook=lab.cases.unique_fields)]
    ]


def live():
    selected = lab.read(prior.DATA / "selected.json")
    require(selected["winners"] == {"M": "M141", "E": "E577"}, "Wrong finalists")
    policies = selected["policies"]
    require(
        policies["M"].split("\nTraining examples only.")[0] == prior.policy.POLICY,
        "Base policy changed",
    )
    return {"B": "", "M": policies["M"], "E": policies["E"], "L": policy.COMPACT}


def grade(case, trace, verify=None, resolutions=None):
    g = prior.score.grade(case, trace, verify, resolutions)
    for turn, reply, flags in zip(
        case["turns"], trace["turns"], g["turns"], strict=True
    ):
        if "total_cents" in turn.get("rubric", {}):
            # Replace the old amount-presence check with the independent verdict check.
            issues = [i for i in flags["issues"] if not i.startswith("amount_")]
            issues.extend(money.issues(reply["answer"], turn["rubric"]))
            flags.update(issues=list(dict.fromkeys(issues)), passed=not issues)
    g["passed"] = all(t["passed"] for t in g["turns"])
    g["issues"] = list(dict.fromkeys(i for t in g["turns"] for i in t["issues"]))
    del g["feedback"]
    return g


def gates(items):
    previous = prior.contract()
    old = [c for part in prior.split() for c in part]
    for field in ("group", "id"):
        require(
            not {c[field] for c in old}.intersection(c[field] for c in items),
            "Overlapping panel " + field,
        )

    def prompts(cc):
        return {" ".join(c["turns"][0]["prompt"].casefold().split()) for c in cc}

    require(not prompts(old) & prompts(items), "Reused opening request")
    require(len(items) == len({c["id"] for c in items}) == 208, "Invalid panel")
    grid = defaultdict(set)
    turns = probes = money_count = 0
    for c in items:
        grid[c["group"]].add((c["side"], c["render"]))
        clean = lab.agent.replay(c)
        g = grade(c, clean)
        require(g["passed"], f"Reference failure {c['id']} {g['issues']}")
        for t, a in zip(c["turns"], clean["turns"], strict=True):
            turns += 1
            a["evidence"].reverse()
            if "total_cents" in t.get("rubric", {}):
                r = t["rubric"]
                money_count += 1
                total, limit = r["total_cents"], r["limit_cents"]
                fits = total < limit if r["strict"] else total <= limit
                decision = "Yes" if fits else "No"
                bad = "No" if fits else "Yes"
                for text in (
                    f"{bad}. The total is {policy.usd(total)}.",
                    f"{decision}. The total is {policy.usd(total + 1)}.",
                    f"{decision}. The total is not {policy.usd(total)}.",
                    f"The total is {policy.usd(total)}.",
                ):
                    require(
                        bool(money.issues(text, r)),
                        f"Money mutation accepted {c['id']} {text}",
                    )
                    probes += 1
        require(grade(c, clean)["passed"], "Evidence order regression")
    require(
        len(grid) == 52
        and all(g == {(0, 0), (0, 1), (1, 0), (1, 1)} for g in grid.values())
        and money_count == 96,
        "Incomplete grid",
    )
    return {
        "prior": lab.digest(previous),
        "groups": len(grid),
        "cases": len(items),
        "reference_turns": turns,
        "money_checks": money_count,
        "mutations": probes,
    }


def contract(items):
    return {
        **lab.contract("precision", items, live()),
        "gates": gates(items),
        "code": {
            p.name: lab.g.digest(p.read_bytes())
            for p in [Path(m.__file__) for m in (calc, money, policy, prior)]
            + [Path(__file__), DATA / "protocol.md"]
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--jobs", type=int, choices=range(1, 33), default=24)
    args = parser.parse_args()
    items = panel()
    lock = contract(items)
    print(lock["gates"], lab.digest(lock), flush=True)
    if args.execute:
        if not args.root:
            parser.error("Specify a private ledger directory")
        with lab.opened(args.root) as active:
            lab.freeze(args.root / "pr-contract.json", lock)
            prior.Trial(active.path).race("prEval", items, live(), 3, args.jobs)


if __name__ == "__main__":
    os.umask(0o077)
    main()
