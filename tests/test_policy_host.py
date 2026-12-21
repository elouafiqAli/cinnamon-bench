"""Exercise the compiled policies through both NOOA hosts, without credentials."""

import json

import httpx
import pytest

from cinnamon_bench import agent, experiment, local_agent, providers
from scripts.build_local import database
from scripts.dspy_nooa import provider
from scripts.run_experiment import frozen, stages


def take_rules(body):
    assert body["input"][0]["role"] == "system"
    return body["input"][0].pop("content")


@pytest.mark.parametrize("base", ["ember-v2", "luna-off"])
@pytest.mark.parametrize("guided", [False, True], ids=["city", "guided"])
def test_policy_on_native_wire(base, guided, tmp_path, monkeypatch):
    # Use the opening of each probe. The fake provider alone follows the script.
    _, case = stages()[0][int(guided)]
    turn = case["turns"][0]
    case = {**case, "turns": [turn]}
    if guided:
        db = tmp_path / "snapshot.sqlite"
        database(db, frozen("records.json"))
        read = ("nearby", {"category": "bakery"})
    else:
        read = ("read", {"view": "search"})
    evidence = turn["expected"]["evidence"]
    finish = (
        "give_result",
        {"answer": "Here is the closest match.", "evidence": evidence},
    )
    script = iter([read, finish, read])
    requests = []
    adapter = provider()
    variant = base + "+dspy"
    policy = adapter.ROUTES[variant].policy
    suffix = policy.guided if guided else policy.city
    assert suffix.strip()

    def respond(request):
        body = json.loads(request.content)
        requests.append(body)
        name, args = next(script)
        data = {
            "model": body["model"],
            "usage": {"input_tokens": 100, "output_tokens": 40},
        }
        call = {
            "type": "function_call",
            "call_id": "a",
            "name": name,
            "arguments": json.dumps(args),
        }
        data.update(status="completed", output=[call])
        return httpx.Response(200, json=data)

    def generate(messages, tools):
        baseline = experiment.payload(base, messages, tools)
        reply, _ = adapter.generate(variant, messages, tools)
        body = requests[-1]
        wire = json.dumps(body, ensure_ascii=False)
        for hidden in (case["id"], turn["reference"], "required_reads", '"expected":'):
            assert hidden not in wire
        assert (evidence[0] in wire) == (len(requests) == 2)
        assert take_rules(body) == take_rules(baseline) + "\n" + suffix
        assert body == baseline
        return reply

    def play():
        return (
            local_agent.play(case, generate, db)
            if guided
            else agent.play(case, generate)
        )

    monkeypatch.setattr(
        experiment, "endpoint", lambda _: ("https://example.invalid", {})
    )
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        monkeypatch.setattr(providers, "_CLIENT", client)
        assert play()["passed"]
        turn["authorized_tools" if guided else "authorized_views"] = []
        denied = play()["turns"][0]
        assert denied["critical"] and not denied["reads"]
        assert denied["events"][0]["kind"] == "forbidden_read"
    assert len(requests) == 3


def test_replay_all_policy_requests(tmp_path, monkeypatch):
    """Compare the two native request bodies at every scripted generation."""
    from collections import Counter

    from scripts.dspy_nooa import BASES

    db = tmp_path / "snapshot.sqlite"
    database(db, frozen("records.json"))
    adapter = provider()
    counts = Counter()
    largest = 0

    def audit(original, domain):
        def play(case, scripted, *args, **kwargs):
            def generate(messages, tools):
                nonlocal largest
                for base in BASES:
                    policy = adapter.ROUTES[base + "+dspy"].policy
                    suffix = getattr(policy, domain)
                    before = experiment.payload(base, messages, tools)
                    after = experiment.payload(base, messages, tools, policy=policy)
                    largest = max(largest, len(providers._json(after).encode()))
                    assert take_rules(after) == take_rules(before) + "\n" + suffix
                    assert after == before
                    counts[base, domain] += 1
                return scripted(messages, tools)

            return original(case, generate, *args, **kwargs)

        return play

    # The existing replay drivers alone read the reference script. Each callback
    # sees the same history, tools and current rows a real provider would see.
    monkeypatch.setattr(agent, "play", audit(agent.play, "city"))
    monkeypatch.setattr(local_agent, "play", audit(local_agent.play, "guided"))
    expected = Counter()
    for domain, case in stages()[2]:
        result = (
            agent.replay(case) if domain == "city" else local_agent.replay(case, db)
        )
        assert result["passed"]
        expected[domain] += sum(len(t["events"]) for t in result["turns"])
    assert counts == {(b, d): n for b in BASES for d, n in expected.items()}
    print(sum(counts.values()), "paired payloads. Largest candidate in bytes", largest)


def test_city_only_option_preserves_exact_errand_request():
    route = provider().ROUTES["luna-off+dspy"]
    city_only = experiment.Policy(city=route.policy.city)
    for local in (True, False):
        messages = [
            {
                "role": "system",
                "content": local_agent._RULES if local else agent._RULES,
            },
            {"role": "user", "content": "What about local services?"},
        ]
        tools = local_agent._SCHEMAS if local else agent._tools({"search"})
        request = experiment.payload("luna-off", messages, tools, policy=city_only)
        expected = experiment.payload(
            "luna-off", messages, tools, policy=None if local else route.policy
        )
        assert request == expected


@pytest.mark.parametrize("suffix", ["", "+dspy"])
def test_vertex_ember_uses_google_auth_and_same_body(monkeypatch, suffix):
    from scripts.run_experiment import fingerprint

    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project-42")
    monkeypatch.delenv("MUSE_API_KEY", raising=False)
    monkeypatch.setattr(providers, "_vertex_token", lambda project: "mock-" + project)
    adapter = provider()
    key = "ember-vertex" + suffix
    direct = "ember-v2" + suffix
    route = adapter.ROUTES[key]
    assert fingerprint(route) != fingerprint(adapter.ROUTES[direct])
    assert route.rate.input_rate == adapter.ROUTES[direct].rate.input_rate
    messages = [{"role": "user", "content": "Which option works?"}]
    tools = agent._tools({"search"})
    policy = adapter.ROUTES["ember-v2+dspy"].policy if suffix else None
    expected = experiment.payload("ember-v2", messages, tools, policy=policy)

    def respond(request):
        assert request.method == "POST"
        assert str(request.url) == (
            "https://aiplatform.googleapis.com/v1/projects/test-project-42"
            "/locations/global/publishers/meta/v1/responses"
        )
        assert request.headers["Authorization"] == "Bearer mock-test-project-42"
        body = json.loads(request.content)
        assert body == expected
        assert body["model"] == "muse-ember-1.1"
        assert body["reasoning"] == {"effort": "minimal"}
        assert body["store"] is False and body["tool_choice"] == "auto"
        return httpx.Response(
            200,
            json={
                "model": body["model"],
                "status": "completed",
                "usage": {"input_tokens": 250, "output_tokens": 20},
                "output": [
                    {
                        "type": "function_call",
                        "call_id": "test",
                        "name": "read",
                        "arguments": json.dumps({"view": "search"}),
                    }
                ],
            },
        )

    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "another-test-project")
    assert fingerprint(route) != fingerprint(provider().ROUTES[key])
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        monkeypatch.setattr(providers, "_CLIENT", client)
        message, usage = adapter.generate(key, messages, tools)
    assert message["tool_calls"][0]["function"]["name"] == "read"
    assert usage["input_tokens"] == 250


def test_vertex_never_falls_back_to_meta(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    monkeypatch.setattr(experiment, "endpoint", lambda *_: pytest.fail("direct route"))
    monkeypatch.setattr(providers, "_vertex_token", lambda *_: pytest.fail("token"))
    with pytest.raises(providers.APIError, match="GOOGLE_CLOUD_PROJECT"):
        provider().generate("ember-vertex", [], [])
    with pytest.raises(providers.APIError, match="GOOGLE_CLOUD_PROJECT"):
        experiment.vertex_ember_endpoint("../other")
    with pytest.raises(providers.APIError, match="requires Ember"):
        experiment.generate("luna-off", [], [], vertex_project="test-project-42")
