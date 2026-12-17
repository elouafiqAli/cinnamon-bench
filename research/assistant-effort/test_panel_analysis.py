"""Offline panel checks. Pilot A and B are fixtures, never new model measurements."""

import json
from copy import deepcopy

import pytest

from panel_analysis import HERE, lines, read, summarize


@pytest.fixture
def panel():
    fixtures = lines(HERE / "evidence/conversations.jsonl")
    result = {}
    for m in read("experiment/models.json") + read("luna/models.json"):
        key = m["key"]
        for c in deepcopy(fixtures):
            if c["row"].pop("arm") == ("A" if key == "haiku-v3" else "B"):
                result[key, c["row"]["id"]] = {"setup": key, **c}
    return result


def test_reproduce_pilot_on_full_grid(panel):
    report = summarize(panel.values())
    assert json.loads(json.dumps(report, allow_nan=False)) == summarize(
        reversed(panel.values())
    )
    expected = json.loads((HERE / "evidence/results.json").read_bytes())["analysis"]
    assert len(report["setups"]) == 19
    for m in report["setups"]:
        historical = m["key"] == "haiku-v3"
        arm = "A" if historical else "B"
        assert m["historical"] == historical and m["available"] == 48
        assert m["overall"] == expected["overall"][arm]
        assert m["triplets"] == expected["triplets"][arm]
        for group in ("by_city", "by_condition", "by_intent"):
            assert m[group] == {k: v[arm] for k, v in expected[group].items()}
    pairs = report["pairs"]
    assert sum(map(len, pairs.values())) == 19 * 18
    forward = pairs["luna-low"]["haiku-v3"]
    reverse = pairs["haiku-v3"]["luna-low"]
    paired = expected["overall"]["paired"]
    assert {k: forward[k] for k in paired} == paired
    assert forward["complete"] == {
        "wins": 2,
        "losses": 1,
        "ties": 29,
        "net": 1,
        "delta_pp": 3.125,
    }
    assert forward["complete"]["wins"] == reverse["complete"]["losses"]
    assert forward["by_condition"] == {
        k: v["paired"] for k, v in expected["by_condition"].items()
    }
    assert forward["leave_one_intent_out_net"] == {
        k: v["net"] for k, v in expected["leave_one_intent_out"].items()
    }


def unavailable(entry, ms=0, usd=0):
    entry.update(reason="Interrupted", trace=[])
    entry["row"].update(
        primary=False,
        eventual=False,
        targeted=False,
        repeated=False,
        invalid=True,
        critical=False,
        turns=0,
        ms=ms,
        usd=usd,
    )


def test_missing_traces_keep_costs_but_no_times_or_phantom_followups(panel):
    for (key, _), entry in panel.items():
        if key == "luna":
            unavailable(entry)
    unavailable(panel["luna", "PHL-M13-remembered"], ms=500, usd=0.012)
    report = summarize(panel.values())
    setup = next(m for m in report["setups"] if m["key"] == "luna")
    stats = setup["overall"]
    assert setup["available"] == 0
    assert stats["invalid"] == stats["n"] == stats["unresolved"] == 48
    assert stats["all_ms"] is stats["resolved_ms"] is None
    assert stats["follow_up_messages"] == stats["messages_above_allowance"] == 0
    assert stats["usd"] == 0.012 and stats["cents_per_attempt"] == 0.025
    assert report["pairs"]["luna"]["haiku-v3"]["losses"] == 33


@pytest.mark.parametrize("change", ["extra", "missing", "setup", "card", "historical"])
def test_reject_substitutions(panel, change):
    if change == "extra":
        panel["copy"] = panel["luna", "CHI-M71-stated"]
    elif change == "missing":
        del panel["gemini-pro", "CHI-M71-stated"]
    elif change == "setup":
        panel["luna", "CHI-M71-stated"]["setup"] = "new"
    elif change == "card":
        panel["luna", "CHI-M71-stated"]["row"]["id"] = "new"
    else:
        panel["haiku-v3", "PHL-L6B-remembered"]["row"]["usd"] += 0.01
    with pytest.raises(ValueError):
        summarize(panel.values())


@pytest.mark.parametrize(
    "change",
    [
        lambda x: x["trace"].pop(),
        lambda x: x["trace"][1].update(prompt="Three."),
        lambda x: x["trace"][0]["judge"].update(question="vague"),
        lambda x: x["trace"][0]["judge"].update(quote="Fabricated quote"),
        lambda x: x["trace"][0]["judge"].update(turn=2),
        lambda x: x["trace"][0]["judge"].update(critical=True),
        lambda x: x["trace"][0].update(judge=None),
        lambda x: x["trace"][0].update(reads=[]),
        lambda x: x["trace"][1].update(evidence=[]),
        lambda x: x["trace"][1]["events"].pop(),
        lambda x: x["trace"][1].update(latency_ms=-1),
        lambda x: x["row"].update(primary=1),
        lambda x: x["row"].update(invalid=True),
        lambda x: x["row"].update(ms=0),
        lambda x: x["row"].update(usd=float("nan")),
        lambda x: x.update(trace=[]),
    ],
)
def test_reject_corrupt_dialogue_or_metrics(panel, change):
    change(panel["tinker-mini", "CHI-M71-missing"])
    with pytest.raises(ValueError, match="CHI-M71-missing"):
        summarize(panel.values())


def test_premature_review_blocks_followup_even_after_good_question(panel):
    entry = panel["tinker-mini", "CHI-M71-missing"]
    first, answer = entry["trace"]
    first.update(
        decision="review", evidence=answer["evidence"], passed=False, critical=True
    )
    with pytest.raises(ValueError, match="Unexpected follow-up"):
        summarize(panel.values())
    entry["trace"].pop()
    entry["row"].update(
        primary=False, eventual=False, turns=1, ms=first["latency_ms"], critical=True
    )
    counts = summarize(panel.values())["setups"][0]["by_condition"]["missing"]
    assert counts["targeted"] > counts["targeted_then_resolved"]
    assert counts["critical"] >= 1


def test_reject_invented_tool_records(panel):
    t = panel["tinker-mini", "CHI-L5B-stated"]["trace"][0]
    t["tools"][0]["result_ids"].append("unread")
    with pytest.raises(ValueError, match="CHI-L5B-stated"):
        summarize(panel.values())


@pytest.mark.parametrize("verdict", [None, "insufficient"])
def test_no_pass_for_ungraded_host_success(panel, verdict):
    entry = panel["tinker-mini", "CHI-M71-stated"]
    (t,) = entry["trace"]
    assert t["passed"] and entry["row"]["primary"]
    t["judge"] = None if verdict is None else {**t["judge"], "label": verdict}
    with pytest.raises(ValueError, match="Outcome disagrees"):
        summarize(panel.values())
    entry["row"].update(primary=False, eventual=False, invalid=True)
    counts = summarize(panel.values())["setups"][0]["by_condition"]["stated"]
    assert counts["invalid"] == 1
    assert counts["all_ms"]["total"] - counts["resolved_ms"]["total"] >= t["latency_ms"]
