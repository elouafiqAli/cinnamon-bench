"""Offline reader with synthetic episodes only."""

from html import escape
from pathlib import Path

import pytest

from scripts import four_reader as reader

ATTACK = '</summary><script>alert("bad")</script><iframe src="https://example.test">'
EXTRA = "Double-check before deciding. " + ATTACK


@pytest.fixture
def panel(monkeypatch):
    arm = {
        "episodes": 12,
        "complete": 11,
        "critical": 1,
        "turns": 59,
        "follow_through": 4,
        "pairs": 6,
        "usd": 0.02,
        "mean_ms": 1500,
        "p95_ms": 2800,
        "calls": 132,
    }

    def decision(root, phase):
        assert phase == "fresh"
        return {
            "records": {
                m: {
                    "arms": {"H": arm, "M": {**arm, "usd": None}},
                    "paired": {
                        "M": {
                            "promote": False,
                            "criteria": {
                                "complete_panel": True,
                                "more_complete": False,
                            },
                        }
                    },
                }
                for m in reader.run.ROUTES
            }
        }

    def obs(root, m, text, c, r):
        trace = {"secret": "EXCLUDE", "turns": []}
        grades = []
        for i, t in enumerate(c["turns"]):
            critical = bool(text and i == 0)
            trace["turns"].append(
                {
                    "prompt": t["prompt"],
                    "answer": f"{m}-{r}-{i}" + ATTACK,
                    "reads": ["availability"],
                    "evidence": ["id1"],
                    "decision": "recommend",
                    "raw": "EXCLUDE",
                }
            )
            grades.append(
                {
                    "critical": critical,
                    "passed": not critical,
                    "issues": ["critical_structure"] if critical else [],
                    "recovered": False,
                    "regressed": False,
                }
            )
        return (
            "private",
            trace,
            {
                "passed": not text,
                "critical": bool(text),
                "breakdown": {"turns": grades, "turn_passes": 4 if text else 5},
            },
        )

    monkeypatch.setattr(reader.analysis, "decision", decision)
    monkeypatch.setattr(reader.analysis, "observation", obs)
    monkeypatch.setattr(reader.run, "finalists", lambda *args: {"H": "", "M": EXTRA})
    monkeypatch.setattr(
        reader.run, "request", lambda *args: pytest.fail("offline only")
    )


def test_reader(tmp_path, panel):
    out = tmp_path / "reader.html"
    reader.build(tmp_path, out)
    assert out.stat().st_mode & 0o777 == 0o600
    text = out.read_text()
    assert text.count("<article hidden>") == 48
    assert text.count('<details class="turn"') == 240
    assert text.count('class="reply"') == 480
    assert text.count("<script>") == 1 and "default-src 'none'" in text
    assert "EXCLUDE" not in text and ATTACK not in text
    for marker in [
        escape(EXTRA),
        escape(reader.run.H),
        escape(reader.run.d.evidence._HINT),
        "59/60",
        "11/12",
        "1.5s",
        "$0.02000",
        "Unpriced",
        "critical structure",
        "inkling-2-4",
        "MIPROv2",
        "availability",
        "recommend",
    ]:
        assert marker in text
    with pytest.raises(FileExistsError):
        reader.build(tmp_path, out)


def test_no_private_reply_under_git(tmp_path, panel):
    with pytest.raises(ValueError):
        reader.build(tmp_path, Path(__file__).with_suffix(".html"))
    with pytest.raises(ValueError):
        reader.build(Path(__file__).parent, tmp_path / "out.html")
    with pytest.raises(ValueError):
        reader.build(tmp_path, tmp_path / "out.txt")


def test_missing_pairs_are_visible_but_excluded(tmp_path, panel, monkeypatch):
    records = reader.analysis.decision(tmp_path, "fresh")
    report = records["records"]["ember"]
    report["missing"] = [
        {"case": "Q10", "repeat": r, "reason": "Simulated provider outage " + ATTACK}
        for r in (1, 2)
    ]
    report["paired"]["M"]["promote"] = True
    report["arms"] = {
        k: {**a, "episodes": 10, "complete": 9, "turns": 49}
        for k, a in report["arms"].items()
    }
    obs = reader.analysis.observation

    def observed(root, m, text, c, r):
        assert (m, c["id"]) != ("ember", "Q10")
        return obs(root, m, text, c, r)

    monkeypatch.setattr(reader.analysis, "decision", lambda *args: records)
    monkeypatch.setattr(reader.analysis, "observation", observed)
    page = reader.render(tmp_path)
    assert "Qualifies for further testing" not in page
    assert "Inconclusive · incomplete panel" in page
    assert "10 of 12 paired conversations scored" in page
    assert "9/10" in page and "49/50" in page
    assert page.count("Simulated provider outage") == 2 and ATTACK not in page
    assert page.count("<article hidden>") == 48
    assert page.count('class="reply"') == (48 - len(report["missing"])) * 10
    ember = page.split("<code>muse-ember-1.1</code>")[1].split("<article hidden>")
    assert "Q10 · Run 1 · Pair unavailable" in ember[3]
    assert "Q10 · Run 2 · Pair unavailable" in ember[4]
    assert 'class="reply"' in ember[5]
    report["arms"]["H"]["episodes"] = 12
    with pytest.raises(ValueError, match="denominator"):
        reader.render(tmp_path)


def test_rating_must_match_visible_reply():
    grade = {
        "issues": ["evidence"],
        "recovered": False,
        "regressed": False,
        "passed": False,
        "critical": False,
    }
    reply = {
        "reads": [],
        "evidence": [],
        "answer": "Monday",
        "prompt": "When?",
        "decision": "recommend",
    }
    line = reader._answer("H", reply, grade, ("When?", "Monday", 2))
    assert "2/2 masked" in line and "Missed" in line
    with pytest.raises(ValueError, match="does not match"):
        reader._answer("H", reply, grade, ("When?", "Tuesday", 2))
