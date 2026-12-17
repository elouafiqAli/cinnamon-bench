# Philadelphia storefronts

[Cinnamon Bench](README.md) · [Philadelphia shops](https://elouafiqali.github.io/cinnamon-bench/#shops/philadelphia) · [Chicago directory](CHICAGO.md) · [Map data](docs/assets/maps/README.md)

The [Philadelphia directory](docs/data/local/philadelphia.json) contains **33 storefront listings** collected on 17 December 2026. It supports questions such as “Which of these bakeries is closer to Rittenhouse Square?” A result is the nearest match **among the selected records**. The directory covers a small, deliberately chosen sample of Philadelphia.

**[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright).** This selected Philadelphia database is available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). It is a separate downloadable database. Keep attribution visible on public displays, link to the license, and preserve the share-alike and access requirements when publicly using an adapted database. The project’s software license does not replace the data license.

## What counts as evidence

We used [OpenDataPhilly’s OpenStreetMap business lists](https://opendataphilly.org/datasets/osm-business-lists/) to find candidates. We selected named shop and café nodes with a street number, street name and category evidence in OpenStreetMap. The published fields come directly from pinned OpenStreetMap node versions. A listing gives no assurance about ownership, staffing, accessibility, availability, prices or current hours.

| Category | Rows | Evidence required |
| --- | ---: | --- |
| Bakery | 6 | `shop=bakery` |
| Coffee | 6 | `amenity=cafe` and “coffee” in the storefront name |
| Barber | 6 | `shop=hairdresser` and “barber” in the storefront name |
| Nails | 6 | `shop=beauty` and `beauty=nails` |
| Laundry | 5 | `shop=laundry` |
| Bicycles | 4 | `shop=bicycle` |

A bakery with “coffee” in its name remains a bakery when its mapped category is bakery. Three bicycle shops carry `service:bicycle:repair=yes`. Three laundry listings carry `self_service=yes`. A missing tag leaves the service unknown. Even a positive tag needs confirmation for a specific visit.

## Where to start

These approximate query points are illustrative. Counts use a straight line from the point to the mapped node. They cannot establish walking distance or travel time.

| Starting point | Latitude | Longitude | Example within this sample |
| --- | ---: | ---: | --- |
| Rittenhouse Square | 39.9496 | −75.1719 | Three bakeries and four coffee shops within 1 km |
| 19th and Spring Garden | 39.9635 | −75.1700 | Two nail salons within 600 m |
| 40th and Market | 39.9570 | −75.2020 | Two coffee shops within 750 m |

## Check the records

Every place links to its exact map revision and gives a node ID, version, edit date, street address, WGS 84 point and the relevant tags. The edit dates run from 10 September 2013 to 29 November 2026. They indicate map edits only. A stale listing may have moved or closed. Names are storefront labels. The directory excludes contact details, editor identities and residential listings.

From the repository root, run `python scripts/collect_philadelphia.py --check` with Python 3.12 or 3.13. This makes one anonymous read of the 33 pinned revisions from the OpenStreetMap API and checks the complete file byte for byte. Omit `--check` to rebuild. The retrieval date describes the original capture. Replaying the same revisions preserves it. The SHA-256 in the source record covers the ordered `places` array serialized as compact UTF-8 JSON with sorted keys. The collector stops if the API cannot supply a selected revision or its evidence fails validation.
