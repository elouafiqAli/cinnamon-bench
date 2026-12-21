"""Join private, verified exports into one offline trial switcher."""

import argparse
import json
from pathlib import Path

from scripts import luna_effort_export as export
from scripts import luna_effort_report as writer
from scripts import luna_lab as lab
from scripts import luna_precision_audit as audit
from scripts import luna_precision_report as report

TITLES = [
    (
        "Mixed tasks",
        "The compact policy accounted for most of the improvement on mixed tasks. The first checks also catch some price errors and prevent management of cancelled bookings.",
    ),
    (
        "Explicit yes or no",
        "A new pricing panel used the same output request in every situation. The second check mistook it for a negation and made no edits. This panel shows the four underlying policies.",
    ),
    (
        "Varied wording",
        "Compare B with C to isolate the revised arithmetic check on the original policy. This is an exploratory comparison. P versus B was the primary test.",
    ),
]


def combine(directory):
    trials = []
    for (key, study), (name, desc) in zip(audit.STUDIES.items(), TITLES, strict=True):
        html = (directory / f"luna-{key}.html").read_text()
        source = html.split('<script id="data" type="application/json">', 1)[1].split(
            "</script>", 1
        )[0]
        data = json.loads(source, object_pairs_hook=lab.cases.unique_fields)
        if (
            data["cases"] != study.panel()
            or data["stats"] != lab.read(study.DATA / "results.json")
            or [report.project(v) for v in data["runs"]]
            != lab.read(study.DATA / "runs.json")
        ):
            raise ValueError("Reader diverged from the frozen dataset")
        trials.append(
            {
                "name": name,
                "description": desc,
                "data": data,
                "fees": lab.read(study.DATA / "accounting.json"),
                "checks": lab.read(study.DATA / "checks.json"),
            }
        )
    template = (
        (report.DATA / "reader.html")
        .read_text()
        .replace("Precision study |", "Three trials |")
    )
    return export.build_html(template, [], [], {"trials": trials})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    writer._write_private(args.directory / "luna-trials.html", combine(args.directory))
