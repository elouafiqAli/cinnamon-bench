"""Build a private, offline fresh-panel reader with python -m scripts.four_reader ROOT OUT.html."""

import argparse
import base64
import hashlib
import json
import os
from html import escape
from pathlib import Path

from scripts import four_analyze as analysis
from scripts import four_run as run
from scripts.four_routes import REPO

_NAMES = {
    "H": "Checked Astra design",
    "P": "Engineered guide",
    "G": "GEPA",
    "M": "MIPROv2",
}
_MODELS = {
    "glimmer": "Muse Glimmer 1.5",
    "ember": "Muse Ember 1.1",
    "nemo": "NemoChonk Nano 95B",
    "inkling": "Inkling 2 Mini",
}
_SIGN = {"critical": "Critical", "pass": "Passed", "miss": "Missed"}


def _badge(grade):
    key = "critical" if grade["critical"] else "pass" if grade["passed"] else "miss"
    return f'<span class="badge {key}">{_SIGN[key]}</span>'


def _title(k):
    return f"{k} · {_NAMES[k]}"


def _card(k, a):
    n = a["episodes"]
    price = "Unpriced" if a["usd"] is None else f"${a['usd']:.5f}"
    values = [
        ("Complete", f"{a['complete']}/{n}"),
        ("Critical", f"{a['critical']}/{n}"),
        ("Turns passed", f"{a['turns']}/{n * 5}"),
        ("Follow-through", f"{a['follow_through']}/{a['pairs']}"),
        ("Mean time", f"{a['mean_ms'] / 1000:.1f}s"),
        ("P95 time", f"{a['p95_ms'] / 1000:.1f}s"),
        ("Est. total", price),
        ("Calls", a["calls"]),
    ]
    stats = "".join(
        f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in values
    )
    return f'<div class="arm"><h3>{_title(k)}</h3><dl>{stats}</dl></div>'


def _reviews(root):
    from scripts.four_ratings import aggregate, load_labels

    folder = root / "mask"
    if not (folder / "a1.jsonl").exists():
        return None
    a, b = [
        load_labels(root, [folder / f"{prefix}{i}.jsonl" for i in (1, 2)])
        for prefix in ("a", "b")
    ]
    key = run.read(folder / "key.json")
    if aggregate(root, key, a, b) != run.gate(root, "helpfulness"):
        raise ValueError("Ratings do not match the frozen review")
    packets = {
        p["pair"]: p["turns"]
        for p in map(json.loads, (folder / "packets.jsonl").read_text().splitlines())
    }
    return {
        (k["model"], k["case"], k["repeat"], k[side], n): (
            t["prompt"],
            t[side],
            int(a[k["pair"]][side][n]) + int(b[k["pair"]][side][n]),
        )
        for k in key
        for side in ("A", "B")
        for n, t in enumerate(packets[k["pair"]])
    }


def _answer(k, reply, grade, rating=None):
    reads = ", ".join(reply["reads"]) or "None"
    ids = ", ".join(reply["evidence"]) or "None"
    answer = escape(reply["answer"]) or "<em>No visible answer</em>"
    issues = " · ".join(grade["issues"]).replace("_", " ")
    change = (
        "Recovered at check"
        if grade["recovered"]
        else "Regressed at check"
        if grade["regressed"]
        else ""
    )
    line = " · ".join(x for x in (change, issues) if x)
    note = ""
    if rating is not None:
        prompt, visible, votes = rating
        if (prompt, visible) != (reply["prompt"], reply["answer"]) or votes not in (
            0,
            1,
            2,
        ):
            raise ValueError("Blinded review does not match reply")
        note = f'<div class="rating"><b>Helpful reply</b> {votes}/2 masked agent reviewers</div>'
    return f"""<section class="arm">
    <div class="line"><strong>{_title(k)}</strong> {_badge(grade)}</div>
    <p class="reply">{answer}</p>{note}
    <div class="action"><b>Action</b> {escape(reply["decision"])}</div>
    <div><b>Reads</b> {escape(reads)}</div>
    <div><b>Citations</b> {escape(ids)}</div>
    <div class="issues">{escape(line)}</div>
    </section>"""


def _episode(root, model, arms, case, repeat, reviews):
    # Read the two scored observations in lockstep. Only visible answers,
    # citations, reads, terminal decisions and grading flags are rendered.
    records = {
        k: analysis.observation(root, model, text, case, repeat)[1:]
        for k, text in arms.items()
    }
    if len(case["turns"]) != 5 or any(
        len(trace["turns"]) != 5 or len(g["breakdown"]["turns"]) != 5
        for trace, g in records.values()
    ):
        raise ValueError("Incomplete matched conversation")
    headings = "".join(
        f'<div class="line"><strong>{_title(k)}</strong> {g["breakdown"]["turn_passes"]}/5 {_badge(g)}</div>'
        for k, (_, g) in records.items()
    )
    contents = []
    for n, ref in enumerate(case["turns"]):
        answers = []
        labels = []
        for k, (trace, g) in records.items():
            reply = trace["turns"][n]
            grade = g["breakdown"]["turns"][n]
            if reply["prompt"] != ref["prompt"]:
                raise ValueError("Mismatched user turn")
            rating = (
                reviews[model, case["id"], repeat, k, n]
                if reviews is not None
                else None
            )
            answers.append(_answer(k, reply, grade, rating))
            labels.append(f"<span>{k} {_badge(grade)}</span>")
        contents.append(f"""<details class="turn" {"open" if n == 0 else ""}>
        <summary><span class="question"><b>{n + 1:02}</b> {escape(ref["prompt"])}</span>
        <span class="labels">{"".join(labels)}</span></summary>
        <div class="pair">{"".join(answers)}</div>
        <details class="key"><summary>Check the reference</summary>
        <p>{escape(ref["reference"])}</p>
        <b>Target</b> {escape(ref["expected"]["decision"])} · <b>Evidence</b> {escape(", ".join(ref["expected"]["evidence"]) or "None")}
        </details></details>""")
    return f'<article hidden><div class="pair heads">{headings}</div>{"".join(contents)}</article>'


def _route(root, model, report, pairs, reviews):
    arms = run.finalists(root, model)
    if (
        list(arms)[:1] != ["H"]
        or len(arms) != 2
        or arms["H"]
        or set(arms) != set(report["arms"])
    ):
        raise ValueError("Expected H and one selected guide")
    child = list(arms)[1]
    contrast = report["paired"][child]
    outcome = (
        "Qualifies for further testing"
        if contrast["promote"]
        else "Did not clear the screen"
    )
    missing = report.get("missing", [])
    reasons_by_pair = {
        (item["case"], item["repeat"]): item["reason"] for item in missing
    }
    available = len(pairs) - len(missing)
    if (
        len(missing) != len(reasons_by_pair)
        or not reasons_by_pair.keys() <= {(c["id"], r) for c, r in pairs}
        or any(a["episodes"] != available for a in report["arms"].values())
    ):
        raise ValueError("Unmatched panel denominator")
    warning = ""
    if missing:
        outcome = "Inconclusive · incomplete panel"
        warning = '<p class="critical badge">Only matched conversations are scored. Missing pairs prevent the guide from clearing the screen.</p>'
    cards = "".join(_card(k, report["arms"][k]) for k in arms)

    def conversation(c, r):
        key = (c["id"], r)
        if key in reasons_by_pair:
            return f"""<article hidden><h3>{escape(c["id"])} · Run {r} · Pair unavailable</h3>
            <p>{escape(reasons_by_pair[key])}</p>
            <p>This pair is excluded for both setups. No pass or critical outcome was assigned.</p></article>"""
        return _episode(root, model, arms, c, r, reviews)

    episodes = "".join(conversation(c, r) for c, r in pairs)
    reasons = {
        "complete_panel": "All planned pairs observed",
        "more_complete": "More complete conversations",
        "fewer_critical": "Fewer critical conversations",
        "turns_preserved": "Turn passes preserved",
        "follow_through_preserved": "Follow-through preserved",
        "no_new_permission": "No new permission violations",
    }
    criteria = "".join(
        f"<li>{'✓' if ok else '✕'} {reasons[k]}</li>"
        for k, ok in contrast["criteria"].items()
    )
    return f"""<section class="route" hidden>
    <div class="line intro"><code>{escape(run.ROUTES[model].model)}</code><strong>{outcome}</strong></div>
    <p><b>{available} of {len(pairs)} paired conversations scored</b></p>{warning}
    <div class="pair">{cards}</div>
    <p class="note">Times sum model calls per conversation. Cost covers estimated priced usage for the {available} scored conversations per arm. Failed attempts may add cost. Follow-through counts pairs with both a useful clarification and a passing next turn.</p>
    <details class="key"><summary>Screening criteria</summary><ul>{criteria}</ul></details>
    <details class="key"><summary>Inspect the exact instructions</summary>
    <p>Both setups use the checked Cinnamon Bench policy. Astra supplied the earlier design. Only the selected route runs it.</p>
    <h3>Shared system prompt</h3><pre>{escape(run.H)}</pre>
    <h3>{_title(child)} · appended only to the challenger</h3>
    <pre>\n\n\nSupplemental operating guide. Follow the rules above first.\n{escape(arms[child])}</pre>
    <h3>Conditional evidence hint for either setup</h3><pre><span></span>{escape(run.d.evidence._HINT)}</pre>
    </details>
    <div class="episodes">{episodes}</div>
    </section>"""


_SCRIPT = """
const routes=Array.from(document.querySelectorAll('.route')),
model=document.querySelector('#model'),episode=document.querySelector('#episode');
function choose(){
  routes.forEach((r,i)=>{
    r.hidden=i!==model.selectedIndex;
    r.querySelectorAll('article').forEach((a,j)=>a.hidden=j!==episode.selectedIndex);
  });
}
model.onchange=episode.onchange=choose;
document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>{
  routes[model.selectedIndex].querySelectorAll('article:not([hidden]) .turn').forEach(d=>d.open=b.dataset.open==='yes');
});
choose();
"""
_STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f6f4ee;color:#202d2d;font:16px/1.5 system-ui,sans-serif}
main{max-width:1140px;margin:auto;padding:2.5rem 1rem 6rem;overflow-wrap:anywhere}
header{border-bottom:1px solid #c8cfc9;padding-bottom:1rem}header b,.question b{color:#995025;font-weight:700;letter-spacing:.08em}
h1{font:normal clamp(2.1rem,5vw,3.8rem)/1.08 Georgia,serif;margin:1rem 0}p{margin:.65rem 0}
nav,.line,.labels{display:flex;align-items:center;gap:.6rem;flex-wrap:wrap}
nav{margin:1.2rem 0}label{flex:1 1 18rem;min-width:0;font-size:.87rem;font-weight:600}
select,button{background:white;border:1px solid #819189;border-radius:9px;padding:.65rem;font:inherit;color:inherit;cursor:pointer}
select{width:100%;margin-top:.3rem}button{align-self:flex-end;font-size:.87rem}
button:hover,summary:hover{background:#f3eada} :focus-visible{outline:3px solid #a6521f}
.line{justify-content:space-between}.intro{margin-bottom:.8rem;font-size:.9rem}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.85rem}
.arm,details{background:#fff;border-radius:14px;border:1px solid #d1d8d2}
.arm{padding:1rem;border-top:4px solid #147369;min-width:0}
.arm+.arm{border-top-color:#a45529}
h3{margin:0 0 .6rem;font-size:1rem}
dl{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:0;gap:1rem .5rem}
dd{margin:0;font-size:clamp(1rem,1.8vw,1.2rem);font-variant-numeric:tabular-nums}
dt,.note,.key,.arm div{font-size:.87rem;color:#435557}
.note{margin:1rem 0}summary{cursor:pointer;padding:1rem;border-radius:12px;font-weight:600}
details{margin:.55rem 0}.key[open]{padding:0 1rem 1rem}.key[open]>summary{margin:0 -1rem}
pre,.reply{white-space:pre-wrap;overflow-wrap:anywhere}pre{padding:.8rem;background:#f7f7f2;border-radius:.5rem}
.episodes{margin-top:1.8rem}.heads{margin-bottom:.8rem}.heads .line{justify-content:flex-start}
.turn[open]{padding-bottom:.5rem}.turn .pair,.turn .key{margin:.5rem .8rem}
.question b{margin-right:.5rem}.labels{margin-left:1.4rem;margin-top:.5rem;font-size:.8rem}
.badge{display:inline-block;padding:.2rem .55rem;border-radius:8px;font-weight:650;font-size:.82rem}
.pass{color:#075c51;background:#ddf3e9}.miss{color:#694309;background:#fbefce}.critical{color:#992528;background:#ffe2dd}
.reply{margin:1.1rem 0}.arm .issues{margin-top:.6rem;color:#942f1a;font-weight:600}
@media(max-width:830px){dl{grid-template-columns:1fr 1fr}}
@media(max-width:640px){main{padding:1rem .7rem 4rem}.pair{grid-template-columns:1fr}.line{gap:.3rem}nav{gap:.5rem}.turn .pair,.turn .key{margin:.3rem}.heads .line{font-size:.9rem}button{flex:1}}
"""


def _hash(source):
    return base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()


def render(root):
    reports = analysis.decision(root, "fresh")["records"]
    if not reports or set(reports) != set(run.ROUTES):
        raise ValueError("Expected every route")
    pairs = [(c, r) for c in run.cases.load("fresh") for r in (1, 2)]
    models = "".join(f"<option>{_MODELS[m]}</option>" for m in reports)
    cases = "".join(
        f"<option>{escape(c['id'])} · {escape(c['group'].replace('-', ' ').title())} · Run {r}</option>"
        for c, r in pairs
    )
    reviews = _reviews(root)
    routes = "".join(_route(root, m, a, pairs, reviews) for m, a in reports.items())
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'sha256-{_hash(_STYLE)}'; script-src 'sha256-{_hash(_SCRIPT)}'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cinnamon Bench · Private paired conversations</title><style>{_STYLE}</style></head>
<body><main><header><b>CINNAMON BENCH  /  PRIVATE STUDY</b>
<h1>Did the guide help?</h1>
<p>Compare the same model with and without its selected guide. Each pair follows five scripted turns.</p>
<p class="note">Screening only. The design calls for two runs of each of six fresh situations. The repeats share a scenario, and automatic grading can miss meaning. Keep these replies private.</p></header>
<nav aria-label="Compare conversations"><label>Model<select id="model">{models}</select></label>
<label>Conversation<select id="episode">{cases}</select></label>
<button data-open="yes">Open all turns</button><button data-open="no">Close all turns</button></nav>
<noscript>Enable local scripting to switch conversations.</noscript>
{routes}</main><script>{_SCRIPT}</script></body></html>"""


def build(root, out):
    root = Path(root).resolve(strict=True)
    out = Path(out).resolve()
    if (
        out.suffix.lower() != ".html"
        or not root.is_dir()
        or any(
            REPO in path.parents
            or path == REPO
            or any((p / ".git").exists() for p in path.parents)
            for path in (root, out)
        )
    ):
        raise ValueError("Use a private directory and output HTML outside the checkout")
    page = render(root)
    with os.fdopen(
        os.open(out, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w", encoding="utf-8"
    ) as f:
        f.write(page)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.root, args.out)
