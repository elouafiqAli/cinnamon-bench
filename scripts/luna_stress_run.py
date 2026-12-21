"""Final, disjoint pricing challenge. Reuse exactly the second scoring procedure."""

import argparse
import json
import os
from pathlib import Path

from scripts import luna_confirm_run as prev
from scripts import luna_lab as lab
from scripts import luna_stress_policy as policy

DATA = prev.DATA.parent / "luna-stress"
grade = prev.grade


def panel():
    items = []
    for name in ("stock", "posted"):
        for line in (DATA / f"{name}.jsonl").read_bytes().splitlines():
            c = json.loads(line, object_pairs_hook=lab.cases.unique_fields)
            items.append({**c, "id": "st-" + c["id"]})
    return items


def contract(items):
    earlier = prev.panel()

    def prompts(cases):
        return {" ".join(c["turns"][0]["prompt"].lower().split()) for c in cases}

    prev.require(not prompts(items) & prompts(earlier), "Overlapping prompts")
    prev.require(
        not {c["group"] for c in items} & {c["group"] for c in earlier}, "Group overlap"
    )
    lock = prev.contract(items)
    return {
        **lock,
        "panel": "stress",
        "earlier_cases": lab.digest(earlier),
        "additional_code": {
            p.name: lab.g.digest(p.read_bytes())
            for p in (Path(__file__), Path(policy.__file__), DATA / "protocol.md")
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 25), default=12)
    args = parser.parse_args()
    cases = panel()
    lock = contract(cases)
    print("Varied wording", len(cases), lab.digest(lock), flush=True)
    if args.execute:
        if not args.root:
            parser.error("Supply private directory")
        with lab.opened(args.root) as active:
            lab.freeze(args.root / "pr-contract.json", lock)
            prev.first.prior.Trial(active.path).race(
                "prEval", cases, prev.first.live(), 3, args.jobs
            )


if __name__ == "__main__":
    os.umask(0o077)
    main()
