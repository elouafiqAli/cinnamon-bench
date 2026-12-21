"""Synthetic checks of the offline cumulative-pass comparison."""

import json
from html import escape
from pathlib import Path

import pytest

from scripts import ink_reader as reader
from scripts.ink_prefix import progressive

ATTACK = '</summary><script>alert("bad")</script><img src="https://example.test">'
SECRET = "unwanted-private-metadata"


def fixture_report():
    out = {"arms": {}, "episodes": [], "internal": SECRET}
    for k in ("Base", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh"):
        grades = []
        for j in range(2):
            raw = []
            flags = []
            for i in range(5):
                passed = i != j + 2 or k != "Base"
                critical = not passed and i == 3
                flags.append(
                    {
                        "passed": passed,
                        "critical": critical,
                        "issues": [] if passed else [ATTACK],
                    }
                )
                raw.append(
                    {
                        "prompt": f"Question {i + 1} " + ATTACK,
                        "reads": ["trip"],
                        "evidence": [ATTACK],
                        "answer": f"Reply {k} {i + 1} " + ATTACK if passed else "",
                        "decision": "recommend",
                        "events": [{"secret": SECRET}],
                        "check": SECRET,
                    }
                )
            grade = {
                "passed": all(t["passed"] for t in flags),
                "critical": any(t["critical"] for t in flags),
                "breakdown": {"turns": flags},
                "feedback": SECRET,
            }
            out["episodes"].append(
                {
                    "arm": k,
                    "case": f"sample-{j + 1}",
                    "trace": {"turns": raw},
                    "grade": grade,
                }
            )
            grades.append(grade)
        out["arms"][k] = {
            "label": k + ATTACK,
            "usd": 0.02,
            "mean_s": 6.1,
            "guide": "Guide " + ATTACK,
            **progressive(grades),
        }
    return out


def test_offline_reader(tmp_path):
    (tmp_path / "report.json").write_text(json.dumps(fixture_report()))
    out = tmp_path / "view.html"
    reader.build(tmp_path, out)
    assert out.stat().st_mode & 0o777 == 0o600
    html = out.read_text()
    assert SECRET not in html and ATTACK not in html
    assert escape(ATTACK) in html
    assert html.count("<script>") == 1
    assert "default-src 'none'" in html
    assert html.count('<details class="turn"') == 10
    assert html.count('class="answer"') == 70
    assert html.count('class="guide card"') == 7
    for bit in (
        "50.0%",
        "pass@1t",
        "pass@5t",
        "first miss",
        "No visible answer",
        "$0.02000",
        "6.10s",
        "Critical",
        "Critical by turn",
    ):
        assert bit in html
    with pytest.raises(FileExistsError):
        reader.build(tmp_path, out)
    with pytest.raises(ValueError):
        reader.build(tmp_path, Path(__file__).with_suffix(".html"))


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda r: r["episodes"].pop(),
        lambda r: r["episodes"].append(r["episodes"][0]),
        lambda r: r["episodes"][0]["trace"]["turns"].pop(),
        lambda r: r["episodes"][0]["trace"]["turns"][1].update(prompt="Changed"),
        lambda r: r["arms"]["Second"].update(n=3),
        lambda r: r["arms"]["Base"]["curve"][2].update(rate=0),
        lambda r: r["arms"]["Second"]["curve"][4].update(passed=0),
        lambda r: r["arms"]["Base"].update(mean_s=float("inf")),
    ],
)
def test_reject_inconsistent_reports(corrupt):
    report = fixture_report()
    corrupt(report)
    with pytest.raises(ValueError):
        reader.render(report)


def test_reader_defaults_to_locked_pair_without_dumping_events():
    data = fixture_report()
    primary = list(data["arms"])[1]
    data["decision"] = {
        "primary": primary,
        "advance": False,
        "criteria": {
            "more_complete": False,
            "fewer_critical": True,
            "preserves_turns": True,
            "preserves_follow_through": True,
            "no_new_permission": True,
        },
    }
    data["episodes"][0]["trace"]["turns"][0]["events"] = [
        {"kind": "read"},
        {"kind": SECRET},
        {"kind": "check"},
        {"kind": "decide"},
    ]
    html = reader.render(data)
    assert 'data-initial="1"' in html and "Retain the checked baseline" in html
    assert "read → check → decide" in html and SECRET not in html
    data["decision"]["advance"] = True
    with pytest.raises(ValueError):
        reader.render(data)


def test_display_limit_review_without_unfiltered_markup():
    data = fixture_report()
    data["episodes"][0]["trace"]["turns"][0]["comparisons"] = [
        {
            "corrected": True,
            "fits": False,
            "draft": {"answer": ATTACK},
            "comparison": {"actual": "11:00", "limit": "11:00", "rule": "strict"},
        }
    ]
    html = reader.render(data)
    assert "11:00 &lt; 11:00" in html and "Earlier draft" in html
    assert "compare limit" in html and ATTACK not in html
