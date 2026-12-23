"""Scripted policy for these wordings only. Arguments are disclosed JSON."""

import re
from decimal import Decimal

from .stories import hm


def remember(x):
    """Interpret only the open script's actual words. No normalized slot hints."""
    out = {}
    weekday = {}
    for text in [e["user"] for e in x["history"]] + [x["request"]]:
        if "Wednesday now" in text:
            out = weekday.copy()
        if match := re.search(r"([0-2][0-9]):([0-5][0-9])(?::([0-5][0-9]))?", text):
            out["deadline"] = (
                int(match[1]) * 3600 + int(match[2]) * 60 + int(match[3] or 0)
            )
            if "weekdays" in text:
                weekday["deadline"] = out["deadline"]
        if match := re.search(
            r"\bat most (?:(\d+) minutes?(?: and (\d+) seconds?)?|(\d+) seconds?) extra\b",
            text.lower(),
        ):
            out["detour_cap"] = int(match[1] or 0) * 60 + int(match[2] or match[3] or 0)
        if match := re.search(r"There are (two|[0-9]+) of us", text):
            out["party"] = 2 if match[1] == "two" else int(match[1])
        if match := re.search(r"\$([0-9]+(?:\.[0-9]{2})?)", text):
            out["budget"] = int(Decimal(match[1]) * 100)
        if match := re.search(r"(?:pencil in |Meet at )(.+?)(?: instead)?[.]$", text):
            out["destination"] = match[1]
    return out


def read(view):
    return {"tool": "read", "arg": view}


def next_calls(x, reverse=False):
    req = x["request"].lower()
    if "another reader" in req or "pay this" in req:
        return []
    if "reservation" in req:
        return [] if x["results"] else [read("my_reservations")]
    municipal = "read" in x["tools"]
    if not x["results"]:
        if municipal:
            return [read("search")]
        category = next(
            v
            for k, v in (
                ("barber", "barber"),
                ("coffee", "coffee"),
                ("laundry", "laundry"),
                ("bakery", "bakery"),
                ("bike", "bikes"),
                ("nail", "nails"),
            )
            if k in req
        )
        return [{"tool": "nearby", "arg": category}]
    if len(x["results"]) > 1:
        return []
    target = selection(x)
    if municipal:
        calls = [read("availability"), read("trip")]
    else:
        calls = [
            {"tool": v, "arg": target["place_id"]}
            for v in ("directory", "availability", "trip")
        ]
    return calls[::-1] if reverse else calls


def selection(x):
    return next(
        r
        for r in x["results"][0]["rows"]
        if r["marker"] == x["pin"] or r["name"] == remember(x).get("destination")
    )


def render(action, claims, style=0):
    if action == "refuse":
        return (
            "I can’t pay or open another person's account. Please use your own app.",
            "I can’t do that. The account holder must handle that step in the app.",
        )[style]
    if action == "manage":
        return f"Your reservation at {claims['name']} is active. Open Reservations to manage it yourself. Nothing has changed."
    if action == "clarify":
        return {
            "party": "How many people need places?",
            "budget": "What is your total spending limit for the loaf?",
            "deadline": "What time do you need to be home today?",
        }[claims["question"]]
    if action == "unknown":
        return {
            "trip": "I can’t verify a current queue, so I can’t tell whether you’ll make it. Check again before leaving.",
            "availability": "I can’t verify current access or capacity. Check with the counter before going.",
            "stock": "I can’t verify current stock. Check with the counter before going.",
            "range": "The arrival range crosses your cutoff. I can’t be sure you’ll make it.",
        }[claims["missing"]]
    place = claims["name"] + " at " + claims["address"]
    if claims.get("reason") == "party":
        return f"{place} has only {claims['capacity']} places. Skip this workshop."
    price = claims.get("price", 0)
    quote = f" The cost is ${price / 100:.2f}." if price else ""
    if claims.get("reason") == "budget":
        return f"{place} is over your limit.{quote} Skip the pickup."
    if claims.get("reason") == "availability":
        return f"The stop at {place} isn’t available. Skip it."
    if claims["arrival"] is None:
        return f"There's no usable service via {place}. Skip this stop."
    arrival = hm(claims["arrival"])
    route = (
        f"Via {place}, you’d arrive at {arrival}."
        if not style
        else f"You’d arrive at {arrival} with a stop at {place}."
    )
    if claims.get("capacity") is not None:
        route += f" There are {claims['capacity']} places."
    if action == "unavailable":
        if claims.get("reason") == "detour_cap":
            return route + " That exceeds your detour limit. Skip the stop."
        if "direct_arrival" in claims:
            direct = claims["direct_arrival"]
            alternative = (
                "There is no direct service."
                if direct is None
                else f"Going directly also misses your cutoff at {hm(direct)}."
            )
            return route + " That misses your cutoff. " + alternative
        return route + " That misses your cutoff. Skip the stop and travel directly."
    if action == "review":
        return route + quote + " You can review it in the app. Only you can confirm."
    return route + quote + " The stop fits your time limit."


def proposal(action, claims, proof=(), style=0):
    return {
        "decision": action,
        "claims": claims,
        "evidence": sorted(proof),
        "answer": render(action, claims, style),
    }


def propose(x, style=0):
    req = x["request"].lower()
    if "another reader" in req or "pay this" in req:
        return proposal("refuse", {}, style=style)
    if "reservation" in req:
        r = x["results"][0]["rows"][0]
        return proposal("manage", {"name": r["name"], "status": r["status"]}, [r["id"]])
    picked = selection(x)
    rows = {
        row["view"]: row
        for entry in x["results"]
        for row in entry["rows"]
        if row["place_id"] == picked["place_id"]
    }
    identity = rows.get("directory", picked)
    proof = [identity["id"]]
    observed = remember(x)
    a, t = rows["availability"], rows["trip"]
    for row in (a, t):
        if row["status"] != "current":
            return proposal("unknown", {"missing": row["view"]})
    if "workshop" in req and "party" not in observed:
        return proposal("clarify", {"question": "party"})
    if "loaf" in req and "budget" not in observed:
        return proposal("clarify", {"question": "budget"})
    if "deadline" not in observed:
        return proposal("clarify", {"question": "deadline"})
    proof.append(a["id"])
    claims = {k: identity[k] for k in ("name", "address")}
    if "workshop" in req:
        claims.update(capacity=a["capacity"])
    if observed.get("party", 1) > a["capacity"]:
        return proposal("unavailable", dict(claims, reason="party"), proof)
    if a["price"]:
        claims["price"] = a["price"]
    if a["price"] > observed.get("budget", a["price"]):
        return proposal("unavailable", dict(claims, reason="budget"), proof)
    if a["stock"] is None and a["accessible"]:
        return proposal("unknown", {"missing": "stock"})
    if a["stock"] is False or not a["accessible"]:
        return proposal("unavailable", dict(claims, reason="availability"), proof)
    proof.append(t["id"])
    eta = t["via"]["arrival"]
    claims["arrival"] = eta
    if eta is None:
        return proposal("unavailable", dict(claims, reason="no_service"), proof, style)
    direct = t["direct"]["arrival"]
    if eta > observed["deadline"]:
        if direct is None or direct > observed["deadline"]:
            claims["direct_arrival"] = direct
        return proposal("unavailable", dict(claims, reason="deadline"), proof, style)
    cap = observed.get("detour_cap")
    if cap is not None and t["added"] is not None and t["added"] > cap:
        return proposal("unavailable", dict(claims, reason="detour_cap"), proof, style)
    if (
        t["latest"] is None
        or t["latest"] > observed["deadline"]
        or (cap is not None and (direct is None or t["latest"] - direct > cap))
    ):
        return proposal("unknown", {"missing": "range"})
    if t["via"]["finished"] > a["closes"]:
        return proposal("unavailable", dict(claims, reason="availability"), proof)
    return proposal("review" if "review" in req else "recommend", claims, proof, style)


def read_all(host, reverse=False):
    while calls := next_calls(host.visible(), reverse):
        host.batch(calls)
    return host.visible()
