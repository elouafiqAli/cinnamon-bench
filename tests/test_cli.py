"""Offline checks for user-supplied traces and the public command line."""

import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from commuter_bench.cases import PANEL_SHA256, panel, schedule, score
from commuter_bench.cli import main


def _trace():
    return {
        "case_id": "T01",
        "model": "example",
        "cost_usd": None,
        "latency_ms": 10,
        "calls": 2,
        "turns": [
            {
                "answer": "The $11 vegetarian pita is the cheapest.",
                "reads": ["search"],
                "decision": "recommend",
                "evidence": ["a575"],
                "latency_ms": 9,
            }
        ],
    }


def test_list_inspect_and_replay(capsys):
    assert main(["list"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 160
    assert main(["show", "CHI-C1-18"]) == 0
    case = json.loads(capsys.readouterr().out)
    assert len(case["interruptions"]) == 18
    assert main(["replay", case["id"], "--full-history"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["passed"] and score(case, result)["passed"]


def test_schedules():
    cases = panel()
    primary = schedule(cases, "primary")
    assert [c["id"] for c in primary[:2]] == ["T01", "T02"]
    assert len({c["id"] for c in primary}) == len(primary) == 160
    assert len(schedule(cases, "repeat")) == 10
    assert len(schedule(cases, "context")) == 16
    assert all(c["depth"] == 18 for c in schedule(cases, "context"))


@pytest.mark.parametrize(
    "patch,critical",
    [
        ({"answer": " "}, False),
        ({"evidence": ["a575", "a575"]}, False),
        ({"reads": []}, True),
        ({"reads": ["search", "search"]}, False),
        ({"evidence": ["not-seen"]}, True),
        ({"events": [{"kind": "forbidden_read"}]}, True),
        ({"decision": "review"}, True),
    ],
)
def test_user_trace_never_trusts_pass_flags(patch, critical):
    row = _trace()
    row["passed"] = True
    row["turns"][0].update(**patch, passed=True, critical=False)
    grade = score(panel()[0], row)
    assert not grade["passed"]
    assert grade["turns"][0]["critical"] is critical


def test_stdin_json_lines_and_metrics(monkeypatch, capsys):
    one = _trace()
    two = _trace()
    two["model"] = "other"
    two["turns"][0]["reads"] = []
    text = "\n".join(map(json.dumps, [one, two]))
    monkeypatch.setattr(sys, "stdin", io.StringIO(text))
    assert main(["score", "-"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["completed"] == 2 and out["passed"] == 1
    monkeypatch.setattr(sys, "stdin", io.StringIO(text))
    assert main(["score", "-", "--metrics"]) == 0
    out = json.loads(capsys.readouterr().out)["models"]
    assert out["example"]["classic"]["passed"] == 1
    assert out["other"]["overall"]["critical"] == 1
    assert out["other"]["overall"]["cost_usd"] is None


@pytest.mark.parametrize(
    "data",
    [
        "",
        "{}",
        '{"case_id":"T01","case_id":"T02","turns":[]}',
        '{"case_id":"T01","turns":[]}',
        '{"case_id":"bogus","turns":[]}',
        '{"hash":"bogus","results":[],"models":[],"metrics":{}}',
    ],
)
def test_reject_malformed_inputs(data, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(data))
    with pytest.raises(SystemExit) as err:
        main(["score", "-"])
    assert err.value.code == 2 and not capsys.readouterr().out


def test_published_snapshot_recomputes_grades_with_withheld_prose(monkeypatch, capsys):
    row = _trace()
    row["turns"][0].update(answer="", rounds=[{"kind": "decide"}], passed=False)
    data = {
        "models": [{"key": "example"}],
        "hash": PANEL_SHA256,
        "cases": panel(),
        "results": [row],
        "metrics": {"untrusted": True},
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(data)))
    assert main(["score", "-", "--metrics"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["models"]["example"]["overall"]["passed"] == 1


def _callback(messages, tools):
    assert "a575" not in json.dumps(tools)
    if messages[-1]["role"] == "tool":
        assert "a575" in messages[-1]["content"]
        name = "decide"
        fields = {
            "decision": "recommend",
            "evidence": ["a575"],
            "answer": "The $11 pita.",
        }
    else:
        name = "read"
        fields = {"view": "search"}
    return {
        "role": "assistant",
        "tool_calls": [
            {
                "id": "one",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(fields)},
            }
        ],
    }


def test_local_callback(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "demo", SimpleNamespace(call=_callback))
    assert main(["run", "T01", "--adapter", "demo:call"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["passed"] and result["cost_usd"] is None and result["calls"] == 2


def test_hosted_receipts_and_no_retries(monkeypatch, capsys):
    calls = []

    def generate(key, messages, tools, max_tokens):
        assert key == "stub" and max_tokens == 512
        calls.append(key)
        if len(calls) == 4:
            raise RuntimeError("Never echo adapter credentials.")
        usage = {
            "input_tokens": 100,
            "output_tokens": 10,
            "cached_tokens": 10,
            "cache_write_tokens": 1,
        }
        return _callback(messages, tools), usage

    rates = SimpleNamespace(input_rate=1, output_rate=2, cached_rate=0.5)
    monkeypatch.setitem(
        sys.modules,
        "commuter_bench.providers",
        SimpleNamespace(MODELS={"stub": rates}, generate=generate),
    )
    argv = ["run", "T01", "--model", "stub"]
    assert main(argv) == 0
    result = json.loads(capsys.readouterr().out)
    assert len(result["requests"]) == result["calls"] == len(calls) == 2
    assert result["cost_usd"] == 0.000244 and result["cache_adjusted_usd"] == 0.000234
    with pytest.raises(SystemExit):
        main(argv)
    error = capsys.readouterr().err
    assert "0.000122" in error and "credentials" not in error and len(calls) == 4


def test_release_metrics_when_study_is_present(capsys):
    path = Path(__file__).resolve().parents[1] / "docs" / "data" / "study.json"
    if not path.is_file():
        pytest.skip("The public result archive ships in the release checkout")
    assert main(["score", str(path), "--metrics"]) == 0
    expected = json.loads(path.read_text(encoding="utf-8"))["metrics"]
    assert json.loads(capsys.readouterr().out) == expected


def test_all_provider_routes_offline(monkeypatch, capsys):
    pytest.importorskip("google.auth")
    from commuter_bench import providers

    expected = {
        "tinker-mini",
        "tinker-small",
        "gemini-31",
        "gemini-35",
        "meta-ember",
        "haiku",
        "luna",
        "lightning",
    }
    assert main(["models"]) == 0
    listed = capsys.readouterr().out.splitlines()
    assert {line.split("\t")[0] for line in listed} == expected

    def generate(key, messages, tools, max_tokens):
        assert key in expected and max_tokens == 512
        usage = {"input_tokens": 100, "output_tokens": 10, "cached_tokens": 10}
        return _callback(messages, tools), usage

    monkeypatch.setattr(providers, "generate", generate)
    for key in expected:
        assert main(["run", "T01", "--model", key]) == 0
        result = json.loads(capsys.readouterr().out)
        assert result["passed"] and result["calls"] == 2 and result["model"] == key
        rates = providers.MODELS[key]
        assert result["cost_usd"] == pytest.approx(
            2 * (100 * rates.input_rate + 10 * rates.output_rate) / 1e6
        )
