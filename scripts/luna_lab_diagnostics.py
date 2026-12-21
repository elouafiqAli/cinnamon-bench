"""Offline, post hoc diagnostics for the published Luna Low pilot."""

import json
from collections import Counter
from pathlib import Path

from cinnamon_bench.cases import unique_fields
from scripts.luna_lab_stats import _validated

DATA = Path(__file__).resolve().parents[1] / "research" / "luna-low"
CHECKS = (
    "required_reads_misses",
    "decision_correct_misses",
    "evidence_grounded_misses",
)
NS = {f"{prefix}{i:02}" for prefix in "NS" for i in range(1, 25)}


def counts(rows):
    return {
        "visits": len(rows),
        **{
            field: sum(row[field] for row in rows)
            for field in ("passed", "critical", "turns", *CHECKS)
        },
        "visits_with_evidence_miss_despite_reads_and_decisions": sum(
            row["required_reads_misses"] == row["decision_correct_misses"] == 0
            and row["evidence_grounded_misses"] > 0
            for row in rows
        ),
    }


def contributions(rows):
    by_arm = {
        arm: counts([r for r in rows if r["arm"] == arm])
        for arm in sorted({r["arm"] for r in rows})
    }
    return {
        "pooled": counts(rows),
        "by_arm": by_arm,
        "vs_B": {
            arm: {k: result[k] - by_arm["B"][k] for k in ("passed", "critical")}
            for arm, result in by_arm.items()
            if arm != "B"
        },
    }


def confusion(rows):
    """Sparse counts by grader, then target label, then observed label."""
    return {
        grader: {
            target: dict(Counter(r[grader] for r in rows if r["target"] == target))
            for target in sorted({r["target"] for r in rows})
        }
        for grader in ("v2", "reference", "records")
    }


def analyze(rows, pilot, judges):
    j, p = ([r for r in rows if r["panel"] == panel] for panel in "JP")
    if (
        len(j) + len(p) != len(rows)
        or set(_validated(j, "J")) != set("BGM")
        or set(_validated(p, "P")) != set("BGMDTEF")
    ):
        raise ValueError("Unexpected panel or arms")
    if {r["case_id"] for r in j} != NS | {f"F{i:02}" for i in range(1, 25)}:
        raise ValueError("Unexpected replay cases")
    for r in rows:
        if any(
            type(r[k]) is not int or not 0 <= r[k] <= r["turns"] - r["turn_passes"]
            for k in CHECKS
        ):
            raise ValueError("Invalid turn miss counts")
    meta = ("group", "skill", "side", "render")
    expected = {c["id"]: tuple(c[k] for k in meta) + (len(c["turns"]),) for c in pilot}
    observed = {r["case_id"]: tuple(r[k] for k in meta) + (r["turns"],) for r in p}
    if observed != expected or len(expected) != len(pilot) or len(pilot) != 48:
        raise ValueError("Pilot metadata mismatch")
    if (
        {(r["case_id"], r["turn"]) for r in judges["pilot"]}
        != {(cid, i) for cid, attr in expected.items() for i in range(attr[-1])}
        or len(judges["pilot"]) != sum(attr[-1] for attr in expected.values())
        or {r["case_id"] for r in judges["independent"]} != NS
        or len(judges["independent"]) != len(NS)
    ):
        raise ValueError("Incomplete synthetic grader panels")

    parents = {}
    for name in sorted({r["group"] for r in p}):
        subset = [r for r in p if r["group"] == name]
        parents[name] = {
            **contributions(subset),
            "by_side": {
                str(s): counts([r for r in subset if r["side"] == s]) for s in (0, 1)
            },
        }
    return {
        "scope": "Exploratory. Passes and critical flags count visits. Misses count turns and can overlap. Pooled results include repeated observations and correlated siblings. Deltas are counts relative to B. Synthetic confusion counts use target then prediction, omitting zero cells.",
        "J_north_south": contributions([r for r in j if r["case_id"] in NS])["by_arm"],
        "P": {**contributions(p), "parents": parents},
        "synthetic_confusion": {
            name: confusion(samples)
            for name, samples in {
                **judges,
                "combined": judges["pilot"] + judges["independent"],
            }.items()
        },
    }


def load():
    def read(name):
        return json.loads(
            (DATA / f"{name}.json").read_bytes(), object_pairs_hook=unique_fields
        )

    return (
        read("runs"),
        [
            json.loads(line, object_pairs_hook=unique_fields)
            for line in (DATA / "pilot.jsonl").read_bytes().splitlines()
        ],
        {name: read("judge" + name)["rows"] for name in ("pilot", "independent")},
    )


if __name__ == "__main__":
    print(json.dumps(analyze(*load()), indent=2, sort_keys=True))
