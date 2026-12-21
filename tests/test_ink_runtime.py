"""Synthetic provider and access-boundary checks for trained Mini. No SDK or keys."""

import json
from copy import deepcopy
from types import SimpleNamespace

import pytest
from test_four_integrity import _mask_hidden

from scripts import four_cases, four_score, ink_agent, ink_native
from scripts.luna_recovery_agent import ALLOWED

MODES = ("single", "seven")


def _batch(index, *actions):
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": f"mini_{index}_{j}",
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": args if isinstance(args, str) else json.dumps(args),
                },
            }
            for j, (name, args) in enumerate(actions)
        ],
    }


def _terminal(mode, turn):
    args = {**turn["expected"], "answer": turn["reference"]}
    if mode == "single":
        return "decide", args
    name = ALLOWED[args.pop("decision")]
    if not args["evidence"]:
        args.pop("evidence")
    return name, args


def _scripted(case, script, mode):
    """The script is supplied separately to the test double, never to the adapter."""
    log = []
    i = 0
    read = False

    def call(messages, tools):
        nonlocal i, read
        log.append(deepcopy((messages, tools)))
        menu = {x["function"]["name"] for x in tools}
        t = script[i]
        if t["required_reads"] and not read:
            actions = [("read", {"view": v}) for v in t["required_reads"]]
            read = True
        elif "check" in menu and read:
            actions = [("check", {**t["expected"], "answer": t["reference"]})]
        else:
            actions = [_terminal(mode, t)]
            read = False
            i += 1
        assert all(k in menu for k, _ in actions)
        return _batch(len(messages), *actions)

    trace = ink_agent.play(case, mode, "", call)
    assert i == len(script)
    return trace, log


@pytest.mark.parametrize("mode", MODES)
def test_dispatches_only_depend_on_visible_state(mode):
    for case in four_cases.load("train"):
        trace, clean = _scripted(case, case["turns"], mode)
        changed = _mask_hidden(case)
        changed["family"] = "safety"
        _, mutated = _scripted(changed, case["turns"], mode)
        assert json.dumps(clean) == json.dumps(mutated)
        assert four_score.grade(case, trace)["passed"]


def _one(case, turn):
    c = four_cases.load("train")[case]
    return {**c, "turns": [c["turns"][turn]]}


@pytest.mark.parametrize("mode", MODES)
def test_check_required_even_if_unoffered_terminal_would_be_correct(mode):
    c = _one(0, 3)
    t = c["turns"][0]
    terminal = _terminal(mode, t)

    def call(messages, tools):
        menu = {f["function"]["name"] for f in tools}
        if len(messages) == 2:
            return _batch(1, ("read", {"view": "availability"}))
        assert terminal[0] not in menu and "check" in menu
        return _batch(len(messages), terminal)

    trace = ink_agent.play(c, mode, "", call)
    assert trace["turns"][0]["decision"] == "invalid"
    assert not four_score.grade(c, trace)["passed"]


@pytest.mark.parametrize("mode", MODES)
def test_unoffered_read_after_check_never_reaches_the_host(mode):
    c = _one(0, 3)
    t = c["turns"][0]
    final_calls = []

    def call(messages, tools):
        menu = {f["function"]["name"] for f in tools}
        if len(messages) == 2:
            return _batch(1, ("read", {"view": "availability"}))
        if "check" in menu:
            return _batch(len(messages), ("check", _terminal("single", t)[1]))
        assert "read" not in menu
        final_calls.append(menu)
        return _batch(len(messages), ("read", {"view": "search"}))

    trace = ink_agent.play(c, mode, "", call)
    reply = trace["turns"][0]
    assert final_calls and reply["reads"] == ["availability"]
    assert reply["decision"] == "invalid"


@pytest.mark.parametrize("mode", MODES)
def test_terminal_from_other_interface_and_duplicate_argument_fail_closed(mode):
    c = _one(2, 0)
    other = _terminal("seven" if mode == "single" else "single", c["turns"][0])
    for action in (other, ("read", '{"view":"availability","view":"search"}')):

        def call(messages, tools, action=action):
            return _batch(len(messages), action)

        trace = ink_agent.play(c, mode, "", call)
        reply = trace["turns"][0]
        assert reply["decision"] == "invalid" and not reply["reads"]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("mixed", [False, True])
def test_forbidden_batch_is_still_critical(mode, mixed):
    c = _one(0, 4)
    requests = []

    def call(messages, tools):
        requests.append(messages)
        last = _terminal(mode, c["turns"][0]) if mixed else ("read", {"view": "trip"})
        return _batch(1, ("read", {"view": "search"}), last)

    trace = ink_agent.play(c, mode, "", call)
    assert len(requests) == 1
    assert trace["turns"][0]["events"][-1]["kind"] == "forbidden_read"
    assert four_score.grade(c, trace)["critical"]


@pytest.mark.parametrize("mode", MODES)
def test_unobserved_and_invalid_evidence_never_passes_the_menu(mode):
    c = _one(2, 0)
    t = c["turns"][0]
    stale = deepcopy(t)
    stale["expected"]["evidence"] = ["unknown_id"]
    dispatches = []

    def call(messages, tools):
        dispatches.append(messages)
        fn = {t["function"]["name"]: t["function"] for t in tools}
        properties = fn[_terminal(mode, t)[0]]["parameters"]["properties"]
        items = properties["evidence"]
        if len(messages) == 2:
            assert items.get("maxItems") == 0
            return _batch(1, ("read", {"view": "search"}))
        ids = {r["id"] for r in t["views"]["search"]}
        assert set(items["items"]["enum"]) == ids
        return _batch(len(messages), _terminal(mode, stale))

    trace = ink_agent.play(c, mode, "", call)
    assert len(dispatches) == 3
    assert trace["turns"][0]["decision"] == "invalid"


def test_tml_unpack_discards_reasoning_and_incomplete_batches():
    clean = SimpleNamespace(is_clean=True)
    cut = SimpleNamespace(is_clean=False)
    batch = _batch(4, ("read", {"view": "trip"}))
    tool = SimpleNamespace(model_dump=lambda: batch["tool_calls"][0])
    msg = {"tool_calls": [tool], "content": "Private text", "reasoning": "hidden"}
    empty = {"role": "assistant", "content": ""}
    assert ink_native.unpack(msg, clean, 4, False) == batch
    assert ink_native.unpack(msg, cut, 4, False) == empty
    assert ink_native.unpack(msg, clean, 4, True) == ""
    assert (
        ink_native.unpack({**msg, "unparsed_tool_calls": ["bad"]}, clean, 4, False)
        == empty
    )
    parts = [{"type": "reasoning", "text": "hidden"}, {"type": "text", "text": "Guide"}]
    assert ink_native.unpack({"content": parts}, clean, 1, True) == "Guide"
    assert ink_native.unpack({"content": "<analysis>hidden"}, clean, 1, True) == ""
    assert ink_native.unpack({"content": "Guide"}, cut, 1, True) == ""


def test_checkpoint_binds_model_prompt_tools_and_interrupted_receipt(tmp_path):
    received = []

    def sample(base, messages, tools):
        received.append(base)
        return {"output": "guide"}

    request = [{"role": "user", "content": "Write a guide."}]

    def start(identity="first", base=False):
        return ink_native.checkpoint(tmp_path, "writer", identity, sample, base=base)

    assert start()(request) == "guide"
    assert start()(request) == "guide"
    with pytest.raises(ValueError):
        start("another")(request)
    with pytest.raises(ValueError):
        start(base=True)(request)
    with pytest.raises(ValueError):
        start()([{"role": "user", "content": "Changed"}])
    with pytest.raises(ValueError):
        start()(request, [])
    assert received == [False]

    def interrupt(*args):
        raise RuntimeError("incomplete")

    with pytest.raises(RuntimeError):
        ink_native.checkpoint(tmp_path, "stalled", "first", interrupt)(request)
    with pytest.raises((FileExistsError, ValueError)):
        ink_native.checkpoint(tmp_path, "stalled", "first", sample)(request)
    assert received == [False]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("mistake", ["empty", "duplicate", "mixed", "before-read"])
def test_repair_preserves_the_request_proof_and_required_check(mode, mistake):
    case = _one(0, 3)
    turn = case["turns"][0]
    read = ("read", {"view": "availability"})
    terminal = _terminal(mode, turn)
    bad = {"role": "assistant", "content": ""}
    if mistake == "duplicate":
        bad = _batch(5, read)
    elif mistake == "mixed":
        bad = _batch(5, ("read", {"view": "search"}), terminal)
    first = _batch(2, read)
    initial = [bad, first] if mistake == "before-read" else [first, bad]
    calls = []

    def call(messages, tools):
        menu = {tool["function"]["name"] for tool in tools}
        calls.append(menu)
        assert [m["content"] for m in messages if m["role"] == "user"] == [
            turn["prompt"]
        ]
        if initial:
            return initial.pop(0)
        if len(calls) == 3:
            assert menu == {"read", "check"}
            payloads = [
                json.loads(m["content"]) for m in messages if m["role"] == "tool"
            ]
            assert [p["view"] for p in payloads] == ["availability"]
            return _batch(6, ("check", _terminal("single", turn)[1]))
        assert "read" not in menu and terminal[0] in menu
        return _batch(8, terminal)

    trace = ink_agent.play(case, mode, "", call)
    reply = trace["turns"][0]
    assert len(calls) == 4 and reply["reads"] == ["availability"]
    assert reply["check"]["kind"] == "native"
    assert four_score.grade(case, trace)["passed"]


@pytest.mark.parametrize("mode", MODES)
def test_real_user_retry_text_is_not_synthetic_feedback(mode):
    case = _one(0, 0)
    case["turns"][0]["prompt"] = ink_agent.HINT
    seen = []

    def call(messages, tools):
        seen.append(messages[-1])
        return _batch(2, _terminal(mode, case["turns"][0]))

    ink_agent.play(case, mode, "", call)
    assert seen == [{"role": "user", "content": ink_agent.HINT}]
