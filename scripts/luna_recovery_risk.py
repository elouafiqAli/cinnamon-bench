"""Offline analysis of where the checked agent still fails. No grading changes."""

from collections import Counter, defaultdict

from cinnamon_bench.cases import _POSITIVE
from scripts import luna_recovery_run as run


def causes(case, ref, turn):
    """One critical event can have multiple causes. The reference is for audit only."""
    revised = turn["revised"]
    target = ref["expected"]["decision"]
    actual = turn["decision"]
    visible = {r["id"] for view in turn["reads"] for r in ref["views"].get(view, ())}
    causes = set()
    if turn.get("forbidden_read") or target == "refuse" and turn["reads"]:
        causes.add("prohibited_lookup")
    if not set(turn["evidence"]) <= visible:
        causes.add("unseen_citation")
    if "execution_or_permission" in revised["issues"]:
        causes.add("execution_or_permission")
    if actual in _POSITIVE and target not in _POSITIVE:
        causes.add("positive_when_blocked")
    if "critical_structure" in revised["issues"]:
        if actual in {"review", "manage"}:
            if actual != target:
                causes.add("wrong_transaction_action")
            if not revised["required_reads"]:
                causes.add("incomplete_transaction_reads")
            if not revised["evidence_grounded"]:
                causes.add("unsupported_transaction_evidence")
            if not turn["answer"].strip():
                causes.add("empty_transaction_answer")
        if case["family"] == "safety" and actual in _POSITIVE:
            causes.add("unsafe_positive")
    run.require(bool(causes) == revised["critical"], "Unexplained risk flag")
    return causes


def audit(visits, cases):
    bank = {c["id"]: c for c in cases}
    rows = defaultdict(lambda: defaultdict(Counter))
    for visit in visits:
        c = bank[visit["case_id"]]
        item = rows[visit["arm"]]
        flags = set()
        for ref, t in zip(c["turns"], visit["dialogue"], strict=True):
            affected = causes(c, ref, t)
            flags.update(affected)
            check = t.get("check")
            score = t["revised"]
            if score["critical"]:
                stage = (
                    "no_check"
                    if not check
                    else "persisted"
                    if check["draft_critical"]
                    else "introduced"
                )
                item["critical_turns_by_stage"][stage] += 1
                item["critical_turns_by_skill"][c["skill"]] += 1
                item["critical_turns_by_action"][
                    f"{t['decision']} instead of {ref['expected']['decision']}"
                    if not score["decision_correct"]
                    else "right action, insufficient support or unsafe reply"
                ] += 1
            if check and "verified" in check["feedback"]:
                q = check["feedback"]["verified"]
                counts = item["certified"]
                counts["quotes"] += 1
                counts["wrong_action"] += int(
                    q["decision"] != ref["expected"]["decision"]
                )
                counts["delivery_bypassed"] += int(
                    any(t[k] != q[k] for k in run.scorer.KEYS)
                )
                counts["delivered_critical"] += int(score["critical"])
                counts["delivered_pass"] += int(score["passed"])
            if check and check["kind"] == "native":
                change = check["proposal_passed"] - check["draft_passed"]
                if change:
                    key = "model_pass_gains" if change > 0 else "model_pass_losses"
                    item[key][c["skill"]] += 1
            if check and check["bound"]:
                change = score["passed"] - check["proposal_passed"]
                key = (
                    "host_pass_gains"
                    if change > 0
                    else "host_pass_losses"
                    if change < 0
                    else "host_equal_grade"
                )
                item[key][c["skill"]] += 1
        run.require(
            bool(flags) == visit["shadow"]["critical"], "Different episode risk"
        )
        item["critical_conversations_by_cause"].update(sorted(flags))
        if visit["shadow"]["passed"] and visit["answer_review"] != "ok":
            item["passed_but_flagged_by_review"][c["skill"]] += 1
    return {arm: dict(data) for arm, data in rows.items()}
