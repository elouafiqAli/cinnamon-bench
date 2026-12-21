"""Generate an owner-only, offline explorer of scored conversation prefixes."""

import argparse
import base64
import hashlib
import json
import math
import os
from html import escape
from pathlib import Path

from scripts.ink_prefix import progressive

_METRICS = {
    "passed": (
        "All turns so far",
        "pass@",
        "Every turn from the start through this turn must pass. A later recovery cannot restore a lost conversation.",
    ),
    "turn_passes": (
        "This turn alone",
        "turn ",
        "Count successful replies on each turn, including conversations with earlier failures.",
    ),
    "first_failures": (
        "First failure",
        "lost at ",
        "Count the conversations that first failed here. Each failed conversation appears once.",
    ),
    "critical": (
        "Critical by turn",
        "critical by ",
        "Count conversations with at least one critical failure through this turn, including those that already failed earlier.",
    ),
}


def _checked(report):
    arms = report["arms"]
    if not isinstance(arms, dict) or len(arms) < 2:
        raise ValueError("At least two setups required")
    groups = {}
    for episode in report["episodes"]:
        case = episode["case"]
        rep = episode.get("repeat", 1)
        if not isinstance(case, str) or not case or type(rep) is not int or rep < 1:
            raise ValueError("Invalid case or repeat")
        group = groups.setdefault((case, rep), {})
        k = episode["arm"]
        if k not in arms or k in group:
            raise ValueError("Unexpected or duplicate setup for conversation")
        turns = episode["trace"]["turns"]
        grades = episode["grade"]["breakdown"]["turns"]
        if len(turns) != 5 or len(grades) != 5:
            raise ValueError("Five complete turns required")
        group[k] = episode
    for group in groups.values():
        if group.keys() != arms.keys():
            raise ValueError("Missing matched conversation")
        prompts = [
            tuple(t["prompt"] for t in e["trace"]["turns"]) for e in group.values()
        ]
        if not all(p == prompts[0] for p in prompts):
            raise ValueError("Mismatched user prompts")
    for k, arm in arms.items():
        actual = progressive([g[k]["grade"] for g in groups.values()])
        if type(arm["n"]) is not int or actual["n"] != arm["n"]:
            raise ValueError("Wrong conversation count")
        for row, expected in zip(arm["curve"], actual["curve"], strict=True):
            for field in ("turn", *_METRICS):
                if type(row[field]) is not int or row[field] != expected[field]:
                    raise ValueError("Inconsistent curve")
            if type(row["rate"]) not in (int, float) or not math.isclose(
                row["rate"], expected["rate"], abs_tol=1e-6
            ):
                raise ValueError("Inconsistent pass rate")
        for field in ("usd", "mean_s"):
            x = arm[field]
            if x is not None and (
                type(x) not in (int, float) or not math.isfinite(x) or x < 0
            ):
                raise ValueError("Invalid metering")
    return groups


def _cell(value, n):
    return f'<td><b>{value}/{n}</b> <span>{value / n:.1%}</span><progress aria-hidden="true" max="{n}" value="{value}"></progress></td>'


def _name(k, a):
    return f"{escape(k)} · {escape(a['label'])}"


def _table(arms, metric):
    title, tag, description = _METRICS[metric]
    headers = "".join(f'<th scope="col">{tag}{i}t</th>' for i in range(1, 6))
    body = []
    for k, a in arms.items():
        counts = "".join(_cell(t[metric], a["n"]) for t in a["curve"])
        body.append(f'<tr><th scope="row">{_name(k, a)}</th>{counts}</tr>')
    return f"""<section class="metric {metric}" {"hidden" if metric != "passed" else ""}>
    <p>{description}</p><div class="scroll" role="region" aria-label="{title}" tabindex="0">
    <table><thead><tr><th scope="col">Setup</th>{headers}</tr></thead>
    <tbody>{"".join(body)}</tbody></table></div></section>"""


def _guide(k, a):
    cost = "Unpriced" if a["usd"] is None else f"${a['usd']:.5f}"
    mean = "Unknown" if a["mean_s"] is None else f"{a['mean_s']:.2f}s"
    curve = a["curve"]
    n = a["n"]
    critical = curve[-1]["critical"]
    lost = max(curve, key=lambda x: x["first_failures"])
    failure = (
        f"Largest loss at turn {lost['turn']} · {lost['first_failures']} of {n} first failed here."
        if lost["first_failures"]
        else "All conversations passed."
    )
    return f"""<section class="guide card"><h3>{_name(k, a)}</h3>
    <dl><div><dt>Complete</dt><dd>{curve[-1]["passed"]}/{n}</dd></div><div><dt>Critical</dt><dd>{critical}/{n}</dd></div>
    <div><dt>Mean time</dt><dd>{mean}</dd></div><div><dt>Panel cost</dt><dd>{cost}</dd></div></dl>
    <p class="note">{failure}</p><details><summary>Instructions and operating guide</summary>
    <pre>{escape(a["guide"]) or "No additional guide."}</pre></details></section>"""


def _reply(k, t, g, first):
    status = "Critical" if g["critical"] else "Pass" if g["passed"] else "Miss"
    prefix = " · first miss" if first else ""
    issues = " · ".join(escape(x).replace("_", " ") for x in g.get("issues", []))
    path = [
        event["kind"].replace("_", " ")
        for event in t.get("events", [])
        if event.get("kind") in ("read", "invalid", "forbidden_read", "check", "decide")
    ]
    checks = t.get("check")
    if (
        isinstance(checks, dict)
        and checks.get("kind") == "native"
        and "check" not in path
    ):
        path.insert(-1, "check")
    notes = []
    for inspection in t.get("comparisons", []):
        path.insert(-1, "compare limit")
        note = "No verified operand pair. Kept the draft."
        if "fits" in inspection:
            change = inspection["comparison"]
            op = "&lt;" if change["rule"] == "strict" else "≤"
            compared = f"{escape(change['actual'])} {op} {escape(change['limit'])}"
            disposition = "Met the limit" if inspection["fits"] else "Missed the limit"
            status_text = "Revised" if inspection["corrected"] else "Kept the draft"
            note = f"{compared} · {disposition} · {status_text}"
        if inspection.get("corrected"):
            note += f"<br>Earlier draft · {escape(inspection['draft']['answer'])}"
        notes.append(f'<p class="note">{note}</p>')
    audit = "".join(notes)
    steps = " → ".join(path) or "Unavailable"
    action = escape(t["decision"])
    reads = escape(", ".join(t["reads"])) or "None"
    evidence = escape(", ".join(t["evidence"])) or "None"
    answer = escape(t["answer"]) or "<em>No visible answer</em>"
    return f"""<section class="reply card"><div class="bar"><b>{escape(k)}</b>
    <span class="badge {status}">{status}{prefix}</span></div>
    <p class="answer">{answer}</p><p class="issue">{issues}</p>
    <div><b>Tool path</b> {steps}</div><div><b>Decision</b> {action}</div><div><b>Read</b> {reads}</div>
    <div><b>Citations</b> {evidence}</div>{audit}</section>"""


def _conversation(group, arms):
    first = {
        k: next(
            (
                i
                for i, g in enumerate(group[k]["grade"]["breakdown"]["turns"])
                if not g["passed"]
            ),
            None,
        )
        for k in arms
    }
    parts = []
    for i in range(5):
        labels = []
        replies = []
        for k in arms:
            e = group[k]
            t = e["trace"]["turns"][i]
            g = e["grade"]["breakdown"]["turns"][i]
            status = "Critical" if g["critical"] else "Pass" if g["passed"] else "Miss"
            marker = " · first miss" if first[k] == i else ""
            labels.append(
                f'<span class="badge {status}">{escape(k)} · {status}{marker}</span>'
            )
            replies.append(_reply(k, t, g, first[k] == i))
        prompt = escape(t["prompt"])
        parts.append(f"""<details class="turn" {"open" if not i else ""}>
        <summary><strong>{i + 1:02}</strong> {prompt}<span class="outcomes">{"".join(labels)}</span></summary>
        <div class="pair">{"".join(replies)}</div></details>""")
    return "<article hidden>" + "".join(parts) + "</article>"


_JS = """
const $ = s => document.querySelector(s);
const left = $('#left'), right = $('#right'), pick = $('#pick');
const articles = [...document.querySelectorAll('article')];
function metrics(){
 document.querySelectorAll('.metric').forEach((el,i)=>el.hidden=i!==$('#metric').selectedIndex);
}
function match(){
 const a=left.selectedIndex, b=right.selectedIndex;
 document.querySelectorAll('.pair,.outcomes').forEach(el=>{
  [...el.children].forEach((card,i)=>{
   card.hidden = i!==a && i!==b;
   card.classList.toggle('right',i===b);
   card.classList.toggle('left',i===a);
  });
 });
 articles.forEach((el,i)=>el.hidden=i!==pick.selectedIndex);
}
left.selectedIndex=0; right.selectedIndex=Number(right.dataset.initial);
for(const select of [left,right]){
 select.onchange=()=>{
  if(left.selectedIndex===right.selectedIndex){
   const other=select===left?right:left;
   other.selectedIndex=(select.selectedIndex+1)%other.length;
  }
  match();
 };
}
$('#swap').onclick=()=>{
 const i=left.selectedIndex;
 left.selectedIndex=right.selectedIndex;
 right.selectedIndex=i;
 match();
};
$('#metric').onchange=metrics;
pick.onchange=match;
for(const button of document.querySelectorAll('[data-view]')){
 button.onclick=()=>{
  articles[pick.selectedIndex].querySelectorAll('.turn').forEach(turn=>{
   turn.open=button.dataset.view==='open';
  });
 };
}
metrics();match();
"""

_CSS = """
*{box-sizing:border-box}[hidden]{display:none!important}
:root{--line:#c8d4cb;--text:#14323a;--green:#08675d;--rust:#95481d}
body{background:#f7f6f1;color:var(--text);font:16px/1.5 system-ui,sans-serif;margin:0}
main{max-width:1160px;margin:auto;padding:2rem 1rem 6rem;overflow-wrap:anywhere}
header{border-top:4px solid var(--green);padding:1rem 0}
.eyebrow,summary strong{font-size:.8rem;color:var(--rust);letter-spacing:.09em;font-weight:750}
h1,h2{font:normal clamp(2.2rem,5vw,3.6rem)/1.05 Georgia,serif;margin:.7rem 0}
h2{font-size:clamp(1.65rem,4vw,2.3rem)}
h3{font-size:1.04rem;margin:0 0 .6rem}
.bar,nav,.outcomes{display:flex;align-items:center;gap:.7rem;flex-wrap:wrap}
.bar{justify-content:space-between}
p{margin:.5rem 0}
.note,dt,.metric p{color:#475f64;font-size:.9rem}
label{display:grid;gap:.35rem;font-weight:600;font-size:.88rem;min-width:0}
nav{align-items:end;margin:1rem 0}
nav label{flex:1 1 14rem}
select,button{min-width:0;max-width:100%;font:inherit;background:white;color:inherit;border:1px solid #9aacae;padding:.55rem .8rem;border-radius:9px;cursor:pointer;height:2.8rem}
button{font-size:.87rem;font-weight:650}
button:hover,summary:hover{background:#edf4f1}:focus-visible{outline:3px solid var(--rust);outline-offset:2px}
.scroll{overflow:auto;border:1px solid var(--line);border-radius:12px;background:white}
table{border-collapse:separate;border-spacing:0;width:100%;font-variant-numeric:tabular-nums;font-size:.95rem}
th,td{text-align:left;border-bottom:1px solid #dce3dc;padding:.75rem .9rem}
tr:last-child>*{border-bottom:none}
tr>th:first-child{width:24%;min-width:9rem;max-width:15rem;position:sticky;left:0;z-index:1;background:white}
thead th,thead tr>th:first-child{background:#14323a;color:#fff;font-weight:600;font-size:.88rem;white-space:nowrap}
td{min-width:8.1rem;white-space:nowrap}td span{color:#496468;font-size:.82rem;margin-left:.3rem}
progress{display:block;width:100%;height:.5rem;margin-top:.28rem;accent-color:var(--green)}
.first_failures progress,.critical progress{accent-color:var(--rust)}
.panel{margin-top:2rem;padding-top:.65rem;border-top:1px solid var(--line)}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.9rem}
.card,.turn{border:1px solid var(--line);background:white;border-radius:12px;min-width:0}
.card{border-top:4px solid var(--green);padding:1.1rem}
.card.right{border-top-color:var(--rust)}
.left{order:-1}.right{order:1}
dl{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.6rem;margin:.7rem 0}
dd{margin:0;font-size:1.13rem;font-weight:600;font-variant-numeric:tabular-nums}
summary{border-radius:10px;padding:1rem;cursor:pointer;font-weight:600}
.guide summary{color:var(--green);padding:.65rem 0}
pre,.answer{white-space:pre-wrap;overflow-wrap:anywhere}
pre{margin:.2rem 0;font:inherit;font-size:.94rem}
.turn{margin:.7rem 0}.turn .pair{padding:0 .85rem .85rem}
.outcomes{margin-top:.6rem}.badge{display:inline-block;padding:.15rem .52rem;border-radius:6px;font-size:.82rem;font-weight:620}
.Pass{color:#035947;background:#def2e8}.Miss{color:#733a07;background:#fff0d4}.Critical{color:#92272c;background:#ffe5e6}
.reply{font-size:.9rem}.answer{font-size:1rem;margin:1rem 0}.issue{color:#9c331c;font-weight:600}
@media(max-width:900px){dl{grid-template-columns:1fr 1fr}}
@media(max-width:620px){main{padding:1.2rem .7rem 5rem}.pair{grid-template-columns:1fr}.card{padding:.8rem}
nav label{flex-basis:100%}.turn .pair{padding:.4rem}tr>th:first-child{min-width:6.4rem;max-width:7rem;font-size:.83rem}
th,td{padding:.66rem .55rem}td{min-width:7.5rem}.outcomes{gap:.3rem}}
"""


def _hash(text):
    return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()


def render(report):
    arms = report["arms"]
    groups = _checked(report)
    decision = report.get("decision", {})
    primary = decision.get("primary", next(reversed(arms)))
    initial = list(arms).index(primary) or 1
    verdict = ""
    if decision:
        if (
            primary not in arms
            or primary == "H"
            or type(decision.get("advance")) is not bool
        ):
            raise ValueError("Invalid primary comparison")
        names = {
            "more_complete": "more complete conversations",
            "fewer_critical": "fewer critical conversations",
            "preserves_turns": "at least as many good turns",
            "preserves_follow_through": "no loss of clarification follow-through",
            "no_new_permission": "no new permission breach",
        }
        criteria = decision["criteria"]
        if (
            set(criteria) != set(names)
            or any(type(v) is not bool for v in criteria.values())
            or all(criteria.values()) != decision["advance"]
        ):
            raise ValueError("Inconsistent promotion decision")
        text = (
            "Advance for replication"
            if decision["advance"]
            else "Retain the checked baseline"
        )
        missing = ", ".join(v for k, v in names.items() if not criteria[k])
        detail = (
            "Unmet requirements include " + missing + "."
            if missing
            else "All advancement criteria passed."
        )
        verdict = f'<p class="note"><b>{text}.</b> The comparison locked before testing was {escape(primary)} against H. {detail} All other comparisons are exploratory.</p>'
    tables = "".join(_table(arms, k) for k in _METRICS)
    guides = "".join(_guide(k, a) for k, a in arms.items())
    setups = "".join(f"<option>{_name(k, a)}</option>" for k, a in arms.items())
    options = "".join(f"<option>{v[0]}</option>" for v in _METRICS.values())
    repeated = any(r > 1 for _, r in groups)
    choices = []
    conversations = []
    for case, r in sorted(groups):
        group = groups[case, r]
        prompt = next(iter(group.values()))["trace"]["turns"][0]["prompt"]
        run = f" · Run {r}" if repeated else ""
        choices.append(f"<option>{escape(case)}{run} · {escape(prompt[:70])}</option>")
        conversations.append(_conversation(group, arms))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'sha256-{_hash(_CSS)}'; script-src 'sha256-{_hash(_JS)}'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Conversation progress · Cinnamon Bench</title><style>{_CSS}</style></head>
<body><main><header><div class="bar eyebrow"><span>CINNAMON BENCH / CONVERSATION PROGRESS</span><span>PRIVATE · OFFLINE</span></div>
<h1>Where does the conversation break?</h1>
<p>{len(arms)} setups · {len(groups)} matched conversations per setup · 5 turns each</p>{verdict}</header>
<div class="bar"><h2>Follow the first five turns</h2>
<label>Scoring view<select id="metric">{options}</select></label></div>
{tables}
<p class="note">Each percentage uses the full conversation count for that setup. Every setup follows the same scripted requests. Automatic grading can miss useful replies.</p>
<section class="panel"><h2>Compare two setups</h2>
<nav aria-label="Setup comparison">
<label>First setup<select id="left">{setups}</select></label>
<button id="swap">Swap</button>
<label>Second setup<select id="right" data-initial="{initial}">{setups}</select></label>
</nav>
<div class="pair">{guides}</div>
<p class="note">Mean time covers one conversation. Cost estimates cover the full panel for each setup.</p></section>
<section class="panel"><h2>Inspect the replies</h2>
<nav aria-label="Conversation">
<label>Case<select id="pick">{"".join(choices)}</select></label>
<button data-view="open">Expand turns</button><button data-view="close">Collapse turns</button></nav>
<p class="note">Badges score each turn on its own. The first miss ends the passing prefix. Replies are AI-generated. Keep this file private.</p>
<noscript>Enable local scripting to compare individual replies.</noscript>
{"".join(conversations)}</section></main><script>{_JS}</script></body></html>"""


def build(root, out):
    root = Path(root).resolve(strict=True)
    out = Path(out).resolve()
    source = (root / "report.json").resolve(strict=True)
    if (
        source.parent != root
        or out.suffix.lower() != ".html"
        or any((p / ".git").exists() for path in (source, out) for p in path.parents)
    ):
        raise ValueError("Use a private root and output HTML outside Git")
    page = render(json.loads(source.read_text(encoding="utf-8")))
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
