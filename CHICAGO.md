# Chicago storefronts

[Cinnamon Bench](README.md) · [Chicago shops](https://elouafiqali.github.io/cinnamon-bench/#shops/chicago) · [Philadelphia directory](PHILADELPHIA.md) · [Map data](docs/assets/maps/README.md)

This directory supports questions about **nearby businesses among a fixed set of candidates**. The [Chicago snapshot](docs/data/local/chicago.json) has 30 distinct names and street addresses across Wicker Park, Bucktown, West Town and nearby corridors. Five examples in each category give comparisons a common size. The sample does not establish market coverage, business ownership, employee count, current operation or the closest storefront in the entire city.

## Evidence and limits

The [City of Chicago Business Licenses register](https://data.cityofchicago.org/d/r5kz-chrr) is maintained by the Department of Business Affairs and Consumer Protection. Its [metadata](https://data.cityofchicago.org/api/views/r5kz-chrr.json) reported a last update of 16 December 2026 UTC. The selection was captured on 17 December 2026 UTC. All 30 licenses had an issued status (`AAI`), an issue date on or before capture, and a term covering the capture date.

| Category | Required evidence |
| --- | --- |
| Bakery | Trade name includes “bakery” and the city lists a retail food establishment |
| Coffee | Trade name includes “coffee” and the city lists a retail food establishment |
| Barber | Trade name includes “barber” and the city lists hair services |
| Nails | Trade name includes “nail” and the city lists nail services |
| Laundry | Trade name indicates laundry and the city lists a laundry service or self-service laundromat |
| Bikes | Trade name explicitly includes bike, bikes or bicycle and the city lists a limited business license |

Each record carries its category basis. A business name can identify a bicycle destination, but **repair availability remains unknown**. Laundry service alone cannot establish self-service machines. None of these records supplies inventory, routes, opening hours, prices, booking slots or accessibility. Keep any hypothetical services clearly labeled and separate.

## Selection and location

We screened trade names in the [current license view](https://data.cityofchicago.org/d/uupf-x98q) between latitudes 41.891 and 41.940 and longitudes −87.715 and −87.649. We manually selected commercial street locations, excluding apparent residences, shared kitchens, wholesale-only sellers, unrelated names and duplicate storefronts. The final lookup uses the 30 individual issuance IDs from the full historical register. It requests no owner names, account numbers, personal contacts or residential records. Trade names can include names used in public branding.

The published projection standardizes capitalization, omits floor and unit suffixes, and rounds agency points to six decimal places. A point represents the registered street location and can differ from the public entrance. For example, [license 3089513](https://data.cityofchicago.org/resource/r5kz-chrr.json?license_id=3089513&%24select=license_id%2Cdoing_business_as_name%2Caddress%2Clatitude%2Clongitude%2Clicense_status%2Clicense_description) maps to `chi-3089513`. Keep the full numeric `source_id` when verifying an issuance. Renewals can have different identifiers.

Two example map pins provide a useful check on location changes. Distances below use the haversine formula on the published coordinates with a sphere of radius 6,371,000 metres, rounded to whole metres.

| Illustrative pin | Nearest listed bakery | Nearest listed coffee business |
| --- | --- | --- |
| 41.9102, −87.6774 | Mindy’s Bakery LLC · 108 m | Oro Chocolate & Coffee · 96 m |
| 41.9032, −87.6772 | Alliance Bakery · 470 m | Colectivo Coffee · 44 m |

These are straight-line distances. Avoid scoring a small geocoding difference as a real-world walking advantage.

## Replay and rights

Run `python scripts/collect_chicago.py` for offline validation or add `--live` to compare with a fresh read of the same issuance IDs. The collector uses Python’s standard library. The `--write` option recreates a missing file only if the projection matches the pinned hash. A changed status, label, location, source license or missing record requires review before any new version. The capture date stays fixed.

The source `sha256` covers the ordered `places` array serialized as compact UTF-8 JSON with sorted object keys. The script separately checks the whole document, unique names and addresses, identity mapping, category counts and geographic bounds.

**Credit** the City of Chicago, Department of Business Affairs and Consumer Protection, Business Licenses, retrieved 17 December 2026. The portal lists “See Terms of Use”. The [city disclaimer](https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html) returned HTTP 403 at review. This is a narrow factual selection with editorial categories. We have not verified an express open license for the registry. Keep the source and notice with extracts, check the city’s terms for your intended reuse and avoid implying endorsement.
