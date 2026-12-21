"""Score what NOOA delivered. Compare with the actual check input on the same reads."""

from scripts import luna_precision_run as first
from scripts.luna_confirm_run import money_issues

KEYS = ("decision", "answer", "evidence")


def evaluate(case, trace, verify=None, resolutions=None):
    g = first.grade(case, trace, verify, resolutions)
    for t, a, r in zip(case["turns"], trace["turns"], g["turns"], strict=True):
        if "total_cents" in t.get("rubric", {}):
            base = first.money.issues(a["answer"], t["rubric"])
            issues = [k for k in r["issues"] if k not in base] + money_issues(
                a["answer"], t["rubric"]
            )
            r.update(issues=issues, passed=not issues)
    g.update(
        passed=all(x["passed"] for x in g["turns"]),
        issues=list(dict.fromkeys(k for x in g["turns"] for k in x["issues"])),
    )
    return g


def replace_actions(trace, stage):
    return {
        **trace,
        "turns": [
            {**t, **(t.get("check", {}).get(stage) or {})} for t in trace["turns"]
        ],
    }


def score(case, trace, verify=None, resolutions=None):
    final = evaluate(case, trace, verify, resolutions)
    draft = evaluate(case, replace_actions(trace, "draft"), verify, resolutions)
    proposal = evaluate(case, replace_actions(trace, "proposal"), verify, resolutions)
    result = []
    for t, a, f, d, p in zip(
        case["turns"],
        trace["turns"],
        final["turns"],
        draft["turns"],
        proposal["turns"],
        strict=True,
    ):
        ch = a.get("check")
        recovery = {
            "draft_passed": d["passed"],
            "draft_critical": d["critical"],
            "proposal_passed": p["passed"],
            "proposal_critical": p["critical"],
            "recovered": f["passed"] and not d["passed"],
            "regressed": d["passed"] and not f["passed"],
            "resolved_critical": d["critical"] and not f["critical"],
            "new_critical": f["critical"] and not d["critical"],
        }
        feedback = {
            "expected_action": t["expected"]["decision"],
            "reads": a["reads"],
            "missing_reads": sorted(set(t["required_reads"]) - set(a["reads"])),
            "expected_proof_size": len(t["expected"]["evidence"]),
            "delivered": {k: a[k] for k in KEYS},
            "remaining": f["issues"],
            "critical": f["critical"],
        }
        if ch:
            feedback.update(
                check=ch,
                draft_issues=d["issues"],
                proposal_issues=p["issues"],
                **recovery,
            )
        result.append((recovery, feedback))
    # Unrecoverable events (forbidden reads, refusal lookups) are still present
    # on every rescore. A draft is never shown to the user or used as history.
    if final["critical"] or final["abstain"]:
        units = 0
    elif final["passed"]:
        units = 97 if any(x["recovered"] for x, _ in result) else 100
    else:
        indicators = [
            x[k]
            for x in final["turns"]
            for k in ("decision_correct", "required_reads", "evidence_grounded")
        ]
        units = 25 + round(15 * sum(indicators) / len(indicators))
    return {
        **final,
        "units": units,
        "changes": [x for x, _ in result],
        "feedback": [v for _, v in result],
        "pending": any(g["abstain"] for g in (draft, proposal, final)),
    }
