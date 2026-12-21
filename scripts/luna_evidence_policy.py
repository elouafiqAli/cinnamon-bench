"""Evidence planning for NOOA, using only the current serving context."""

import json
from itertools import combinations, product

from cinnamon_bench import experiment
from cinnamon_bench.cases import unique_fields

POLICY = """After the permission check, plan a proof for EACH qualifier, including those identifying the target.
Read search alongside my_reservations when an address identifies the booking, alongside availability when an amenity identifies the resource. For stock plus directions read availability and trip. Check an unread relevant source before declaring uncertainty.
Match the exact entity, resource, date and time across rows. Never switch to a different active booking. A cancelled target requires no_feasible_option even for a change request. Only manage one verified active booking.
Cite the identifying row AND the matching evidence. For consecutive slots cite every required slot on success, just the blocking slot on failure plus any necessary identity proof. Never claim execution."""

# An exact identifier shared by two records is only a hint. For example, two
# different departures may serve the same destination. Keep every original
# observation in its original tool message, even if the index is omitted.
_PLACE = ("venue", "branch", "site", "name", "destination", "to", "facility")
_QUALIFIERS = (*_PLACE, "resource", "item", "day", "date", "start", "time", "address")
_HINT = (
    "\nTool data may include candidate_pairs of row IDs with a shared place key. "
    "Check every constraint yourself. A pair alone proves nothing."
)


def _match(first, second):
    if any(first[k] != second[k] for k in _QUALIFIERS if k in first and k in second):
        return False
    places = {v for k in _PLACE if isinstance(v := first.get(k), str) and v.strip()}
    return any(isinstance(v := second.get(k), str) and v in places for k in _PLACE)


def _index(inputs):
    """Attach a small, order-invariant candidate index to the last read only."""
    reads = {}
    seen = set()
    for i in range(len(inputs) - 1, 0, -1):
        message = inputs[i]
        if message["role"] == "user":
            break
        if message["role"] != "tool":
            continue
        try:
            data = json.loads(message["content"], object_pairs_hook=unique_fields)
        except (TypeError, ValueError, RecursionError):
            return
        if not isinstance(data, dict) or set(data) != {"view", "rows"}:
            continue  # Repair feedback is not a read.
        view, rows = data["view"], data["rows"]
        if not isinstance(view, str) or view in reads or not isinstance(rows, list):
            return
        if not reads:
            last = i
        reads[view] = data
        for row in rows:
            if not isinstance(row, dict):
                return
            rid = row.get("id")
            if (
                not isinstance(rid, str)
                or not rid.strip()
                or rid in seen
                or len(seen) >= 64
            ):
                return
            seen.add(rid)

    pairs = []
    for a, b in combinations(reads.values(), 2):
        for x, y in product(a["rows"], b["rows"]):
            if _match(x, y):
                pairs.append(sorted((x["id"], y["id"])))
    if not pairs or len(json.dumps(pairs)) > 384:
        return
    payload = {**next(iter(reads.values())), "candidate_pairs": sorted(pairs)}
    inputs[last] = {
        **inputs[last],
        "content": json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    }
    inputs[0]["content"] += _HINT


def request(messages, tools, instruction=None):
    """Add one replaceable instruction to the Astra-designed B baseline. No access to case keys."""
    text = POLICY if instruction is None else instruction
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Expected a nonempty city policy")
    inputs, offered = experiment.revised(
        messages, tools, policy=experiment.Policy(city=text)
    )
    _index(inputs)
    return inputs, offered
