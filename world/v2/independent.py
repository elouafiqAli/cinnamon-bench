"""Evaluator-only calculation for the v2 pilot.

Exhaust the Cartesian product of departures, independent of the simulator's
greedy boarding logic. Check money as decimal dollars. No host calls or keys.
"""

from datetime import date
from decimal import Decimal
from itertools import product


def _trains(line):
    changes = {str(k): v for k, v in line.get("delays", {}).items()}
    for t in line["departures"]:
        if t not in line.get("cancelled", ()):
            yield t + changes.get(str(t), 0)


def audit(plan):
    """Compute earliest possible path times and quoted amount, before eligibility."""
    start = plan["start"]
    change = plan["transfer"]
    running = (
        start >= plan.get("valid_from", 0)
        and start < plan.get("valid_until", start + 1)
        and date.fromisoformat(plan["date"]).weekday() in plan.get("weekdays", range(7))
        and (not change or change["accessible"])
    )
    direct, via = [], []
    if running:
        connections = _trains(change) if change else (None,)
        for train, connection in product(_trains(plan), connections):
            end = train + plan["ride"]
            if change:
                if connection - end < change["walk"] + change["margin"]:
                    continue
                end = connection + change["ride"]
            arrival = end + plan["final_walk"]
            # Work backward from a train's boarding deadline.
            last_board = train - plan["margin"]
            if last_board - plan["direct_walk"] >= start:
                direct.append(arrival)
            if plan["queue"] is not None:
                latest_start = last_board - sum(
                    plan[key] for key in ("platform_walk", "service", "queue")
                )
                if (
                    latest_start >= plan["opens"]
                    and latest_start - plan["shop_walk"] >= start
                ):
                    via.append(arrival)
    dollars = Decimal(plan["price"]).scaleb(-2) + Decimal(plan.get("fare", 0)).scaleb(
        -2
    )
    return {
        "direct_arrival": min(direct, default=None),
        "via_arrival": min(via, default=None),
        "total_cents": int(dollars * 100),
    }
