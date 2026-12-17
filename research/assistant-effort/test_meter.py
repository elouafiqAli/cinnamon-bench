"""All transport in these tests is synthetic."""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import httpx
import pytest

from meter import MODELS, Meter

BODY = {"generationConfig": {"maxOutputTokens": 100}}
NEON = {
    "modelVersion": MODELS["neon"],
    "usageMetadata": {
        "promptTokenCount": 123,
        "candidatesTokenCount": 8,
        "thoughtsTokenCount": 12,
        "totalTokenCount": 143,
    },
    "candidates": [
        {
            "content": {
                "parts": [
                    {"thought": True, "text": "hidden"},
                    {"text": "ok", "thoughtSignature": "hidden"},
                ]
            }
        }
    ],
}


@pytest.fixture
def meter(tmp_path, monkeypatch):
    monkeypatch.setenv("VERTEX_TOKEN", "fixture")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "fixture-project")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fixture")
    monkeypatch.setattr(httpx, "post", lambda *a, **k: pytest.fail("Unexpected HTTP"))
    return Meter(tmp_path)


def test_neon_resume(meter, monkeypatch, tmp_path):
    def send(url, **kwargs):
        assert url.endswith("/models/gemini-4-neon:generateContent")
        assert kwargs["headers"]["Authorization"] == "Bearer fixture"
        return httpx.Response(200, json=NEON)

    monkeypatch.setattr(httpx, "post", send)
    result = meter.call("cal-a", "neon", BODY)
    assert "hidden" not in json.dumps(result)
    assert b"hidden" not in meter.path.read_bytes()
    assert b"fixture" not in meter.path.read_bytes()
    monkeypatch.delenv("VERTEX_TOKEN")
    assert Meter(tmp_path).call("cal-a", "neon", BODY) == result
    with pytest.raises(RuntimeError, match="changed"):
        meter.call("cal-a", "neon", dict(BODY, contents=[]))
    (row,) = meter.entries()
    assert row["input"] == 123 and row["output"] == 20 and row["usd"] == 0.000669


def test_haiku(meter, monkeypatch):
    raw = {
        "model": MODELS["haiku"],
        "usage": {
            "input_tokens": 100,
            "output_tokens": 10,
            "cache_read_input_tokens": 50,
            "cache_creation_input_tokens": 12,
        },
        "content": [
            {"type": "thinking", "thinking": "hidden"},
            {"type": "text", "text": "ok"},
        ],
    }
    monkeypatch.setattr(httpx, "post", lambda *a, **k: httpx.Response(200, json=raw))
    reply = meter.call("arm", "haiku", {"model": raw["model"], "max_tokens": 32})
    assert reply["content"] == [raw["content"][1]]
    (row,) = meter.entries()
    assert (row["input"], row["cache"], row["usd"]) == (162, 50, 0.0000173)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500, text="private"),
        httpx.Response(200, json={}),
        httpx.Response(200, json=dict(NEON, modelVersion="changed")),
        httpx.Response(
            200,
            json=dict(
                NEON, usageMetadata=dict(NEON["usageMetadata"], totalTokenCount=0)
            ),
        ),
    ],
)
def test_hold(meter, tmp_path, monkeypatch, response):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: response)
    with pytest.raises(RuntimeError, match="held"):
        meter.call("cal-a", "neon", BODY)
    (row,) = meter.entries()
    assert row["status"] == "held" and row["usd"] > 0
    assert b"private" not in meter.path.read_bytes()
    with pytest.raises(RuntimeError, match="already held"):
        meter.call("cal-a", "neon", BODY)
    with pytest.raises(RuntimeError, match="Unresolved"):
        Meter(tmp_path).call("cal-b", "neon", BODY)


def test_caps(meter):
    for name, limit in [("cal-large", 200000), ("large", 666667)]:
        with pytest.raises(RuntimeError, match="Budget"):
            meter.call(name, "neon", {"generationConfig": {"maxOutputTokens": limit}})
    assert meter.entries() == []


def test_concurrent(meter, monkeypatch):
    barrier = Barrier(4, timeout=5)

    def send(*args, **kwargs):
        barrier.wait()
        return httpx.Response(200, json=NEON)

    monkeypatch.setattr(httpx, "post", send)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i: meter.call(f"cal-{i}", "neon", BODY), range(4)))
    assert [r["status"] for r in meter.entries()] == ["settled"] * 4


def test_pending_counts_against_both_caps(meter, monkeypatch):
    def send(*args, **kwargs):
        # This call has reserved over $1.50 but has no usage yet.
        (held,) = meter.entries()
        assert held["status"] == "held" and held["usd"] > 1.5
        for name, limit in [("cal-other", 100000), ("arm", 570000)]:
            with pytest.raises(RuntimeError, match="Budget"):
                meter.call(
                    name, "neon", {"generationConfig": {"maxOutputTokens": limit}}
                )
        return httpx.Response(200, json=NEON)

    monkeypatch.setattr(httpx, "post", send)
    meter.call("cal-first", "neon", {"generationConfig": {"maxOutputTokens": 100000}})
    assert meter.entries()[0]["usd"] < 0.001


def test_interrupted_call(meter, monkeypatch, tmp_path):
    def interrupted(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(httpx, "post", interrupted)
    with pytest.raises(KeyboardInterrupt):
        meter.call("cal-a", "neon", BODY)
    reopened = Meter(tmp_path)
    with pytest.raises(RuntimeError, match="already held"):
        reopened.call("cal-a", "neon", BODY)
    with pytest.raises(RuntimeError, match="Unresolved"):
        reopened.call("cal-b", "neon", BODY)
