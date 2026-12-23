"""Finite, simulated walking and scheduled-transit paths, v2.

Clocks are elapsed seconds since the local service midnight. Each path has
one first line and optionally one connecting line. Ride times are constant
per line, so taking the first feasible departure minimizes arrival time.
No inference clock, wall time or external service enters the calculation.
"""

from copy import deepcopy
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

ZONES = {"CHI": "America/Chicago", "PHL": "America/New_York"}


def _integer(value, field):
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a nonnegative integer")
    return value


def _midnight(plan):
    day = date.fromisoformat(plan["date"])
    return datetime.combine(day, time.min, ZoneInfo(ZONES[plan["city"]]))


def local_stamp(plan, seconds):
    """Unambiguous local timestamp, also for overnight trains and DST folds."""
    midnight = _midnight(plan)
    instant = midnight.astimezone(UTC) + timedelta(seconds=_integer(seconds, "time"))
    return instant.astimezone(midnight.tzinfo).isoformat()


def elapsed(plan, wall, *, fold=None):
    """Resolve a service-day local HH:MM[:SS], rejecting gaps and implicit folds."""
    midnight = _midnight(plan)
    clock = time.fromisoformat(wall)
    if clock.tzinfo is not None or clock.microsecond:
        raise ValueError("local service time in whole seconds required")
    if fold not in (None, 0, 1):
        raise ValueError("fold must be 0 or 1")
    stamp = datetime.combine(midnight.date(), clock, midnight.tzinfo)
    instants = [stamp.replace(fold=n).astimezone(UTC) for n in (0, 1)]
    if instants[0].astimezone(midnight.tzinfo) != stamp:
        raise ValueError("nonexistent local time")
    if instants[0] != instants[1] and fold is None:
        raise ValueError("ambiguous local time requires fold=0 or fold=1")
    return int((instants[fold or 0] - midnight.astimezone(UTC)).total_seconds())


def coffee(city, queue_seconds):
    """Tuesday after work. The two pilots share the canonical boarding boundary."""
    ZONES[city]  # Validate city before generating identifiers.
    return {
        "version": 2,
        "city": city,
        "date": "2026-06-16",
        "origin": f"{city}-office",
        "destination": f"{city}-home",
        "start": 17 * 3600 + 30 * 60,
        "deadline": 18 * 3600 + 15 * 60,
        "direct_walk": 180,
        "shop_walk": 240,
        "queue": queue_seconds,
        "service": 180,
        "platform_walk": 300,
        "opens": 7 * 3600,
        "closes": 19 * 3600,
        "margin": 60,
        "departures": [63300, 63900, 64800],
        "ride": 1200,
        "final_walk": 300,
        "price": 450 if city == "CHI" else 475,
        "budget": 600,
        "stock": True,
        "accessible": True,
        "detour_cap": None,
        "line": f"{city}-evening",
        "transfer": None,
    }


def transfer(city, change_seconds):
    """Morning civic stop followed by two trains. Change only transfer walking."""
    shift = 0 if city == "CHI" else 600
    start = 8 * 3600 + shift
    plan = coffee(city, 0)
    plan.update(
        origin=f"{city}-home",
        destination=f"{city}-work",
        start=start,
        deadline=start + 45 * 60,
        departures=[start + m * 60 for m in (5, 15, 30)],
        ride=540,
        line=f"{city}-feeder",
        price=0,
        budget=None,
        transfer={
            "walk": change_seconds,
            "margin": 60,
            "departures": [start + m * 60 for m in (18, 27, 42)],
            "ride": 720 if city == "CHI" else 660,
            "accessible": True,
            "line": f"{city}-connector",
        },
        final_walk=180 if city == "CHI" else 240,
    )
    return plan


def rebase(plan, now, *, position, direct_walk, shop_walk, platform_walk=None):
    """Replan from a measured position. Durations are the *remaining* walks."""
    if _integer(now, "now") < plan["start"]:
        raise ValueError("cannot move backward")
    updated = deepcopy(plan)
    updated.update(
        origin=position, start=now, direct_walk=direct_walk, shop_walk=shop_walk
    )
    if platform_walk is not None:
        updated["platform_walk"] = platform_walk
    return updated


def _board(line, platform):
    ready = platform + _integer(line["margin"], "margin")
    # Match disruptions to scheduled departures before ordering actual departures.
    cancelled = {_integer(x, "cancellation") for x in line.get("cancelled", [])}
    delays = {int(k): _integer(v, "delay") for k, v in line.get("delays", {}).items()}
    offered = []
    for departure in line["departures"]:
        _integer(departure, "departure")
        actual = departure + delays.get(departure, 0)
        if departure not in cancelled and actual >= ready:
            offered.append((actual, departure))
    actual, scheduled = min(offered, default=(None, None))
    return {
        "line": line["line"],
        "platform": platform,
        "ready": ready,
        "scheduled": scheduled,
        "departure": actual,
        "arrival": None if actual is None else actual + _integer(line["ride"], "ride"),
    }


def _path(plan, platform, available):
    row = {
        "platform": platform,
        "ready": None,
        "departure": None,
        "arrival": None,
        "legs": [],
    }
    if platform is None or not available:
        return row
    first = _board(plan, platform)
    row.update(ready=first["ready"], departure=first["departure"])
    row["legs"].append(first)
    change = plan["transfer"]
    if first["arrival"] is not None and change and change["accessible"]:
        platform = first["arrival"] + _integer(change["walk"], "transfer walk")
        row["legs"].append(_board(change, platform))
    if change and not change["accessible"]:
        return row
    last = row["legs"][-1]["arrival"]
    if last is not None:
        row["arrival"] = last + plan["final_walk"]
    return row


def journey(plan):
    """Compare a single stop with going directly, using identical service.

    eligible is true only when the whole reported interval fits. If uncertainty
    could change the answer, uncertain is true and the host must not infer
    unavailability. The caller handles permissions and authenticates inputs.
    """
    for field in (
        "start",
        "direct_walk",
        "shop_walk",
        "platform_walk",
        "service",
        "opens",
        "closes",
        "final_walk",
        "price",
    ):
        _integer(plan[field], field)
    for field in ("budget", "deadline", "detour_cap", "queue", "queue_max"):
        if plan.get(field) is not None:
            _integer(plan[field], field)
    if type(plan["accessible"]) is not bool or (
        plan["transfer"] and type(plan["transfer"]["accessible"]) is not bool
    ):
        raise ValueError("access must be confirmed")
    if plan["stock"] is not None and type(plan["stock"]) is not bool:
        raise ValueError("stock must be boolean or absent")
    now = plan["start"]
    deadline = plan["deadline"]
    queue = plan["queue"]
    upper = plan.get("queue_max", queue)
    if queue is not None and (upper is None or upper < queue):
        raise ValueError("reversed queue interval")
    active_day = _midnight(plan).weekday() in plan.get("weekdays", range(7))
    current = plan.get("valid_from", 0) <= now < plan.get("valid_until", now + 1)
    available = current and active_day
    direct = _path(plan, now + plan["direct_walk"], available)
    direct_at = direct["arrival"]
    fare = _integer(plan.get("fare", 0), "fare")
    direct_ok = (
        direct_at is not None
        and (deadline is None or direct_at <= deadline)
        and (plan["budget"] is None or fare <= plan["budget"])
    )
    total = plan["price"] + fare
    failures, gaps = [], []
    if plan["budget"] is not None and total > plan["budget"]:
        failures.append("budget")
    if plan["stock"] is None:
        gaps.append("missing_stock")
    elif plan["stock"] is False:
        failures.append("stock")
    if not plan["accessible"]:
        failures.append("access")
    if not current:
        gaps.append("validity")
    elif not active_day:
        failures.append("no_service")
    elif plan["transfer"] and not plan["transfer"]["accessible"]:
        failures.append("transfer_access")
    if queue is None:
        gaps.append("missing_queue")
    if deadline is None:
        gaps.append("missing_deadline")

    def candidate(wait):
        entered = now + plan["shop_walk"]
        begin = max(entered, plan["opens"])
        finish = None if wait is None else begin + wait + plan["service"]
        platform = None if finish is None else finish + plan["platform_walk"]
        route = _path(plan, platform, available)
        route.update(reached=entered, queue_start=begin, finished=finish)
        arrival = route["arrival"]
        added = None if arrival is None or direct_at is None else arrival - direct_at
        blocked = []
        if finish is not None and (begin >= plan["closes"] or finish > plan["closes"]):
            blocked.append("closed")
        if (
            arrival is None
            and available
            and wait is not None
            and "transfer_access" not in failures
        ):
            blocked.append("no_service")
        if arrival is not None and deadline is not None and arrival > deadline:
            blocked.append("deadline")
        if (
            plan["detour_cap"] is not None
            and added is not None
            and added > plan["detour_cap"]
        ):
            blocked.append("detour_cap")
        return route, added, blocked

    via, added, blocked = candidate(queue)
    # Even an unknown, nonnegative wait cannot rescue an impossible zero-wait trip.
    # Never report the optimistic bound as an observed itinerary.
    if queue is None:
        _, _, blocked = candidate(0)
    failures.extend(blocked)
    latest = via["arrival"]
    if queue is not None and queue != upper:
        late, _, late_blocked = candidate(upper)
        latest = late["arrival"]
        if not blocked and late_blocked:
            gaps.append("queue_range")
    if added is None and via["arrival"] is not None and plan["detour_cap"] is not None:
        gaps.append("missing_comparator")
    return {
        "direct": direct,
        "via": via,
        "added": added,
        "direct_ok": direct_ok,
        "eligible": not failures and not gaps,
        "uncertain": bool(gaps) and not failures,
        "latest": latest,
        "reasons": failures + gaps,
        "total_cents": total,
    }


def compare_stops(plan, stops):
    """Compare a complete, nonempty set of authorized stop overlays.

    Each overlay can change only stop attributes. Authorization, evidence
    freshness and completeness of discovery remain the host's responsibility.
    """
    fields = {
        "shop_walk",
        "queue",
        "queue_max",
        "service",
        "platform_walk",
        "opens",
        "closes",
        "price",
        "stock",
        "accessible",
    }
    if not stops:
        raise ValueError("no observed alternatives")
    itineraries = {}
    for identifier, overlay in stops.items():
        if set(overlay) - fields:
            raise ValueError("a stop cannot change the shared trip or constraints")
        itineraries[identifier] = journey({**plan, **overlay})
    return {
        "trips": itineraries,
        "eligible": sorted(k for k, v in itineraries.items() if v["eligible"]),
        "unresolved": sorted(k for k, v in itineraries.items() if v["uncertain"]),
        "all_ruled_out": all(
            not trip["eligible"] and not trip["uncertain"]
            for trip in itineraries.values()
        ),
    }
