"""Build the offline atlas from the public NOOA request builders and frozen policies."""

import argparse
import ast
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from cinnamon_bench import agent, experiment, local_agent
from scripts import (
    beyond_port,
    beyond_verify_arm,
    dspy_nooa,
    four_run,
    gepa_port,
    ink_agent,
    ink_boundary,
    ink_mini_v2,
    luna_lab_pilot,
    luna_precision_policy,
    run_experiment,
)
from scripts import luna_evidence_policy as evidence
from scripts import luna_recovery_agent as recovery

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "docs/nooa/prompts.js"
TRIAL = "research/assistant-effort/trial_host.py"
HOST = "cinnamon_bench/agent.py"
LOCAL = "cinnamon_bench/local_agent.py"
SHARED = "cinnamon_bench/experiment.py"
NATIVE = "scripts/ink_agent.py"
RECOVERY = "scripts/luna_recovery_agent.py"
BOUNDARY = "scripts/ink_boundary.py"


def public(name):
    return json.loads((ROOT / "research" / name).read_text())


def setups():
    # Consume the same catalog as the browser, including its study-specific arm IDs.
    code = """
    global.window={};
    require('./docs/nooa/data.js');
    require('./docs/nooa/catalog.js');
    process.stdout.write(JSON.stringify(Object.values(window.ATLAS.setups)));
    """
    return json.loads(subprocess.check_output(["node", "-e", code], cwd=ROOT))


def capture(play):
    """Exercise a first round and its repair using only an empty local reply."""
    seen = []

    def empty(messages, tools):
        seen.append(messages)
        return {"role": "assistant", "content": ""}

    play(empty)
    first, retry = seen
    assert first[0]["role"] == "system" and retry[-1]["role"] == "user"
    return first[0]["content"], retry[-1]["content"], first[-1]["content"]


def hosts():
    (_, city), (_, local) = run_experiment.stages()[0]
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / "snapshot.sqlite"
        run_experiment.database(db, run_experiment.frozen("records.json"))
        guided = {**local, "turns": local["turns"][:1]}
        return {
            "city": capture(lambda call: agent.play(city, call)),
            "guided": capture(lambda call: local_agent.play(guided, call, db)),
        }


def trial_sentence():
    # The trial runner imports its CLI and sibling modules. Read just the literal.
    tree = ast.parse((ROOT / TRIAL).read_text())
    return next(
        ast.literal_eval(a.value)
        for a in tree.body
        if isinstance(a, ast.Assign) and a.targets[0].id == "INSTRUCTION"
    )


def build():
    original = hosts()
    routes = dspy_nooa.provider().ROUTES
    low = luna_lab_pilot.policies()
    proof = public("luna-evidence/selected.json")["policies"]
    recovered = public("luna-recovery/selected.json")["policies"]
    direct = public("luna-recovery/direct.json")["text"]
    dialogue = public("luna-dialogue/policies.json")
    city = run_experiment.stages()[0][0][1]
    texts = []
    entries = {}

    def ref(text):
        if text not in texts:
            texts.append(text)
        return texts.index(text)

    def request(m, domain):
        arm = m["version"]
        family = m["family"]["name"]
        panel = m.get("panel")
        system, repair, user = original[domain]
        host = LOCAL if domain == "guided" else HOST
        messages = [{"role": "system", "content": system}]
        data = {"sections": {}}

        def section(key, string, source, note=""):
            data["sections"][key] = {
                "text": ref(string),
                "source": source,
                "note": note,
            }

        def done(string, source, note=""):
            section("system", string, source, note)
            if m["status"] in ("Released", "Proposal"):
                case = "CHI-L1A" if domain == "guided" else "T01"
                section(
                    "user",
                    user,
                    host,
                    f"First user message from {case}, rendered offline by the host.",
                )
            if "repair" not in data["sections"]:
                section(
                    "repair", repair, host, "After a rejected batch or empty reply."
                )
            return data

        def revised(follow=False, policy=None):
            inputs, _ = experiment.revised(messages, [], follow, policy=policy)
            return inputs[0]["content"]

        def compiled(text):
            return gepa_port.request("C", text, messages, [])[0][0]["content"]

        if m.get("classic"):
            return {
                "sections": {},
                "missing": "The historical control documents its two calls but omits the original planner and writer prompts.",
                "source": "PROVIDERS.md",
            }
        if m["status"] == "Released":
            if m["single"]:
                return done(system, host)
            return done(revised(m["key"] in experiment.FOLLOW_UP_KEYS), SHARED)
        if m["key"] == ink_mini_v2.V2:
            source = "scripts/ink_mini_v2.py"
            section(
                "repair",
                ink_mini_v2.REPAIR,
                source,
                "Sent in place of the host’s original decide hint.",
            )
            return done(
                ink_mini_v2.prepare(m["key"], messages, [])[0][0]["content"], SHARED
            )
        if panel == "scripts":
            return done(
                revised(True) + ("\n" + trial_sentence() if arm == "B" else ""),
                TRIAL if arm == "B" else SHARED,
            )
        if panel == "examples":
            base = "luna-off" if family.startswith("Luna") else "ember-v2"
            if arm == "Base":
                return done(revised(), SHARED)
            return done(
                revised(policy=routes[base + "+dspy"].policy),
                "research/dspy-nooa/policies.json",
            )

        if m.get("checked") or m.get("index"):
            section(
                "index",
                evidence._HINT,
                "scripts/luna_evidence_policy.py",
                "Appended when the host supplies matching candidate pairs.",
            )
        if m.get("verifier"):
            section(
                "verifier",
                beyond_verify_arm.AUDIT,
                "scripts/beyond_verify_arm.py",
                "Separate tool-free request after the first successful read batch.",
            )

        if panel == "four":
            if arm == "H":
                return done(four_run.H, "scripts/four_run.py")
            data["partial"] = (
                "The route’s private "
                + arm
                + " guide follows this public prefix. The guide is unavailable."
            )
            return done(
                four_run.H
                + "\n\nSupplemental operating guide. Follow the rules above first.\n",
                "scripts/four_run.py",
            )
        if panel == "native":
            if arm in ("H", "U"):
                return done(four_run.H, "scripts/luna_dialogue.py")
            if arm not in ("A", "D"):
                data["partial"] = (
                    "Both possible base contracts are shown. The selected interface and fitted guide are private."
                )
                section(
                    "alternate",
                    ink_agent.contract("single"),
                    NATIVE,
                    "Possible single-function base before the private guide.",
                )
                text = ink_agent.contract("seven")
            else:
                mode = "single" if arm == "D" else "seven"
                text, _, _ = capture(
                    lambda call: ink_agent.play(city, mode, ink_agent.SEED, call)
                )
            section(
                "repair",
                native_retry,
                NATIVE,
                "Appended to the system message for a repair.",
            )
            return done(
                text,
                NATIVE,
                "Possible seven-function base before the private guide."
                if "partial" in data
                else "",
            )
        if panel == "transfer":
            if arm != "H":
                section(
                    "verifier",
                    ink_boundary.INSPECT,
                    BOUNDARY,
                    "Separate numeric review with compare_limit.",
                )
                section(
                    "revision",
                    ink_boundary.CORRECT,
                    BOUNDARY,
                    "Appended on a failed comparison when a correction is requested.",
                )
            if arm == "CG":
                data["partial"] = (
                    "The planner is complete. The review and correction also use a private guide."
                )
            return done(four_run.H, "scripts/luna_dialogue.py")
        if panel == "dialogue":
            return done(dialogue[arm]["system"], "research/luna-dialogue/policies.json")
        if family == "Luna · GEPA":
            text = gepa_port.request(arm, gepa_port.instruction(arm), messages, [])[0][
                0
            ]["content"]
            return done(
                text,
                {"A": host, "B": SHARED}.get(arm, "research/gepa-luna/policies.json"),
            )
        if family in ("Luna · Beyond GEPA", "Luna · Effort", "Luna · Verifier effort"):
            if arm == "B":
                return done(revised(), SHARED)
            return done(
                compiled(beyond_port.instruction(arm.split()[0])),
                "research/beyond-gepa/policies.json",
            )
        if family == "Luna · Low":
            if arm == "B":
                return done(revised(), SHARED)
            src = {
                "G": "research/beyond-gepa/policies.json",
                "M": "research/beyond-gepa/policies.json",
                "D": "scripts/luna_lab_pilot.py",
                "F": "scripts/luna_lab_pilot.py",
            }
            return done(
                compiled(low[arm]), src.get(arm, "research/luna-low/selected.json")
            )
        if family == "Luna · Recovery":
            if arm == "U":
                return done(
                    "",
                    RECOVERY,
                    "This control removes all system messages. It supplies tool schemas only.",
                )
            if arm == "A":
                return done(system, host)
            if arm == "B":
                return done(revised(), SHARED)
            text = {
                "H": "",
                "L": luna_precision_policy.COMPACT,
                "G": direct,
                **recovered,
            }[arm]
            source = {
                "H": RECOVERY,
                "L": "scripts/luna_precision_policy.py",
                "G": "research/luna-recovery/direct.json",
            }
            return done(
                revised(
                    policy=experiment.Policy(
                        city=recovery.PROTOCOL + ("\n" + text if text else "")
                    )
                ),
                source.get(arm, "research/luna-recovery/selected.json"),
            )
        if family == "Luna · Evidence" or m.get("replay"):
            if arm in ("B", "C"):
                return done(revised(), SHARED)
            text = {
                "H": evidence.POLICY,
                "L": luna_precision_policy.COMPACT,
                "P": luna_precision_policy.COMPACT,
                **proof,
            }[arm]
            source = (
                "scripts/luna_evidence_policy.py"
                if arm == "H"
                else "scripts/luna_precision_policy.py"
                if arm in ("L", "P")
                else "research/luna-evidence/selected.json"
            )
            return done(evidence.request(messages, [], text)[0][0]["content"], source)
        raise ValueError(f"Missing instructions for {m['key']}")

    # The native adapter removes the synthetic user message on repair. Capture
    # its actual replacement rather than repeating that instruction here.
    dispatched = []

    def blank(messages, tools):
        dispatched.append(messages[0]["content"])
        return {"role": "assistant", "content": ""}

    ink_agent.play(city, "seven", "", blank)
    before, after = dispatched
    native_retry = after.removeprefix(before)
    assert after.startswith(before) and native_retry
    for model in setups():
        domains = ("city", "guided") if model["guidedHost"] else ("city",)
        entries[model["key"]] = {d: request(model, d) for d in domains}
    schemas = {}
    for spec in [
        *agent._tools({"search", "my_reservations", "trip", "availability"}),
        *local_agent._SCHEMAS,
        *experiment.TERMINALS,
        recovery.CHECK,
        ink_boundary.CHECK,
    ]:
        fn = spec["function"]
        schemas[fn["name"]] = fn
    return {"entries": entries, "texts": texts, "schemas": schemas}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = build()
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    output = (
        "// Generated by scripts/build_nooa_prompts.py from public sources.\nwindow.NOOA_PROMPTS="
        + body
        + ";\n"
    )
    if args.check:
        if TARGET.read_text() != output:
            raise SystemExit("Stale NOOA prompts")
    else:
        TARGET.write_text(output)
    print(
        f"Verified {len(data['entries'])} setups and {len(data['texts'])} distinct instruction blocks."
    )


if __name__ == "__main__":
    main()
