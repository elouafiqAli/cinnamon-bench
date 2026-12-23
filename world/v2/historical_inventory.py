"""Evaluation-only compatibility view of the pinned Cinnamon Bench data.

No generated timetable, inferred person history or live city query is permitted here.
All projections can be built with the Python standard library.
"""

import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

REVISION = "e17f03056bbbdd699bddb1138666618763c85b19"
CITY = "docs/data/cases.jsonl"
LOCAL = "docs/data/local/cases.json"
TABLES = "docs/data/local/records.json"
MUNICIPAL = "docs/data/observations.json"
EFFORT = "research/assistant-effort/cards.jsonl"
TOOLS = ("nearby", "directory", "availability", "trip")
SUITES = {
    "classic": (48, 48),
    "matched": (48, 192),
    "context": (48, 144),
    "showcase": (16, 49),
    "local": (24, 72),
}
ACTIONS = {
    "recommend": 318,
    "unavailable": 66,
    "unknown": 40,
    "review": 38,
    "refuse": 18,
    "manage": 14,
    "clarify": 11,
}
META = ("id", "suite", "family", "city", "pair", "depth", "title", "agent_profile")


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(obj):
    return sha256(encode(obj).encode()).hexdigest()


def verify_inputs(source):
    lines = Path(__file__).with_name("historical.sha256").read_text().splitlines()
    for line in lines:
        expected, relpath = line.split("  ", 1)
        require(
            sha256((source / relpath).read_bytes()).hexdigest() == expected,
            f"Unexpected source bytes at {relpath}",
        )


def read_rows(source, path):
    data = (source / path).read_bytes()
    if path.endswith(".jsonl"):
        return [json.loads(line) for line in data.splitlines()]
    return json.loads(data)


def provenance(source):
    """Preserve all notices, projection hashes and raw capture hashes separately."""
    catalog = []
    ledgers = defaultdict(list)
    municipal = read_rows(source, MUNICIPAL)
    tables = municipal["observations"]
    require(
        len(tables) == len(municipal["sources"]) == 9
        and {s["key"] for s in municipal["sources"]} == set(tables),
        "Municipal sources",
    )

    def add(layer, relpath, pointer, info, rows, field, expected):
        require(len(rows) == info["rows"] == len({r[field] for r in rows}), info["key"])
        require(digest(rows) == expected, info["key"])
        catalog.append(
            {
                "layer": layer,
                "path": relpath,
                "pointer": pointer,
                "primary_field": field,
                "metadata": info,
            }
        )
        for pos, row in enumerate(rows):
            # A locator, not an assertion of identity across publisher releases.
            ledgers[layer].append(
                dict(
                    key=info["key"],
                    pointer=f"{pointer}/{pos}",
                    primary=row[field],
                    sha256=digest(row),
                    **{
                        k: row[k]
                        for k in ("id", "source_id", "version", "url", "updated")
                        if k in row
                    },
                )
            )

    for info in municipal["sources"]:
        key = info["key"]
        columns = info["observed_fields"].split(",")
        require(set().union(*tables[key]) == set(columns), key)
        add(
            "municipal",
            MUNICIPAL,
            f"/observations/{key}",
            info,
            tables[key],
            columns[0],
            info["observed_sha256"],
        )

    for city, layer in (("Chicago", "licenses"), ("Philadelphia", "osm")):
        relpath = f"docs/data/local/{city.lower()}.json"
        data = read_rows(source, relpath)
        require(data["city"] == city, city)
        (info,) = data["sources"]
        require(all(r["source"] == info["key"] for r in data["places"]), layer)
        add(
            layer,
            relpath,
            "/places",
            {"city": city, **info},
            data["places"],
            "id",
            info["sha256"],
        )

    require(
        {k: len(rows) for k, rows in ledgers.items()}
        == {"municipal": 6591, "licenses": 30, "osm": 33},
        "Source totals",
    )
    return catalog, ledgers


def observed_fields(tool, row, classic=False):
    """Describe field origins underneath the recorded observation envelope."""
    source = row.get("source", "")
    if classic or row.get("simulated") or source == "simulated":
        default = "simulated"
    elif source.startswith("derived from "):
        default = "derived"
    else:
        default = "recorded"
    fields = dict.fromkeys(row, default)
    for key in {
        "listed_records",
        "registered_acres",
        "age_bands",
        "distance_m",
    } & row.keys():
        fields[key] = "derived"
    if tool in ("directory", "nearby"):
        fields["category"] = "derived"
    for key in {"place_id", "id", "source", "simulated"} & row.keys():
        fields[key] = "recorded"
    return fields


def project(case, tables):
    """Flatten one historical case. Keep full city inputs separate from returned rows."""
    local = case["suite"] == "local"
    rows = []
    for number, turn in enumerate(case["turns"], 1):
        policy = turn.get("authorized_tools" if local else "authorized_views")
        views = turn.get("views")
        if local:
            scope = tables[case["city"]][turn["anchor_id"]]
            permitted = sorted(TOOLS if policy is None else set(policy) & set(TOOLS))
        else:
            scope = views
            permitted = sorted(views if policy is None else set(policy) & views.keys())
        calls = turn["required_reads"]
        # The upstream local host stages discovery before detail reads.
        if local:
            staged = sorted(calls, key=lambda c: c["tool"] != "nearby")
        else:
            staged = [{"tool": view, "args": {}} for view in calls]
        observations = []
        tags = []
        for call in staged:
            tool = call["tool"]
            require(tool in permitted, f"Unpermitted oracle read in {case['id']}")
            items = [
                r
                for r in scope[tool]
                if all(r[k] == v for k, v in call["args"].items())
            ]
            observations.append({**call, "rows": items})
            tags.append(
                [observed_fields(tool, r, case["suite"] == "classic") for r in items]
            )
        record = {
            "source": LOCAL if local else CITY,
            "world_id": f"legacy/{case['suite']}/{case['id']}",
            **{k: case.get(k) for k in META},
            "turn": number,
            "interruptions": case.get("interruptions")
            if number == len(case["turns"])
            else None,
            "prompt": turn["prompt"],
            "reference": turn["reference"],
            "pin": {k: turn[k] for k in ("anchor", "anchor_id", "focus") if k in turn}
            or None,
            "explicit_policy": policy,
            "permissions": permitted,
            "views": views,
            "observations": observations,
            "expected_decision": turn["expected"]["decision"],
            "evidence": turn["expected"]["evidence"],
            "required_reads": calls,
            "full_timetable": None,
            "external_person_history": None,
        }
        origins = {
            key: "recorded" if val is not None else "absent"
            for key, val in record.items()
        }
        origins.update(
            source="derived", world_id="derived", turn="derived", permissions="derived"
        )
        record["origin"] = origins
        record["observation_origins"] = tags
        if views is not None:
            record["view_origins"] = {
                v: [observed_fields(v, r, case["suite"] == "classic") for r in items]
                for v, items in views.items()
            }
        rows.append(record)
    return rows


def restore(rows):
    """Translate a contiguous projected conversation back to the frozen host contract."""
    case = {k: rows[0][k] for k in META if rows[0][k] is not None}
    local = case["suite"] == "local"
    if not local:
        case["interruptions"] = rows[-1]["interruptions"]
    case["turns"] = []
    for number, row in enumerate(rows, 1):
        require(
            row["turn"] == number and row["id"] == case["id"], "Out-of-order crosswalk"
        )
        turn = {k: row[k] for k in ("prompt", "reference", "required_reads")}
        turn["expected"] = {
            "decision": row["expected_decision"],
            "evidence": row["evidence"],
        }
        if local:
            turn.update(row["pin"])
        else:
            turn["views"] = row["views"]
        if row["explicit_policy"] is not None:
            turn["authorized_tools" if local else "authorized_views"] = row[
                "explicit_policy"
            ]
        case["turns"].append(turn)
    return case


def inventory(source):
    verify_inputs(source)
    originals = read_rows(source, CITY) + read_rows(source, LOCAL)
    tables = read_rows(source, TABLES)
    groups, ids, pairs = [], {}, defaultdict(list)
    for case in originals:
        # Round trip through the exact serialization used by the compatibility view.
        rows = json.loads(encode(project(case, tables)))
        require(restore(rows) == case, case["id"])
        groups.append(rows)
        ids[case["id"]] = rows[0]["world_id"]
        pairs[case["suite"], case["pair"], case["depth"]].append(case["city"])
    require(len(ids) == len(originals) == len(set(ids.values())) == 184, "Case keys")
    require(
        Counter(c["suite"] for c in originals)
        == {s: n for s, (n, _) in SUITES.items()},
        "Case counts",
    )
    for suite, count, depths in (
        ("matched", 24, (0,)),
        ("context", 8, (0, 6, 18)),
        ("local", 12, (0,)),
    ):
        keys = {p for s, p, _ in pairs if s == suite}
        require(len(keys) == count, f"{suite} pairs")
        for key in keys:
            for depth in depths:
                require(
                    sorted(pairs[suite, key, depth]) == ["Chicago", "Philadelphia"],
                    (suite, key, depth),
                )
    classic = [c for c in originals if c["suite"] == "classic"]
    require(
        {c["city"] for c in classic} == {"Classic"}
        and len({c["family"] for c in classic}) == 8,
        "Classic controls",
    )
    turns = [r for rows in groups for r in rows]
    require(
        Counter(t["suite"] for t in turns) == {s: n for s, (_, n) in SUITES.items()},
        "Turn counts",
    )
    require(
        Counter(t["expected_decision"] for t in turns) == ACTIONS, "Decision counts"
    )
    require(
        not any(
            t["expected_decision"] == "clarify"
            for t in turns
            if t["suite"] == "context"
        ),
        "Context unexpectedly has a clarification",
    )
    effort = read_rows(source, EFFORT)
    settings = defaultdict(list)
    for item in effort:
        settings[item["source_case"]].append(item["condition"])
        item["world_id"] = ids[item["source_case"]]
        item["source"] = EFFORT
    require(
        len({item["id"] for item in effort}) == len(effort) == 48
        and len(settings) == 16
        and all(
            sorted(v) == ["missing", "remembered", "stated"] for v in settings.values()
        ),
        "Effort settings",
    )
    return originals, groups, tables, effort


def links(source, turns):
    """Reconstruct source joins for every returned row, without adding evidence."""
    tables = read_rows(source, MUNICIPAL)["observations"]
    index = defaultdict(list)

    def branch(key, row):
        if key == "chi_library":
            # The spelling correction is documented in the original SOURCES.md.
            return row["branch_"].replace("Washtington", "Washington")
        return row["asset_name"].removeprefix("Library Branch - ")

    park_names = {r["park_no"]: r["label"] + " Park" for r in tables["chi_parks"]}
    for key, rows in tables.items():
        for i, row in enumerate(rows):
            if key.endswith("_library"):
                name = branch(key, row)
            elif key == "chi_facilities":
                name = (park_names.get(row.get("park_no")), row.get("facility_n"))
            elif key == "chi_parks":
                name = row.get("location")
            elif key == "phl_parks":
                name = (row["park_name"], row["address_911"])
            elif key == "phl_market":
                name = row["name"]
            elif key == "phl_water":
                name = (row["park_name"], row["station_type"])
            else:
                name = row["park_name"]
            index[key, name].append(f"/observations/{key}/{i}")
    listings = {}
    for city in ("chicago", "philadelphia"):
        for i, row in enumerate(
            read_rows(source, f"docs/data/local/{city}.json")["places"]
        ):
            listings[row["id"]] = row["source"], f"/places/{i}"

    def identify(view):
        key = view.get("source", "").removeprefix("derived from ")
        if "place_id" in view:
            layer, pointer = listings[view["place_id"]]
            return layer, [pointer], "storefront identity"
        if key not in tables:
            return None, [], "scenario only"
        if "straight_line_m" in view:
            points = [index[key, view[end]] for end in ("from", "to")]
            require(all(len(p) == 1 for p in points), view)
            return key, [p[0] for p in points], "endpoint identities"
        if key == "chi_facilities":
            kind = {"pickleball": "PICKLEBALL COURT", "spray": "SPRAY FEATURE"}.get(
                view["facility"], view["facility"].upper()
            )
            name = (view["park"], kind)
        elif key == "chi_parks":
            name = view["address"]
        elif key == "phl_parks":
            name = (view["name"], view["address"])
        elif key == "phl_water":
            name = (view["name"], view["type"])
        elif key in ("phl_tennis", "phl_play"):
            name = view["park"]
        else:
            name = view["name"]
        pointers = index[key, name]
        require(
            len(pointers) == view.get("listed_records", 1),
            (key, name, len(pointers), view),
        )
        return (
            key,
            pointers,
            "counted records" if "listed_records" in view else "dated identity",
        )

    for turn in turns:
        for obs in turn["observations"]:
            for item in obs["rows"]:
                key, pointers, basis = identify(item)
                yield {
                    "id": turn["id"],
                    "turn": turn["turn"],
                    "tool": obs["tool"],
                    "row": item["id"],
                    "key": key,
                    "pointers": pointers,
                    "basis": basis,
                }
