"""Rebuild the NOOA catalog table and exercise tool boundaries without inference."""

import json

from cinnamon_bench import agent, experiment, providers
from scripts import four_cases, four_wire, ink_agent, luna_recovery_strict
from scripts.analyze_experiment import summarize
from scripts.diagnose import panels
from scripts.reader import read


def catalog():
    """Use the released city and guided panels, excluding historical controls."""
    models = read("experiment/models.json") + read("luna/models.json")
    configured = experiment.configuration()
    if sorted(models, key=lambda m: m["key"]) != sorted(
        configured, key=lambda m: m["key"]
    ):
        raise ValueError("Released and configured setups differ")
    additions = read("experiment/results.json") + read("luna/results.json")
    stats = {}
    for name, cases, originals in panels():
        ids = {case["id"] for case in cases}
        rows = originals + [r for r in additions if r["case_id"] in ids]
        for model in models:
            key = model["key"]
            selected = [r for r in rows if r["model"] == key]
            runs = {r["case_id"]: r for r in selected}
            if runs.keys() != ids or len(selected) != len(ids):
                raise ValueError(f"Unexpected coverage for {key} on {name}")
            stats[key, name] = summarize(cases, runs)

    yield "| Setup | Prompt | Effort | Choice | Cap | City | Guided | Repairs | Invalid | Extras / citation misses |"
    yield "|---|---|---|---|---:|---:|---:|---:|---:|---:|"
    for m in models:
        key = m["key"]
        city, guided = stats[key, "City"], stats[key, "Guided"]
        errors = city["failing_turns"]
        yield (
            f"| `{key}` | {m['prompt']} | {m['effort']} | {m['choice']} | {m['limit']} "
            f"| {city['passed']} | {guided['passed']} | {city['turns_with_repair']} "
            f"| {errors['no valid decision']} | {city['surplus_only']} / {errors['evidence only']} |"
        )


def after_check(mode, empty):
    """Try an authorized second view immediately after check or after a blank final."""
    case = next(c for c in four_cases.load("train") if c["id"] == "Q01")
    turn = case["turns"][3]
    case = {**case, "turns": [turn]}
    draft = {**turn["expected"], "answer": turn["reference"]}
    steps = iter(["availability", "check", *([None] if empty else []), "search"])
    menus = []

    def scripted(messages, tools):
        names = [t["function"]["name"] for t in tools]
        menu = [n for n in names if n not in experiment.ACTIONS]
        if "give_result" in names:
            menu.append("verbs")
        menus.append("+".join(menu))
        step = next(steps, "check" if "check" in names else "finish")
        if step is None:
            return {"role": "assistant", "content": ""}
        if step in ("availability", "search"):
            name, args = "read", {"view": step}
        elif step == "check":
            name, args = "check", draft
        elif mode == "single":
            name, args = "decide", draft
        else:
            name = "no_feasible_option"
            args = {k: draft[k] for k in ("answer", "evidence")}
        call = {
            "type": "function",
            "id": f"call_{len(menus)}",
            "function": {"name": name, "arguments": json.dumps(args)},
        }
        return {"role": "assistant", "content": "", "tool_calls": [call]}

    if mode == "strict":
        try:
            trace = agent.play(case, luna_recovery_strict.adapter(scripted))
        except luna_recovery_strict.ProtocolError as exc:
            return menus, str(exc)
    else:
        guide = "" if mode == "H" else ink_agent.SEED
        trace = ink_agent.play(case, mode, guide, scripted)
    return menus, trace["turns"][0]["reads"]


def mixed_batch():
    """A completed Responses envelope with one incomplete function call."""
    return {
        "model": "muse-ember-1.1",
        "status": "completed",
        "usage": {"input_tokens": 100, "output_tokens": 20},
        "output": [
            {
                "type": "function_call",
                "name": "read",
                "call_id": view,
                "arguments": json.dumps({"view": view}),
                "status": status,
            }
            for view, status in (("search", "completed"), ("trip", "incomplete"))
        ],
    }


if __name__ == "__main__":
    print(*catalog(), sep="\n")
    for blank in (False, True):
        print("\nRead after", "a blank final" if blank else "check")
        for mode in ("H", "seven", "single", "strict"):
            menus, result = after_check(mode, blank)
            print(mode, " -> ".join(menus), "=>", result)
    print("\nSurviving calls from a mixed batch")
    for key in ("meta-ember", "luna"):
        response = mixed_batch()
        response["model"] = providers.MODELS[key].model_id
        print(key, len(providers._assistant(key, response, 0).get("tool_calls", [])))
    print(
        "four-route ember",
        len(four_wire.parse("meta", mixed_batch())[0].get("tool_calls", [])),
    )
