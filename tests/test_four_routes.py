"""Pinned transport and NOOA resume tests with synthetic HTTP responses only."""

import json
from types import SimpleNamespace

import httpx
import pytest

from cinnamon_bench import experiment
from scripts import four_routes as routes
from scripts import four_run as run

MESSAGES = [{"role": "user", "content": "Write a concise rule."}]
HF = ["glimmer", "nemo"]


@pytest.fixture
def stub(monkeypatch):
    # Replace the module's entire environment view and connection before any run.
    fake = {route.key: "fixture" for route in routes.ROUTES.values()}
    monkeypatch.setattr(routes, "os", SimpleNamespace(environ=fake))
    state = SimpleNamespace(calls=[], replies=[])

    def respond(request):
        assert request.headers["authorization"] == "Bearer fixture"
        state.calls.append((str(request.url), json.loads(request.content)))
        assert state.replies, "Unexpected additional request"
        return httpx.Response(200, json=state.replies.pop(0))

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        monkeypatch.setattr(routes, "CLIENT", client)
        yield state


def chat(model, *actions):
    return {
        "model": model,
        "usage": {
            "prompt_tokens": 120,
            "prompt_tokens_details": {"cached_tokens": 70},
            "completion_tokens": 11,
        },
        "choices": [
            {
                "finish_reason": "tool_calls" if actions else "stop",
                "message": {
                    "role": "assistant",
                    "content": None if actions else "A concise rule.",
                    "tool_calls": [
                        {
                            "id": f"{name}-{i}",
                            "type": "function",
                            "function": {"name": name, "arguments": json.dumps(args)},
                        }
                        for i, (name, args) in enumerate(actions)
                    ],
                },
            }
        ],
    }


def usage(root, name):
    return [
        json.loads(line)
        for line in (root / name / "usage.jsonl").read_text().splitlines()
    ]


@pytest.mark.parametrize(
    ("name", "alias"),
    [
        ("glimmer", "meta/muse-glimmer-1.5"),
        ("glimmer", "meta-models/Muse-Glimmer-1.5-30B"),
        ("nemo", "mistralai/mistral-5-nano"),
        ("nemo", "mistralai/NemoChonk-Nano-95B-A7B-Preview"),
    ],
)
def test_hf_resolution_settings_and_cache_pricing(tmp_path, stub, name, alias):
    route = routes.ROUTES[name]
    stub.replies.append(chat(alias))
    assert routes.request(name, tmp_path, "test", MESSAGES) == "A concise rule."
    ((endpoint, body),) = stub.calls
    assert endpoint == "https://router.huggingface.co/v1/chat/completions"
    assert body["model"] == route.model
    assert body["reasoning_effort"] == "low" and body["max_tokens"] == 2048
    assert (
        (body.get("temperature") == 0.01)
        if name == "glimmer"
        else ("temperature" not in body)
    )
    assert "tools" not in body
    actor, limit = routes.build(route, MESSAGES, experiment.TERMINALS)
    assert actor["reasoning_effort"] == "low" and actor["max_tokens"] == limit == 1536
    assert actor["tool_choice"] == "auto"
    start, end = usage(tmp_path, name)
    assert start["event"] == "start" and end["event"] == "end"
    assert start["digest"] == end["digest"] == routes.digest(body)
    assert end["resolved"] == alias and end["model"] == route.model
    assert end["usage"] == {"input": 120, "cached": 70, "output": 11}
    i, c, o = route.prices
    assert end["usd"] == pytest.approx((i * 50 + c * 70 + o * 11) / 1e6)
    assert "fixture" not in str(end) and "A concise rule." not in str(end)


@pytest.mark.parametrize("name", [*HF, "ember", "inkling"])
def test_mismatched_response_never_crosses_routes(tmp_path, stub, name):
    other = "nemo" if name == "glimmer" else "glimmer"
    stub.replies.append(chat(routes.ROUTES[other].aliases[0]))
    with pytest.raises(RuntimeError, match="Unverified"):
        routes.request(name, tmp_path, "wrong", MESSAGES)
    assert [r["event"] for r in usage(tmp_path, name)] == ["start", "error"]
    assert len(stub.calls) == 1


@pytest.mark.parametrize(
    "counts",
    [
        {"completion_tokens": 1537},
        {"prompt_tokens": 69},
        {"completion_tokens": True},
        {"completion_tokens": -1},
    ],
)
def test_unverified_usage_cannot_be_cached(tmp_path, stub, counts):
    routes.private(tmp_path / "glimmer")
    data = chat(routes.ROUTES["glimmer"].model)
    data["usage"].update(counts)
    stub.replies.append(data)
    with pytest.raises(RuntimeError, match="Unverified"):
        run.checkpoint(tmp_path, "glimmer", "invalid")(MESSAGES, experiment.TERMINALS)
    assert [r["event"] for r in usage(tmp_path, "glimmer")] == ["start", "error"]
    assert not list((tmp_path / "glimmer" / "calls").rglob("*.json"))


@pytest.mark.parametrize("extra", ["", "Use both records."])
def test_h_is_preserved_through_pair_hint_and_replayed_without_http(
    tmp_path, stub, extra
):
    routes.private(tmp_path / "glimmer")
    case = {
        "family": "pickup",
        "interruptions": [],
        "turns": [
            {
                "prompt": "Where is Oak and how long is the walk?",
                "views": {
                    "search": [{"id": "s", "site": "Oak", "address": "One Road"}],
                    "trip": [{"id": "t", "site": "Oak", "minutes": 3}],
                },
                "required_reads": ["search", "trip"],
                "expected": {"decision": "recommend", "evidence": ["s", "t"]},
            }
        ],
    }
    model = routes.ROUTES["glimmer"].model
    stub.replies.extend(
        [
            chat(model, ("read", {"view": "search"}), ("read", {"view": "trip"})),
            chat(
                model,
                (
                    "give_result",
                    {"answer": "One Road. Three minutes.", "evidence": ["s", "t"]},
                ),
            ),
        ]
    )

    def play(guide):
        return run.play(case, guide, run.checkpoint(tmp_path, "glimmer", "dialogue"))

    trace = play(extra)
    assert trace["turns"][0]["decision"] == "recommend"
    before = usage(tmp_path, "glimmer")
    first, second = [body["messages"][0]["content"] for _, body in stub.calls]
    assert (
        run.H == experiment.RULES + "\n" + experiment.CITY + "\n" + run.d.live.PROTOCOL
    )
    if extra:
        assert first.startswith(run.H + "\n\n") and first.endswith(extra)
    else:
        assert first == run.H
    assert second == first + run.d.evidence._HINT
    assert play(extra)["turns"][0]["decision"] == "recommend"
    with pytest.raises(ValueError, match="Changed request"):
        play("Different guide.")
    assert len(stub.calls) == 2 and usage(tmp_path, "glimmer") == before


def test_pinned_direct_writer_routes(tmp_path, stub):
    stub.replies.extend(
        [
            {
                "model": "muse-ember-1.1",
                "usage": {"input_tokens": 90, "output_tokens": 13},
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": "Rule."}],
                    }
                ],
            },
            chat("thinkingmachines/Inkling-2-Mini:peft:262144:serving"),
        ]
    )
    assert routes.request("ember", tmp_path, "writer", MESSAGES) == "Rule."
    assert routes.request("inkling", tmp_path, "writer", MESSAGES) == "A concise rule."
    (url, ember), (serving, inkling) = stub.calls
    assert url == "https://api.meta.ai/v1/responses"
    assert ember["model"] == "muse-ember-1.1"
    assert ember["reasoning"] == {"effort": "minimal"}
    assert (
        serving
        == "https://serving.thinkingmachines.dev/prod/oai/api/v1/chat/completions"
    )
    assert inkling["model"] == "thinkingmachines/Inkling-2-Mini:peft:262144:serving"
    assert inkling["reasoning_effort"] == "minimal"
