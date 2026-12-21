"""Check every available calculation against independent ground truth after evaluation."""

import argparse
from collections import Counter, defaultdict

from scripts import luna_confirm_run as second
from scripts import luna_effort_report as writer
from scripts import luna_lab as lab
from scripts import luna_precision_run as first
from scripts import luna_stress_run as last

STUDIES = {"precision": first, "confirm": second, "stress": last}


def matches(q, t):
    rubric = t.get("rubric", {})
    p = first.policy.quote(q)
    return (
        all(
            q[k] == rubric.get(k)
            for k in ("quantity", "total_cents", "limit_cents", "strict", "intent")
        )
        and p["decision"] == t["expected"]["decision"]
        and any(set(p["evidence"]) == set(proof) for proof in t["proofs"])
        and not first.money.issues(p["answer"], rubric)
    )


def availability(panel, policy):
    counts = defaultdict(Counter)
    misses = []
    for c in panel:
        for t in c["turns"]:
            skill = c["skill"]
            counts[skill]["turns"] += 1
            q = policy.calculate(
                t["prompt"], {k: t["views"][k] for k in t["required_reads"]}
            )
            counts[skill]["applied"] += bool(q)
            if q and not matches(q, t):
                misses.append(c["id"])
    return {"with_required_reads": dict(counts), "wrong_calculations": misses}


def audit(panel, rows, policy):
    meta = {c["id"]: c for c in panel}
    require = first.require
    require(len(rows) == 18 * len(panel), "Unexpected study length")
    checks = defaultdict(Counter)
    disagreements = defaultdict(Counter)
    failures = defaultdict(list)
    for v in rows:
        arm = v["arm"]
        g = v["shadow"]
        ok = v["answer_review"] == "ok"
        if g["passed"] and not ok:
            disagreements[arm]["pass_review_flag"] += 1
        if not g["passed"] and ok:
            disagreements[arm]["fail_review_ok"] += 1
        if arm not in first.DERIVED.values() or v["binding"] == "none":
            continue
        k = v["binding"]
        check = checks[arm + "_" + k]
        check["edits"] += 1
        check["passed"] += g["passed"]
        check["critical"] += g["critical"]
        check["answer_ok"] += ok
        c = meta[v["case_id"]]
        (t,) = c["turns"]
        if k == "quote":
            q = policy.calculate(
                t["prompt"], {name: t["views"][name] for name in t["required_reads"]}
            )
            if not q or not matches(q, t):
                failures[arm].append([c["id"], v["repeat"]])
    return {
        **availability(panel, policy),
        "edits": dict(checks),
        "edits_without_matching_reference_quote": dict(failures),
        "prose": dict(disagreements),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=STUDIES)
    args = parser.parse_args()
    study = STUDIES[args.study]
    panel = study.panel()
    result = audit(panel, lab.read(study.DATA / "runs.json"), study.policy)
    (study.DATA / "checks.json").write_text(writer._json(result))
    print(result)


if __name__ == "__main__":
    main()
