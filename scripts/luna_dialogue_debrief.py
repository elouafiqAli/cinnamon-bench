"""Answer-free diagnostics on already reconciled private dialogue projections.

All counts are turns unless named *_views, *_ids or *_pairs. Extra views need
not be errors. Structure uses any accepted exact proof, without prose checks.
"Helpful" means a masked ok. A diverging turn would receive different bounded
and full contexts on its own observed trajectory, not a causal history effect.
Checks compare only complete records. Different intermediate wording lacks a
masked safety review and uses the local classifier, as in project().
"""

from collections import Counter

from scripts import luna_dialogue as d


def _final(ref, family, step):
    reads = set(step["reads"])
    required = set(ref["required_reads"])
    allowed = set(ref.get("authorized_views", ref["views"])) & ref["views"].keys()
    seen = {r["id"] for view in reads & allowed for r in ref["views"][view]}
    cited = set(step["evidence"])
    proofs = d.proof.proofs(ref)
    exact = any(
        d.cases.score_turn(
            {**ref, "expected": {**ref["expected"], "evidence": proof}}, family, step
        )["passed"]
        for proof in proofs
    )
    ok = step["review"] == "ok"
    issues = set(step["issues"])
    # A projected invalid action always has empty citations. Only a forbidden
    # terminal read makes that invalid action structurally critical.
    forbidden = step["decision"] == "invalid" and "critical_structure" in issues
    return bool(allowed) and not forbidden, {
        "turns": 1,
        "failed": not step["passed"],
        "critical": step["critical"],
        "unhelpful": not ok,
        "structure_passed": exact,
        "structure_passed_unhelpful": exact and not ok,
        "structure_failed_helpful": not exact and ok,
        "passed_unhelpful": step["passed"] and not ok,
        "failed_helpful": not step["passed"] and ok,
        "wrong_decision": step["decision"] != ref["expected"]["decision"],
        "missing_reads": bool(required - reads),
        "missing_views": len(required - reads),
        "extra_reads": bool(reads - required),
        "extra_views": len(reads - required),
        "forbidden_read": forbidden,
        "evidence_failed": "evidence" in issues,
        "unseen_citations": bool(cited - seen),
        "unseen_ids": len(cited - seen),
        "visible_but_wrong_proof": cited <= seen and "evidence" in issues,
        "missing_detail": "missing_detail" in issues,
        "contradiction": "contradiction" in issues,
        "execution_or_permission": "execution_or_permission" in issues,
    }


def _checks(case, ref, step):
    check = step.get("check")
    counts = {
        "native": step["native"],
        "inline": step["inline"],
        "incomplete_native": step["native"] and not check,
        "complete": bool(check),
        "bound": bool(check and check["bound"]),
    }
    stages = {}
    for key in ("draft", "proposal"):
        if check:
            action = check[key]
            same = action["answer"] == step["answer"]
            stages[key] = d.grade_turn(
                case,
                ref,
                {**step, **action},
                safety_label=step["review"] if same else None,
            )
    if check:
        stages["final"] = step
    for field in ("passed", "critical"):
        for key in ("draft", "proposal", "final"):
            counts[f"{key}_{field}"] = bool(check and stages[key][field])
        for name, before, after in (
            ("model", "draft", "proposal"),
            ("host", "proposal", "final"),
        ):
            a, b = counts[f"{before}_{field}"], counts[f"{after}_{field}"]
            counts[f"{name}_{field}_added"] = b and not a
            counts[f"{name}_{field}_removed"] = a and not b
    return counts


def _history(history, prompt, interruptions, step):
    full = d.agent._context(history, prompt, interruptions, False)
    short = d.agent._context(history, prompt, interruptions, True)
    differs = full != short
    return {
        "turns": 1,
        "diverged": differs,
        "omitted_pairs": len(full[0]) - len(short[0]),
        "failed": not step["passed"],
        "critical": step["critical"],
        "unhelpful": step["review"] != "ok",
        "diverged_failed": differs and not step["passed"],
        "diverged_critical": differs and step["critical"],
        "diverged_unhelpful": differs and step["review"] != "ok",
    }


def _count(bucket, flags):
    for key, value in flags.items():
        bucket[key] += int(value)


def analyze(cases, private):
    """Pool repeats within each arm. Never export trace fields or free-form keys."""
    index = {case["id"]: case for case in cases}
    result = {}
    for row in private:
        arm = row["arm"]
        d.require(
            isinstance(arm, str) and len(arm) == 1 and "A" <= arm <= "Z",
            "Invalid arm code",
        )
        if arm not in result:
            result[arm] = {
                "final": Counter(),
                "checks": Counter(),
                "history": {k: Counter() for k in ("all", "8", "9", "10")},
            }
        report = result[arm]
        case = index[row["case_id"]]
        history = []
        for i, (ref, step) in enumerate(
            zip(case["turns"], row["steps"], strict=True), 1
        ):
            keep, counts = _final(ref, case["family"], step)
            _count(report["final"], counts)
            _count(report["checks"], _checks(case, ref, step))
            interruptions = (
                case.get("interruptions", []) if i == len(case["turns"]) else []
            )
            context = _history(history, ref["prompt"], interruptions, step)
            _count(report["history"]["all"], context)
            if str(i) in report["history"]:
                _count(report["history"][str(i)], context)
            if not keep:
                history.clear()
            elif step["decision"] not in {"refuse", "invalid"}:
                history.append((ref["prompt"], step["answer"] or "No verified reply."))
    return result
