"""Rebuild the Philadelphia storefront sample from pinned OpenStreetMap revisions."""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

OUTPUT = Path(__file__).resolve().parents[1] / "docs/data/local/philadelphia.json"
API = "https://api.openstreetmap.org/api/0.6/nodes.json?nodes="
OSM = "https://www.openstreetmap.org"
SOURCE = "osm_phl"
CAPTURE = "2026-12-17"
# Each item is an OSM node ID and a revision. Request these together in one read.
SELECTION = """
bakery 2912805532v3 11111732559v3 13087214201v3 3683223252v4 12410638446v1 2102269259v6
coffee 13297034679v2 11922062269v3 3010293016v4 13271333747v3 14428092732v1 13685117291v2
barber 10578141484v1 13456568890v1 10978033946v3 2151219110v3 5524163944v2 6861389545v3
nails 10736232844v3 5605176321v3 13931212301v3 12537194941v1 12581666081v1 7976943921v3
laundry 6498487667v2 12950516401v1 12856565301v1 2179184405v4 2571955823v2
bikes 1491913852v6 11050911630v5 2453577957v1 12633433304v1
"""
PINS = {
    revision: category
    for category, *revisions in (
        line.split() for line in SELECTION.strip().splitlines()
    )
    for revision in revisions
}
RULES = {
    "bakery": {"shop": "bakery"},
    "coffee": {"amenity": "cafe"},
    "barber": {"shop": "hairdresser"},
    "nails": {"shop": "beauty", "beauty": "nails"},
    "laundry": {"shop": "laundry"},
    "bikes": {"shop": "bicycle"},
}


def project(node):
    number, version = node["id"], node["version"]
    revision = f"{number}v{version}"
    if node["type"] != "node" or revision not in PINS:
        raise ValueError("Unexpected object or revision")
    category = PINS[revision]
    attrs = node["tags"]
    tags = RULES[category].copy()
    if category == "bikes" and "service:bicycle:repair" in attrs:
        tags["service:bicycle:repair"] = attrs["service:bicycle:repair"]
    if category == "laundry" and "self_service" in attrs:
        tags["self_service"] = attrs["self_service"]
    if not tags.items() <= attrs.items():
        raise ValueError(f"Category tags disagree for {revision}")
    name = attrs["name"]
    if category in {"coffee", "barber"} and category not in name.casefold():
        raise ValueError(f"Ambiguous category for {revision}")
    if not (39.90 < node["lat"] < 40 and -75.24 < node["lon"] < -75.11):
        raise ValueError(f"Outside the study area for {revision}")
    address = f"{attrs['addr:housenumber']} {attrs['addr:street']}"
    if not name.strip() or not address[0].isdigit() or not attrs["addr:street"].strip():
        raise ValueError(f"Incomplete storefront for {revision}")
    return {
        "id": f"phl-{number}",
        "name": name,
        "address": address,
        "lat": node["lat"],
        "lon": node["lon"],
        "category": category,
        "source": SOURCE,
        "source_id": f"node/{number}",
        "version": version,
        "url": f"{OSM}/node/{number}/history/{version}",
        "updated": node["timestamp"][:10],
        "tags": tags,
    }


def collect():
    url = API + ",".join(PINS)
    request = Request(
        url,
        headers={
            "User-Agent": "CinnamonBench/1.0 (+https://github.com/elouafiqali/cinnamon-bench)"
        },
    )
    with urlopen(request, timeout=30) as response:
        elements = json.load(response)["elements"]
    places = sorted(map(project, elements), key=lambda p: (p["category"], p["id"]))
    if len(places) != len(PINS) or len({p["id"] for p in places}) != len(PINS):
        raise ValueError("Missing or duplicate node")
    content = json.dumps(
        places, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    source = {
        "key": SOURCE,
        "name": "OpenStreetMap storefront nodes in Philadelphia",
        "url": OSM + "/copyright",
        "endpoint": url,
        "terms": "https://opendatacommons.org/licenses/odbl/1-0/",
        "retrieved": CAPTURE,
        "updated": max(p["updated"] for p in places),
        "notice": "© OpenStreetMap contributors. This selected Philadelphia database is available under ODbL 1.0. Listings do not verify current operations.",
        "rows": len(places),
        "sha256": hashlib.sha256(content.encode()).hexdigest(),
    }
    return {"city": "Philadelphia", "sources": [source], "places": places}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare without writing")
    args = parser.parse_args()
    data = collect()
    payload = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()
    if args.check:
        if OUTPUT.read_bytes() != payload:
            raise SystemExit("Published data differs from the pinned selection")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_bytes(payload)
    print(len(data["places"]), data["sources"][0]["sha256"])


if __name__ == "__main__":
    main()
