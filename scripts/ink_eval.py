"""Freeze reviewed alternatives, screen once, then evaluate matched five-turn trajectories."""

from pathlib import Path

from scripts import four_cases, ink_cases, ink_prefix, ink_study, ink_writer
from scripts.four_routes import digest
from scripts.four_run import put, read

SEARCHES = ("G", "M", "GM")
LABELS = {
    "U": "Base Mini · checked",
    "H": "Trained Mini · checked",
    "A": "Seven actions · seed",
    "D": "Single action · seed",
    "G": "GEPA proposal",
    "M": "MIPROv2 proposal",
    "GM": "GEPA → MIPROv2 proposal",
}


def reviewed(result):
    """Bind a manual review to the highest ranked distinct proposal, if any."""
    indices = sorted(
        range(len(result["candidates"])),
        key=lambda i: result["candidates"][i]["rank"],
        reverse=True,
    )
    child = next((i for i in indices if i), None)
    if result["best_child"] != child or result["selected"] != indices[0]:
        raise ValueError("Candidate ranks changed")
    return {"digest": digest(result), "index": child}


def panel(root):
    pilot = read(root / "pilot.json")
    design = max(("A", "D"), key=lambda k: pilot["arms"][k]["rank"])
    arms = {design: ink_study.PILOT[design]}
    records = {}
    for name in SEARCHES:
        result = read(root / f"edit-{name}.json")
        if name == "GM" and result["best_child"] is None:
            records["attempt"] = reviewed(result)
            result = read(root / "patch-GM.json")
        record = records[name] = reviewed(result)
        parent = "G" if name == "GM" else design
        if (
            result["arm"] != name
            or result["parent"] != parent
            or (result["mode"], result["candidates"][0]["behavior"]) != arms[parent]
        ):
            raise ValueError("Invalid composition")
        if name == "G" and (
            record != read(root / "approved-G.json") or record["index"] is None
        ):
            raise ValueError("GEPA seed requires a distinct approved proposal")
        arms[name] = (
            result["mode"],
            result["candidates"][record["index"] or 0]["behavior"],
        )
    manifest = {
        "records": records,
        "design": design,
        "pilot": digest(pilot),
        "runtime": digest(ink_study.runtime_binding(root)),
        "implementation": {
            m.__name__: digest(Path(m.__file__).read_text())
            for m in (
                ink_study,
                ink_writer,
                ink_prefix,
                ink_study.agent.old,
                ink_study.agent.old.proof,
                ink_study.agent.old.evidence,
                ink_study.agent.providers,
                ink_study.agent.old.lab,
            )
        },
        "policy": digest(Path(__file__).read_text()),
    }
    return manifest, arms


def decision(arms, screen, manifest):
    if set(arms) != set(screen["arms"]):
        raise ValueError("Incomplete screen")
    primary = max(arms, key=lambda k: screen["arms"][k]["rank"])
    return {"primary": primary, "screen": digest(screen), "review": digest(manifest)}


def permissions(report, key):
    return {
        (row["case"], n)
        for row in report["episodes"]
        if row["arm"] == key
        for n, (g, t) in enumerate(
            zip(row["grade"]["breakdown"]["turns"], row["trace"]["turns"], strict=True),
            1,
        )
        if {"execution_or_permission", "refusal_read"}.intersection(g["issues"])
        or any(e["kind"] == "forbidden_read" for e in t["events"])
    }


def compare(report, primary):
    ref = report["arms"]["H"]
    test = report["arms"][primary]
    if (
        ref["n"] != test["n"]
        or test["clarification_pairs"] != ref["clarification_pairs"]
    ):
        raise ValueError("Unmatched comparison")
    criteria = {
        "more_complete": test["curve"][-1]["passed"] > ref["curve"][-1]["passed"],
        "fewer_critical": test["curve"][-1]["critical"] < ref["curve"][-1]["critical"],
        "preserves_turns": test["turn_passes"] >= ref["turn_passes"],
        "preserves_follow_through": test["follow_through"] >= ref["follow_through"],
        "no_new_permission": not (
            permissions(report, primary) - permissions(report, "H")
        ),
    }
    return {"primary": primary, "criteria": criteria, "advance": all(criteria.values())}


def stage(study, name, approve=None):
    root = study.root
    if read(root / "runtime.json") != ink_study.runtime_binding(root):
        raise ValueError("Changed runtime")
    if name == "review-g":
        record = reviewed(read(root / "edit-G.json"))
        if record["index"] is None:
            raise ValueError("No distinct GEPA proposal")
        if approve is None:
            print(record["digest"])
            return
        if record["digest"] != approve:
            raise ValueError("Stale GEPA approval")
        put(root / "approved-G.json", record)
        return
    manifest, arms = panel(root)
    if name == "review":
        if approve is None:
            print(digest(manifest))
            return
        if approve != digest(manifest):
            raise ValueError("Stale review")
        put(root / "approved.json", manifest)
        return
    if manifest != read(root / "approved.json"):
        raise ValueError("Changed search or runtime after review")
    if name == "select":
        screen = study.grid(arms, four_cases.load("select"))
        put(root / "select.json", screen)
        frozen = decision(arms, screen, manifest)
        put(root / "selection.json", frozen)
        print("Locked", frozen["primary"])
        return
    if name not in ("fresh", "replay"):
        raise ValueError("Unknown stage")
    screen = study.grid(arms, four_cases.load("select"), True)
    frozen = decision(arms, screen, manifest)
    if screen != read(root / "select.json") or frozen != read(root / "selection.json"):
        raise ValueError("Selection changed")
    primary = frozen["primary"]
    full = {**ink_study.PILOT, **arms}
    order = dict.fromkeys(["H", primary, *full])
    report = study.grid({k: full[k] for k in order}, ink_cases.load(), name == "replay")
    for key, row in report["arms"].items():
        label = LABELS[key]
        if key in SEARCHES and manifest["records"][key]["index"] is None:
            label += " · duplicate of parent"
        row["label"] = label + (" · locked" if key == primary else "")
        if row["mode"] == "H":
            row["guide"] = ink_study.agent.old.BASE["H"].system()
        else:
            row["guide"] = (
                ink_study.agent.contract(row["mode"])
                + "\nSupplemental guide, subject to all rules above.\n"
                + row["guide"]
            )
    report["decision"] = compare(report, primary)
    report["selection"] = frozen
    if name == "replay":
        if report != read(root / "report.json"):
            raise ValueError("Changed evaluation")
    else:
        put(root / "report.json", report)
    print(name, report["decision"])
