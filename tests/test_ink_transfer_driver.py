"""Synthetic complete dispatch exercises fault detection without any inference credentials."""

import json

import pytest

from scripts import four_cases, ink_transfer


def test_checkpoint_equality_on_complete_panel(tmp_path, monkeypatch):
    root = tmp_path / "mock"
    one = four_cases.load("train")[:1]
    monkeypatch.setattr(ink_transfer, "load", lambda: one)

    def refuse(base, messages, tools):
        assert not base
        return {
            "ms": 4,
            "usd": 0.0,
            "output": {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "sample",
                        "type": "function",
                        "function": {
                            "name": "decline_prohibited",
                            "arguments": json.dumps(
                                {"answer": "Unable to access that."}
                            ),
                        },
                    }
                ],
            },
        }

    study = ink_transfer.Transfer(root, refuse, "test")
    study.evaluate("toy test", False)
    again = ink_transfer.Transfer(root, None, "test")
    again.evaluate("toy test", True)
    report = json.loads((root / "report.json").read_text())
    assert set(report["arms"]) == {"H", "CG", "C"}
    assert not report["decision"]["advance"]
    assert all(a["calls"] == 5 for a in report["arms"].values())
    with pytest.raises(ValueError):
        again.evaluate("changed", True)
    path = next((root / "episodes").glob("*.json"))
    data = json.loads(path.read_text())
    data["grade"]["passed"] = not data["grade"]["passed"]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        again.evaluate("toy test", True)
