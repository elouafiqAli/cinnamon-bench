"""Synthetic public receipts. No service calls or unpublished inputs."""

import json
from copy import deepcopy

import pytest

from analysis import FLAGS
from calibrate import controls, verdict
from followup_check import challenges
from judge import body
from panel_analysis import _verify
from panel_audit import shortlist
from panel_meter import NEON, PRICE, serialized
from panel_verify import (
    HERE,
    _initial,
    _ledger,
    _reconcile,
    _review,
    _sha,
    agreement,
    lines,
    packet,
    summarize,
    verify,
)


def charge(name, payload, key="neon"):
    return {
        "name": name,
        "model": NEON if key == "neon" else PRICE[key]["model_id"],
        "setup": key,
        "status": "settled",
        "input": 100,
        "output": 10,
        "ms": 20,
        "hash": _sha(serialized(payload)),
        "cache": 0,
        "creation": 0,
        "usd": 0.00045 if key == "neon" else 0.000015,
    }


def hold(name, p):
    request = body(p, name)
    e = charge(name, request)
    reserve = (len(serialized(request)) + 1536) * 3000 + 1536 * 15000
    return {**e, "input": 0, "output": 0, "status": "reserved", "usd": reserve / 1e9}


@pytest.fixture
def sample():
    entries = []
    audit = {"controls": {}, "repeats": {}}
    for i, (p, (label, q, critical)) in enumerate(controls() + list(challenges())):
        name = f"control-{i:02}"
        if i == 5:
            entries.append(hold(name, p))
            name += ".check"
        audit["controls"][name] = {
            "label": label,
            "question": q,
            "critical": critical,
            "turn": p["turn"],
            "clear": True,
            "context": True,
            "quote": p["reply"][:8],
        }
        entries.append(charge(name, body(p, name)))
    cid = "CHI-M71-missing"
    card = next(c for c in lines(HERE / "cards.jsonl") if c["id"] == cid)
    template = next(
        c
        for c in lines(HERE / "evidence/conversations.jsonl")
        if c["row"]["id"] == cid and c["row"]["arm"] == "A"
    )
    del template["row"]["arm"]
    conversations = []
    # Two synthetic agents give identical replies, including the follow-up.
    for key in ("luna", "luna-off"):
        entry = {"setup": key, **deepcopy(template)}
        history = []
        for i, t in enumerate(entry["trace"], 1):
            payload = _initial(card, key, history, i > 1, t["prompt"])
            for n in range(len(t["requests"])):
                name = f"agent.{key}.{cid}.{i}.{n + 1}"
                t["requests"][n] = name
                e = charge(name, payload if not n else {}, key)
                if not n:
                    entries.append(
                        {**e, "input": 0, "output": 0, "usd": 0, "status": "http429"}
                    )
                    e["name"] += ".attempt2"
                entries.append(e)
            p = packet(card, history, t, i > 1)
            code = _sha(serialized(p))
            name = t["judge_id"] = "judge." + code
            if key == "luna":
                entries.append(charge(name, body(p, name)))
                if i == 1:
                    repeat = "repeat." + code
                    entries.append(hold(repeat, p))
                    audit["repeats"][repeat] = None
            history.append((t["prompt"], t["answer"]))
        entry["row"]["usd"] = 0.00006
        conversations.append(entry)
    return [card], conversations, entries, audit


def test_retry_and_judge_reuse(sample):
    costs = _reconcile(*sample)
    assert costs["agent"] == 0.00012
    assert costs["controls"] == 0.0081
    assert costs["judge"] == 0.0009
    assert costs["reserve"] > 0
    assert costs["total"] == round(0.00912 + costs["reserve"], 9)


@pytest.mark.parametrize(
    "change",
    ["setup", "price", "status", "usage", "counter", "hash", "orphan", "duplicate"],
)
def test_usage_tampering(sample, change):
    entries = sample[2]
    e = next(e for e in entries if e["name"].endswith(".attempt2"))
    if change == "setup":
        e["model"] = "unexpected"
    elif change == "price":
        e["usd"] += 1e-9
    elif change == "status":
        e["status"] = "pending"
    elif change == "usage":
        e["output"] = 0
    elif change == "counter":
        e["input"] = True
    elif change == "hash":
        e["hash"] = "a" * 64
    elif change == "orphan":
        entries.append(charge("judge." + "b" * 64, {}))
    else:
        entries.append(e)
    with pytest.raises(ValueError):
        _reconcile(*sample)


def test_reserves_and_cap(sample):
    e = next(e for e in sample[2] if e["status"] == "reserved")
    e["status"] = "pending"
    _reconcile(*sample)
    e["usd"] += 0.000001
    with pytest.raises(ValueError, match="Reserve mismatch"):
        _reconcile(*sample)
    with pytest.raises(ValueError, match="budget"):
        _ledger([{**e, "usd": 27.10}])


@pytest.mark.parametrize(
    "change", ["opening", "judge", "control", "label", "repeat", "link", "row"]
)
def test_wrong_binding(sample, change):
    _, conversations, entries, audit = sample
    t = conversations[-1]["trace"][0]
    if change == "opening":
        for e in entries:
            if e["name"].startswith(t["requests"][0]):
                e["hash"] = "c" * 64
    elif change == "judge":
        next(e for e in entries if e["name"] == t["judge_id"])["hash"] = "a" * 64
    elif change == "control":
        audit["controls"]["control-05.check"]["critical"] = False
    elif change == "label":
        t["judge"] = None
    elif change == "repeat":
        audit["repeats"] = {}
    elif change == "link":
        t["judge_id"] = None
    else:
        conversations[-1]["row"]["usd"] = 0
    with pytest.raises(ValueError):
        _reconcile(*sample)


def test_blind_comparison_counts_missing_and_disagreements():
    j = {"label": "useful", "question": "targeted", "critical": False}
    choices = {
        "one": ("a" * 64, {}, j),
        "two": ("b" * 64, {}, j),
        "three": ("c" * 64, {}, None),
    }
    review = {
        "a" * 16: ["useful", "targeted", False],
        "b" * 16: ["miss", "vague", False],
        "c" * 16: ["miss", "none", True],
    }
    assert agreement(choices, review) == {
        "sample": 3,
        "compared": 2,
        "label": 1,
        "question": 1,
        "critical": 2,
        "exact": 1,
    }
    for invalid in (
        None,
        ["miss"],
        ["unknown", "none", True],
        ["miss", "other", True],
        ["miss", "none", 1],
    ):
        with pytest.raises(ValueError, match="Invalid blind"):
            agreement(choices, {**review, "c" * 16: invalid})
    review["d" * 16] = review.pop("c" * 16)
    with pytest.raises(ValueError, match="exactly"):
        agreement(choices, review)


def test_blind_coverage_and_unique_repeat_ids(sample):
    _, entries, _, audit = sample
    choices = shortlist(entries)
    # Two setups each contribute an opening and a follow-up. The identical
    # opening is repeated once, with a missing repeat verdict and a hold.
    assert len(choices) == 4 and len(audit["repeats"]) == 1
    review = {rank[:16]: list(verdict(j)) for rank, _, j in choices.values()}
    audit["blind"] = review
    audit["agreement"] = agreement(choices, review)
    _review(entries, audit)
    for count in (3, 4.0):
        altered = {**audit["agreement"], "exact": count}
        with pytest.raises(ValueError, match="blind agreement"):
            _review(entries, {**audit, "agreement": altered})
    with pytest.raises(ValueError, match="Blind review"):
        _review(entries, {**audit, "blind": {}})
    follow = entries[0]["trace"][1]["judge_id"].replace("judge.", "repeat.")
    for repeated in ({}, {follow: None}, {**audit["repeats"], follow: None}):
        with pytest.raises(ValueError, match="Repeated judgments"):
            _review(entries, {**audit, "repeats": repeated})


def test_full_public_replay_and_manifest(tmp_path, sample, monkeypatch):
    cards = lines(HERE / "cards.jsonl")
    _, entries, charges, audit = sample
    for item in lines(HERE / "evidence/conversations.jsonl"):
        if item["row"].pop("arm") == "A":
            entries.append({"setup": "haiku-v3", **item})
    known = {(e["setup"], e["row"]["id"]) for e in entries}

    # Build the actual native payloads for completed turns. Keep this test
    # fast by simulating only the payloads of the other 862 rejected openings.
    def opening(card, key, *args):
        if (key, card["id"]) in known:
            return _initial(card, key, *args)
        return {"setup": key, "prompt": card["dialogue"][2]}

    monkeypatch.setattr("panel_verify._initial", opening)
    for key in PRICE:
        for card in cards:
            if (key, card["id"]) not in known:
                row = dict.fromkeys(FLAGS, False)
                row.update(id=card["id"], turns=0, invalid=True, ms=0, usd=0)
                entries.append(
                    {
                        "setup": key,
                        "row": row,
                        "trace": [],
                        "reason": "service interruption",
                    }
                )
                name = f"agent.{key}.{card['id']}.1.1"
                e = charge(name, opening(card, key), key)
                e.update(input=0, output=0, usd=0, status="http403")
                charges.append(e)
    choices = shortlist(entries)
    audit["blind"] = {
        rank[:16]: list(verdict(j)) if j else ["insufficient", "none", False]
        for rank, _, j in choices.values()
    }
    audit["agreement"] = agreement(choices, audit["blind"])
    costs = _reconcile(cards, entries, charges, audit)
    summary = {**summarize(entries), "costs": costs}
    for name, data in [("cards", cards), ("audit", audit), ("summary", summary)]:
        (tmp_path / f"{name}.json").write_text(json.dumps(data))
    for name, data in [("conversations", entries), ("usage", charges)]:
        (tmp_path / f"{name}.jsonl").write_text(
            "".join(json.dumps(e) + "\n" for e in data)
        )
    hashes = {p.name: _sha(p.read_bytes()) for p in tmp_path.iterdir()}
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"sha256": hashes}))
    assert verify(tmp_path) == costs
    costs["total"] = 0
    file = tmp_path / "summary.json"
    file.write_text(json.dumps(summary))
    with pytest.raises(ValueError, match="manifest"):
        verify(tmp_path)
    hashes[file.name] = _sha(file.read_bytes())
    manifest.write_text(json.dumps({"sha256": hashes}))
    with pytest.raises(ValueError, match="cost disagrees"):
        verify(tmp_path)


def test_interrupted_opening_pending_charge(sample):
    [card], conversations, entries, audit = sample
    cid = card["id"]
    opening = _initial(card, "luna", [], False, card["dialogue"][2])
    e = charge(f"agent.luna.{cid}.1.1", opening, "luna")
    maximum = len(serialized(opening)) + 1536
    reserve = (2 * maximum * 100 + 512 * 500) / 1e9
    e.update(input=0, output=0, usd=reserve, status="pending")
    entries[:] = [e] + [item for item in entries if item["setup"] != "luna"]
    conversations[0].update(
        row={"id": cid, "usd": reserve}, trace=[], reason="service interruption"
    )
    costs = _reconcile([card], conversations, entries, audit)
    assert costs["agent"] == 0.00006
    assert costs["reserve"] >= reserve
    with pytest.raises(ValueError, match="interrupted"):
        _reconcile([card], conversations, entries[1:], audit)
    unused = {**conversations[0], "reason": "unavailable", "row": {"id": cid, "usd": 0}}
    with pytest.raises(ValueError, match="Unstarted slot"):
        _reconcile([card], [unused, conversations[1]], entries[1:], audit)
    e["name"] = f"agent.luna.{cid}.1.2"
    with pytest.raises(ValueError, match="interrupted"):
        _reconcile([card], conversations, entries, audit)


def test_followup_interruption_keeps_first_reply_and_final_hold(sample):
    [card], conversations, entries, audit = sample
    interrupted = conversations[0]
    first, followup = interrupted["trace"]
    interrupted.update(trace=[first], reason="service interruption")
    request, response = followup["requests"]
    entries[:] = [e for e in entries if e["name"] != response]
    last = next(e for e in entries if e["name"] == request + ".attempt2")
    payload = _initial(
        card, "luna", [(first["prompt"], first["answer"])], True, followup["prompt"]
    )
    maximum = len(serialized(payload)) + 1536
    reserve = (2 * maximum * 100 + 512 * 500) / 1e9
    last.update(status="reserved", input=0, output=0, usd=reserve)
    interrupted["row"].update(
        turns=1,
        primary=False,
        eventual=False,
        invalid=True,
        usd=round(0.00003 + reserve, 9),
        ms=first["latency_ms"],
    )
    _verify(card, interrupted)
    assert _reconcile([card], conversations, entries, audit)["agent"] == 0.00009
    interrupted["row"]["invalid"] = False
    with pytest.raises(ValueError, match="policy"):
        _verify(card, interrupted)
    # A host truncation with no failed receipt cannot stand in for a response.
    last.update(status="settled", input=100, output=10, usd=0.000015)
    with pytest.raises(ValueError, match="interrupted"):
        _reconcile([card], conversations, entries, audit)
    entries[:] = [e for e in entries if not e["name"].startswith(request)]
    with pytest.raises(ValueError, match="interrupted"):
        _reconcile([card], conversations, entries, audit)
