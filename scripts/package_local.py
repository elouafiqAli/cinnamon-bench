"""Package the reviewed Neighborhoods data and rights notices without network access."""

import argparse
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from scripts.build_release import archive, require, sha

DATA = "docs/data/local/"
MANIFEST = DATA + "manifest.json"
ZIP = "docs/data/neighborhoods.zip"
NOTICES = (
    "CHICAGO.md",
    "PHILADELPHIA.md",
    "LICENSE.md",
    "NEIGHBORHOODS.md",
    "LOCAL_DESIGN.md",
    "LOCAL_AGENT.md",
    "LOCAL_PROTOCOL.md",
)
# Exact reviewed bytes, including CSV line endings. Never discover inputs by glob.
PINNED = {
    "cases.json": "cb5772b8ee82751f2bfd454ae4a93dbd768a721b0a86761d13a297321078bf92",
    "chicago.json": "62f92d964ed55530d8305570afac117f92820dc7fd176679da5cb8f96dc55895",
    "philadelphia.json": "9bf4f21d7c51691d97c7909919a4c879353549802f7d9140aa66e6bf12ae86ec",
    "pins.json": "5bc127c09cc255b2a5badf8eb433ef94284597224de48c55ad8f6135365fb106",
    "receipts.csv": "949d3670b6137a94d69bd406edfcb7c9cc051a258b2adf107635967df01977f3",
    "records.json": "cfe8058273631a82a30ccfcbe8a55736bff358a35749b5372b1b7527adc62fae",
    "results.json": "1a66ad62de69185518d5cfbf006c48732ef4a8467d99879d8d13c73af4b83e03",
    "review.json": "864821e5cba6eb61a01b69ee35b264a9b390cb74d043fdfe862cb30f8fd6b67c",
    "spend.json": "28bb5ddec66962bf65d7ccabed0b82042bc00d8de174ae3b5854d0e9bb2f1b56",
    "control/cases.json": "54b4286e98e46384c593492a95c68f573f07cb644949c23d8771f26bfe72b753",
    "control/receipts.csv": "ff413e29660aed00a2a9f0568863d40cc7a5458b3221a9d8aee0810b5d474a41",
    "control/records.json": "50dbf7aca78170a93f644fecc913e9a8b8309fa57046fa27628fbe61c89a94a9",
    "control/results.json": "e92fbdba6b0ceeebe8191b761ebbb1d284471c2cd48e16b34809f0ecabf95bcc",
    "control/spend.json": "2f4b4b08ea74393e5e72446415c783a52a78d4c36d7e4bc1b2cbfebf3a4855df",
}


def regular(root, name):
    path = root / name
    require(
        path.resolve() == root / name and path.is_file(),
        f"Missing or unsafe file {name}",
    )
    return path.read_bytes()


def check_prices(summary, rows):
    for key in ("cost_usd", "cache_adjusted_usd"):
        total = sum(Decimal(r[key] or "0") for r in rows)
        require(total == Decimal(str(summary[key])), f"Mismatch in {key}")
    require(len(rows) == summary["calls"], "Dispatch count mismatch")


def check_spend(summary, receipts, completed):
    check_prices(summary, receipts)
    counts = Counter(r["status"] for r in receipts)
    require(summary["completed"] == completed, "Conversation count mismatch")
    for status in ("settled", "held", "pending", "rejected"):
        require(summary[status] == counts[status], "Status count mismatch")
    holds = sum(
        Decimal(r["reserved_usd"])
        for r in receipts
        if r["status"] in ("held", "pending")
    )
    require(holds == Decimal(str(summary["held_usd"])), "Hold mismatch")


def coverage(files, prefix):
    base = DATA + prefix
    cases = json.loads(files[base + "cases.json"])
    results = json.loads(files[base + "results.json"])
    spend = json.loads(files[base + "spend.json"])
    receipts = list(csv.DictReader(io.StringIO(files[base + "receipts.csv"].decode())))
    ids = {c["id"] for c in cases}
    require(len(ids) == len(cases) == 24, "Case list mismatch")
    counts = Counter(r["model"] for r in results)
    groups = defaultdict(list)
    for row in receipts:
        key = row["model"], row["case_id"]
        require(key[0] in spend["models"] and key[1] in ids, "Unknown dispatch")
        require(int(row["seq"]) == len(groups[key]) + 1, "Dispatch order mismatch")
        groups[key].append(row)
    for result in results:
        key = result["model"], result["case_id"]
        rows = groups.pop(key, [])
        require(
            rows and all(r["status"] == "settled" for r in rows),
            "Missing or unpaid result",
        )
        check_prices(result, rows)
        offset = 0
        for turn in result["turns"]:
            end = offset + len(turn["events"])
            check_prices(turn, rows[offset:end])
            offset = end
        require(offset == len(rows) and len(result["turns"]) == 3, "Incomplete turns")
    # Partially paid conversations stay in spend, but have no completed result.
    require(
        all(rs[-1]["status"] in ("held", "rejected") for rs in groups.values()),
        "Unmatched receipts",
    )
    check_spend(spend["total"], receipts, len(results))
    for model, summary in spend["models"].items():
        check_spend(
            summary, [r for r in receipts if r["model"] == model], counts[model]
        )
    return {
        "cases": len(ids),
        "conversations": len(results),
        "turns": sum(len(r["turns"]) for r in results),
        "receipts": len(receipts),
        "complete_routes": sum(n == len(ids) for n in counts.values()),
    }


def release(root=ROOT):
    root = root.resolve()
    members = {}
    for name, digest in PINNED.items():
        raw = regular(root, DATA + name)
        require(sha(raw) == digest, f"Unapproved snapshot for {name}")
        members[DATA + name] = raw
    for name in NOTICES:
        members[name] = regular(root, name).replace(b"\r\n", b"\n")
    manifest = {
        "name": "Commuter Bench Neighborhoods",
        "schema_version": 1,
        "release": "0.3.0",
        "counts": {
            "guided": coverage(members, ""),
            "control": coverage(members, "control/"),
        },
        "files": [
            {"path": name, "bytes": len(raw), "sha256": sha(raw)}
            for name, raw in sorted(members.items())
        ],
    }
    members[MANIFEST] = (json.dumps(manifest, indent=2) + "\n").encode()
    blob = archive(members)
    return {
        MANIFEST: members[MANIFEST],
        ZIP: blob,
        ZIP + ".sha256": f"{sha(blob)}  {Path(ZIP).name}\n".encode(),
    }


def package(root=ROOT, *, check=False):
    root = root.resolve()
    outputs = release(root)
    for name, raw in outputs.items():
        target = root / name
        require(
            target.resolve() == target and not target.is_symlink(),
            f"Unsafe output {name}",
        )
        if check:
            require(
                target.is_file() and target.read_bytes() == raw,
                f"Stale download {name}",
            )
        else:
            target.write_bytes(raw)
        print(sha(raw), name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the three downloads without writing",
    )
    package(check=parser.parse_args().check)
