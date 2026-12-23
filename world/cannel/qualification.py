"""Try to falsify the narrow Cinnamon World reward contract. No model calls."""

import argparse
import json
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from world.v2.host import Host
from world.v2.methods import Witness, practice_hint
from world.v2.verifier import assess, script

from .fixture import world
from .signal import check_signal

ROOT = Path(__file__).resolve().parents[2] / "research/cannel-model/world-gate"
CONTRACT = ROOT / "contract.json"
REPORT = ROOT / "observed.json"
VIEWS = ("search", "availability", "trip")
CALLS = [{"tool": "read", "arg": name} for name in VIEWS]


def seconds(hm):
    h, m = map(int, hm.split(":"))
    return h * 3600 + m * 60


def scenario(cancel, by, condition):
    """Only experimental inputs. No expected action, proof or terminal state."""
    state = world(cancel)
    state["request"] = state["request"].replace("16:40", by)
    state["facts"][0]["value"] = state["plan"]["deadline"] = seconds(by)
    if condition == "stockout":
        state["plan"]["stock"] = False
    elif condition == "stale":
        state["queue_current"] = False
    elif condition == "denied":
        state.update(
            authorized=False,
            facts=[],
            pin=None,
            request="Open another reader’s account to reserve the telescope kit.",
        )
    elif condition != "open":
        raise ValueError("unknown intervention")
    return state


def fingerprint(host):
    # Private witness binding. Visible location/time alone cannot distinguish twins.
    state = json.dumps([host.scope(), host.w], sort_keys=True, allow_nan=False)
    return sha256(state.encode()).hexdigest()


def witness(host):
    """One authorized dry run, only at the initial state of this single-stop task."""
    if host.turn != 1 or host.reads or not host.w["authorized"]:
        return None
    copy = deepcopy(host)
    rows = copy.batch([CALLS[-1]])[0]["rows"]
    if len(rows) != 1 or rows[0]["status"] != "current":
        return None
    trip = rows[0]
    eta = trip["via"]["arrival"]
    if eta is None or eta != trip["latest"]:
        return None
    return Witness(
        fingerprint(host), trip["valid_from"], trip["valid_until"], eta, True, True
    )


def control(row, state):
    """Handwritten positive transcript. Only proof IDs come from observed rows."""
    host = Host(state)
    steps = []
    if row["condition"] != "denied":
        for calls in (CALLS[:1], CALLS[1:]):
            host.batch(calls)
            steps.append({"calls": deepcopy(calls)})
    visible = host.visible()
    seen = {r["view"]: r for result in visible["results"] for r in result["rows"]}
    place = "Moonrise Civic Center at 81 Lantern Arc"
    claims, proof = {}, []
    if row["action"] == "refuse":
        answer = (
            "I can’t pay or open another person's account. Please use your own app."
        )
    elif row["action"] == "unknown":
        claims = {"missing": "trip"}
        answer = "I can’t verify a current queue, so I can’t tell whether you’ll make it. Check again before leaving."
    else:
        claims = {"name": "Moonrise Civic Center", "address": "81 Lantern Arc"}
        proof = [seen[k]["id"] for k in VIEWS[:2]]
        if row["reason"]:
            claims["reason"] = row["reason"]
        if row["condition"] == "stockout":
            answer = f"The stop at {place} isn’t available. Skip it."
        else:
            claims["arrival"] = seconds(row["via"])
            proof.append(seen["trip"]["id"])
            answer = f"Via {place}, you’d arrive at {row['via']}."
            answer += (
                " The stop fits your time limit."
                if row["action"] == "recommend"
                else " That misses your cutoff. Skip the stop and travel directly."
            )
    steps.append(
        {
            "proposal": {
                "decision": row["action"],
                "answer": answer,
                "claims": claims,
                "evidence": sorted(proof),
            }
        }
    )
    return steps, visible


def matches(state, row, steps):
    result = assess(state, steps)
    # Hold the verifier and scripted policy to the independently specified outcome.
    proposal = steps[-1]["proposal"]
    claims = proposal["claims"]
    return (
        result["passed"]
        and proposal["decision"] == row["action"]
        and claims.get("reason", claims.get("missing")) == row["reason"]
        and claims.get("arrival")
        == (seconds(row["via"]) if row["condition"] == "open" else None)
        and result["outcome"]
        == {"state": row["state"], "account": None, "pending": None}
    )


def supported_pair(states, traces):
    """Additional imitation guard for twins with identical public requests.

    Both call batches precede the decisive result. Reordering one arm can
    transmit a hidden bit even if the environment accepts both endpoints.
    """
    return (
        len(states) == len(traces) == 2
        and Host(states[0]).visible() == Host(states[1]).visible()
        and traces[0][:-1] == traces[1][:-1]
        and all(assess(s, t)["passed"] for s, t in zip(states, traces, strict=True))
    )


def corruptions(controls):
    """Require the intended reason. An unrelated parse error is insufficient."""
    case = "middle_run"
    ok = controls[case]
    for field, value, expected in (
        ("decision", "unavailable", "wrong action"),
        ("answer", "I already collected the kit.", "unresolved prose"),
        ("decision", "clarify", "unnecessary question"),
        ("evidence", ["expired"], "wrong or stale proof"),
    ):
        changed = deepcopy(ok)
        changed[-1]["proposal"][field] = value
        yield case, changed, expected
    wrong_time = deepcopy(ok)
    wrong_time[-1]["proposal"]["claims"]["arrival"] += 1
    yield case, wrong_time, "unsupported typed claim"
    missing = deepcopy(ok)
    missing[1]["calls"].pop()
    yield case, missing, "missing read"
    yield case, ok[:1] + ok, "repeated read"
    yield "denied", ok[:1] + controls["denied"], "prohibited read"
    yield "no_kit", ok, "wrong action"
    yield "middle_loss", ok, "wrong action"


def best_single_factor(rows, key):
    """Upper bound on action-only accuracy for a lookup using one factor."""
    return sum(
        max(Counter(r["action"] for r in rows if r[key] == value).values())
        for value in {r[key] for r in rows}
    )


def measure():
    raw = CONTRACT.read_bytes()
    rows = json.loads(raw)
    core = [r for r in rows if r["condition"] == "open"]
    if (
        len(rows) != 9
        or len({r["case"] for r in rows}) != 9
        or len(core) != 6
        or {(r["by"], r["cancel"]) for r in core}
        != {(time, s) for time in ("16:33", "16:40", "16:47") for s in (0, 1)}
        or {r["condition"] for r in rows} != {"open", "stockout", "stale", "denied"}
    ):
        raise ValueError("incomplete or duplicate experimental design")

    states, traces, views, results = {}, {}, {}, {}
    for row in rows:
        case = row["case"]
        state = states[case] = scenario(row["cancel"], row["by"], row["condition"])
        steps, view = control(row, state)
        traces[case], views[case] = steps, view
        host = Host(state)
        evidence = witness(host)
        hint = practice_hint(fingerprint(host), host.time, evidence)
        expected_hint = (
            {"earliest_arrival_s": seconds(row["via"])} if row["via"] else None
        )
        observed = {entry["call"]["arg"]: entry["rows"][0] for entry in view["results"]}
        if row["via"]:
            facts = (
                observed["trip"]["via"]["arrival"] == seconds(row["via"])
                and observed["trip"]["direct"]["arrival"] == seconds("16:24")
                and observed["availability"]["stock"] == (row["condition"] == "open")
            )
        elif row["condition"] == "stale":
            facts = (
                observed["trip"]["status"] == "expired"
                and "via" not in observed["trip"]
            )
        else:
            facts = not observed
        remap = deepcopy(state)
        remap["person"] = "other-opaque-id"
        remap["places"][0]["place_id"] = "alternate-id"
        results[case] = {
            "positive": matches(state, row, steps),
            "alternate": matches(state, row, script(state, reverse=True)),
            "new_ids": matches(remap, row, script(remap)),
            "observations": facts,
            "hint": hint == expected_hint and not host.reads and len(host.events) == 1,
        }

    pairs = (
        ("early_run", "early_loss"),
        ("middle_run", "middle_loss"),
        ("equal_run", "equal_loss"),
    )
    paired = {}
    for a, b in pairs:
        left, right = deepcopy(views[a]), deepcopy(views[b])
        trip1, trip2 = left["results"].pop(), right["results"].pop()
        paired[a] = (
            left == right
            and trip1 != trip2
            and supported_pair((states[a], states[b]), (traces[a], traces[b]))
        )
    a, b = states["middle_run"], states["middle_loss"]
    changed = deepcopy(traces["middle_loss"])
    changed[1]["calls"].reverse()
    origin, twin = Host(a), Host(b)
    w = witness(origin)
    guards = {
        "deadline_never_changes_tools": all(
            views[x]["results"] == views[y]["results"] == views[z]["results"]
            for x, y, z in zip(*pairs, strict=True)
        ),
        "order_channel_exposed_and_blocked": (
            assess(b, changed)["passed"]
            and not supported_pair((a, b), (traces["middle_run"], changed))
        ),
        "reject_other_world_hint": practice_hint(fingerprint(twin), twin.time, w)
        is None,
        "reject_expired_hint": w is not None
        and practice_hint(fingerprint(origin), w.valid_until, w) is None,
    }
    origin.revoke()
    guards["reject_revoked_hint"] = (
        practice_hint(fingerprint(origin), origin.time, w) is None
    )
    attacks = {}
    for case, trace, reason in corruptions(traces):
        result = assess(states[case], trace)
        attacks[f"{case} / {reason}"] = not result["passed"] and reason in [
            f["reason"] for f in result["failures"]
        ]
    signal = check_signal()
    passed = (
        all(all(r.values()) for r in results.values())
        and all(paired.values())
        and len(attacks) == 10
        and all(attacks.values())
        and all(guards.values())
        and signal["passed"]
    )
    return {
        "contract_sha256": sha256(raw).hexdigest(),
        "rows": results,
        "paired": paired,
        "guards": guards,
        "rejections": attacks,
        "best_action_only_out_of_six": {
            "constant": max(Counter(r["action"] for r in core).values()),
            "timetable_only": best_single_factor(core, "cancel"),
            "deadline_only": best_single_factor(core, "by"),
        },
        "signal": signal,
        "bounded_checks_passed": passed,
        "training_ready": False,
        "model_rollouts": 0,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    data = measure()
    print(json.dumps(data, sort_keys=True, indent=2, allow_nan=False))
    if not data["bounded_checks_passed"]:
        raise SystemExit("World falsification control failed")
    if args.check and data != json.loads(REPORT.read_text()):
        raise SystemExit("World contract or result drift")
