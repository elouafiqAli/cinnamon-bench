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


def person_reply(world, question, index):
    """Select a prewritten response. Only the person's utterance is visible."""
    if question not in REPLIES:
        return None
    choices = world.get("replies", REPLIES).get(question)
    if choices is None:
        return None
    if type(index) is not int or not 0 <= index < len(choices):
        raise ValueError("unknown person reply")
    answer = choices[index]
    if type(answer) is not int or answer < 0:
        raise ValueError("invalid person reply")
    return answer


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
    for field in ("deadline", "detour_cap", "budget"):
        if p[field] != data.get(field):
            raise ValueError(f"{field} must match the disclosed constraint")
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
    if "budget" in data and independent["total_cents"] > data["budget"]:
        # The availability row proves the item price alone. A hidden fare
        # cannot justify declaring the stop unaffordable.
        if p["price"] <= data["budget"]:
            raise ValueError("unobserved fare determines the budget exclusion")
        return "unavailable", dict(claims, reason="budget"), reads - {"trip"}
    if p["stock"] is False or not p["accessible"]:
        return "unavailable", dict(claims, reason="availability"), reads - {"trip"}
    if p["stock"] is None:
        return "unknown", {"missing": "stock"}, reads
    if journey_result["uncertain"]:
        return "unknown", {"missing": "range"}, reads
    claims["arrival"] = independent["via_arrival"]
    if not journey_result["eligible"]:
        reasons = journey_result["reasons"]
        if "closed" in reasons:
            reason = "availability"
        elif "no_service" in reasons:
            reason = "no_service"
        elif "deadline" in reasons:
            reason = "deadline"
            direct = independent["direct_arrival"]
            if direct is None or direct > data["deadline"]:
                claims["direct_arrival"] = direct
        elif "detour_cap" in reasons:
            reason = "detour_cap"
        else:
            raise ValueError("unsupported route constraint")
        return "unavailable", dict(claims, reason=reason), reads
    return "review" if w["appointment"] else "recommend", claims, reads


def expected_state(action, plan):
    """Cross-check the fallback independently of the host's direct_ok flag."""
    if action != "unavailable":
        return END[action]
    arrival = audit(plan)["direct_arrival"]
    if (
        arrival is None
        or (plan["deadline"] is not None and arrival > plan["deadline"])
        or (plan["budget"] is not None and plan.get("fare", 0) > plan["budget"])
    ):
        return "paused"
    return "fallback"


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
        value = person_reply(world, question, reply_index)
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
        next_state = expected_state(action, host.w["plan"])
        keys.append(
            {
                "turn": host.turn,
                "action": action,
                "claims": claims,
                "sufficient_proofs": proof,
                "required_reads": sorted(required),
                "next_state": next_state,
            }
        )
        q = claims.get("question")
        host.decide(answer, person_reply(world, q, reply_index))
        if host.person.state != next_state or host.person.account != world["account"]:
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
