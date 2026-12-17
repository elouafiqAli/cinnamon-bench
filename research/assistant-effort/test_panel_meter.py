"""Ledger invariants with fake provider traffic and independent SQLite clients."""

import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest

import panel_meter as meter
from panel_meter import Ledger, Stop

SECRET = "synthetic-header-credential"
PRIVATE = "synthetic-private-content"
BODY = {"model": "gpt-6-luna", "max_output_tokens": 512, "input": PRIVATE}
JUDGE = {"generationConfig": {"maxOutputTokens": 1536}}
USAGE = {
    "input_tokens": 100,
    "output_tokens": 10,
    "input_tokens_details": {"cached_tokens": 50},
}
# The ledger reserves for every byte of the serialized request plus overhead,
# at the write rate, and for the full output. One dollar is 10**9 units.
MAX_INPUT = len(meter.serialized(BODY)) + 1536
RESERVE = MAX_INPUT * 200 + 512 * 500
COST = 50 * 100 + 50 * 10 + 10 * 500


def success(**changes):
    data = {"model": BODY["model"], "usage": USAGE, "output": [PRIVATE]}
    return httpx.Response(200, json={**data, **changes})


@pytest.fixture
def send(monkeypatch):
    def endpoint(key):
        return "https://provider.invalid/", {"Authorization": "Bearer " + SECRET}

    monkeypatch.setattr(meter, "endpoint", endpoint)
    clock = SimpleNamespace(monotonic=time.monotonic, sleep=Mock())
    monkeypatch.setattr(meter, "time", clock)
    handler = Mock(side_effect=lambda request: success())
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        monkeypatch.setattr(meter, "CLIENT", client)
        yield handler


@pytest.fixture
def ledger(tmp_path, send):
    result = Ledger(tmp_path)
    yield result
    data = result.path.read_bytes()
    assert SECRET.encode() not in data
    assert PRIVATE.encode() not in data


def test_atomic_admission_and_release(ledger, send, monkeypatch):
    monkeypatch.setattr(meter, "CAP", 2 * RESERVE)
    other = Ledger(ledger.root)
    ready = Barrier(3, timeout=10)
    release = Event()

    def wait_for_probe(request):
        ready.wait()
        assert release.wait(timeout=10)
        return success()

    send.side_effect = wait_for_probe
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(ledger.call, "first", "luna", BODY)
        second = pool.submit(other.call, "second", "luna", BODY)
        try:
            ready.wait()
            assert [(r["status"], r["usd"]) for r in ledger.entries()] == [
                ("pending", RESERVE / 1e9),
                ("pending", RESERVE / 1e9),
            ]
            with pytest.raises(Stop, match="already attempted"):
                other.call("first", "luna", BODY)
            with pytest.raises(Stop, match="budget"):
                ledger.call("third", "luna", BODY)
            assert send.call_count == 2
        finally:
            release.set()
        first.result()
        second.result()
    send.side_effect = lambda request: success()
    other.call("third", "luna", BODY)
    assert ledger.stats() == ({"settled": 3}, 3 * COST / 1e9)


def test_settlement_and_replay_prevention(ledger, send):
    assert ledger.call("agent.1", "luna", BODY) == success().json()
    request = send.call_args.args[0]
    assert request.headers["Authorization"] == "Bearer " + SECRET
    assert request.content == meter.serialized(BODY)
    reopened = Ledger(ledger.root)
    (row,) = reopened.entries("agent.")
    assert row["hash"] == hashlib.sha256(request.content).hexdigest()
    assert (row["status"], row["model"]) == ("settled", BODY["model"])
    assert [row[k] for k in ("input", "output", "cache", "creation")] == [
        100,
        10,
        50,
        0,
    ]
    assert row["usd"] == COST / 1e9
    with pytest.raises(Stop, match="already attempted"):
        reopened.call("agent.1", "luna", BODY)
    with pytest.raises(Stop, match="changed request"):
        reopened.call("agent.1", "luna", {**BODY, "input": "changed"})
    with pytest.raises(Stop, match="changed request"):
        reopened.call("agent.1", "luna-low", BODY)
    assert send.call_count == 1


def test_only_sanitized_judge_output_can_be_reused(ledger, send):
    raw = {
        "modelVersion": "gemini-4-neon",
        "usageMetadata": {
            "promptTokenCount": 100,
            "cachedContentTokenCount": 50,
            "candidatesTokenCount": 8,
            "thoughtsTokenCount": 2,
            "totalTokenCount": 110,
        },
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"thought": True, "text": PRIVATE},
                        {"text": "ok", "thoughtSignature": PRIVATE},
                    ]
                }
            }
        ],
        "extra": PRIVATE,
    }
    send.side_effect = [httpx.Response(200, json=raw)]
    result = ledger.call("judge.1", "neon", JUDGE)
    assert result["candidates"] == [{"content": {"parts": [{"text": "ok"}]}}]
    assert "extra" not in result
    assert Ledger(ledger.root).call("judge.1", "neon", JUDGE) == result
    with pytest.raises(Stop, match="changed request"):
        ledger.call("judge.1", "neon", {**JUDGE, "contents": []})
    (row,) = ledger.entries()
    assert (row["input"], row["output"], row["cache"]) == (100, 10, 50)
    assert row["usd"] == (100 * 3000 + 10 * 15000) / 1e9
    assert send.call_count == 1


@pytest.mark.parametrize(
    "setup,body",
    [
        ("luna", {**BODY, "max_output_tokens": 513}),
        ("luna", {**BODY, "max_tokens": 512, "max_output_tokens": 2048}),
        ("luna", {**BODY, "model": "other"}),
        ("luna", {**BODY, "stream": True}),
        (
            "tinker-mini",
            {
                "model": meter.PRICE["tinker-mini"]["model_id"],
                "max_completion_tokens": 512,
                "n": 2,
            },
        ),
        ("neon", {**JUDGE, "tools": []}),
        ("neon", {**JUDGE, "cachedContent": "cached"}),
        ("neon", {"generationConfig": {"maxOutputTokens": 1537}}),
        ("neon", {"generationConfig": {"maxOutputTokens": 1536, "candidateCount": 2}}),
    ],
)
def test_bad_requests_never_reach_provider(ledger, send, setup, body):
    with pytest.raises(Stop):
        ledger.call("bad", setup, body)
    assert not ledger.entries()
    send.assert_not_called()


@pytest.mark.parametrize(
    "failure",
    [
        httpx.ReadTimeout(PRIVATE),
        httpx.Response(503, text=PRIVATE),
        httpx.Response(
            200,
            content=b'{"model":"wrong","model":"gpt-6-luna","usage":{"input_tokens":100,"output_tokens":10}}',
        ),
        success(model="different-model"),
        success(usage={**USAGE, "input_tokens": MAX_INPUT + 1}),
        success(usage={**USAGE, "output_tokens": 513}),
        success(usage={**USAGE, "output_tokens": 0}),
        success(usage=None),
    ],
)
def test_uncertain_calls_keep_full_reserve(ledger, send, failure, monkeypatch):
    monkeypatch.setattr(meter, "CAP", 2 * RESERVE - 1)
    send.side_effect = [failure]
    with pytest.raises(Stop, match="reserved") as exc:
        ledger.call("uncertain", "luna", BODY)
    assert PRIVATE not in str(exc.value)
    reopened = Ledger(ledger.root)
    (row,) = reopened.entries()
    assert (row["status"], row["usd"]) == ("reserved", RESERVE / 1e9)
    with pytest.raises(Stop, match="already attempted"):
        reopened.call("uncertain", "luna", BODY)
    with pytest.raises(Stop, match="budget"):
        reopened.call("new", "luna", BODY)
    assert send.call_count == 1


@pytest.mark.parametrize("exhausted", [False, True])
def test_rate_limit_attempts_are_bounded_and_durable(
    ledger, send, exhausted, monkeypatch
):
    monkeypatch.setattr(meter, "CAP", RESERVE)
    responses = [httpx.Response(429, text=PRIVATE) for _ in range(3)]
    if not exhausted:
        responses[-1] = success()
    send.side_effect = responses
    if exhausted:
        with pytest.raises(Stop, match="http429"):
            ledger.call("agent.2", "luna", BODY)
    else:
        assert ledger.call("agent.2", "luna", BODY) == success().json()
    reopened = Ledger(ledger.root)
    with pytest.raises(Stop, match="rejected" if exhausted else "already attempted"):
        reopened.call("agent.2", "luna", BODY)
    rows = reopened.entries("agent.2")
    assert [r["name"] for r in rows] == [
        "agent.2",
        "agent.2.attempt2",
        "agent.2.attempt3",
    ]
    assert len({r["hash"] for r in rows}) == 1
    assert [(r["status"], r["usd"]) for r in rows] == [
        ("http429", 0),
        ("http429", 0),
        ("http429", 0) if exhausted else ("settled", COST / 1e9),
    ]
    assert send.call_count == 3
    assert meter.time.sleep.call_count == 2


@pytest.mark.parametrize("code", [400, 401, 403, 404])
def test_http_rejections_are_retained_without_retry(ledger, send, code):
    send.side_effect = [httpx.Response(code, text=PRIVATE)]
    with pytest.raises(Stop, match=f"http{code}"):
        ledger.call("rejected", "luna", BODY)
    (row,) = ledger.entries()
    assert (row["status"], row["usd"]) == (f"http{code}", 0)
    with pytest.raises(Stop, match="already attempted"):
        ledger.call("rejected", "luna", BODY)
    assert send.call_count == 1


def test_revised_model_must_match_requested_model_even_on_shared_adapter(ledger, send):
    terra = {**BODY, "model": "gpt-6.1-terra", "max_output_tokens": 1024}
    send.side_effect = [success(), success(model=terra["model"])]
    with pytest.raises(Stop, match="reserved"):
        ledger.call("mismatch", "terra-low", terra)
    ledger.call("matched", "terra-low", terra)
    rejected, matched = ledger.entries()
    assert rejected["status"] == "reserved"
    assert rejected["usd"] > matched["usd"]
    assert (matched["status"], matched["model"]) == ("settled", terra["model"])
    assert matched["usd"] == (50 * 1000 + 50 * 50 + 10 * 5000) / 1e9


def test_uncertain_judge_usage_never_replays_as_a_verdict(ledger, send):
    raw = {
        "modelVersion": "gemini-4-neon",
        "usageMetadata": {
            "promptTokenCount": 10,
            "candidatesTokenCount": 5,
            "thoughtsTokenCount": 2,
            "totalTokenCount": 15,
        },
        "candidates": [],
    }
    send.side_effect = [httpx.Response(200, json=raw)]
    with pytest.raises(Stop, match="reserved"):
        ledger.call("judge.2", "neon", JUDGE)
    with pytest.raises(Stop, match="already attempted"):
        Ledger(ledger.root).call("judge.2", "neon", JUDGE)
    (row,) = ledger.entries()
    expected = (len(meter.serialized(JUDGE)) + 1536) * 3000 + 1536 * 15000
    assert (row["status"], row["usd"]) == ("reserved", expected / 1e9)
    assert send.call_count == 1
