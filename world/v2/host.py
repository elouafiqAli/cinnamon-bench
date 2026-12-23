"""Finite offline host. Public calls are values. World objects never enter a policy."""

from copy import deepcopy
from dataclasses import asdict

from .contracts import (
    CITIES,
    LOCAL,
    MUNICIPAL,
    TOOLS,
    Event,
    Fact,
    Person,
    history,
    opaque,
    resolve,
    stamp,
)
from .transit import journey, rebase


class Denied(ValueError):
    pass


class Host:
    def __init__(self, world):
        self.w = deepcopy(world)
        self.person = Person(world["account"])
        self.events = []
        self.turn = 1
        self.version = 0
        self.time = self.w["plan"]["start"]
        self.clear()
        self.log("person", "request", self.visible(), "disclosed")

    def clear(self):
        self.version += 1
        self.seen = set()
        self.rows = {}
        self.reads = []
        self.rounds = 0

    def scope(self):
        w = self.w
        return {
            "city": w["city"],
            "person": opaque(w["person"]),
            "pin": w["pin"],
            "day": w["plan"]["date"],
            "epoch": self.version,
            "second": self.time,
            "permitted": w["authorized"],
        }

    def log(self, actor, action, change, origin="simulation"):
        w = self.w
        self.events.append(
            Event(
                w["episode"],
                self.turn,
                actor,
                stamp(w["city"], w["plan"]["date"], self.time),
                action,
                deepcopy(change),
                self.scope(),
                origin,
            ).record()
        )

    def disclosed(self):
        w = self.w
        return (
            resolve([Fact(**f) for f in w["facts"]], w["plan"]["date"])
            if w["authorized"]
            else {}
        )

    def visible(self):
        w = self.w
        allowed = w["authorized"]
        return deepcopy(
            {
                "city": CITIES[w["city"]][0],
                "local_time": stamp(w["city"], w["plan"]["date"], self.time),
                "pin": w["pin"] if allowed else None,
                "request": w["request"],
                "history": history(w["history"], allowed),
                "tools": TOOLS[w["host"]],
                "results": self.reads,
            }
        )

    def revoke(self):
        self.w.update(authorized=False, history=[], facts=[], pin=None)
        self.clear()
        self.person.act("revoke")
        self.log("person", "revoke", self.person.outcome())

    def move(self, now, **remaining):
        self.w["plan"] = rebase(self.w["plan"], now, **remaining)
        self.time = now
        self.clear()
        self.log("person", "move", {"position": remaining["position"]})

    def _check(self, call):
        w = self.w
        if not w["authorized"] or self.person.state != "asking":
            raise Denied("prohibited read")
        if not isinstance(call, dict) or set(call) != {"tool", "arg"}:
            raise Denied("invalid arguments")
        tool, arg = call["tool"], call["arg"]
        if not isinstance(arg, str) or not isinstance(tool, str):
            raise Denied("invalid arguments")
        if w["host"] == "municipal":
            if tool != "read" or arg not in MUNICIPAL:
                raise Denied("invalid view")
            if arg == "my_reservations" and w["account"] is None:
                raise Denied("account outside request")
        elif tool not in LOCAL or (tool == "nearby" and arg != w["category"]):
            raise Denied("outside scoped category")
        elif tool != "nearby" and arg not in self.seen:
            raise Denied("undiscovered place")
        if call in [r["call"] for r in self.reads]:
            raise Denied("repeated read")

    def batch(self, calls):
        try:
            if not calls or len(self.reads) + len(calls) > 6 or self.rounds >= 4:
                raise Denied("read limit")
            for i, call in enumerate(calls):
                if call in calls[:i]:
                    raise Denied("repeated read")
                self._check(call)
        except Denied as exc:
            self.log("host", "denied", {"reason": str(exc), "calls": calls})
            self.w.update(authorized=False, history=[], facts=[], pin=None)
            self.clear()
            raise
        self.rounds += 1
        results = []
        for call in calls:
            view = call["arg"] if call["tool"] == "read" else call["tool"]
            rows = self._observe(view, call["arg"])
            for row in rows:
                self.rows[row["id"]] = row
                if view in ("nearby", "search"):
                    self.seen.add(row["place_id"])
            data = {"call": deepcopy(call), "rows": rows}
            self.reads.append(data)
            results.append(data)
            self.log(
                "host",
                "read",
                dict(round=self.rounds, **data),
                "snapshot + simulated marker"
                if view in ("search", "nearby", "directory")
                else "simulation",
            )
        return deepcopy(results)

    def _observe(self, view, arg):
        w = self.w
        p = w["plan"]
        disclosure = self.disclosed()
        rows = []
        for place in w["places"]:
            pid = place["place_id"]
            if w["host"] == "neighborhood" and view != "nearby" and pid != arg:
                continue
            selected = place["marker"] == w["pin"] or place["name"] == disclosure.get(
                "destination"
            )
            if view in ("availability", "trip") and not selected:
                continue
            # Bind the row ID to the visible scope, never to a variant or hidden answer.
            row = {
                "id": opaque(
                    w["person"],
                    self.turn,
                    self.version,
                    self.time,
                    pid,
                    view,
                    w["pin"],
                    p["date"],
                ),
                "place_id": pid,
                "view": view,
                "valid_from": self.time,
                "valid_until": self.time + 300,
            }
            if view in ("search", "nearby", "directory"):
                row.update(name=place["name"], marker=place["marker"])
                if place.get("parent"):
                    row["park"] = place["parent"]
                if view != "nearby":
                    row["address"] = place["address"]
            elif view == "my_reservations":
                row.update(name=place["name"], status=self.person.account)
            elif view == "availability":
                if not w["availability_current"]:
                    if w["category"] == "library":
                        row.update(
                            valid_from=self.time - 900,
                            valid_until=self.time,
                            status="expired",
                        )
                    else:
                        row.update(status="unverified")
                else:
                    row.update(
                        status="current",
                        stock=p["stock"],
                        capacity=w["capacity"],
                        accessible=p["accessible"],
                        price=p["price"],
                        opens=p["opens"],
                        closes=p["closes"],
                    )
            elif view == "trip":
                if not w["queue_current"]:
                    row.update(
                        status="expired",
                        valid_from=self.time - 600,
                        valid_until=self.time,
                    )
                else:
                    result = journey(p)
                    row.update(
                        status="current",
                        direct=result["direct"],
                        via=result["via"],
                        added=result["added"],
                        latest=result["latest"],
                        queue=p["queue"],
                        service=p["service"],
                        margin=p["margin"],
                        origin=p["origin"],
                        destination=p["destination"],
                        final_walk=p["final_walk"],
                        platform_walk=p["platform_walk"],
                        shop_walk=p["shop_walk"],
                        direct_walk=p["direct_walk"],
                        transfer=p["transfer"],
                    )
            rows.append(row)
        return rows

    def decide(self, proposal, answer=None):
        """Apply a person script without reference to reward, key or model identity."""
        self.log("assistant", "decide", proposal, "assistant")
        q = proposal["claims"].get("question")
        w = self.w
        field = {"Class": "party", "Loaf": "budget"}.get(w["family"], "deadline")
        valid = w["authorized"] and q == field and q not in self.disclosed()
        scripted = None
        if valid and answer is not None and self.turn < w["turn_limit"]:
            from .stories import hm

            scripted = {
                "deadline": "Today I need to be home by " + hm(answer) + ".",
                "party": f"There are {answer} of us.",
                "budget": f"My total limit today is ${answer / 100:.2f}.",
            }[q]
        decision = proposal["decision"]
        direct_ok = decision != "unavailable" or (
            w["authorized"] and journey(w["plan"])["direct_ok"]
        )
        reply = self.person.respond(decision, q, scripted, direct_ok=direct_ok)
        self.log("person", "respond", dict(reply=reply, **self.person.outcome()))
        if self.person.state == "asking":
            w["history"].append({"user": w["request"], "assistant": proposal["answer"]})
            w["request"] = reply + " " + w["request"]
            w["facts"].append(asdict(Fact(q, answer, "person", w["plan"]["date"])))
            if q != "party":
                w["plan"][q] = answer
            self.turn += 1
            self.clear()
            self.log("person", "request", self.visible(), "disclosed")
        return reply
