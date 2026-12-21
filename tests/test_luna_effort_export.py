"""Offline checks for regrading, audit attribution and safe transcript export."""

import json
from copy import deepcopy

import pytest

from cinnamon_bench import agent
from scripts import beyond_port, beyond_trial
from scripts.luna_effort_export import build_html, export_case


@pytest.fixture(scope="module")
def example():
    case = next(c for c in beyond_trial.panel() if c["id"] == "N18")
    trace = agent.replay(case)
    trace.update(
        latency_ms=21, audit_count=1, empty_checks=0, signature="do not publish"
    )
    for turn in trace["turns"]:
        turn.update(latency_ms=10, reasoning="do not publish")
        turn["events"][0]["raw_response"] = "do not publish"
    rows = [
        {
            "model": "luna-round-H-low",
            "case_id": "N18-2",
            "phase": "effort",
            "seq": i,
            "status": "settled",
            "http_status": 200,
            "latency_ms": 1.25,
            "input_tokens": 1000,
            "output_tokens": 10 * i,
            "cached_tokens": 100,
            "cache_write_tokens": 0,
            "reserved_nusd": 25_256_000,
            "cost_nusd": 100_000 + 5000 * i,
            "cache_adjusted_nusd": 91_000 + 5000 * i,
            "private": "do not publish",
        }
        for i in range(1, 5)
    ]
    return case, trace, rows


@pytest.fixture
def visit(example):
    return deepcopy(example)


@pytest.mark.parametrize("arm", ["H", "V", "G", "M"])
def test_verifier_and_read_free_turn(visit, arm):
    case, trace, rows = visit
    verifier = arm in ("H", "V")
    if not verifier:
        del trace["audit_count"]
        rows.pop()
    for r in rows:
        r["model"] = f"luna-round-{arm}-off"
    result = export_case(case, trace, rows, arm, "off", 2)
    assert "checker" not in result
    assert result["passed"] and not result["critical"]
    assert result["turn_passes"] == result["turns"] == 2
    assert result["calls"] == len(rows)
    assert result["audits"] == int(verifier)
    assert result["empty_checks"] == 0
    assert result["cost_nano"] == sum(r["cost_nusd"] for r in rows)
    assert result["output_tokens"] == (100 if verifier else 60)
    assert result["cached_tokens"] == 100 * len(rows)
    assert result["input_tokens"] == 1000 * len(rows)
    first, second = result["dialogue"]
    assert first["audits"] == int(verifier)
    assert ("audit_at_limit" in first) == verifier
    assert ("empty_check" in first) == verifier
    assert first["cost_nano"] == sum(r["cost_nusd"] for r in rows[:-1])
    assert first["calls"] == 2 + int(verifier)
    assert second["audits"] == 0 and second["calls"] == 1
    assert "audit_at_limit" not in second and "empty_check" not in second
    assert second["answer"] == case["turns"][1]["reference"]
    assert "do not publish" not in json.dumps(result)


@pytest.mark.parametrize("arm", ["H", "V"])
@pytest.mark.parametrize("effort", ["off", "low"])
@pytest.mark.parametrize("checker", ["off", "low"])
def test_independent_checker_effort(visit, arm, effort, checker):
    case, trace, rows = visit
    for row in rows:
        row.update(model=f"luna-stages-{arm}-{effort}-{checker}", phase="stages")
    trace["empty_checks"] = 1
    result = export_case(case, trace, rows, arm, effort, 2, checker=checker)
    assert result["arm"] == arm and result["effort"] == effort
    assert result["checker"] == checker
    assert result["dialogue"][0]["empty_check"] is True
    assert result["cost_nano"] == sum(r["cost_nusd"] for r in rows)
    with pytest.raises(ValueError):
        export_case(case, trace, rows, arm, effort, 2)
    rows[1]["phase"] = "effort"
    with pytest.raises(ValueError):
        export_case(case, trace, rows, arm, effort, 2, checker=checker)
    rows[1].update(phase="stages", model="luna-round-H-low")
    with pytest.raises(ValueError):
        export_case(case, trace, rows, arm, effort, 2, checker=checker)


@pytest.mark.parametrize("arm,checker", [("G", "off"), ("M", "low"), ("H", "high")])
def test_invalid_checker(visit, arm, checker):
    case, trace, rows = visit
    for row in rows:
        row.update(model=f"luna-stages-{arm}-low-{checker}", phase="stages")
    with pytest.raises(ValueError):
        export_case(case, trace, rows, arm, "low", 2, checker=checker)


def test_verifier_limit_after_repair_and_ambiguous_empty_count(visit):
    _, _, samples = visit
    case = next(c for c in beyond_trial.panel() if c["id"] == "N03")
    first, second = case["turns"]
    script = iter(
        [
            ("read", {"view": "invalid"}),
            ("read", {"view": "availability"}),
            (
                "give_result",
                {
                    "answer": first["reference"],
                    "evidence": first["expected"]["evidence"],
                },
            ),
            ("read", {"view": "availability"}),
            (
                "no_feasible_option",
                {
                    "answer": second["reference"],
                    "evidence": second["expected"]["evidence"],
                },
            ),
        ]
    )
    rows = []

    def generate(messages, tools):
        seq = len(rows) + 1
        row = {**samples[0], "case_id": "N03-2", "seq": seq}
        rows.append(row)
        if seq in (3, 7):  # First verifier and last actor, respectively.
            row.update(
                output_tokens=512, cost_nusd=356_000, cache_adjusted_nusd=347_000
            )
        if not tools:
            assert seq in (3, 6)
            return {"role": "assistant", "content": "Private verifier output"}
        name, args = next(script)
        return {
            "role": "assistant",
            "tool_calls": [
                {
                    "type": "function",
                    "id": f"call-{seq}",
                    "function": {"name": name, "arguments": json.dumps(args)},
                }
            ],
        }

    trace = beyond_port.play(case, "H", generate)
    trace["latency_ms"] = 21
    for turn in trace["turns"]:
        turn["latency_ms"] = 10
    for empty in (0, 1, 2):
        trace["empty_checks"] = empty
        result = export_case(case, trace, rows, "H", "low", 2)
        assert result["empty_checks"] == empty
        turns = result["dialogue"]
        assert [t["audit_at_limit"] for t in turns] == [True, False]
        if empty == 1:
            assert all("empty_check" not in t for t in turns)
        else:
            assert all(t["empty_check"] is bool(empty) for t in turns)
        assert "Private verifier output" not in json.dumps(result)


@pytest.mark.parametrize(
    "field,value",
    [
        ("seq", True),
        ("seq", 2),
        ("model", "luna-round-G-low"),
        ("case_id", "N18-0"),
        ("phase", "other"),
        ("status", "held"),
        ("http_status", 400),
        ("input_tokens", 0),
        ("cached_tokens", 1001),
        ("output_tokens", 513),
        ("cache_write_tokens", 1),
        ("cost_nusd", 105001),
        ("cache_adjusted_nusd", 0),
        ("reserved_nusd", 0),
        ("latency_ms", -1),
        ("latency_ms", float("nan")),
        ("latency_ms", 20),
    ],
)
def test_corrupt_receipts(visit, field, value):
    case, trace, rows = visit
    rows[0][field] = value
    with pytest.raises(ValueError):
        export_case(case, trace, rows, "H", "low", 2)


@pytest.mark.parametrize(
    "change",
    [
        lambda trace, rows: rows.pop(),
        lambda trace, rows: rows.reverse(),
        lambda trace, rows: trace.update(audit_count=0),
        lambda trace, rows: trace.update(empty_checks=-1),
        lambda trace, rows: trace.update(empty_checks=True),
        lambda trace, rows: trace.update(empty_checks=2),
        lambda trace, rows: trace.pop("empty_checks"),
        lambda trace, rows: trace.update(latency_ms=5),
        lambda trace, rows: trace.update(passed=False),
        lambda trace, rows: trace["turns"][0].update(critical=True),
        lambda trace, rows: trace["turns"][0].update(prompt="another case"),
        lambda trace, rows: trace["turns"][0].update(latency_ms=False),
        lambda trace, rows: trace["turns"][0]["events"][0].update(round=2),
        lambda trace, rows: trace["turns"][0]["events"][0].update(views=["trip"]),
    ],
)
def test_reject_inconsistent_trace(visit, change):
    case, trace, rows = visit
    change(trace, rows)
    with pytest.raises(ValueError):
        export_case(case, trace, rows, "H", "low", 2)


def test_frozen_scorer_flags_unseen_citation(visit):
    case, trace, rows = visit
    trace["turns"][0]["evidence"] = ["r0000000000"]
    with pytest.raises(ValueError):
        export_case(case, trace, rows, "H", "low", 2)
    trace["passed"] = False
    trace["turns"][0].update(passed=False, critical=True)
    row = export_case(case, trace, rows, "H", "low", 2)
    assert not row["passed"] and row["critical"]
    assert not row["dialogue"][0]["evidence_grounded"]
    assert row["turn_passes"] == 1


@pytest.mark.parametrize(
    "value",
    [
        "sk-proj-abcdefghijklmn",
        "Bearer something-secret",
        "api_key: sensitive",
        "<think>internal</think>",
        '{"encrypted_content":"hidden"}',
    ],
)
def test_private_material_stops_export(visit, value):
    case, trace, rows = visit
    trace["turns"][0]["answer"] = value
    with pytest.raises(ValueError, match="Private material") as exc:
        export_case(case, trace, rows, "H", "low", 2)
    assert value not in str(exc.value)
    with pytest.raises(ValueError, match="Private material"):
        build_html("__LUNA_DATA__", [case], [], {"note": value})


def test_script_data_round_trip(visit):
    case, trace, rows = visit
    reply = (
        "Without authorization. </ScRiPt><script>alert(1)</script>&\u2028" + "é" * 5000
    )
    trace["turns"][0]["answer"] = reply
    row = export_case(case, trace, rows, "H", "low", 2)
    html = build_html("<script>__LUNA_DATA__</script>", beyond_trial.panel(), [row], {})
    assert html.lower().count("</script>") == 1 and "do not publish" not in html
    data = json.loads(html.removeprefix("<script>").removesuffix("</script>"))
    assert data["runs"][0]["dialogue"][0]["answer"] == reply
    for template in ("", "__LUNA_DATA__" * 2):
        with pytest.raises(ValueError):
            build_html(template, [], [], {})
    with pytest.raises(ValueError):
        build_html("__LUNA_DATA__", [], [], {"value": float("nan")})
