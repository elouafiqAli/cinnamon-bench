"""Stage one reviewed direct Haiku export alongside its frozen v0.3.0 arm.

Pass docs/data/local (guided) or docs/data/local/control as --source. The
--addition is the matching direct-only export_local.py output, including its
private provenance.json. The --output must be a new directory outside the repo.
"""

import argparse
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from commuter_bench.cases import unique_fields
from scripts.export_local import (
    COLUMNS,
    EXPORTS,
    INPUTS,
    MODELS,
    render,
    snapshot_id,
    summary,
)
from scripts.measure_local import REPO
from scripts.package_local import DATA, coverage, regular, require

# Immutable even after the publication pins in package_local.py advance.
V030 = {
    "82543854f5f244bf63edd8f5ee50d7e9365c08b99d6251c0e53e191849fc6093",  # guided
    "d8cb453a23af9e9c7c45bca4e249303f92dfac3829f7aaf314134338da9705da",  # control
}


def receipts(blob):
    reader = csv.DictReader(io.StringIO(blob.decode(), newline=""), strict=True)
    require(reader.fieldnames == list(COLUMNS), "Unexpected receipt columns")
    return list(reader)


def spend_from_receipts(rows, results):
    """Recover the meter's integer units before adding any dollar amounts."""
    completed = Counter(r["model"] for r in results)
    grouped = defaultdict(list)
    ledger = []
    for row in rows:
        item = {"status": row["status"]}
        for key in ("reserved", "cost", "cache_adjusted"):
            value = row[key + "_usd"]
            amount = Decimal(value) * 10**9 if value else None
            if amount is not None:
                require(amount >= 0 and amount == int(amount), "Invalid dollar amount")
            item[key + "_nusd"] = int(amount) if amount is not None else None
        ledger.append(item)
        grouped[row["model"]].append(item)
    return {
        "models": {m: summary(grouped[m], completed[m]) for m in sorted(grouped)},
        "total": summary(ledger, len(results)),
    }


def extend(source, addition, output):
    source, addition = source.resolve(), addition.resolve()
    require(
        not any(output.resolve().is_relative_to(p) for p in (REPO, source, addition)),
        "Use a separate private staging directory",
    )
    base = {k: regular(source, k) for k in (*INPUTS, *EXPORTS)}
    require(snapshot_id(base) in V030, "Expected an unchanged v0.3.0 source arm")
    extra = {k: regular(addition, k) for k in EXPORTS}
    proof = json.loads(
        regular(addition, "provenance.json"), object_pairs_hook=unique_fields
    )
    require(
        proof
        == {
            "provider": "Anthropic",
            "model_id": "claude-haiku-5-5",
            "sha256": snapshot_id(base | extra),
        },
        "Direct Haiku export or arm mismatch",
    )
    ids = [c["id"] for c in json.loads(base["cases.json"])]
    new = json.loads(extra["results.json"], object_pairs_hook=unique_fields)
    rows = receipts(extra["receipts.csv"])
    require(
        Counter((r["model"], r["case_id"]) for r in new)
        == Counter(("haiku", cid) for cid in ids)
        and all(
            r["model"] == "haiku"
            and r["status"] == "settled"
            and r["phase"] == ("probe" if r["case_id"] == ids[0] else "full")
            for r in rows
        ),
        "Expected one complete settled direct Haiku panel",
    )
    require(
        spend_from_receipts(rows, new)
        == json.loads(extra["spend.json"], object_pairs_hook=unique_fields),
        "Direct spend mismatch",
    )

    # Keep each provider's original sequence, including the rejected Vertex
    # probe at seq 1. Only the Anthropic sequence has a completed Haiku result.
    prior = receipts(base["receipts.csv"])
    for row in prior:
        model = row["model"]
        row["provider"] = "Vertex AI" if model == "haiku" else MODELS[model].provider
    for row in rows:
        row["provider"] = "Anthropic"
    results = json.loads(base["results.json"]) + new
    spend = spend_from_receipts(prior + rows, results)
    files = render(results, spend, prior + rows, (*COLUMNS, "provider"))
    coverage({DATA + k: v for k, v in (base | files).items()}, "")

    output.mkdir(mode=0o700, parents=True)
    for name, content in files.items():
        (output / name).write_bytes(content)
    return spend


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "addition", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    print(json.dumps(extend(**vars(parser.parse_args()))["total"]))
