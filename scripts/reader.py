"""Rescore the public trials and build a small overview and cost planner offline."""

import argparse
import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cinnamon_bench.cases import panel, score
from cinnamon_bench.local_agent import grade
from scripts.analyze_experiment import passed
from scripts.run_experiment import stages

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/data"
SUMMARY = ROOT / "docs/assets/overview.json"


def read(name):
    return json.loads((DATA / name).read_bytes())


def verify(case, row):
    if case["suite"] == "local":
        checks = [grade(q, t) for q, t in zip(case["turns"], row["turns"], strict=True)]
    else:
        checks = score(case, row, published=True)["turns"]
    if any(
        t[k] != expected[k]
        for t, expected in zip(row["turns"], checks, strict=True)
        for k in ("passed", "critical")
    ) or row["passed"] != all(t["passed"] for t in checks):
        raise ValueError(f"Grade mismatch for {row['model']} {case['id']}")


def measure(rows):
    return {
        "tasks": len(rows),
        "passed": sum(passed(row) for row in rows),
        "ms": median(t["latency_ms"] for r in rows for t in r["turns"]),
        "calls": sum(r["calls"] for r in rows),
        "usd": float(sum(Decimal(str(r["cost_usd"])) for r in rows)),
        "cached": float(sum(Decimal(str(r["cache_adjusted_usd"])) for r in rows)),
    }


def breakdown(cases, rows):
    """Save counts and a real example for each drill-down, without the replies."""
    families, depths = defaultdict(list), defaultdict(list)
    for case in cases:
        if case["suite"] == "matched":
            families[case["family"]].append(rows[case["id"]])
        if case["suite"] == "context":
            depths[str(case["depth"])].append(rows[case["id"]])

    def examples(groups):
        values = {}
        for name, group in groups.items():
            failures = [r for r in group if not passed(r)]
            values[name] = {
                "passed": len(group) - len(failures),
                "example": (failures or group)[0]["case_id"],
            }
        return values

    return {"families": examples(families), "interruptions": examples(depths)}


def examples(cases, groups):
    """Project the opening exchanges directly from released turns."""
    sample = {}
    for cid, number, pair in (
        ("CHI-L1B", 3, ("meta-ember", "haiku")),
        ("T42", 1, ("tinker-mini", "gemini-35")),
        ("PHL-M83", 4, ("gemini-35", "ember-v2")),
        ("CHI-M11", 3, ("lightning", "tinker-mini")),
        ("PHL-L4B", 2, ("meta-ember", "haiku")),
        ("T15", 1, ("luna-low", "luna-off")),
    ):
        replies = []
        for key in pair:
            turn = groups[key][cid]["turns"][number - 1]
            if not turn["answer"] or turn["passed"] != (key == pair[0]):
                raise ValueError(f"Review example {cid} for {key}")
            replies.append(
                {
                    "key": key,
                    "task_ms": groups[key][cid]["latency_ms"],
                    "task_usd": groups[key][cid]["cost_usd"],
                    **{k: turn[k] for k in ("answer", "passed", "decision")},
                }
            )
        sample[cid] = {
            "turn": number,
            "prompt": cases[cid]["turns"][number - 1]["prompt"],
            "replies": replies,
        }
    return sample


def build():
    city = read("study.json")
    guided = read("local/cases.json")
    cases = {c["id"]: c for c in list(panel()) + guided}
    groups = defaultdict(dict)
    for r in (
        city["results"]
        + read("local/results.json")
        + read("experiment/results.json")
        + read("luna/results.json")
    ):
        key, cid = r["model"], r["case_id"]
        if cid in groups[key]:
            raise ValueError(f"Duplicate {key} {cid}")
        verify(cases[cid], r)
        groups[key][cid] = r
    configurations = read("experiment/models.json") + read("luna/models.json")
    if (
        len(cases) != 184
        or len(groups) != 19
        or len(configurations) != 19
        or set(groups) != {m["key"] for m in configurations}
    ):
        raise ValueError("Unexpected panel coverage")
    matched = [c for c in city["cases"] if c["suite"] == "matched"]
    subsets = {
        "city": city["cases"],
        "errands": guided,
        "matched": matched,
        **{
            name.lower(): [c for c in matched if c["city"] == name]
            for name in ("Chicago", "Philadelphia")
        },
    }
    phases = {
        name: [c for _, c in subset]
        for name, subset in zip(("probe", "pilot", "full"), stages(), strict=True)
    }
    models = []
    for m in configurations:
        key = m["key"]
        rows = groups[key]
        if rows.keys() != cases.keys():
            raise ValueError(f"Missing tasks for {key}")
        metrics = {
            k: measure([rows[c["id"]] for c in group]) for k, group in subsets.items()
        }
        if m["profile"] == "revised":
            metrics["plan"] = {
                k: measure([rows[c["id"]] for c in group])
                for k, group in phases.items()
            }
        models.append(
            {
                **{k: m[k] for k in ("key", "name", "effort", "prompt", "provider")},
                **metrics,
                **breakdown(city["cases"], rows),
            }
        )
    return {
        "models": models,
        "examples": examples(cases, groups),
        "modelCount": len({m["model_id"] for m in configurations}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="fail on a stale website summary"
    )
    parser.add_argument(
        "--write", action="store_true", help="update the website summary"
    )
    parser.add_argument(
        "--estimate",
        metavar="KEY",
        nargs="+",
        help="list price for one or more revised model keys, or all",
    )
    args = parser.parse_args()
    data = build()
    raw = (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    if args.check and SUMMARY.read_bytes() != raw:
        raise SystemExit("Stale website summary")
    if args.write:
        SUMMARY.write_bytes(raw)
    if args.estimate:
        plans = {m["key"]: m["plan"] for m in data["models"] if "plan" in m}
        selected = list(plans) if args.estimate == ["all"] else args.estimate
        if len(selected) != len(set(selected)) or set(selected) - plans.keys():
            parser.error("Choose distinct keys from " + ", ".join(plans))
        for stage in ("probe", "pilot", "full"):
            rows = [plans[key][stage] for key in selected]
            print(
                f"{stage}  {sum(r['tasks'] for r in rows)} conversations  {sum(r['calls'] for r in rows)} calls  {sum(r['usd'] for r in rows) * 100:,.4f}¢"
            )
    else:
        print("Verified 19 configurations, 3496 complete conversations and 9595 turns.")


if __name__ == "__main__":
    main()
