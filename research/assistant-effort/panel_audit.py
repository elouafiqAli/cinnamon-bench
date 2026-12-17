"""Preselect audit turns using setup, script and position alone."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from panel_meter import Ledger
from panel_queue import digest, grade
from panel_run import CARDS, schedule
from replay import lines
from trial import packet, policy

HERE = Path(__file__).resolve().parent


def shortlist(entries):
    """One opening per condition and one follow-up, if present, per setup."""
    choices = {}
    for entry in entries:
        key = entry["setup"]
        card = CARDS[entry["row"]["id"]]
        history = []
        revealed = False
        for i, t in enumerate(entry["trace"]):
            if t["answer"].strip():
                category = "follow" if i else card["condition"]
                rank = digest(["cinnamon-audit-1", key, card["id"], i])
                group = (key, category)
                if group not in choices or rank < choices[group][0]:
                    p = packet(card, history, t, revealed)
                    choices[group] = (rank, p, t["judge"])
            history.append((t["prompt"], t["answer"]))
            _, _, revealed = policy(card, entry["trace"][: i + 1])
    return choices


def historical():
    for entry in lines(HERE / "evidence/conversations.jsonl"):
        if entry["row"].pop("arm") == "A":
            yield dict(setup="haiku-v3", **entry)


def available(root):
    yield from historical()
    for key, cid in schedule():
        trace = []
        for n in range(1, 5):
            path = root / "turn" / f"{key}.{cid}.{n}.json"
            if not path.exists():
                break
            t = json.loads(path.read_bytes())
            revealed = policy(CARDS[cid], trace)[2] if trace else False
            history = [(s["prompt"], s["answer"]) for s in trace]
            p = packet(CARDS[cid], history, t, revealed)
            file = root / "labels" / (digest(p) + ".json")
            t["judge"] = json.loads(file.read_bytes()) if file.exists() else None
            trace.append(t)
        yield {"setup": key, "row": {"id": cid}, "trace": trace}


def deck(choices, follow):
    return sorted(
        [
            (rank[:16], p)
            for (_, category), (rank, p, _) in choices.items()
            if (category == "follow") == follow
        ]
    )


def repeats(choices):
    """One opening per new setup with a new mask. Never retry a missing grade."""
    keys = {k for k, c in choices if c != "follow" and k != "haiku-v3"}
    for key in sorted(keys):
        _, p, j = min(v for (k, c), v in choices.items() if k == key and c != "follow")
        if j is not None:
            yield digest(p), p


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("phase", choices=("opening", "follow", "repeat"))
    args = parser.parse_args()
    m = Ledger(args.root)
    choices = shortlist(available(m.root))
    if args.phase == "repeat":
        if (m.root / "controls.ok").read_text() != "18":
            raise ValueError("controls")
        (m.root / "repeats").mkdir(exist_ok=True)
        pairs = dict(repeats(choices))

        def one(item):
            return grade(m, *item, repeat=True)

        with ThreadPoolExecutor(8) as pool:
            print(list(pool.map(one, pairs.items())))
    else:
        for code, p in deck(choices, args.phase == "follow"):
            print(json.dumps(dict(code=code, **p), ensure_ascii=False))


if __name__ == "__main__":
    main()
