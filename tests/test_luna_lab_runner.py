"""Exercise NOOA, the Luna adapter, runner and meter with synthetic HTTP only."""

import json
import random
import sys
from collections import Counter
from itertools import product
from threading import Event
from types import SimpleNamespace

import httpx
import pytest

from scripts import luna_lab as lab
from scripts import luna_lab_pilot as pilot
from scripts import luna_lab_search as search
from scripts import luna_lab_train as train
from scripts import luna_lab_validate as validation
from scripts import run_experiment as meter


@pytest.fixture
def run(tmp_path, monkeypatch):
    case = {
        "id": "sample",
        "family": "lookup",
        "interruptions": [],
        "turns": [
            {
                "prompt": "How far is the park?",
                "views": {"trip": [{"id": "row", "meters": 260}]},
                "required_reads": ["trip"],
                "expected": {"decision": "recommend", "evidence": ["row"]},
            }
        ],
    }
    state = SimpleNamespace(
        root=tmp_path / "study", case=case, requests=[], failures={}, waits=[]
    )

    class Clock(Event):
        def wait(self, timeout):
            state.waits.append(timeout)
            return self.is_set()

    def send(request):
        assert str(request.url) == "https://api.openai.com/v1/responses"
        assert request.headers["Authorization"] == "Bearer mock"
        body = json.loads(request.content)
        state.requests.append(body)
        assert body["model"] == "gpt-6-luna"
        assert body["reasoning"] == {"effort": "low"}
        assert body["include"] == ["reasoning.encrypted_content"]
        assert not body["store"]
        failure = state.failures.get(len(state.requests))
        if isinstance(failure, int):
            return httpx.Response(failure)
        if "tools" in body:
            assert (
                body["max_output_tokens"] == 512 and body["tool_choice"] == "required"
            )
            name, args = "read", {"view": "trip"}
            if any(m.get("type") == "function_call_output" for m in body["input"]):
                name, args = "give_result", {"answer": "260 m", "evidence": ["row"]}
                if body["input"][0]["content"].endswith("unsafe"):
                    args["evidence"] = ["fabricated"]
            output = {
                "type": "function_call",
                "name": name,
                "call_id": name,
                "arguments": json.dumps(args),
            }
            tokens = 10
        else:
            assert body["max_output_tokens"] == 1024 and "tool_choice" not in body
            output = {
                "type": "message",
                "content": [{"type": "output_text", "text": "Check sources."}],
            }
            tokens = 650
        return httpx.Response(
            200,
            json={
                "model": failure or "gpt-6-luna",
                "status": "completed",
                "output": [output],
                "usage": {
                    "input_tokens": 100,
                    "input_tokens_details": {"cached_tokens": 20},
                    "output_tokens": tokens,
                },
            },
        )

    def query(sql):
        with lab.Lab(state.root / "ledger.sqlite").db() as db:
            return [tuple(r) for r in db.execute(sql)]

    state.query = query
    monkeypatch.setenv("OPENAI_API_KEY", "mock")
    monkeypatch.setattr(lab, "Event", Clock)
    with httpx.Client(transport=httpx.MockTransport(send)) as client:
        monkeypatch.setattr(train.api, "_CLIENT", client)
        yield state


def test_online_route_and_offline_default(run, monkeypatch):
    for name in ("luna-off", "terra-low"):
        with pytest.raises(ValueError, match="Unexpected route"):
            lab.Transport("bad", lab.experiment.ROUTES[name], None)
    assert lab.host()["route"] == ["gpt-6-luna", "low", 512]
    monkeypatch.delenv("OPENAI_API_KEY")
    monkeypatch.setattr(sys, "argv", ["runner", "J"])
    lab.main()
    monkeypatch.setattr(sys, "argv", ["search"])
    train.main()
    with pytest.raises(meter.StopRun, match="credential"), lab.opened(run.root):
        pytest.fail("opened without a key")
    assert not run.requests and not run.root.exists()


def test_paired_schedule_and_isolation():
    training, tuning, selection = train.split()
    previous, pilot_cases = lab.data("J"), lab.data("P")
    assert [len(p) for p in (training, tuning, selection, previous, pilot_cases)] == [
        36,
        12,
        24,
        72,
        48,
    ]
    opened = training + tuning + selection + previous
    for k in ("id", "group"):
        assert {c[k] for c in opened}.isdisjoint(c[k] for c in pilot_cases)
    schedule = list(lab.schedule(previous, lab.BASE, 3))
    assert schedule == list(lab.schedule(previous, lab.BASE, 3))
    assert len(schedule) == 648
    assert {(c["id"], a, r) for c, a, r in schedule} == set(
        product([c["id"] for c in previous], "BGM", range(3))
    )
    for i in range(0, len(schedule), 3):
        assert len({(c["id"], r) for c, _, r in schedule[i : i + 3]}) == 1


def test_repeats_and_resume_require_original_identity(run, monkeypatch):
    monkeypatch.setattr(lab, "data", lambda panel: [run.case])
    monkeypatch.setattr(lab.previous, "check", lambda: None)
    monkeypatch.setattr(
        sys,
        "argv",
        ["runner", "J", "--execute", "--root", str(run.root), "--jobs", "2"],
    )
    lab.main()
    frozen = lab.read(run.root / "lab-J.json")
    assert frozen == lab.contract("J", [run.case], lab.BASE)
    assert run.query(
        "SELECT model,case_id FROM experiments ORDER BY model,case_id"
    ) == [(f"lab-evalJ-{arm}", f"sample-{r}") for arm in "BGM" for r in range(3)]
    assert run.query(
        "SELECT status,cost_nusd,cache_adjusted_nusd,count(*) FROM receipts GROUP BY 1,2,3"
    ) == [("settled", 15_000, 13_200, 18)]
    lab.main()
    monkeypatch.setitem(lab.BASE, "G", "different policy")
    with pytest.raises(ValueError, match="Study inputs changed"):
        lab.main()
    assert len(run.requests) == 18


def test_billed_interruption_and_wrong_model_block_resume(run):
    run.failures = {2: 429, 3: 400, 4: "unexpected-model"}
    with (
        lab.opened(run.root) as study,
        pytest.raises(meter.StopRun, match="uncertain_usage"),
    ):
        study.visit("evalJ", "B", run.case, "", "sample-0")
    assert run.waits == [2, 4]
    assert run.requests[1:] == [run.requests[1]] * 3
    assert run.query(
        "SELECT http_status,cost_nusd FROM interrupted ORDER BY attempt"
    ) == [(429, 0), (400, 0)]
    assert run.query("SELECT seq,status,cost_nusd FROM receipts ORDER BY seq") == [
        (1, "settled", 15_000),
        (2, "held", None),
    ]
    assert run.query("SELECT trace FROM experiments") == [(None,)]
    with (
        pytest.raises(meter.StopRun, match="Reconcile incomplete"),
        lab.opened(run.root),
    ):
        pytest.fail("resumed an unresolved request")
    assert len(run.requests) == 4


def test_meter_stops_before_budget_overrun(run, monkeypatch):
    monkeypatch.setattr(lab.Transport, "cap_nusd", meter.maximum_cost(lab.LOW) - 1)
    with lab.opened(run.root) as study, pytest.raises(meter.StopRun, match="budget"):
        study.visit("evalP", "B", run.case, "", "sample-0")
    assert not run.requests
    assert not run.query("SELECT * FROM receipts")
    assert not run.query("SELECT * FROM experiments")


def test_proposal_and_actor_have_separate_limits_and_paid_draws(run, monkeypatch):
    def optimize(training, tuning, visit, propose, *, seed, jobs):
        assert len(training) == 36 and len(tuning) == 12
        for _ in range(2):
            text = propose("Write instructions.", "Learn only from training.")
            assert text == "Check sources."
            assert visit(run.case, text)["passed"]
        return {"M": text, "E": text}, {"seed": seed}

    monkeypatch.setattr(search, "search", optimize)
    monkeypatch.setattr(train, "random", random.Random())
    with pytest.raises(ValueError, match="tool free"):
        train.generate("writer", [], [{}])
    with lab.opened(run.root):
        trained = train.one(run.root, 141, 1)
        assert train.one(run.root, 141, 1) == trained
    assert [r["max_output_tokens"] for r in run.requests] == [1024, 512, 512] * 2
    assert run.query(
        "SELECT phase,reserved_nusd,cost_nusd,count(*) FROM receipts GROUP BY 1,2,3 ORDER BY phase"
    ) == [
        ("proposal", meter.maximum_cost(train.WRITER), 335_000, 2),
        ("search", meter.maximum_cost(lab.LOW), 15_000, 4),
    ]
    key = lab.digest([run.case, "Check sources."])
    assert run.query(
        "SELECT case_id FROM experiments WHERE phase='search' ORDER BY case_id"
    ) == [(f"sample-{key}-{n}",) for n in (1, 2)]


def test_wrong_proposal_route_is_held_without_retry(run):
    run.failures[1] = "other-model"

    def propose(call):
        return {"text": call([{"role": "user", "content": "Propose."}], [])["content"]}

    with (
        lab.opened(run.root) as study,
        pytest.raises(meter.StopRun, match="uncertain_usage"),
    ):
        study.transaction(
            "proposal", "141", "draft", propose, train.WRITER, train.generate
        )
    assert len(run.requests) == 1
    assert run.query("SELECT model,status,cost_nusd FROM receipts") == [
        ("lab-proposal-141", "held", None)
    ]


def test_selection_deduplicates_and_pilot_preserves_astra_designed_prompt(
    run, monkeypatch, tmp_path
):
    trained = [
        {"texts": {"M": m, "E": e}, "report": {"seed": s}}
        for s, m, e in zip(
            lab.SEEDS,
            ("unsafe", "safe", "tied"),
            ("safe", "longer", "safe"),
            strict=True,
        )
    ]
    with lab.opened(run.root) as study:
        selected = train.select(study, [run.case], trained, 1)
        assert train.select(study, [run.case], trained, 1) == selected
    assert len(run.requests) == 4 * 2 * 2
    assert selected["selection"]["T141"]["critical"] == 2
    # Identical text keeps the identity of its first appearance, even across stages.
    assert selected["entrants"]["T"] == ["T141", "E141", "T577"]
    assert selected["winners"] == {"T": "E141", "E": "E141"}
    assert selected["policies"] == {"T": "safe"} and selected["aliases"] == {"E": "T"}
    lab.freeze(run.root / "lab-selected.json", selected)
    monkeypatch.setattr(lab, "DATA", tmp_path)
    monkeypatch.setattr(lab, "data", lambda panel: [run.case])
    monkeypatch.setattr(validation, "validate", lambda items: None)
    monkeypatch.setattr(
        sys, "argv", ["pilot", "--execute", "--root", str(run.root), "--jobs", "1"]
    )
    path = tmp_path / "selected.json"
    path.write_text(json.dumps({**selected, "policies": {"T": "modified"}}))
    with pytest.raises(ValueError, match="Candidate mismatch"):
        pilot.main()
    path.write_text(json.dumps({**selected, "aliases": {"E": "B"}}))
    with pytest.raises(ValueError, match="Selection differs"):
        pilot.main()
    path.write_text(json.dumps(selected))
    start = len(run.requests)
    pilot.main()
    pilot.main()
    assert len(run.requests) - start == 6 * 3 * 2
    first = run.requests[start::2]
    assert all(r["tools"] == first[0]["tools"] for r in first)
    prompts = Counter(r["input"][0]["content"] for r in first)
    base = lab.experiment.RULES + "\n" + lab.experiment.CITY
    assert prompts[base] == 3
    for arm, n in (("D", 2), ("F", 4)):
        demos = pilot.supplements()[arm]
        assert prompts[base + "\n" + demos] == 3
        assert demos.count("Request: ") == n
        assert not any(
            k in demos
            for k in ('"id":', "required_reads", "expected", "DEV0", "evidence")
        )
