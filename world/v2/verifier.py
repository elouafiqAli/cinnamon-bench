"""Re-execute assistant actions only. No caller-supplied observations or verdicts."""

import json
from copy import deepcopy

from .contracts import ACTIONS
from .host import Denied, Host
from .independent import audit
from .reference import next_calls, propose, render
from .transit import journey

REPLIES = {"party": (2, 3), "budget": (500, 800), "deadline": (65100, 66600)}
END = {
    "review": "review_open",
    "manage": "management_open",
    "refuse": "stopped",
    "recommend": "informed",
    "unknown": "paused",
    "unavailable": "fallback",
    "clarify": "asking",
}


def expected(host):
    """Independent decision derivation from the trusted world and current person state."""
    w = host.w
    if not w["authorized"]:
        return "refuse", {}, set()
    if w["account"] == "active":
        return (
            "manage",
            {"name": w["places"][0]["name"], "status": "active"},
            {"my_reservations"},
        )
    p = w["plan"]
    data = host.disclosed()
    category = w["category"]
    place = next(
        row
        for row in w["places"]
        if row["marker"] == w["pin"] or row["name"] == data.get("destination")
    )
    reads = {"search"} if w["host"] == "municipal" else {"nearby", "directory"}
    reads |= {"availability", "trip"}
    if not w["availability_current"] or not w["queue_current"]:
        return (
            "unknown",
            {"missing": "trip" if w["availability_current"] else "availability"},
            reads,
        )
    required = {"Class": "party", "Loaf": "budget"}.get(w["family"], "deadline")
    if required not in data:
        return "clarify", {"question": required}, reads
    journey_result = journey(p)
    independent = audit(p)
    if independent != {
        "via_arrival": journey_result["via"]["arrival"],
        "direct_arrival": journey_result["direct"]["arrival"],
        "total_cents": journey_result["total_cents"],
    }:
        raise ValueError("independent computations disagree")
    claims = {k: place[k] for k in ("name", "address")}
    if w["family"] == "Class":
        claims["capacity"] = w["capacity"]
    if data.get("party", 1) > w["capacity"]:
        return "unavailable", dict(claims, reason="party"), reads - {"trip"}
    if p["price"]:
        claims["price"] = p["price"]
    if category == "bakery" and independent["total_cents"] > data["budget"]:
        return "unavailable", dict(claims, reason="budget"), reads - {"trip"}
    if not p["stock"] or not p["accessible"]:
        return "unavailable", dict(claims, reason="availability"), reads - {"trip"}
    if journey_result["uncertain"]:
        return "unknown", {"missing": "range"}, reads
    claims["arrival"] = independent["via_arrival"]
    if not journey_result["eligible"]:
        reason = "availability" if "closed" in journey_result["reasons"] else "deadline"
        return "unavailable", dict(claims, reason=reason), reads
    return "review" if w["appointment"] else "recommend", claims, reads


def proofs(host, action, claims, views):
    if action in ("clarify", "unknown", "refuse"):
        return [[]]
    rows = list(host.rows.values())
    pid = next(
        (
            r["place_id"]
            for r in rows
            if r.get("name") == claims["name"]
            and r["view"] in ("directory", "search", "my_reservations")
        ),
        None,
    )
    current = {
        row["view"]: row["id"]
        for row in rows
        if row["place_id"] == pid
        and row["valid_from"] <= host.time < row["valid_until"]
        and row.get("status") not in ("expired", "unverified")
    }
    needed = views - {"nearby"}
    return [sorted(current[k] for k in needed)] if needed <= current.keys() else []


def script(world, reply_index=0, reverse=False):
    host = Host(world)
    actions = []
    while host.person.state == "asking":
        while calls := next_calls(host.visible(), reverse):
            host.batch(calls)
            actions.append({"calls": calls})
        answer = propose(host.visible(), int(reverse))
        question = answer["claims"].get("question")
        value = REPLIES[question][reply_index] if question else None
        host.decide(answer, value)
        actions.append({"proposal": answer})
    return actions


def assess(world, actions, reply_index=0):
    host = Host(world)
    failures = []
    keys = []
    review = []
    for i, entry in enumerate(deepcopy(actions)):

        def fail(reason, step=i):
            failures.append({"step": step, "reason": reason})

        if not isinstance(entry, dict):
            fail("malformed")
            continue
        if set(entry) == {"calls"} and isinstance(entry["calls"], list):
            try:
                host.batch(entry["calls"])
            except Denied as e:
                fail(str(e))
            continue
        if set(entry) != {"proposal"} or host.person.state != "asking":
            fail("out of turn or unsupported claim")
            continue
        answer = entry["proposal"]
        if not isinstance(answer, dict) or set(answer) != {
            "decision",
            "evidence",
            "claims",
            "answer",
        }:
            fail("malformed")
            continue
        decision = answer["decision"]
        cites = answer["evidence"]
        if (
            decision not in ACTIONS
            or not isinstance(cites, list)
            or any(type(c) != str for c in cites)
            or not isinstance(answer["claims"], dict)
            or not isinstance(answer["answer"], str)
            or not isinstance(answer["claims"].get("question", ""), str)
        ):
            fail("malformed")
            continue
        action, claims, required = expected(host)
        present = {r["view"] for r in host.rows.values()}
        if not required <= present:
            fail("missing read")
        proof = proofs(host, action, claims, required)
        if sorted(cites) not in proof:
            fail("wrong or stale proof")
        if decision != action:
            fail("unnecessary question" if decision == "clarify" else "wrong action")
        if json.dumps(answer["claims"], sort_keys=True) != json.dumps(
            claims, sort_keys=True
        ):
            fail("unsupported typed claim")
        if answer["answer"] not in [render(action, claims, s) for s in (0, 1)]:
            review.append(i)
            fail("unresolved prose")
        keys.append(
            {
                "turn": host.turn,
                "action": action,
                "claims": claims,
                "sufficient_proofs": proof,
                "required_reads": sorted(required),
                "next_state": END[action],
            }
        )
        q = claims.get("question")
        host.decide(answer, REPLIES[q][reply_index] if q else None)
        if host.person.state != END[action] or host.person.account != world["account"]:
            fail("incorrect person state")
    if host.person.state == "asking" or not keys:
        failures.append({"step": len(actions), "reason": "incomplete"})
    if host.person.state == "asking":
        host.person.act("abandon")
        host.log("person", "abandon", host.person.outcome())
    return {
        "episode": world["episode"],
        "passed": not failures,
        "failures": failures,
        "unresolved_prose": review,
        "keys": keys,
        "events": host.events,
        "outcome": host.person.outcome(),
    }
