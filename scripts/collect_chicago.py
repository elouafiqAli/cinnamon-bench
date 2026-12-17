"""Reproduce a manually reviewed selection of Chicago business license facts."""

import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

TARGET = Path(__file__).resolve().parents[1] / "docs/data/local/chicago.json"
PORTAL = "https://data.cityofchicago.org/"
ENDPOINT = PORTAL + "resource/r5kz-chrr.json"
METADATA = PORTAL + "api/views/r5kz-chrr.json"
KEY = "chi_business_licenses"
AS_OF = "2026-12-17"
UPDATED = "2026-12-16"
PUBLISHED_HASH = "8bcdfb4d4c7a72248f09ad04fd1cd040c5b3c750ee81afe215b4f9b00ac3ee6b"
# License IDs refer to individual issuances. Never substitute a renewal or a
# matching company name on refresh, even at the same street address.
SELECTION = {
    "bakery": [3089513, 3077321, 3101832, 3100902, 3033673],
    "coffee": [3050581, 3080809, 3073642, 3026656, 3018619],
    "barber": [3099669, 3084626, 3101860, 3034651, 3104726],
    "nails": [3107941, 3103120, 3073381, 3065476, 3000256],
    "laundry": [3052045, 3023916, 3101933, 3048403, 3034301],
    "bikes": [3048608, 3048826, 3059300, 3043912, 3051122],
}
IDS = {str(k): group for group, ids in SELECTION.items() for k in ids}
FIELDS = (
    "license_id,doing_business_as_name,address,latitude,longitude,license_status,"
    "license_description,business_activity,date_issued,license_start_date,expiration_date"
)
QUERY = (
    ENDPOINT
    + "?"
    + urlencode(
        {
            "$select": FIELDS,
            "$where": f"license_id in ({','.join(sorted(IDS))})",
            "$order": "license_id",
        }
    )
)


def sha(data):
    return hashlib.sha256(
        json.dumps(
            data,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode()
    ).hexdigest()


def get(url):
    request = Request(
        url,
        headers={
            "User-Agent": "CommuterBench/1.0 (+https://github.com/elouafiqAli/commuter-bench)"
        },
    )
    with urlopen(request, timeout=25) as response:
        return json.load(response)


def category_basis(row, category):
    """Require matching public trade names plus an appropriate issuance type."""
    name = row["doing_business_as_name"].upper()
    kind = row["license_description"]
    activities = set(row.get("business_activity", "").split(" | "))
    patterns = {
        "bakery": "BAKERY",
        "coffee": "COFFEE",
        "barber": "BARBER",
        "nails": "NAIL",
        "laundry": "LAUNDR",
        "bikes": r"\b(?:BIKES?|BICYCLE)\b",
    }
    if not re.search(patterns[category], name):
        raise ValueError("Trade name changed")
    if category in {"bakery", "coffee"} and kind == "Retail Food Establishment":
        return "Trade name and retail food establishment license"
    if category == "bikes" and kind == "Limited Business License":
        return "Trade name only. Repair service is unverified."
    if category == "barber" and "Hair Services" in activities:
        return "Trade name and hair services activity"
    if category == "nails" and "Nail Services" in activities:
        return "Trade name and nail services activity"
    if category == "laundry":
        if "Operation of a Laundromat - Self Service" in activities:
            return "Trade name and self-service laundromat activity"
        if "Operation of a Laundry Service" in activities:
            return "Trade name and laundry service activity"
    raise ValueError("Review changed category evidence")


def project(row):
    rid = str(row["license_id"])
    group = IDS[rid]
    if not set(row).issubset(FIELDS.split(",")):
        raise ValueError("Unexpected source field")
    if (
        row["license_status"] != "AAI"
        or row["date_issued"][:10] > AS_OF
        or not row["license_start_date"][:10] <= AS_OF <= row["expiration_date"][:10]
    ):
        raise ValueError(f"Review changed issuance {rid}")
    name = row["doing_business_as_name"].strip()
    if name.isupper():
        name = name.title().replace("'S ", "'s ").replace(" Llc", " LLC")
    # Only street-level facts. Fail closed if a new suffix needs review.
    address = re.fullmatch(
        r"(\d+(?:-\d+)? [NW] \w+ (?:ST|AVE))(?: (?:1|1ST|FIRST)){0,2}",
        " ".join(row["address"].split()),
    )
    if not address:
        raise ValueError(f"Review address for {rid}")
    return {
        "id": "chi-" + rid,
        "name": name,
        "address": address[1].title(),
        "lat": round(float(row["latitude"]), 6),
        "lon": round(float(row["longitude"]), 6),
        "category": group,
        "category_basis": category_basis(row, group),
        "source": KEY,
        "source_id": rid,
    }


def collect():
    first = get(METADATA)
    raw = get(QUERY)
    last = get(METADATA)
    if first["rowsUpdatedAt"] != last["rowsUpdatedAt"]:
        raise ValueError("Source changed during capture")
    if first["license"]["name"] != "See Terms of Use":
        raise ValueError("Review changed terms")
    stamp = datetime.fromtimestamp(first["rowsUpdatedAt"], UTC).date().isoformat()
    if stamp < UPDATED:
        raise ValueError("Source predates selection")
    if len(raw) != len(IDS) or {str(r["license_id"]) for r in raw} != set(IDS):
        raise ValueError("Partial selection or duplicate license ID")
    places = sorted(map(project, raw), key=lambda r: (r["category"], r["name"]))
    source = {
        "key": KEY,
        "name": "City of Chicago · Business Licenses",
        "url": PORTAL + "d/r5kz-chrr",
        "terms": "https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html",
        "license": first["license"]["name"],
        "attribution": "City of Chicago, Department of Business Affairs and Consumer Protection",
        "retrieved": AS_OF,
        "updated": UPDATED,
        "endpoint": ENDPOINT,
        "notice": (
            "Selected trade names, street addresses and approximate coordinates from issued licenses. "
            "Categories are editorial. The portal directs users to City terms. No additional license, "
            "endorsement, current opening or service availability is implied."
        ),
        "rows": len(places),
        "sha256": sha(places),
    }
    return {"city": "Chicago", "sources": [source], "places": places}


def verify(data):
    (source,) = data["sources"]
    places = data["places"]
    if sha(places) != source["sha256"] or len(places) != source["rows"]:
        raise ValueError("Public record count or checksum mismatch")
    if data["city"] != "Chicago" or source["key"] != KEY:
        raise ValueError("Incorrect city or source key")
    if Counter(p["category"] for p in places) != Counter(
        {k: len(v) for k, v in SELECTION.items()}
    ):
        raise ValueError("Category mix changed")
    for field in ("id", "source_id", "name", "address"):
        if len({p[field] for p in places}) != len(IDS):
            raise ValueError(f"Duplicate {field}")
    for p in places:
        rid = p["source_id"]
        if p["id"] != "chi-" + rid or p["source"] != KEY or p["category"] != IDS[rid]:
            raise ValueError("Inconsistent record identity")
        if not (41.891 <= p["lat"] <= 41.940 and -87.715 <= p["lon"] <= -87.649):
            raise ValueError("Point outside review area")
    if sha(data) != PUBLISHED_HASH:
        raise ValueError(
            "Selection changed. Preserve this version and review the changes."
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--live", action="store_true", help="Recheck public facts at the agency"
    )
    mode.add_argument(
        "--write", action="store_true", help="Recreate missing snapshot if unchanged"
    )
    args = parser.parse_args()
    data = collect() if args.live or args.write else json.loads(TARGET.read_bytes())
    verify(data)
    if args.write:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        with TARGET.open("x", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    elif args.live and data != json.loads(TARGET.read_bytes()):
        raise ValueError("Live projection differs from published file")
    print(len(data["places"]), "places verified on", date.today(), sha(data))


if __name__ == "__main__":
    main()
