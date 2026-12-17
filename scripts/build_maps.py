# /// script
# requires-python = ">=3.12"
# dependencies = ["osmium==4.4.0", "shapely==2.2.0"]
# ///
"""Prepare the offline city maps from BBBike OSM extracts. See docs/assets/maps."""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import osmium
import shapely as geo

DEST = Path(__file__).resolve().parents[1] / "docs/assets/maps"

# Longitude, latitude and half-width of the square extract in metres.
CITIES = {
    "Chicago": (-87.6884, 41.9137, 4500),
    "Philadelphia": (-75.1807, 39.95185, 7200),
}
ROADS = {
    "motorway": "express",
    "trunk": "express",
    "primary": "avenue",
    "secondary": "avenue",
    "tertiary": "avenue",
    "residential": "street",
    "living_street": "street",
    "unclassified": "street",
}
AREAS = {
    ("leisure", "park"): "park",
    ("leisure", "nature_reserve"): "park",
    ("landuse", "recreation_ground"): "park",
    ("natural", "wood"): "park",
    ("natural", "water"): "water",
    ("waterway", "riverbank"): "water",
}
DISTRICTS = ("suburb", "quarter", "neighbourhood")


def paths(geom, kind):
    """Iterate over intersecting parts, discarding isolated points."""
    if geom.geom_type == kind:
        yield geom
    elif hasattr(geom, "geoms"):
        for part in geom.geoms:
            yield from paths(part, kind)


def line(coords):
    return [[round(x), round(y)] for x, y in coords]


def extract(city, path):
    x0, y0, radius = CITIES[city]
    dy = math.radians(6371000)
    dx = dy * math.cos(math.radians(y0))
    bounds = geo.box(
        x0 - radius / dx, y0 - radius / dy, x0 + radius / dx, y0 + radius / dy
    )
    geo.prepare(bounds)

    def project(geometry):
        return geo.transform(geometry, lambda v: (v - [x0, y0]) * [dx, -dy])

    tags = [
        *AREAS,
        *(("highway", v) for v in ROADS),
        *(("place", v) for v in DISTRICTS),
    ]
    source = (
        osmium.FileProcessor(path)
        .with_areas(osmium.filter.TagFilter(*AREAS))
        .with_filter(osmium.filter.TagFilter(*tags))
    )
    factory = osmium.geom.WKBFactory()
    areas = defaultdict(list)
    roads = defaultdict(list)
    labels = []
    for item in source:
        t = item.tags
        name = t.get("name", "")
        if item.is_node() and t.get("place") in DISTRICTS and name:
            x = round((item.location.lon - x0) * dx)
            y = round((y0 - item.location.lat) * dy)
            if max(abs(x), abs(y)) <= radius:
                labels.append([DISTRICTS.index(t.get("place")), name, x, y])
        if item.is_way() and (road := ROADS.get(t.get("highway"))):
            if t.get("area") == "yes":
                continue
            geom = geo.from_wkb(factory.create_linestring(item))
            if bounds.intersects(geom):
                clipped = project(bounds.intersection(geom))
                roads[road, name].extend(paths(clipped, "LineString"))
        if item.is_area():
            try:
                geom = geo.from_wkb(factory.create_multipolygon(item))
            except RuntimeError as error:
                if "invalid area" not in str(error):
                    raise
                print("Skipping", error)
                continue
            if bounds.intersects(geom):
                clipped = project(bounds.intersection(geo.make_valid(geom)))
                for (key, value), layer in AREAS.items():
                    if t.get(key) == value:
                        areas[layer].extend(paths(clipped, "Polygon"))
                        break
    layers = defaultdict(list)
    for layer, parts in areas.items():
        merged = geo.union_all([part for part in parts if part.area > 1200])
        for poly in paths(merged.simplify(3), "Polygon"):
            layers[layer].append(line(poly.exterior.coords))
            layers[layer].extend(line(ring.coords) for ring in poly.interiors)
    street_names = defaultdict(list)
    for (layer, name), segments in sorted(roads.items()):
        merged = geo.line_merge(geo.MultiLineString(segments))
        for part in paths(merged, "LineString"):
            if part.length < 15:
                continue
            if name and layer != "express" and part.length > 260:
                street_names[layer].append([name, len(layers[layer])])
            layers[layer].append(line(part.simplify(2).coords))
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return {
        "city": city,
        "credit": "© OpenStreetMap contributors · https://www.openstreetmap.org/copyright",
        "license": "https://opendatacommons.org/licenses/odbl/1-0/",
        "source": f"https://download.bbbike.org/osm/bbbike/{city}/{city}.osm.pbf",
        "sha256": digest,
        "timestamp": source.header.get("osmosis_replication_timestamp"),
        "center": [x0, y0],
        "radius": radius,
        "layers": layers,
        "districts": sorted(labels),
        "streetNames": street_names,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="Directory with City.osm.pbf files"
    )
    parser.add_argument("--check", action="store_true", help="Compare without writing")
    args = parser.parse_args()
    for city in CITIES:
        data = extract(city, args.directory / f"{city}.osm.pbf")
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
        target = DEST / f"{city.lower()}.json"
        if args.check:
            if target.read_bytes() != payload.encode():
                raise SystemExit(f"{city} differs from the published map")
        else:
            target.write_text(payload, encoding="utf-8")
        print(city, data["timestamp"], data["sha256"])


if __name__ == "__main__":
    main()
