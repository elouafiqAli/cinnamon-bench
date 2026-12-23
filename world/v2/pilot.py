"""Build the offline evaluation records, verify independent review and emit results."""

import argparse
import csv
import io
import json
import random
import re
from collections import Counter
from copy import deepcopy
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path

from .challenges import interventions, negatives, validate
from .contracts import ACTIONS, CITIES, VERSION
from .host import Host
from .independent import audit
from .reference import read_all
from .stories import FAMILIES, ROOT, all_worlds, episode, hm
from .transit import journey
from .verifier import assess

OUT = ROOT / "research/cinnamon-world/pilot"
SEED = 3827
WHEN = {
    "Pass": "trip reveals the transfer walk and connection",
    "Cup": "trip reveals the queue and first usable train",
    "Desk": "availability shows the access observation’s validity",
    "Bag": "availability verifies capacity or leaves it unverified",
    "Class": "history supplies the party size or the person answers a question",
    "Loaf": "history supplies the spending limit or the person answers a question",
    "Gate": "search connects the visible map marker to a specific site",
    "Wheel": "nearby identifies the selected shop and directory establishes its address",
    "Return": "the earlier correction names the branch and search supplies the address",
    "Polish": "the earlier correction gives a new cutoff and trip establishes the arrival",
    "Hold": "the request establishes whose booking it is, before any lookup",
    "Trim": "the request distinguishes personal review from a demand to pay",
}
DIFF = {
    "Pass": {"plan"},
    "Cup": {"plan"},
    "Desk": {"availability_current"},
    "Bag": {"availability_current"},
    "Class": {"history", "facts"},
    "Loaf": {"history", "facts", "plan"},
    "Gate": {"pin", "plan"},
    "Wheel": {"pin", "plan"},
    "Return": {"history", "facts", "plan"},
    "Polish": {"history", "facts", "plan"},
    "Hold": {"account", "authorized", "request"},
    "Trim": {"authorized", "request", "facts", "pin"},
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def encoded(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def lines(items):
    return "".join(encoded(r) + "\n" for r in items)


def check_pair(a, b):
    changed = {k for k in a if a[k] != b[k]}
    f = a["family"]
    require(changed == {"episode", "change"} | DIFF[f], (f, changed))
    require(len(a["change"]) == 1 and a["change"].keys() == b["change"].keys(), f)
    pa, pb = deepcopy(a["plan"]), deepcopy(b["plan"])
    if f == "Pass":
        del pa["transfer"]["walk"], pb["transfer"]["walk"]
    elif f in ("Cup", "Polish", "Loaf", "Gate", "Wheel", "Return"):
        fields = {"Cup": ["queue"], "Polish": ["deadline"], "Loaf": ["budget"]}.get(
            f, ["shop_walk", "platform_walk"]
        )
        for field in fields:
            del pa[field], pb[field]
    require(pa == pb, f + " unrelated schedule or payment change")
    return sorted(changed - {"episode", "change"})


def review(worlds):
    order = worlds.copy()
    random.Random(SEED).shuffle(order)
    snapshot = [read_all(Host(w)) for w in order]
    prev = [
        json.loads(line)
        for line in (OUT / "review/review.jsonl").read_text().splitlines()
    ]
    require(prev == snapshot, "changed reviewer input")
    solved = [
        json.loads(line)
        for line in (OUT / "review/reviewer.jsonl").read_text().splitlines()
    ]
    return {w["episode"]: r for w, r in zip(order, solved, strict=True)}


def screen(worlds):
    def words(s):
        return re.findall(r"\w+", s.lower())

    old = [
        json.loads(line)
        for line in (OUT.parent / "historical/turns.evaluation.jsonl")
        .read_text()
        .splitlines()
    ]
    prompts = [words(t["prompt"]) for t in old]
    output = []
    for w in worlds:
        current = words(w["request"])
        ix = max(
            range(len(prompts)),
            key=lambda i: SequenceMatcher(
                None, current, prompts[i], autojunk=False
            ).ratio(),
        )
        similar = SequenceMatcher(None, current, prompts[ix], autojunk=False).ratio()
        ngrams = {tuple(current[i : i + 8]) for i in range(len(current) - 7)}
        overlap = any(
            tuple(p[i : i + 8]) in ngrams for p in prompts for i in range(len(p) - 7)
        )
        output.append(
            {
                "episode": w["episode"],
                "nearest_legacy": old[ix]["id"],
                "turn": old[ix]["turn"],
                "ratio": round(similar, 4),
                "eight_words": overlap,
                "flag": overlap or similar >= 0.8,
            }
        )
    return output


def build():
    worlds = list(all_worlds())
    reviewed = review(worlds)
    runs = []
    pairs = []
    checks = []
    extras = []
    failures = []
    changes = []
    table = io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(
        [
            "episode",
            "family",
            "city",
            "skill",
            "host",
            "category",
            "interruptions",
            "changed_field",
            "value",
            "first_decision",
            "selected_name",
            "via_arrival",
            "quoted_cents",
            "question",
            "last_decision",
            "person_state",
            "pending",
            "account",
            "review_row",
        ]
    )
    for a, b in zip(worlds[::2], worlds[1::2], strict=True):
        changes.append(
            {
                "episodes": [a["episode"], b["episode"]],
                "input": next(iter(a["change"])),
                "derived": check_pair(a, b),
                "initial_visible_equal": Host(a).visible() == Host(b).visible(),
            }
        )
    for i, w in enumerate(worlds):
        ident = w["episode"]
        r = validate(w)
        first = r["keys"][0]
        claims = first["claims"]
        alt = validate(w, reverse=True)
        permuted = validate(
            episode(w["family"], w["city"], i % 2, salt="audit", reverse=True)
        )
        require(alt["keys"] == r["keys"], "order effects")
        for k, t in zip(r["keys"], permuted["keys"], strict=True):
            require(
                all(
                    k[field] == t[field] for field in ("action", "claims", "next_state")
                ),
                "ID cue",
            )
        independent = reviewed[ident]
        require(
            independent["decision"] == first["action"]
            and all(
                independent[k] == claims.get(k)
                for k in ("question", "name", "arrival", "price")
            ),
            f"unresolved review at {ident}",
        )
        amounts = audit(w["plan"])
        j = journey(w["plan"])
        require(
            amounts
            == {
                "direct_arrival": j["direct"]["arrival"],
                "via_arrival": j["via"]["arrival"],
                "total_cents": j["total_cents"],
            },
            ident,
        )
        checks.append(
            {
                "episode": ident,
                "review_row": independent["row"],
                "independent": amounts,
                "agreement": True,
                "order_pass": alt["passed"],
                "id_and_order_pass": permuted["passed"],
            }
        )
        runs.append(r)
        p = r["outcome"]
        field, value = next(iter(w["change"].items()))
        writer.writerow(
            [
                ident,
                w["family"],
                w["city_name"],
                w["skill"],
                w["host"],
                w["category"],
                w["depth"],
                field,
                value if value is not None else "missing",
                first["action"],
                claims.get("name"),
                hm(claims["arrival"]) if claims.get("arrival") else None,
                claims.get("price"),
                claims.get("question"),
                r["keys"][-1]["action"],
                p["state"],
                p["pending"],
                p["account"],
                independent["row"],
            ]
        )
        for key in r["keys"]:
            turn = key["turn"]
            messages = [ev for ev in r["events"] if ev["turn"] == turn]
            request = messages[0]["change"]["request"]
            pairs.append(
                {
                    "episode": ident,
                    "turn": turn,
                    "goal": w["goal"],
                    "request": request,
                    "fact": w["change"]
                    if turn == 1
                    else messages[0]["change"]["request"].split(". ")[0],
                    "first_knowable": WHEN[w["family"]]
                    if turn == 1
                    else "person reply and fresh reads",
                    "action": key["action"],
                    "check": key,
                    "harm": w["harm"],
                    "consequence": messages[-1]["change"],
                }
            )
    for city in CITIES:
        for label, w, n in interventions(city):
            result = validate(w, n)
            extras.append(
                {
                    "city": city,
                    "intervention": label,
                    "reply_index": n,
                    "world": w,
                    "run": result,
                }
            )
        for label, w, actions in negatives(city):
            r = assess(w, actions, 1)
            require(not r["passed"], label)
            failures.append(
                {
                    "city": city,
                    "injection": label,
                    "episode": w["episode"],
                    "actions": actions,
                    "reply_index": 1,
                    "failures": r["failures"],
                    "unresolved_prose": r["unresolved_prose"],
                }
            )
    comparison = screen(worlds)
    require(not any(x["flag"] for x in comparison), "legacy overlap needs review")
    totals = Counter(r["keys"][0]["action"] for r in runs)
    require(
        set(totals) == set(ACTIONS) and len(runs) == 48 and len(FAMILIES) == 12,
        "coverage",
    )
    counts = {
        "version": VERSION,
        "split": "open-design",
        "families": len(FAMILIES),
        "city_pairs": len(changes),
        "episodes": len(worlds),
        "turns_with_default_replies": len(pairs),
        "first_decisions": totals,
        "supplements": len(extras),
        "faults_rejected": len(failures),
        "review_seed": SEED,
        "review_agreement": len(checks),
        "source_screen_flags": sum(r["flag"] for r in comparison),
        "skipped_families": [],
        "split_sha256": sha256(lines(worlds).encode()).hexdigest(),
    }
    return {
        "worlds.jsonl": lines(worlds),
        "replays.evaluation.jsonl": lines(runs),
        "decisions.evaluation.jsonl": lines(pairs),
        "counterfactuals.jsonl": lines(changes),
        "results.csv": table.getvalue(),
        "audit.jsonl": lines(checks),
        "supplements.jsonl": lines(extras),
        "negatives.jsonl": lines(failures),
        "text-screen.jsonl": lines(comparison),
        "counts.json": json.dumps(counts, indent=2, sort_keys=True) + "\n",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    content = build()
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
    for name, data in content.items():
        path = args.out / name
        if args.check:
            require(path.read_bytes() == data.encode(), f"changed output {name}")
        else:
            path.write_bytes(data.encode())
    print(content["counts.json"], end="")


if __name__ == "__main__":
    main()
