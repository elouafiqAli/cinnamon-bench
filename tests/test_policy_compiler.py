"""Reproduce the offline diagnosis separately from compilation and inference."""

import json
from collections import Counter

import pytest

from cinnamon_bench import experiment
from scripts import compile_policy, dspy_nooa
from scripts.analyze_experiment import passed
from scripts.diagnose import DATA, inspect_turn, panels
from scripts.run_experiment import fingerprint


def test_historical_targets():
    """Count affected turns, critical flags, tasks and tasks with no other miss."""
    released = json.loads((DATA / "experiment/results.json").read_bytes())
    runs = {(r["model"], r["case_id"]): r for r in released}
    targets = {
        ("Guided", "ember-v2"): (6, 0, 6, 6),
        ("City", "luna-off"): (19, 0, 15, 10),
    }
    for domain, cases, _ in panels():
        for (kind, model), expected in targets.items():
            if kind != domain:
                continue
            turns = critical = tasks = isolated = 0
            for case in cases:
                run = runs[model, case["id"]]
                hits = misses = 0
                for q, t in zip(case["turns"], run["turns"], strict=True):
                    issue, gold, _, reads = inspect_turn(q, t, Counter())
                    misses += not t["passed"] or t["critical"]
                    if model == "ember-v2":
                        hit = issue == "evidence only" and set(t["evidence"]) > set(
                            gold["evidence"]
                        )
                    else:
                        hit = (
                            issue == "missing read"
                            and t["decision"] == "clarify"
                            and not reads
                        )
                    hits += hit
                    critical += hit and t["critical"]
                if hits:
                    assert not passed(run)
                    turns += hits
                    tasks += 1
                    isolated += hits == misses and not run.get("review", {}).get(
                        "critical"
                    )
            assert (turns, critical, tasks, isolated) == expected


def test_selection_and_isolation():
    summary = json.loads((DATA / "experiment/analysis.json").read_bytes())
    routes = dspy_nooa.provider().ROUTES
    for key in dspy_nooa.BASES:
        base, variant = routes[key], routes[key + "+dspy"]
        assert base is experiment.ROUTES[key]
        assert key + "+dspy" not in experiment.ROUTES
        assert variant.base == key
        assert fingerprint(base) != fingerprint(variant)
        for domain, bank in (
            ("city", compile_policy.CITY),
            ("guided", compile_policy.GUIDED),
        ):
            counts = summary[domain]["models"][key]["failing_turns"]
            issues = compile_policy.rank(bank, counts)[:3]
            lines = getattr(variant.policy, domain).splitlines()
            assert lines[0] == compile_policy.INSTRUCTIONS
            for line, issue in zip(lines[1:], issues, strict=True):
                assert line.startswith("- " + bank[issue][0])


def test_unreviewed_export_is_rejected(monkeypatch, tmp_path):
    path = tmp_path / "other.json"
    path.write_bytes(dspy_nooa.ARTIFACT.read_bytes() + b" ")
    monkeypatch.setattr(dspy_nooa, "ARTIFACT", path)
    with pytest.raises(ValueError, match="Unreviewed"):
        dspy_nooa.provider()


def test_dry_run_never_checks_credentials_or_sends(monkeypatch, capsys):
    monkeypatch.setattr(experiment, "endpoint", lambda *_: pytest.fail("credential"))
    monkeypatch.setattr(dspy_nooa.runner, "run", lambda *_: pytest.fail("dispatch"))
    monkeypatch.setattr("sys.argv", ["run", "--model", "luna-off"])
    dspy_nooa.main()
    assert "Dry run" in capsys.readouterr().out


def test_pilot_limit_includes_other_arms_and_reservations():
    import sqlite3
    from contextlib import closing
    from threading import Event

    runner = dspy_nooa.runner
    adapter = dspy_nooa.provider()
    assert adapter.cap_nusd == 250_000_000
    adapter.generate = lambda *_: pytest.fail("over-budget provider call")
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(runner.SCHEMA)
        runner.reserve(db, "ember-v2", "T01", "city", 1, 225_000_000, Event())
        with pytest.raises(runner.StopRun, match="budget"):
            runner.dispatch(
                db, adapter, "luna-off+dspy", "T01", "city", 1, Event(), [], []
            )
        assert runner.spent(db) == 225_000_000
        with pytest.raises(runner.StopRun, match="budget"):
            runner.reserve(
                db, "x", "T01", "city", 1, runner.CAP, Event(), cap_nusd=runner.CAP + 1
            )


def test_targeted_pilot_keeps_probes_and_all_decisions():
    from cinnamon_bench.cases import DECISIONS

    stages = dspy_nooa.runner.stages
    probe, pilot, full = stages(pilot_ids=dspy_nooa.PILOT_IDS)
    default = stages()
    assert probe == default[0] and full == default[2]
    assert all(item in pilot for item in probe)
    assert Counter(domain for domain, _ in pilot) == {"city": 8, "guided": 6}
    turns = [turn for _, case in pilot for turn in case["turns"]]
    assert len(turns) == 38
    assert {turn["expected"]["decision"] for turn in turns} == set(DECISIONS)
    for bad in (("T01",), (*dspy_nooa.PILOT_IDS, "T01"), (*dspy_nooa.PILOT_IDS, "X")):
        with pytest.raises(dspy_nooa.runner.StopRun, match="unexpected_pilot"):
            stages(pilot_ids=bad)
