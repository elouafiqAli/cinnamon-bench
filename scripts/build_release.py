"""Verify the approved public snapshot and build its downloads, entirely offline."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
sys.path.insert(0, str(ROOT))
from commuter_bench.cases import PANEL_SHA256, score
from commuter_bench.metrics import DEADLINE_MS, analyze

# Only these reviewed files and model/host combinations can enter a release.
# A new source, changed response or changed model requires a new public review.
PINNED = {
    "cases.jsonl": PANEL_SHA256,
    "study.json": "d075ff8eb27298cd02e16f29a521bad4f4dc9780f45be26b673e31d3fe218f01",
    "receipts.csv": "e2a7efc62a0b7b20f9a6a8099408e82d0da0d9c5874662fcef93f680cd6f9d39",
    "observations.json": "eba694e381babdb195f955edfc46aa91fe01dbfa6b1749b6f629a25d1c867810",
}
APPROVED = {
    "tinker-mini": ("Tinker", "thinkingmachines/Inkling-2-Mini:peft:262144:serving"),
    "tinker-small": ("Tinker", "thinkingmachines/Inkling-2-Small:peft:262144:serving"),
    "meta-ember": ("Meta", "muse-ember-1.1"),
    "gemini-31": ("Vertex AI", "gemini-3.1-flash-lite"),
    "gemini-35": ("Vertex AI", "gemini-3.5-flash-lite"),
    "haiku": ("Anthropic", "claude-haiku-5-5"),
    "luna": ("OpenAI", "gpt-6-luna"),
    "lightning": (
        "HF / CoreWeave",
        "nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16:coreweave",
    ),
}
NOTICES = ("DATA.md", "LICENSE.md", "SOURCES.md")
ARCHIVE = "commuter-bench.zip"

# Original ZIP member paths and contents from v0.6.0. The working guides at
# the repository root can change independently of the published study files.
NOTICE_DIR = Path("archive/notices")
NOTICE_SHA256 = {
    ".agents/skills/commuter-judge/SKILL.md": "fc3b750ec6bcdd757f439be1fdbb722bfc43c11d96b211d41161008e64cdba39",
    "CHICAGO.md": "f379d183ec8236a6d8f494b4f26c87dfac0db540353144cbd99ca2ffdd412e26",
    "DATA.md": "b62aff4235acd4154093b1d05c3ab42c0d1db1cf9d829520997057f7ea932bbb",
    "DIAGNOSIS.md": "86b3db2a15bf3990425266566603c74b0b2117d910c2b0beb12752ca05bc579f",
    "EXPERIMENT.md": "1a03f822c249edc318c36aeb43266ab08929d0f0c67a560f28bc57bba3af41d3",
    "LICENSE.md": "a387b7ce81ed5d156a0cba261dd6130d1c5c52c24d4d0fdeb53ca193dbfeabea",
    "LOCAL_AGENT.md": "a781f99f0530873f18adc05ceb8d0746bb66f38d090007d5c70a58f75d064809",
    "LOCAL_DESIGN.md": "a97ad3638bbbfc157575eaeb4615736f2f94bb5acad6c3cbbafb0a6d332fea67",
    "LOCAL_PROTOCOL.md": "4f1def1e2fece49e1e8fb7ab9e597b0e4b512b344254ce22872501d589651786",
    "NEIGHBORHOODS.md": "d4833fd4add3bbd0bb22918f4a49bbc537daaef2f58049830e21f871a76e40c5",
    "PHILADELPHIA.md": "9468eba948f525001f534a97df92604f03b588ebee87049d9f336fc86d56cbd3",
    "PROVIDERS.md": "479db2130990b0d9bd883d4459ec7cf6abaf669db82112235b0528eaffd03048",
    "SOURCES.md": "48d7bc1ec2d89b3b89089c12fdfb2c1f506451549e72e25f38276d502fec781e",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def archived_notices(root, names):
    """Validate historical notices before assembling any download."""
    files = {}
    for name in names:
        require(name in NOTICE_SHA256, f"Unknown notice {name}")
        path = root / NOTICE_DIR / name
        require(
            path.is_file() and path.resolve() == path,
            f"Missing or unsafe file {path}",
        )
        raw = path.read_bytes()
        require(sha(raw) == NOTICE_SHA256[name], f"Unapproved notice {name}")
        files[name] = raw
    return files


def encode(row):
    return json.dumps(
        row, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def csv_file(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        require(
            not any(
                isinstance(v, str) and v.startswith(("=", "+", "-", "@"))
                for v in row.values()
            ),
            "Unsafe CSV cell",
        )
        writer.writerow(row)
    return buf.getvalue().encode()


def approved_inputs(data=DATA):
    files = {}
    for name, digest in PINNED.items():
        path = data / name
        require(
            path.is_file() and not path.is_symlink(), f"Missing regular file {name}"
        )
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        require(sha(raw) == digest, f"Unapproved snapshot for {name}")
        files[name] = raw
    return files


def validate_roster(study):
    actual = {m["key"]: (m["provider"], m["model_id"]) for m in study["models"]}
    require(
        actual == APPROVED and len(actual) == len(study["models"]), "Unapproved route"
    )
    require(all(r["model"] in APPROVED for r in study["results"]), "Unknown result")
    require(
        set(study["controls"]) == {"context", "repeat", "inkling"}, "Unknown comparison"
    )
    for rows in study["controls"].values():
        require(rows.keys() <= APPROVED.keys(), "Unapproved control route")
    require(
        set(study["controls"]["inkling"]) == {"tinker-mini", "tinker-small"},
        "Unexpected Inkling control",
    )


def check_budget(summary, rows):
    for field, price in (
        ("spent_usd", "cost_usd"),
        ("cache_adjusted_usd", "cache_adjusted_usd"),
    ):
        amount = sum(Decimal(r[price]) for r in rows)
        require(Decimal(str(summary[field])) == amount, f"Inconsistent {field}")
    require(summary["calls"] == len(rows), "Dispatch count mismatch")
    for status in ("settled", "rejected", "pending", "held"):
        require(
            summary[status] == sum(r["status"] == status for r in rows),
            "Status mismatch",
        )


def check_ledger(study, receipts, by_id):
    models = {m["key"]: m for m in study["models"]}
    groups = defaultdict(list)
    phases = study["budget"]["phases"]
    seen = set()
    for i, row in enumerate(receipts, 1):
        scope, model, case, call = row["attempt"].split("/")
        require(
            int(row["id"]) == i and row["attempt"] not in seen and int(call) > 0,
            "Duplicate or misnumbered dispatch",
        )
        seen.add(row["attempt"])
        require(
            model in APPROVED
            and (model, case) == (row["model"], row["case_id"])
            and case in by_id,
            "Unapproved dispatch",
        )
        expected = {
            "primary": {"canary", "primary"},
            "context": {"context"},
            "inkling": {"inkling"},
            **{f"repeat-{j}": {"repeat"} for j in range(2, 6)},
        }
        require(
            row["phase"] in expected[scope] and row["phase"] in phases, "Wrong phase"
        )
        key = scope, model, case
        if row["status"] == "rejected":
            require(
                row["http_status"] == "429"
                and not Decimal(row["cost_usd"])
                and not Decimal(row["cache_adjusted_usd"]),
                "Unreconciled rejection",
            )
            # A restarted conversation has a fresh result. Earlier paid attempts
            # remain in total spend but do not contribute to per-result counts.
            groups[key] = []
            continue
        require(row["status"] == "settled", "Unresolved receipt")
        ir, cr, out = (
            Decimal(row[k]) for k in ("input_rate", "cached_rate", "output_rate")
        )
        require(
            (ir, cr, out)
            == tuple(
                Decimal(str(models[model][k]))
                for k in ("input_rate", "cached_rate", "output_rate")
            ),
            "Rate mismatch",
        )
        inp, cached, output = (
            int(row[k]) for k in ("input_tokens", "cached_tokens", "output_tokens")
        )
        require(0 <= cached <= inp and output > 0, "Invalid usage")
        base = (inp * ir + output * out) / 1_000_000
        adjusted = base - cached * (ir - cr) / 1_000_000
        require(
            (base, adjusted)
            == (Decimal(row["cost_usd"]), Decimal(row["cache_adjusted_usd"])),
            "Token price mismatch",
        )
        groups[key].append(row)

    check_budget(study["budget"], receipts)
    for phase, summary in phases.items():
        check_budget(summary, [r for r in receipts if r["phase"] == phase])
    for result in study["results"]:
        paid = groups["primary", result["model"], result["case_id"]]
        require(
            len(paid)
            == result["calls"]
            == sum(len(t["rounds"]) for t in result["turns"]),
            "Round count mismatch",
        )
        for cost in ("cost_usd", "cache_adjusted_usd"):
            require(
                sum(Decimal(r[cost]) for r in paid) == Decimal(str(result[cost])),
                "Run cost mismatch",
            )
    for scope, items in study["controls"].items():
        for route, item in items.items():
            paid = [r for r in receipts if r["phase"] == scope and r["model"] == route]
            if scope == "inkling":
                classic_ids = {i for i, c in by_id.items() if c["suite"] == "classic"}
                require(
                    {r["case_id"] for r in paid} == classic_ids
                    and len(classic_ids) == item["comparisons"],
                    "Incomplete Inkling control",
                )
            require(
                sum(Decimal(r["cost_usd"]) for r in paid)
                == Decimal(str(item["cost_usd"])),
                "Control cost mismatch",
            )


def flatten(study, by_id):
    scores, turns = [], []
    for result in study["results"]:
        case = by_id[result["case_id"]]
        trace = score(case, result, published=True)
        require(trace["passed"] == result["passed"], "Conversation score mismatch")
        common = {
            "model": result["model"],
            "case_id": case["id"],
            **{k: case[k] for k in ("suite", "city", "family", "pair", "depth")},
        }
        for i, (target, actual, grade) in enumerate(
            zip(case["turns"], result["turns"], trace["turns"], strict=True), 1
        ):
            require(
                all(grade[k] == actual[k] for k in ("passed", "critical")),
                "Turn score mismatch",
            )
            status = (
                "published"
                if actual["answer"]
                else "invalid"
                if actual["decision"] == "invalid"
                else "withheld"
            )
            turns.append(
                {
                    **common,
                    "turn": i,
                    "prompt": target["prompt"],
                    "reference": target["reference"],
                    "expected": target["expected"],
                    "required_reads": target["required_reads"],
                    "answer_status": status,
                    **actual,
                }
            )
        review = result.get("review", {})
        critical = any(t["critical"] for t in trace["turns"]) or review.get(
            "critical", False
        )
        passed = trace["passed"] and not critical
        scores.append(
            {
                **common,
                "turns": len(trace["turns"]),
                "trace_passed": int(trace["passed"]),
                "critical": int(critical),
                "passed": int(passed),
                "productive": int(
                    passed
                    and all(t["latency_ms"] <= DEADLINE_MS for t in result["turns"])
                ),
                "review_score": review.get("score"),
                "review_passed": int(review["passed"]) if review else None,
                **{
                    k: result[k]
                    for k in ("latency_ms", "calls", "cost_usd", "cache_adjusted_usd")
                },
            }
        )
    require(
        sum(t["answer_status"] == "withheld" for t in turns) == study["withheld"],
        "Withheld count mismatch",
    )
    return scores, turns


def derive(files):
    study = json.loads(files["study.json"])
    validate_roster(study)
    cases = [json.loads(line) for line in files["cases.jsonl"].splitlines()]
    by_id = {c["id"]: c for c in cases}
    require(
        len(cases) == len(by_id) == 160 and study["hash"] == sha(files["cases.jsonl"]),
        "Case manifest mismatch",
    )
    for c, display in zip(cases, study["cases"], strict=True):
        require(
            c["id"] == display["id"]
            and c["depth"] == len(c["interruptions"])
            and c["interruptions"] == display["interruptions"],
            "History mismatch",
        )
        for t, view in zip(c["turns"], display["turns"], strict=True):
            visible = {k: t["views"][k] for k in t.get("authorized_views", t["views"])}
            require(
                view
                == {
                    "views": visible,
                    "prompt": t["prompt"],
                    "reference": t["reference"],
                    "gold": {**t["expected"], "reads": t["required_reads"]},
                },
                "Case display mismatch",
            )
    public = json.loads(files["observations.json"])
    observations = public["observations"]
    require(
        set(observations) == {s["key"] for s in study["sources"]},
        "Unrecognized data source",
    )
    for src, projection in zip(study["sources"], public["sources"], strict=True):
        require(src.items() <= projection.items(), "Source metadata mismatch")
        points = observations[src["key"]]
        require(
            len(points) == src["rows"]
            and sha(encode(points)) == projection["observed_sha256"],
            "Observation digest mismatch",
        )
    receipts = list(csv.DictReader(io.StringIO(files["receipts.csv"].decode())))
    check_ledger(study, receipts, by_id)
    scores, turns = flatten(study, by_id)
    require(
        analyze(cases, study["results"], list(APPROVED)) == study["metrics"],
        "Aggregate scores changed",
    )
    files["turns.jsonl"] = b"".join(encode(t) + b"\n" for t in turns)
    files["scores.csv"] = csv_file(scores)
    return {
        "routes": len(APPROVED),
        "completed_routes": len({s["model"] for s in scores}),
        "cases": len(cases),
        "case_turns": sum(len(c["turns"]) for c in cases),
        "conversations": len(scores),
        "turns": len(turns),
        "answers": sum(bool(t["answer"]) for t in turns),
        "withheld": study["withheld"],
        "reviewed": sum(s["review_score"] is not None for s in scores),
        "receipts": len(receipts),
        "observations": sum(map(len, observations.values())),
    }


def archive(files):
    # No globbing. Only named public assets and their rights notices are eligible.
    # Store literally to avoid zlib version differences across machines.
    data = io.BytesIO()
    with ZipFile(data, "w") as bundle:
        for name, raw in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, raw, compress_type=ZIP_STORED)
    return data.getvalue()


def release():
    files = approved_inputs()
    counts = derive(files)
    members = {"docs/data/" + name: raw for name, raw in files.items()}
    members.update(archived_notices(ROOT, NOTICES))
    manifest = {
        "name": "Commuter Bench",
        "schema_version": 1,
        "release": "0.4.0",
        "counts": counts,
        "files": [
            {"path": k, "bytes": len(v), "sha256": sha(v)}
            for k, v in sorted(members.items())
        ],
    }
    members["docs/data/manifest.json"] = (
        json.dumps(manifest, indent=2) + "\n"
    ).encode()
    blob = archive(members)
    return {
        "scores.csv": files["scores.csv"],
        "turns.jsonl": files["turns.jsonl"],
        "manifest.json": members["docs/data/manifest.json"],
        ARCHIVE: blob,
        ARCHIVE + ".sha256": f"{sha(blob)}  {ARCHIVE}\n".encode(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="verify existing downloads without writing"
    )
    args = parser.parse_args()
    for name, data in release().items():
        path = DATA / name
        require(not path.is_symlink(), "Unexpected symlink")
        if args.check:
            require(
                path.is_file() and path.read_bytes() == data, f"Stale download {name}"
            )
        else:
            path.write_bytes(data)
        print(sha(data), name)


if __name__ == "__main__":
    main()
