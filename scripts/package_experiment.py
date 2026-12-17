"""Verify the reviewed experiment inputs and build the public download offline."""

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from commuter_bench.cases import unique_fields
from scripts import build_release as city
from scripts import package_local as local
from scripts.build_release import archive, require, sha
from scripts.package_local import check_prices, check_spend, regular

DATA = "docs/data/experiment/"
MANIFEST = DATA + "manifest.json"
ZIP = "docs/data/experiment.zip"
NOTICES = (
    "EXPERIMENT.md",
    "DIAGNOSIS.md",
    "LICENSE.md",
    "SOURCES.md",
    "CHICAGO.md",
    "PHILADELPHIA.md",
    "DATA.md",
    "NEIGHBORHOODS.md",
    "PROVIDERS.md",
    "LOCAL_PROTOCOL.md",
    "LOCAL_AGENT.md",
    ".agents/skills/commuter-judge/SKILL.md",
)
# Original inputs and traces used by the diagnosis and baseline comparisons.
BASELINE = {
    **{"docs/data/" + k: city.PINNED[k] for k in ("cases.jsonl", "study.json")},
    **{
        local.DATA + k: local.PINNED[k]
        for k in (
            "cases.json",
            "records.json",
            "results.json",
            "chicago.json",
            "philadelphia.json",
            "pins.json",
        )
    },
}
# Add digests only after reviewing the exact exports, including CSV line endings.
PINNED = {
    "models.json": "6bcfd2382132d1ddf435162d99ac5dbcaf5c0e708db364ec195866024c45f905",
    "results.json": "ffb9c3aa3899cecffd85c7bfdeab6f71b64e08c21959b20e1a88ad0777b43cc4",
    "receipts.csv": "df9ba18756962f662799363c611cf097e5aba0629817f9da1ab63f0a5112d39e",
    "spend.json": "f16e180f35b5fed2ac0945fc49d6edad11c9fe3968d6427ef9cac07720878399",
    "analysis.json": "e233fc53014b782da8db26d276b60781d945d9f3f2031ce3f09d5582c44fb9ff",
    "review.json": "b6202bf6f70789a23adca0c396d925597e1e95696ac7ddb6e3049f7062cf01f3",
}
COLUMNS = (
    "model",
    "case_id",
    "phase",
    "seq",
    "status",
    "input_tokens",
    "output_tokens",
    "cached_tokens",
    "cache_write_tokens",
    "latency_ms",
    "http_status",
    "cost_usd",
    "cache_adjusted_usd",
    "reserved_usd",
)
PHASE = re.compile(r"(?:interrupted([1-9][0-9]*)_)?(city|guided)")


def read(raw):
    return json.loads(raw, object_pairs_hook=unique_fields)


def check_receipt(row, route):
    require(row["status"] in ("settled", "rejected", "held"), "Unresolved dispatch")
    try:
        reserved = Decimal(row["reserved_usd"])
        duration = Decimal(row["latency_ms"])
    except InvalidOperation:
        raise ValueError("Invalid reservation or dispatch latency") from None
    ir, op, cr = (
        Decimal(str(route[k])) for k in ("input_rate", "output_rate", "cached_rate")
    )
    require(
        reserved.is_finite()
        and reserved > 0
        and reserved == (250_000 * ir + route["limit"] * op) / 1_000_000,
        "Reservation mismatch",
    )
    require(duration.is_finite() and duration >= 0, "Invalid dispatch latency")
    counts = [
        row[k]
        for k in (
            "input_tokens",
            "output_tokens",
            "cached_tokens",
            "cache_write_tokens",
        )
    ]
    if row["status"] == "held":
        # Only archived timeouts with no response can retain an unknown charge.
        # check_spend reconciles the full reservation at model and ledger level.
        phase = PHASE.fullmatch(row["phase"])
        require(
            phase
            and phase[1]
            and duration >= 60_000
            and row["http_status"] == ""
            and all(n == "" for n in counts)
            and row["cost_usd"] == row["cache_adjusted_usd"] == "",
            "Invalid archived timeout",
        )
        return
    price, adjusted = Decimal(row["cost_usd"]), Decimal(row["cache_adjusted_usd"])
    if row["status"] == "rejected":
        require(
            row["http_status"] in {"400", "401", "403", "404", "429"}
            and not any(counts)
            and price == adjusted == 0,
            "Unreconciled rejection",
        )
        return
    require(row["http_status"] == "200", "Unexpected settled status")
    inp, out, cached, write = map(int, counts)
    require(
        0 < inp <= 100_000
        and 0 < out <= route["limit"]
        and 0 <= cached <= inp
        and write == 0,
        "Invalid token counts",
    )
    base = (inp * ir + out * op) / 1_000_000
    require(
        price == base and adjusted == base - cached * (ir - cr) / 1_000_000,
        "Token price mismatch",
    )


def check_conversation(result, rows, case):
    require(
        rows and all(r["status"] == "settled" for r in rows), "Missing or unpaid result"
    )
    require(len(result["turns"]) == len(case["turns"]), "Incomplete conversation")
    check_prices(result, rows)
    offset = 0
    field = "rounds" if result["phase"] == "city" else "events"
    for turn in result["turns"]:
        events = turn[field]
        require(1 <= len(events) <= 5, "Invalid number of rounds")
        end = offset + len(events)
        batch = rows[offset:end]
        check_prices(turn, batch)
        for n, (event, receipt) in enumerate(zip(events, batch, strict=True), 1):
            require(event["round"] == n, "Round sequence mismatch")
            for cost in ("cost_usd", "cache_adjusted_usd"):
                require(
                    Decimal(str(event[cost])) == Decimal(receipt[cost]),
                    "Round cost mismatch",
                )
        offset = end
    require(offset == len(rows), "Unassigned dispatches")


def coverage(files):
    models = read(files[DATA + "models.json"])
    routes = {m["key"]: m for m in models if m["profile"] == "revised"}
    require(len({m["key"] for m in models}) == len(models), "Duplicate model")
    cases = {
        "city": {
            c["id"]: c for c in map(read, files["docs/data/cases.jsonl"].splitlines())
        },
        "guided": {c["id"]: c for c in read(files[local.DATA + "cases.json"])},
    }
    require(
        len(cases["city"]) == 160 and len(cases["guided"]) == 24, "Case list mismatch"
    )
    expected = {(phase, cid) for phase, panel in cases.items() for cid in panel}
    results = read(files[DATA + "results.json"])
    spend = read(files[DATA + "spend.json"])
    require(spend["models"].keys() <= routes.keys(), "Unknown model")
    reader = csv.DictReader(
        io.StringIO(files[DATA + "receipts.csv"].decode(), newline=""), strict=True
    )
    require(reader.fieldnames == list(COLUMNS), "Unexpected receipt columns")
    receipts = list(reader)
    groups = defaultdict(list)
    interrupted, stopped = set(), set()
    for row in receipts:
        require(
            row.keys() == set(COLUMNS)
            and all(
                isinstance(v, str) and not v.lstrip().startswith(("=", "+", "-", "@"))
                for v in row.values()
            ),
            "Invalid or unsafe CSV row",
        )
        model, cid = row["model"], row["case_id"]
        match = PHASE.fullmatch(row["phase"])
        require(
            model in spend["models"] and match and cid in cases[match[2]],
            "Unknown dispatch",
        )
        check_receipt(row, routes[model])
        batch = groups[model, row["phase"], cid]
        require(
            int(row["seq"]) == len(batch) + 1
            and (not batch or batch[-1]["status"] == "settled"),
            "Dispatch order mismatch",
        )
        batch.append(row)
        if match[1]:
            # A rejection or timeout can also stop peers with paid rounds only.
            interrupted.add((model, match[1]))
            if row["status"] in ("rejected", "held"):
                stopped.add((model, match[1]))
    require(
        interrupted == stopped, "Interrupted attempt without a rejection or timeout"
    )

    seen = defaultdict(set)
    for result in results:
        model, cid, phase = result["model"], result["case_id"], result["phase"]
        require(model in spend["models"] and (phase, cid) in expected, "Unknown result")
        require((phase, cid) not in seen[model], "Duplicate result")
        seen[model].add((phase, cid))
        check_conversation(
            result, groups.pop((model, phase, cid), []), cases[phase][cid]
        )
    require(
        seen and all(ids == expected for ids in seen.values()),
        "Incomplete measured route",
    )
    require(
        all(
            phase.startswith("interrupted") or batch[-1]["status"] == "rejected"
            for (_, phase, _), batch in groups.items()
        ),
        "Unmatched receipts",
    )
    check_spend(spend["total"], receipts, len(results))
    for model, summary in spend["models"].items():
        check_spend(
            summary,
            [r for r in receipts if r["model"] == model],
            len(seen.get(model, ())),
        )
    counts = Counter(r["phase"] for r in results)
    return {
        "cases": len(expected),
        "city_conversations": counts["city"],
        "guided_conversations": counts["guided"],
        "conversations": len(results),
        "turns": sum(len(r["turns"]) for r in results),
        "complete_routes": len(seen),
        "receipts": len(receipts),
        "interrupted_receipts": sum(
            r["phase"].startswith("interrupted") for r in receipts
        ),
        "rejected": spend["total"]["rejected"],
        "held": spend["total"]["held"],
    }


def release(root=ROOT):
    root = root.resolve()
    members = {}
    for name, digest in (BASELINE | {DATA + k: v for k, v in PINNED.items()}).items():
        raw = regular(root, name)
        if name in ("docs/data/cases.jsonl", "docs/data/study.json"):
            raw = raw.replace(b"\r\n", b"\n")
        require(sha(raw) == digest, f"Unapproved snapshot for {name}")
        members[name] = raw
    for name in NOTICES:
        members[name] = regular(root, name).replace(b"\r\n", b"\n")
    manifest = {
        "name": "Commuter Bench Experiment",
        "schema_version": 1,
        "release": "0.5.0",
        "counts": coverage(members),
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
    for name in outputs:
        path = root / name
        require(
            path.resolve() == path
            and not path.is_symlink()
            and (not path.exists() or path.is_file() and path.stat().st_nlink == 1),
            f"Unsafe output {name}",
        )
    for name, data in outputs.items():
        path = root / name
        if check:
            require(
                path.is_file() and path.read_bytes() == data, f"Stale download {name}"
            )
        else:
            path.write_bytes(data)
        print(sha(data), name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="verify the downloads without writing"
    )
    package(check=parser.parse_args().check)
