# Street maps for the city explorer

[Chicago](chicago.json) and [Philadelphia](philadelphia.json) are two downloadable databases derived from [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Both are available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The maps use [BBBike extracts](https://download.bbbike.org/osm/bbbike/) of OpenStreetMap data as of 12 December 2026 at 00:00 UTC. Keep the credit and license with the files when sharing them.

These files provide geographic context for the reader. The benchmark uses separate [shop listings and starting points](../../data/local/) for the questions and distance calculations. Its scores do not depend on the street maps. The site renders both layers locally without making any requests to map servers.

## Coordinates and contents

Each file includes the source URL, SHA-256 of the source PBF, replication timestamp, attribution, license and the following fields.

* `center` is the longitude and latitude in degrees of the local origin. The square extends `radius` metres from the center on each side.
* Every `[x, y]` pair gives metres east and south of the origin, respectively. For longitude and latitude **in radians**, use `x = 6371000 × (lon − lon₀) × cos(lat₀)` and `y = 6371000 × (lat₀ − lat)`.
* `layers.park` and `layers.water` contain closed rings. Fill each layer using the even-odd rule. Parks include nature reserves, recreation grounds and woods.
* `layers.street`, `layers.avenue` and `layers.express` contain polylines for selected local streets, larger roads and highways respectively.
* `streetNames.avenue` and `streetNames.street` pair a road name with a zero-based index into the corresponding layer. The map labels only a subset to avoid collisions.
* `districts` contains `[rank, name, x, y]` for OSM place nodes. Ranks 0, 1 and 2 correspond to suburb, quarter and neighbourhood.

The [generator](../../../scripts/build_maps.py) clips to the local extent, merges connected segments of a named road and adjoining areas of the same kind, omits invalid areas and small features, simplifies roads at 2 m and polygons at 3 m, and rounds coordinates to whole metres. Some small or unnamed roads, connectors, paths and green spaces are absent. Use these maps for illustration only.

## Rebuilding

BBBike publishes rolling extracts for [Chicago](https://download.bbbike.org/osm/bbbike/Chicago/Chicago.osm.pbf) and [Philadelphia](https://download.bbbike.org/osm/bbbike/Philadelphia/Philadelphia.osm.pbf). For an exact check, supply the original PBF files identified by their hashes in the JSON files. Newer extracts will differ.

From the repository root, put `Chicago.osm.pbf` and `Philadelphia.osm.pbf` in one directory outside the repository. Run the optional generator with [uv](https://docs.astral.sh/uv/), which isolates its dependencies from the benchmark.

```sh
uv run --no-project scripts/build_maps.py --check /path/to/extracts
```

Omit `--check` to update the maps from a new snapshot. Review the resulting files and update the date above before publishing. No regeneration is needed to host the site.
