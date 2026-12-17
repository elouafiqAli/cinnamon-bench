# Cinnamon Bench municipal data

[Cinnamon Bench](README.md) · [Browse the records](https://elouafiqali.github.io/cinnamon-bench/#data/sources) · [Map sources](docs/assets/maps/README.md) · [Reuse terms](LICENSE.md)

The [observation file](docs/data/observations.json) contains **6,591 records** from nine public datasets collected on **17 December 2026 UTC**. Chicago contributes 5,166 rows and Philadelphia 1,425. One row might describe a park, a tennis court within it, or a library branch. The count includes related records and does not measure distinct destinations or benchmark tasks.

Use these records to check what an assistant could establish from a city directory. For example, a branch listing can settle an address mix-up. It cannot confirm that the doors are open now. The conversations are written scenarios. The cities did not supply user conversations, evaluate the assistants or endorse Cinnamon Bench.

The [neighborhood study](NEIGHBORHOODS.md) uses separate [Chicago business license](CHICAGO.md) and [Philadelphia OpenStreetMap](PHILADELPHIA.md) selections. Their 63 listings are outside these counts.

## Who supplied the data

Each dataset link opens the public catalog. Each publisher link opens the underlying metadata and rights information. **Updated** gives the last row edit reported by the service at capture, in UTC. The information itself can be older.

| Dataset | Publisher | Updated | Rows | What one record describes |
| --- | --- | --- | ---: | --- |
| [Chicago parks](https://data.cityofchicago.org/d/ejsh-fztr) | [Chicago Park District](https://data.cityofchicago.org/api/views/ejsh-fztr.json) | 2022-05-18 | 617 | Property number, names, address and acres |
| [Chicago facilities](https://data.cityofchicago.org/d/eix4-gf83) | [Chicago Park District](https://data.cityofchicago.org/api/views/eix4-gf83.json) | 2022-05-18 | 4,467 | Facility, type, park and coordinates |
| [Chicago libraries](https://data.cityofchicago.org/d/x8fc-8rcq) | [Chicago Public Library](https://data.cityofchicago.org/api/views/x8fc-8rcq.json) | 2026-09-17 | 82 | Branch name and address |
| [Philadelphia properties](https://opendataphilly.org/datasets/ppr-properties/) | [Philadelphia Parks & Recreation](https://www.arcgis.com/home/item.html?id=d52445160ab14380a673e5849203eb64) | 2026-11-16 | 507 | Park and site identifiers, address, acres and nesting |
| [Tennis courts](https://opendataphilly.org/datasets/ppr-tennis-courts/) | [Philadelphia Parks & Recreation](https://www.arcgis.com/home/item.html?id=d25bc8e666374a7b9517162d3784779a) | 2026-12-11 | 225 | Park, court number and point |
| [Playgrounds](https://opendataphilly.org/datasets/ppr-playgrounds/) | [Philadelphia Parks & Recreation](https://www.arcgis.com/home/item.html?id=899c807e205244278b3f39421be8489c) | 2026-12-11 | 461 | Nearby play equipment grouped by age range |
| [City facilities](https://opendataphilly.org/datasets/city-facilities-master-facilities-database/) | [City of Philadelphia](https://www.arcgis.com/home/item.html?id=b3c133c3b15d4c96bcd4d5cc09f19f4e) | 2025-05-07 | 48 | Public library asset, address and point |
| [Farmers’ markets](https://opendataphilly.org/datasets/farmers-markets-locations/) | [Philadelphia Department of Public Health](https://www.arcgis.com/home/item.html?id=0707c1f31e2446e881d680b0a5ee54bc) | 2026-10-14 | 34 | Market, address, point, season, Saturday schedule, exceptions, SNAP and trolley fields |
| [Drinking water stations](https://opendataphilly.org/datasets/ppr-hydration-stations/) | [Philadelphia Parks & Recreation](https://www.arcgis.com/home/item.html?id=cc35dc98180249fb9a6f2f5f06657df1) | 2026-12-11 | 150 | Park, station type, display label and point |

## Rights and notices

The project’s software license does not grant rights to municipal records. Keep the source, date, field selection and applicable notices with any permitted reuse. Consult each publisher’s current terms before redistributing the data.

**Chicago.** The City of Chicago Data Portal marks the two Chicago Park District tables **Public Domain**. Chicago Public Library’s entry says **See Terms of Use**. The [City’s disclaimer](https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html) could not be independently retrieved at review. The public observation file therefore limits that directory to factual branch names and addresses. It omits the captured hours and location coordinates. Separately, selected case records such as `CHI-S1A` and `CHI-S2A` use limited ordinary-hours facts for three branches and derived distances. No broader license is asserted. Check the library’s [current locations](https://chipublib.bibliocommons.com/locations) and [closure notices](https://www.chipublib.org/news/cpl-location-closures) before visiting.

**Philadelphia.** All six datasets come from the City of Philadelphia. The [City’s terms](https://metadata.phila.gov/#help/help-faqs/what-are-the-terms-of-use/) and each linked ArcGIS item apply. The [OpenDataPhilly catalog terms](https://opendataphilly.org/about/) also require users to respect the creator’s rights and prohibit implying endorsement. The City’s notice, reproduced from the six catalog entries, reads as follows.

> Browsing City data on this site constitutes acceptance of the license, the City’s terms of use and your agreement to be bound by them. The City of Philadelphia reserves all rights in the database and any data contained therein, and the end user’s use of the data does not constitute a transfer of, nor does the end user receive, any title or interest in the database or any other City data. The City of Philadelphia makes no representation about the accuracy of any specific information in this data and is provided “as is” and without Warranty of any kind. The user of this data will assume complete responsibility for any and all occurrences resulting from its use or display and will hold the City of Philadelphia harmless from any and all claims, demands, liabilities, obligations, damages, suits, judgments or settlements, including reasonable costs and attorneys’ fees that arise from use of this data.

The ArcGIS items for playgrounds, city facilities and farmers’ markets also state that boundaries are self-reported. This release includes no boundary polygons.

## How to read the snapshot

- **Selection.** We kept all rows in eight tables. The City Facilities query selected only active public library assets with `asset_subtype1='C25' AND not_public='N' AND status='A'`. Each table contains only the listed fields. Contact lists, account information and personal travel histories are excluded.
- **Location.** Philadelphia point layers use longitude `x` and latitude `y` in WGS 84. Chicago facilities use `x_coord` and `y_coord` as text. Identifier values and source spellings remain intact. The Chicago source spells one branch “Harold Washtington Library Center”. Scenarios use “Harold Washington Library Center”, consistent with [the library’s events data](https://data.cityofchicago.org/d/vsdy-d8k7).
- **Counting.** The two Chicago park descriptions date the inventories to November 2016. Join them on `park_no`. One facility has no matching property. Philadelphia lists 133 sites nested inside other properties. Summing all acreages can double-count land. Object identifiers may change across releases.
- **Limits.** Blank, absent and unknown values are inconclusive. For instance, 20 playground age ranges say `UNKNOWN` and three contain only a space. Market hours may have seasonal exceptions. A listed trolley, fountain or court cannot establish live service, working condition or availability.

## Verify the file

In the JSON, each `sources` entry provides a catalog link, API endpoint, filter, update and retrieval dates, rights notice and record count. Look up its rows in `observations` by `key`. The original `fields` and `sha256` describe the capture. The `observed_fields` and `observed_sha256` describe the published rows. Only Chicago libraries differ. The hashes cover each ordered array, serialized as compact UTF-8 JSON with sorted object keys. A fresh API request may return newer data.

Run this offline check with Python 3 from the repository root.

```python
import hashlib
import json
from pathlib import Path

data = json.loads(Path("docs/data/observations.json").read_bytes())
tables = data["observations"]
assert data["version"] == 1
assert len(data["sources"]) == len(tables) == 9
assert {s["key"] for s in data["sources"]} == set(tables)
for source in data["sources"]:
    rows = tables[source["key"]]
    columns = source["observed_fields"].split(",")
    assert len(rows) == source["rows"] == len({r[columns[0]] for r in rows})
    assert set().union(*rows) == set(columns)
    payload = json.dumps(
        rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    assert hashlib.sha256(payload.encode()).hexdigest() == source["observed_sha256"]
assert sum(map(len, tables.values())) == 6591
```
