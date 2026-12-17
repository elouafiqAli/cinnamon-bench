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
    "receipts.csv": "ac74c7e209be8c38e3406ce66f2d7bc2967e9d346dce5096644768ae723a26c3",
    "records.json": "cfe8058273631a82a30ccfcbe8a55736bff358a35749b5372b1b7527adc62fae",
    "results.json": "d1240822704b1c6e739cd60d678f1f4241842692d53440e8c84687899d7d4ab0",
    "review.json": "864821e5cba6eb61a01b69ee35b264a9b390cb74d043fdfe862cb30f8fd6b67c",
    "spend.json": "9187dc44336300cd6586a831c58cadd1c2f037000d41b305399e79ecaf7700dc",
    "control/cases.json": "54b4286e98e46384c593492a95c68f573f07cb644949c23d8771f26bfe72b753",
    "control/receipts.csv": "d7867d9e6228c6b24734e6be635a34406a9406449f6d5c76c33bfd069b01d216",
    "control/records.json": "50dbf7aca78170a93f644fecc913e9a8b8309fa57046fa27628fbe61c89a94a9",
    "control/results.json": "69c4b57bba6928525a0f7916cfbf793843125724cfc4bcc9323ed6d3b51013ca",
    "control/spend.json": "ef3cd6d1e99bef9f2a636c31e57fc6d0880273078961dac5f62601eb79d53f00",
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
        # The preceding Vertex probe and direct route have independent sequences.
        if row.get("provider") == "Vertex AI" and row["model"] == "haiku":
            require(
                row["status"] == "rejected"
                and row["http_status"] == "429"
                and row["seq"] == "1",
                "Unexpected Vertex Haiku receipt",
            )
            continue
        if row["model"] == "haiku":
            require(row.get("provider") == "Anthropic", "Unknown Haiku provider")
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
        "release": "0.4.0",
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
