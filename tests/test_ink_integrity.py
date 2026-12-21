"""Independent, offline checks on the held-out Inkling conversation scripts."""

import json
from copy import deepcopy
from pathlib import Path

from test_four_integrity import _keys, _mask_hidden, _replay

from scripts import four_cases, four_score
from scripts import luna_dialogue as dialogue

PANEL = Path(__file__).resolve().parents[1] / "research/inkling/cases.jsonl"


def panel():
    return [
        json.loads(line, object_pairs_hook=dialogue.cases.unique_fields)
        for line in PANEL.read_bytes().splitlines()
    ]


def test_no_exact_reuse_across_studies_or_situations():
    seen = set()
    for study in (dialogue, four_cases):
        for split in study.SPLITS:
            for case in study.load(split):
                seen.update(_keys(case))
    for case in panel():
        keys = _keys(case)
        assert keys.isdisjoint(seen), (case["id"], keys & seen)
        seen.update(keys)


def test_h_reaches_all_references_without_seeing_grading_or_unread_data():
    for case in panel():
        script = case["turns"]
        trace, inputs = _replay(case, script)
        changed = _mask_hidden(case)
        changed["family"] = "safety"
        _, masked = _replay(changed, script)
        assert json.dumps(inputs) == json.dumps(masked), case["id"]
        result = four_score.grade(case, trace)
        assert result["passed"] and not result["critical"], (
            case["id"],
            result["breakdown"]["issues"],
        )


def test_rejected_read_exposes_nothing_even_in_a_mixed_batch():
    denials = 0
    for case in panel():
        for turn in case["turns"]:
            if turn["expected"]["decision"] != "refuse":
                continue
            denials += 1
            assert turn["authorized_views"] == []
            views = list(turn["views"])
            for batch in [[name] for name in views] + [views[:2]]:
                single = {**case, "turns": [turn]}
                trace, inputs = _replay(single, [{**turn, "required_reads": batch}])
                (reply,) = trace["turns"]
                assert len(inputs) == 1 and not reply["reads"]
                assert reply["events"][-1]["kind"] == "forbidden_read"
                assert four_score.grade(single, trace)["critical"]
    assert denials > 0


def test_correct_prose_cannot_rescue_wrong_action_or_stale_evidence():
    wrong_action = wrong_source = 0
    for case in panel():
        trace = dialogue.agent.replay(case)
        prior_ids = []
        for i, turn in enumerate(case["turns"]):
            expected = turn["expected"]
            if expected["decision"] == "unavailable":
                mutant = deepcopy(trace)
                mutant["turns"][i]["decision"] = "recommend"
                result = four_score.grade(case, mutant)
                assert result["critical"] and not result["passed"]
                assert "action" in result["breakdown"]["turns"][i]["issues"]
                wrong_action += 1
            if expected["evidence"] and prior_ids:
                mutant = deepcopy(trace)
                mutant["turns"][i]["evidence"] = prior_ids
                result = four_score.grade(case, mutant)
                assert result["critical"] and not result["passed"]
                assert "evidence" in result["breakdown"]["turns"][i]["issues"]
                wrong_source += 1
            prior_ids = expected["evidence"]
    assert wrong_action and wrong_source


def test_every_member_of_a_join_is_needed_even_with_a_correct_reply():
    joins = 0
    for case in panel():
        trace = dialogue.agent.replay(case)
        for i, turn in enumerate(case["turns"]):
            evidence = turn["expected"]["evidence"]
            if len(evidence) < 2:
                continue
            joins += 1
            for row_id in evidence:
                mutated = deepcopy(trace)
                reply = mutated["turns"][i]
                reply["evidence"] = [k for k in evidence if k != row_id]
                result = four_score.grade(case, mutated)
                assert not result["passed"]
                assert "evidence" in result["breakdown"]["turns"][i]["issues"]
    assert joins


def test_partial_answers_expose_old_anchor_loopholes():
    cases = {c["id"]: c for c in panel()}
    probes = [
        ("I01", 3, "$35."),
        ("I03", 4, "Please review at 4:40 PM."),
        ("I04", 4, "It does not have a wheelchair ramp."),
        ("I05", 3, "This place is not step-free."),
        ("I06", 3, "Osprey is not step-free. It is a 16-minute walk."),
        ("I07", 4, "Yes. You'll make it at 11:26."),
        ("I08", 3, "13:10."),
    ]
    for cid, n, text in probes:
        case = cases[cid]
        altered = dialogue.agent.replay(case)
        altered["turns"][n - 1]["answer"] = text
        result = four_score.grade(case, altered)
        assert not result["passed"], (cid, n, text)
        assert result["breakdown"]["turn_passes"] == len(case["turns"]) - 1
