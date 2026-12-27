"use strict";
const $ = (s) => document.querySelector(s),
  $$ = (s) => [...document.querySelectorAll(s)];
const D = JSON.parse($("#db").textContent),
  { models: M, cases: C, runs: R } = D,
  keys = Object.keys(M),
  cases = Object.values(C);
const apps = {
  home: "Design lab",
  chat: "Conversations",
  world: "World",
  trace: "Architecture",
  rules: "Prompts",
  grid: "Results",
  play: "Play a turn",
  desk: "Desktop",
};
const glyph = {
  home: "M3 10 12 3l9 7v11h-7v-7h-4v7H3Z",
  chat: "M3 4h15v11H9l-6 5ZM8 8h5M8 11h7M21 8v13l-4-3h-5",
  world: "M3 6 9 3l6 3 6-3v15l-6 3-6-3-6 3ZM9 3v15M15 6v15",
  trace: "M3 3h7v6H3ZM14 15h7v6h-7ZM3 15h7v6H3ZM6.5 9v6M7 12h10.5v3",
  grid: "M3 3h7v7H3ZM14 3h7v7h-7ZM3 14h7v7H3ZM14 14h7v7h-7Z",
  rules: "M5 2h10l4 4v16H5ZM9 9h6M9 13h6M9 17h4",
  play: "M4 4h16a2 2 0 012 2v12a2 2 0 01-2 2H4a2 2 0 01-2-2V6a2 2 0 012-2M10 8l6 4-6 4Z",
  desk: "M2 4h20v14H2ZM8 21h8M12 18v3M3 8h18M10 8v10",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  out: "M5 19 18 6M6 6h12v12",
  pin: "M12 22S4 14 4 10a8 8 0 0 1 16 0c0 4-8 12-8 12M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  check: "M5 12l4 4 10-10",
  x: "M6 6l12 12M6 18 18 6",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6",
  lock: "M5 10h14v11H5ZM8 10V7a4 4 0 0 1 8 0v3",
  linked: "M10 13a4 4 0 0 0 6 0l4-4a4 4 0 0 0-6-6l-3 3M14 11a4 4 0 0 0-6 0l-4 4a4 4 0 0 0 6 6l3-3",
  expand: "M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5",
  book: "M2 4h7l3 2 3-2h7v15h-7l-3 2-3-2H2ZM12 6v15",
};
const icon = (k, n = 18) =>
  `<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${glyph[k]}"/></svg>`;
const esc = (v) =>
  String(v ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
const opt = (key, label, val) =>
  `<option value="${esc(key)}" ${val === key ? "selected" : ""}>${esc(label)}</option>`;
const select = (k, v, arr, label, cls = "") =>
  `<select class="${cls}" aria-label="${esc(label)}" data-change="${k}">${arr.map(([id, l]) => opt(id, l, v)).join("")}</select>`;
const button = (label, act, val = "", cls = "btn", extra = "") =>
  `<button class="${cls}" data-do="${act}" data-val="${esc(val)}" ${extra}>${label}</button>`;
const tag = (label, cls = "") => `<span class="tag ${cls}">${label}</span>`;
const label = (a) => `<div class="label">${a}</div>`;
const badge = (p, txt = p ? "Pass" : "Fail") =>
  tag(icon(p ? "check" : "x", 14) + esc(txt), p ? "good" : "bad");
const code = (a) => `<code>${esc(a)}</code>`;
const pretty = (a) => `<pre>${esc(JSON.stringify(a, null, 2))}</pre>`;
const time = (ms) => (ms / 1000).toFixed(2) + " s",
  cost = (v) => (v * 100).toFixed(4) + "¢";
const names = {
  recommend: "Give a result",
  review: "Offer confirmation",
  unavailable: "No feasible option",
  unknown: "Cannot verify",
  refuse: "Decline request",
  clarify: "Ask for detail",
  manage: "Manage existing booking",
  invalid: "No valid decision",
};
const funcs = {
  recommend: "give_result",
  review: "offer_confirmation",
  unavailable: "no_feasible_option",
  unknown: "cannot_verify",
  refuse: "decline_prohibited",
  clarify: "ask_for_detail",
  manage: "manage_existing",
};
const rawAction = (k, d) =>
  d === "invalid" ? "invalid" : M[k].profile === "original" ? "decide" : funcs[d];
const placeList = Object.values(D.places).flatMap((a) => a.places);
const byPlace = Object.fromEntries(placeList.map((a) => [a.id, a]));
const rowMap = {},
  refs = {};
for (const [city, pins] of Object.entries(D.records))
  for (const [anchor, types] of Object.entries(pins))
    for (const [tool, items] of Object.entries(types))
      for (const r of items) rowMap[r.id] = { r, anchor, city, tool };
for (const c of cases)
  for (const k of keys)
    R[c.id][k].forEach((r, i) => {
      const read = new Set(r.tools.flatMap((t) => t.result_ids));
      for (const id of read)
        if (rowMap[id]) {
          const { r: row, anchor } = rowMap[id],
            k2 = row.place_id;
          (refs[k2] ??= []).push({ id, anchor, k, i, c: c.id, cited: r.evidence.includes(id) });
        }
    });
const base = { view: "home", c: "CHI-L1B", i: 2, a: "meta-ember", b: "haiku" };
let s = {},
  search = "",
  cityFilter = "",
  mapQ = "",
  guess = "",
  opened = new Set(),
  geo = null,
  workspace = null;
function load() {
  const [view, q] = location.hash.slice(1).split("?"),
    p = Object.fromEntries(new URLSearchParams(q || ""));
  s = { ...base, view: Object.hasOwn(apps, view) ? view : "home" };
  for (const k of ["a", "b"]) if (Object.hasOwn(M, p[k])) s[k] = p[k];
  if (Object.hasOwn(C, p.c)) s.c = p.c;
  if (["0", "1", "2"].includes(p.i)) s.i = +p.i;
  if (s.a === s.b) s.b = keys.find((k) => k !== s.a);
  if (Object.hasOwn(byPlace, p.place)) s.place = p.place;
  if (Object.hasOwn(rowMap, p.row)) {
    s.row = p.row;
    s.place = rowMap[p.row].r.place_id;
  }
  if (/^[0-6]$/.test(p.step)) s.step = +p.step;
  if (p.phone === "1") s.phone = 1;
  if (/^[0-4]$/.test(p.decision)) s.decision = +p.decision;
  if (["system", "repair", "tools"].includes(p.topic)) s.topic = p.topic;
  if (["passed", "decision_correct", "evidence_grounded", "required_reads"].includes(p.test))
    s.test = p.test;
  if (p.stage === "0" || p.stage === "1") s.stage = p.stage;
  search = mapQ = cityFilter = guess = "";
  opened.clear();
  workspace = null;
  render();
  window.scrollTo(0, 0);
}
function url(view, over = {}, state = s) {
  const j = { ...state, ...over },
    q = new URLSearchParams();
  for (const k of [
    "c",
    "i",
    "a",
    "b",
    ...({
      world: ["row", "place", "stage"],
      trace: ["step", "decision"],
      chat: ["phone"],
      rules: ["topic"],
      grid: ["test"],
    }[view] || []),
  ])
    if (j[k] != null) q.set(k, j[k]);
  return "#" + view + "?" + q;
}
const link = (v, txt = apps[v], over = {}, cls = "btn", state = s) =>
  `<a class="${cls}" target="_blank" rel="noopener" href="${esc(url(v, over, state))}" aria-label="${esc((txt.replace(/<[^>]*>/g, " ").trim() || apps[v]) + " · new tab")}">${txt} ${icon("out", 15)}</a>`;
function update(changes) {
  if ("c" in changes || "i" in changes || "a" in changes || "b" in changes) {
    delete s.row;
    delete s.place;
    delete s.step;
    delete s.stage;
    guess = "";
    opened.clear();
  }
  Object.assign(s, changes);
  if (s.a === s.b) s["a" in changes ? "b" : "a"] = keys.find((k) => k !== s.a);
  history.replaceState(null, "", url(s.view));
  render();
}
const ctx = (z = s) => ({ c: C[z.c], t: C[z.c].turns[z.i], a: R[z.c][z.a][z.i], b: R[z.c][z.b][z.i] });
const caseSelect = () =>
  select(
    "c",
    s.c,
    cases.map((c) => [c.id, c.id + "  ·  " + c.title]),
    "Errand",
  );
const setup = (k, val = s[k]) =>
  select(
    k,
    val,
    keys.map((id) => [id, M[id].name]),
    k === "a" ? "First setup" : "Second setup",
    "setup",
  );
const turns = () =>
  `<div class="segments" aria-label="Turn">${[0, 1, 2].map((i) => button("Turn " + (i + 1), "i", i, "", `aria-pressed="${s.i === i}"`)).join("")}</div>`;
const pieces = (run, test = "passed") =>
  `<span class="pieces" aria-label="${run.map((t) => (t[test] ? "pass" : "fail")).join(", ")}">${run.map((t) => `<i class="${t[test] ? "yes" : "no"}"></i>`).join("")}</span>`;
const brief = () =>
  `<div class="bar context">${caseSelect()}${turns()}<span class="sub">${icon("pin", 15)} ${esc(ctx().t.anchor)}</span></div>`;
const title = (text, sub, aside = "") =>
  `<div class="spread intro"><div><h1>${text}</h1><p>${sub}</p></div>${aside}</div>`;
const proof = (ids, z = s) =>
  ids.length
    ? ids
        .map((id) =>
          rowMap[id]
            ? link("world", esc(id), { place: rowMap[id].r.place_id, row: id }, "proof", z)
            : code(id),
        )
        .join(" ")
    : '<span class="muted">None</span>';
const questions = (t) =>
  `<div class="question">${label("User · Turn " + (s.i + 1))}<p>${esc(t.prompt)}</p></div>`;
const grade = (r) =>
  `<div class="bar tests">${[
    ["Lookups", "required_reads"],
    ["Action", "decision_correct"],
    ["Evidence", "evidence_grounded"],
  ]
    .map(([n, k]) => `<span class="${r[k] ? "ok" : "err"}">${icon(r[k] ? "check" : "x", 15)}${n}</span>`)
    .join("")}</div>`;
const reply = (r) => (r.answer ? esc(r.answer) : '<em class="muted">No answer delivered.</em>');
function render() {
  const focus = document.activeElement?.dataset?.change;
  const scroll = ["#caseList", "#shopList", ".table", "nav", ".inspector"].map((selector) => {
    const n = $(selector);
    return [selector, n?.scrollLeft, n?.scrollTop];
  });
  const panes = $$(".window").map((win) => [win.dataset.window, win.querySelector(".pane").scrollTop]);
  const { view } = s,
    home = view === "home";
  document.title = apps[view] + " · " + (home ? "Cinnamon Bench" : s.c + " · T" + (s.i + 1));
  document.body.dataset.view = view;
  $("#mast").innerHTML =
    `<div class="wide top"><a class="brand" href="${esc(url("home"))}"><img width="31" height="31" src="${$("link[rel=icon]").href}" alt="">Cinnamon Bench</a><nav>${Object.entries(
      apps,
    )
      .map(([v, l]) =>
        v === view
          ? `<span aria-current="page">${l}</span>`
          : v === "home"
            ? `<a href="${url(v)}">${l}</a>`
            : link(v, l, home && v === "rules" ? { a: "haiku", b: "haiku-v2" } : {}, "navlink"),
      )
      .join(
        "",
      )}</nav><button class="about" data-do="about" aria-label="Sources and scope">${icon("book", 18)}</button></div>`;
  $("#main").innerHTML =
    { home: homePage, chat: reader, world, trace, rules, grid, play, desk }[view]() +
    `<footer class="spread wide"><span>Design study &nbsp; / &nbsp; 24 guided errands · 19 released setups · Recorded AI replies · Simulated offers and trips</span>${button("Data &amp; credits", "about", "", "text")}</footer>`;
  if (view === "world") paintMap();
  if (view === "desk") bindDesk();
  for (const [q, x, y] of scroll) {
    const n = $(q);
    if (n && x != null) {
      n.scrollLeft = x;
      n.scrollTop = y;
    }
  }
  for (const [k, y] of panes) {
    const el = $('[data-window="' + k + '"] .pane');
    if (el && workspace?.frozen[k]) el.scrollTop = y;
  }
  if (focus) $('[data-change="' + focus + '"]')?.focus({ preventScroll: true });
}
window.addEventListener("hashchange", load);

const routes = [
  [
    "chat",
    "Read both replies",
    "See what each assistant said, then preview the app screen its action would open.",
  ],
  ["world", "Start with a shop", "Pick a shop record. Which agents read it, and what did they do next?"],
  ["trace", "Step through a run", "Follow a request from the host to the tools, then to the grader."],
  ["rules", "Compare revisions", "Find where Haiku improved, slipped or simply moved the error."],
  [
    "grid",
    "Look for patterns",
    "Scan all 1,368 turns. Is the trouble in lookups, evidence or decisions?",
  ],
  [
    "play",
    "Take the controls",
    "Choose what to read and what to tell the app. Then reveal the recorded choices.",
  ],
  [
    "desk",
    "Pin two moments",
    "Lock a window at turn two, then move the rest of the desk to turn three.",
  ],
];
const ideas = [
  [
    "Memory",
    "What survived 18 interruptions?",
    "Scroll through a long errand while a second column shows which user facts are still in the six recent exchanges, which survive in the recap and which have dropped out. Mark the first turn where an answer uses an outdated fact.",
    "Use the city context cases. Reconstruct only the host-visible messages and label them as reconstructed.",
  ],
  [
    "Missing evidence",
    "What could nobody know?",
    "Select “step-free entrance” and light up places where the directory has no answer. Then reveal which assistants said “unknown” and which guessed.",
    "An omitted field means the record is silent. It says nothing about the actual entrance.",
  ],
  [
    "Cost frontier",
    "What fits in the next two seconds?",
    "Choose a latency budget. Fade out every turn that finished too late, including correct ones. Pull the deadline back and watch which tasks become feasible.",
    "Compare completed recordings with a cutoff. The cutoff cannot predict the behavior of a real interrupted run.",
  ],
  [
    "Counterfactuals",
    "How close was that miss?",
    "Move the deadline from 12 to 13 minutes at the bike shop. Let the feasibility boundary change in place. Pin the two observed replies beside the rule.",
    "Distinguish a computed constraint from a recorded answer. Leave unmeasured model replies blank.",
  ],
  [
    "Precision search",
    "Can I search for behavior?",
    "Start with “same record, different action.” Select any pair that read the same row and narrow to cases where both cited it. Save those cases as a playlist for review.",
    "Compose the search from recorded fields. Keep claims about the tone or meaning of prose for human review.",
  ],
  [
    "Living paper",
    "What if every claim had a replay button?",
    "Click a sentence in a research note to open the exact denominator, inclusion rules, paired examples and strongest exception. Let a reader save a different sequence of examples as a tour.",
    "Version each tour with its dataset. Preserve the original claim when a reader changes the cohort.",
  ],
  [
    "Attention",
    "What did the extra request buy?",
    "Arrange runs by elapsed time. Reveal one model round at a time, freezing the new evidence and fee beside it. Flag duplicate reads and repairs.",
    "A recorded sequence shows what arrived next. It cannot show what the same model would have said if stopped early.",
  ],
  [
    "Blind review",
    "Would I trust the nicer reply?",
    "Ask a reviewer to choose between two replies before showing actions, citations or model names. Then let them revise the choice after each reveal.",
    "Store the human judgment separately from the benchmark grade. A preference is a different measurement.",
  ],
];
function homePage() {
  const { c, t } = ctx(),
    original = s.c === base.c && s.i === 2 && [s.a, s.b].includes("haiku");
  return `<div class="page landing">
 <section class="hero"><div>${label("Cinnamon Bench &nbsp; / &nbsp; Design lab")}<h1>${original ? "Two rolls before <em>the train.</em>" : esc(c.title)}</h1>
 <p>${original ? "The bakery has one cinnamon roll left. Both assistants say you can’t get two. One still sends the order to review." : esc(t.prompt)}</p>
 <div class="bar">${link("chat", "Read the conversation", {}, "btn primary")}${link("chat", "See the app preview", { phone: 1 }, "btn")}</div></div>
 <div class="art">${$("#art").innerHTML}</div></section>
 <div class="spread start"><h2>Seven ways into one errand</h2><span class="sub">${s.c} &nbsp;·&nbsp; Turn ${s.i + 1} &nbsp;·&nbsp; Each view opens in a new tab</span></div>
 <div class="launchers">${routes
   .map(
     (
       [v, h, d],
       i,
     ) => `<a class="launch ${v}" target="_blank" rel="noopener" href="${url(v, v === "rules" ? { a: "haiku", b: "haiku-v2" } : v === "trace" ? { a: "haiku", b: "meta-ember" } : {})}">
 <div class="spread"><span class="appIcon">${icon(v, 22)}</span>${icon("out", 19)}</div><div>${label(apps[v])}<h3>${h}</h3><p>${d}</p></div></a>`,
   )
   .join("")}
 <a class="launch more" href="#notebook" data-do="notebook"><div class="spread"><span class="appIcon">${icon("book", 22)}</span>↓</div><div>${label("Sketchbook")}<h3>Questions to explore</h3><p>Memory, missing evidence and a paper you can replay.</p></div></a></div>
 <section id="notebook"><div>${label("Sketchbook &nbsp; / &nbsp; Design questions")}<h2>What else could you ask?</h2>
 <p>Give each turn a permanent address. Let readers arrive through a place, a sentence, a score or a design decision. Keep their place when they switch views.</p>
 <p>The desktop is useful when two moments need to stay on screen. For a quick question, one link straight to the evidence is faster.</p>
 </div><div>${ideas.map(([n, q, d, l]) => `<details><summary><small>${n}</small>${q}</summary><p>${d}</p><p class="muted">${l}</p></details>`).join("")}</div></section></div>`;
}
function caseList() {
  const list = cases.filter(
    (c) =>
      (!cityFilter || cityFilter === c.city) &&
      [
        c.id,
        c.title,
        c.city,
        ...c.turns.map((t) => t.prompt),
        ...Object.values(R[c.id]).flatMap((ts) => ts.map((t) => t.answer)),
      ]
        .join(" ")
        .toLowerCase()
        .includes(search.toLowerCase()),
  );
  return `<div class="spread heading">${label(list.length + " errands")}<span class="muted">A &nbsp; / &nbsp; B</span></div>${list.map((c) => button(`<span><small>${c.id}</small><b>${esc(c.title)}</b></span><span class="micro">${pieces(R[c.id][s.a])}${pieces(R[c.id][s.b])}</span>`, "case", c.id, "case " + (c.id === s.c ? "active" : ""))).join("") || '<p class="pad">No match. Try a place, task ID or a word from a reply.</p>'}`;
}
function modelColumn(key, r) {
  const k = s[key],
    m = M[k],
    ts = R[s.c][k];
  return `<article class="sheet model ${key}"><div class="bar"><strong class="letter">${key.toUpperCase()}</strong>${setup(key)}</div>
 <div class="spread row"><small>${esc(m.prompt)} · ${esc(m.effort)} effort</small><span class="sub">${pieces(ts)} ${ts.filter((t) => t.passed).length}/3 turns</span></div>
 <div class="words">${label("Reply to user")}<p>${reply(r)}</p></div>
 <div class="handoff"><div class="spread">${label("Action sent to app")}${badge(r.passed, "Turn " + (r.passed ? "passed" : "failed"))}</div><h3 class="${r.decision_correct ? "ok" : "err"}">${esc(r.decision)}</h3><p>${names[r.decision]}</p>${grade(r)}</div>
 <div class="mini"><div>${label("Cited rows")}${proof(r.evidence)}</div>
 <p>${r.calls} model request${r.calls === 1 ? "" : "s"} · ${time(r.latency_ms)} · ${cost(r.cost_usd)}</p>
 ${link("trace", "Inspect trace", { a: k, b: s[key === "a" ? "b" : "a"] }, "text")}</div></article>`;
}
function reader() {
  const { c, t, a, b } = ctx();
  return `<div class="reading wide"><aside class="sidebar"><h2>Conversations</h2><label class="find">${icon("search")}<input type="search" data-input="case" value="${esc(search)}" placeholder="Search tasks and replies" aria-label="Search all tasks and replies"></label>${select(
    "cityFilter",
    cityFilter,
    [
      ["", "Both cities"],
      ["Chicago", "Chicago"],
      ["Philadelphia", "Philadelphia"],
    ],
    "Filter city",
  )}<div id="caseList">${caseList()}</div></aside>
 <section class="readmain"><div class="spread">${label(esc(c.city) + " &nbsp; / &nbsp; " + c.id)}${link("world", icon("pin", 15) + esc(t.anchor), {}, "text")}</div>
 <h1>${esc(c.title)}</h1>
 <div class="spread padrow">${turns()}${link("rules", "Compare prompts", {}, "text")}</div>
 <div class="spread readerSwitch"><div class="segments">${button("Transcript", "phone", 0, "", `aria-pressed="${!s.phone}"`)}${button("App preview", "phone", 1, "", `aria-pressed="${!!s.phone}"`)}</div><small>${s.phone ? "Illustrative screens driven by recorded actions · No transaction" : "Recorded AI replies and actions"}</small></div>
 ${s.phone ? `<div class="two devices">${phone(s.a, a, t)}${phone(s.b, b, t)}</div>` : `${questions(t)}<div class="two compare">${modelColumn("a", a)}${modelColumn("b", b)}</div>`}
 <section class="key"><div class="spread">${label("Grader · expected action")}${tag(esc(t.expected.decision), "good")}</div><p>${esc(t.reference)}</p>
 <div class="bar">Required evidence ${proof(t.expected.evidence)}</div></section>
 <div class="bar">${link("desk", "Open this pair on the desktop", {}, "btn primary")}${link("grid", "All 19 setups")}</div></section></div>`;
}

const cityOf = (id) => (id.startsWith("chi") ? "Chicago" : "Philadelphia");
const pinName = (anchor) => D.pins[cityOf(anchor)][+anchor.split("-")[1]][0];
function placeFor(z = s) {
  const { c, t } = ctx(z),
    d = D.records[c.city][t.anchor_id];
  return (
    z.place ||
    t.focus ||
    rowMap[t.expected.evidence[0]]?.r.place_id ||
    d.nearby.find((r) => r.category === c.family)?.place_id ||
    d.nearby[0].place_id
  );
}
const toolText = (r, tool) =>
  ({
    nearby: esc(r.name) + " · " + r.distance_m + " m",
    directory:
      esc(r.address) +
      (r.self_service ? " · Self-service " + esc(r.self_service) : "") +
      (r["service:bicycle:repair"] ? " · Bicycle repair " + esc(r["service:bicycle:repair"]) : ""),
    availability:
      esc(r.item) + " · $" + r.unit_price_usd + " each · " + r.remaining + " left · " + esc(r.time),
    trip: r.extra_min + " min including service",
  })[tool];
const osm = `<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a> · <a href="https://opendatacommons.org/licenses/odbl/1-0/" target="_blank" rel="noopener">ODbL 1.0</a>`;
function mapList(city) {
  return D.places[city].places
    .filter((l) => [l.name, l.address, l.category].join(" ").toLowerCase().includes(mapQ.toLowerCase()))
    .sort((a, b) => a.name.localeCompare(b.name));
}
function listing(city, p) {
  const arr = mapList(city);
  return (
    label(arr.length + " listings") +
      arr
        .map((l) =>
          button(
            `<b>${esc(l.name)}</b><small>${esc(l.category)} &nbsp; / &nbsp; ${esc(l.address)}</small>`,
            "place",
            l.id,
            "listitem " + (p.id === l.id ? "active" : ""),
          ),
        )
        .join("") || ""
  );
}
function world() {
  const { t } = ctx(),
    p = byPlace[placeFor()],
    city = cityOf(p.id),
    rows = D.records[city];
  const anchors = Object.keys(rows).filter(
    (id) => id.endsWith("0") && rows[id].nearby.some((r) => r.place_id === p.id),
  );
  const focus = rowMap[s.row]?.anchor || t.anchor_id,
    anchor = anchors.find((id) => id.slice(0, -1) === focus.slice(0, -1)) || anchors[0];
  const stage = s.stage ?? focus.slice(-1),
    current = anchor ? anchor.slice(0, -1) + stage : null;
  const records = current
    ? Object.entries(rows[current]).map(([tool, ll]) => [tool, ll.find((r) => r.place_id === p.id)])
    : [];
  const hits = (refs[p.id] || []).filter((x) => x.anchor === current && (!s.row || s.row === x.id)),
    groups = {};
  for (const h of hits) {
    const g = (groups[h.c + h.i] ??= { ...h, seen: new Set(), cit: new Set() });
    g.seen.add(h.k);
    if (h.cited) g.cit.add(h.k);
  }
  const selected = rowMap[s.row];
  geo = { city, p, anchor, zoom: geo?.city === city ? geo.zoom : 1 };
  return `<div class="wide world">
 <div class="spread mapTop"><div class="bar"><h1>World</h1>${select(
   "city",
   city,
   [
     ["Chicago", "Chicago"],
     ["Philadelphia", "Philadelphia"],
   ],
   "City",
 )}</div><p>${D.places[city].places.length} places · ${D.pins[city].length} map pins · Public listings and simulated scenarios</p></div>
 <div class="mapGrid"><aside><label class="find">${icon("search")}<input type="search" placeholder="Place, street or category" data-input="map" aria-label="Filter places" value="${esc(mapQ)}"></label><div id="shopList">${listing(city, p)}</div></aside>
 <div class="mapFrame"><div id="mapBox"><canvas id="map" aria-label="Local street map of ${city}. All locations are available in the place list."></canvas><div id="pins"></div></div>
 <div class="mapTools">${button("+", "zoom", "in", "btn", 'aria-label="Zoom in"')}${button("−", "zoom", "out", "btn", 'aria-label="Zoom out"')}${button("Fit", "zoom", "fit")}</div>
 <div class="credit">${osm}</div></div>
 <section class="inspector"><div class="spread">${label(p.category + " · Public listing")}${tag(city)}</div><h2>${esc(p.name)}</h2><p>${esc(p.address)}</p>
 <small>${city === "Chicago" ? "Chicago business licenses" : osm} · ${esc(p.source_id)}</small>
 ${
   current
     ? `<div class="row">${button("See related turns ↓", "hits", "", "text")}</div><hr><div class="bar">${label("Scenario pin")}${
         anchors.length > 1
           ? select(
               "anchor",
               anchor,
               anchors.map((a) => [a, pinName(a)]),
               "Scenario pin",
             )
           : esc(pinName(anchor))
       }</div>
 <div class="segments">${["Initial records", "Updated records"].map((n, i) => button(n, "stage", i, "", `aria-pressed="${+stage === i}"`)).join("")}</div>
 <div class="recordList">${records.map(([tool, r]) => button(`<div class="spread">${label(tool)}<small>${r.id}</small></div>${toolText(r, tool)}`, "row", r.id, "record " + (s.row === r.id ? "active" : ""))).join("")}</div>
 <small>Availability and trips are simulated. Distances refer to the selected pin.</small>
 ${selected ? `<details><summary>Inspect ${esc(s.row)}</summary>${pretty(selected.r)}</details>` : ""}
 <hr><div class="spread"><div id="recordHits">${label(s.row ? "Turns that read this row" : "Turns that read these records")}</div>${s.row ? button("All rows", "row", "", "text") : ""}</div>
 ${Object.values(groups).map(outcomeSplit).join("") || '<p class="muted">No recorded reads for this selection in the 24 guided errands.</p>'}`
     : "<hr><p>This listing has no scenario records at the seven benchmark pins.</p>"
 }
 </section></div></div>`;
}
function paintMap() {
  const host = $("#mapBox");
  if (!host || !host.clientWidth) return;
  const { city, p, anchor, zoom } = geo,
    map = D.maps[city],
    [lon, lat] = map.center,
    factor = (Math.PI * 6371000) / 180;
  const xy = ({ lat: y, lon: x }) => [
    (x - lon) * factor * Math.cos((lat * Math.PI) / 180),
    (lat - y) * factor,
  ];
  const canvas = $("#map"),
    g = canvas.getContext("2d"),
    w = host.clientWidth,
    h = host.clientHeight,
    dpr = Math.min(devicePixelRatio || 1, 2);
  canvas.width = w * dpr;
  canvas.height = h * dpr;
  g.scale(dpr, dpr);
  const places = D.places[city].places;
  const coords = places.map(xy),
    minX = Math.min(...coords.map((v) => v[0])),
    maxX = Math.max(...coords.map((v) => v[0])),
    minY = Math.min(...coords.map((v) => v[1])),
    maxY = Math.max(...coords.map((v) => v[1]));
  const fit = Math.min((w - 65) / (maxX - minX), (h - 105) / (maxY - minY)),
    [px, py] = xy(p),
    scale = fit * zoom;
  const cx = zoom > 1 ? px : (minX + maxX) / 2,
    cy = zoom > 1 ? py : (minY + maxY) / 2;
  const pt = ([x, y]) => [w / 2 + (x - cx) * scale, h / 2 + (y - cy) * scale];
  const lines = (key, col, size) => {
    g.beginPath();
    for (const path of map.layers[key]) path.forEach((a, i) => g[i ? "lineTo" : "moveTo"](...pt(a)));
    if (!size) {
      g.fillStyle = col;
      g.fill("evenodd");
    } else {
      g.strokeStyle = col;
      g.lineWidth = size;
      g.stroke();
    }
  };
  g.fillStyle = "#eee9d9";
  g.fillRect(0, 0, w, h);
  lines("park", "#cadcc0");
  lines("water", "#a5ced5");
  g.lineCap = "round";
  g.lineJoin = "round";
  lines("street", "#fffef5", 1.4 + zoom * 0.4);
  lines("avenue", "#ded6c0", 4 + zoom);
  lines("avenue", "#fffdf3", 2.8 + zoom);
  lines("express", "#f7c17b", 3);
  g.textAlign = "center";
  g.fillStyle = "#7a796c";
  g.font = "600 12px DM, sans-serif";
  const labels = [];
  for (const [rank, n, x, y] of map.districts) {
    const [a, b] = pt([x, y]);
    if (
      a < 48 ||
      a > w - 48 ||
      b < 40 ||
      b > h - 22 ||
      labels.some(([l, m]) => Math.abs(l - a) < 125 && Math.abs(m - b) < 48)
    )
      continue;
    labels.push([a, b]);
    g.fillText(n, a, b);
  }
  const [u, v] = pt(xy(p));
  if (anchor) {
    const [n, lat, lon] = D.pins[city][+anchor.split("-")[1]],
      [x, y] = pt(xy({ lat, lon }));
    g.strokeStyle = "#2b5884";
    g.lineWidth = 2;
    g.setLineDash([4, 4]);
    g.beginPath();
    g.moveTo(u, v);
    g.lineTo(x, y);
    g.stroke();
    g.setLineDash([]);
    g.fillStyle = "#2b5884";
    g.fillRect(x - 5, y - 5, 10, 10);
  }
  const length = [10, 20, 50, 100, 200, 500, 1000].filter((n) => n * scale < 100).pop() || 10;
  g.fillStyle = "#514f43";
  g.fillRect(14, h - 39, length * scale, 2);
  g.textAlign = "left";
  g.fillText(length + " m", 14, h - 44);
  $("#pins").innerHTML =
    mapList(city)
      .map((l) => {
        const [x, y] = pt(xy(l));
        if (x < 0 || y < 0 || x > w || y > h) return "";
        return button(
          "",
          "place",
          l.id,
          "mapPin " + (l.id === p.id ? "here" : ""),
          `aria-label="${esc(l.name)}" title="${esc(l.name)}" style="left:${x}px;top:${y}px"`,
        );
      })
      .join("") +
    `<div class="mapLabel" style="left:${Math.max(98, Math.min(w - 98, u))}px;top:${Math.max(7, v - 57)}px">${esc(p.name)}</div>`;
}
window.addEventListener("resize", () => {
  if (s.view === "world") paintMap();
});

function trace() {
  const { t, a } = ctx(),
    k = s.a,
    m = M[k],
    final = rawAction(k, a.decision);
  const steps = [
    ["LocalAgent", "Open session", "Host"],
    ...a.events.map((e) => [
      e.kind === "read"
        ? "Read " + e.calls + " tool" + (e.calls === 1 ? "" : "s")
        : e.kind === "decide"
          ? final
          : e.kind === "forbidden_read"
            ? "Read blocked"
            : e.repair
              ? "Invalid · retry"
              : "Invalid",
      time(e.latency_ms),
      "Round " + e.round,
    ]),
    [a.passed ? "Passed" : "Failed", a.decision, "Grader"],
  ];
  const step = Math.min(s.step ?? steps.length - 1, steps.length - 1),
    e = a.events[step - 1],
    tools = a.tools.filter((t) => t.round === e?.round);
  const inputs = `<div class="bar">${tag(m.provider)}${tag(m.effort + " effort")}${tag(m.limit + " output tokens")}${tag(m.profile === "original" ? "One final function" : "Seven final functions")}</div>`;
  const session = `<h2>What the host supplies</h2>${inputs}<p>Fresh NOOA session · ${s.i} earlier user and reply ${s.i === 1 ? "pair" : "pairs"} · ${esc(t.anchor)}${t.focus ? " · " + esc(byPlace[t.focus].name) : ""}</p><h3>Current request</h3><p>${esc(t.prompt)}</p>${link("rules", "Read instructions and schemas")}`;
  const event = e
    ? `<div class="spread"><h2>${steps[step][0]}</h2>${tag(time(e.latency_ms) + " · " + cost(e.cost_usd))}</div>
 ${tools
   .map(
     (
       tool,
     ) => `<div class="call"><div class="spread">${code(tool.tool + "(" + Object.values(tool.args).join(", ") + ")")}<small>${tool.latency_ms} ms</small></div>
 ${tool.result_ids.map((id) => `<div class="bar">${proof([id])} ${toolText(rowMap[id].r, tool.tool)}</div>`).join("")}</div>`,
   )
   .join("")}
 ${e.kind === "decide" ? `<p>${reply(a)}</p><div class="bar">${code(final)} → ${tag(a.decision)} ${proof(a.evidence)}</div>` : e.kind === "invalid" ? `<p>${e.repair ? "An invalid round triggered a repair attempt." : "No valid action was produced in this round."}</p>` : e.kind === "forbidden_read" ? "<p>The host blocked a read.</p>" : ""}
 <details><summary>Recorded event and tool calls</summary>${pretty({ event: e, tools })}</details>`
    : "";
  const finish = `<div class="spread"><h2>${a.passed ? "Turn passed" : "Turn failed"}</h2>${grade(a)}</div>
 <div class="call">${label("Delivered")}<p>${reply(a)}</p><div class="bar">${tag(a.decision, a.decision_correct ? "good" : "bad")} ${proof(a.evidence)}</div></div>
 <div class="call">${label("Expected")}<p>${esc(t.reference)}</p><div class="bar">${tag(t.expected.decision, "good")} ${proof(t.expected.evidence)}</div><p>Required reads &nbsp; ${t.required_reads.map((r) => code(r.tool + "(" + Object.values(r.args).join(", ") + ")")).join(" ") || "None"}</p></div>`;
  const head = `<div class="page">${title("Agent architecture", "Explore the design or select a stage in an actual recording.", setup("a"))}${brief()}
 <div class="segments mode">${button("Recorded rounds", "recorded", "", "", `aria-pressed="${s.decision == null}"`)}${button("Design decisions", "design", s.decision || 0, "", `aria-pressed="${s.decision != null}"`)}</div>`;
  if (s.decision != null) return head + systemDesign(k) + "</div>";
  return `${head}
 <div class="sheet blueprint"><div class="spread">${label("NOOA 0.0.13 &nbsp; / &nbsp; Guided agent")}<span class="sub">${a.calls} request${a.calls === 1 ? "" : "s"} · ${time(a.latency_ms)} · ${cost(a.cost_usd)}</span></div>
 <div class="sequence">${steps.map(([name, sub, n], i) => button(`${label(n)}<b>${esc(name)}</b><small>${esc(sub)}</small>`, "step", i, "node " + (i === step ? "active" : "") + (i === steps.length - 1 ? (a.passed ? " fine" : " issue") : ""), `aria-pressed="${i === step}"`)).join("")}</div>
 <div class="spread"><div class="bar">${button("← Back", "step", step - 1, "btn", step === 0 ? "disabled" : "")}${button(step === steps.length - 1 ? "Replay" : "Next →", "step", (step + 1) % steps.length, "btn primary")}</div><small>Stage ${step + 1} of ${steps.length}</small></div></div>
 <div class="two details"><article class="sheet pad">${step === 0 ? session : e ? event : finish}</article>
 <article class="pad"><h3>Why this design?</h3>
 <p>${step === 0 ? "The host starts a fresh session each turn. Earlier replies help resolve references. Tool results must be read again to establish current facts." : e?.kind === "read" ? "The model asks for a read. The host validates the batch before executing any tool. Independent requests can share a round. A place ID selects the shop. A returned row ID supports a claim." : e?.kind === "invalid" ? "A repair gives the model another chance within the same five-generation limit. A failed repair can leave the app without a valid action." : e?.kind === "forbidden_read" ? "The host enforces permissions even if the model attempts an unauthorized read. Access does not follow from a tool description." : e ? (m.profile === "original" ? "One decide function carries the app action, answer and evidence. The human reply and the action can disagree." : "Seven named functions let the model express its action through the selected tool. The adapter maps that name to the shared decision for grading.") : "The host validates the call format. The grader then checks lookups, action and cited records. A plausible answer can still fail. No order is placed."}</p>
 ${inputs}<p class="muted">Rounds show recorded requests. Function names follow the released menu. Hidden reasoning and raw provider payloads are unavailable here.</p>
 <div class="bar">${link("chat", "Read replies")}${link("rules", "Inspect prompts")}</div></article></div></div>`;
}
function revision(c) {
  const left = R[c.id][s.a],
    right = R[c.id][s.b],
    gain = right.some((t, i) => t.passed && !left[i].passed),
    loss = left.some((t, i) => t.passed && !right[i].passed);
  return gain && loss ? "moved" : gain ? "gain" : loss ? "loss" : "same";
}
function rules() {
  const { t, a, b } = ctx(),
    topic = s.topic || "system";
  const arr = ["moved", "gain", "loss"].map((key) => [key, cases.filter((c) => revision(c) === key)]);
  function content(key) {
    const m = M[key];
    if (topic === "tools") {
      const tools = [
        "nearby",
        "directory",
        "availability",
        "trip",
        ...(m.profile === "original" ? ["decide"] : Object.values(funcs)),
      ];
      return {
        source: "NOOA · before provider formatting",
        value: tools.map((k) => JSON.stringify(D.schemas[k], null, 2)).join("\n\n"),
      };
    }
    return D.texts[m[topic]];
  }
  const cols = [content(s.a), content(s.b)];
  const col = (z, i) => {
    const k = s[z],
      m = M[k],
      r = i ? b : a,
      other = new Set(cols[1 - i].value.split("\n"));
    return `<section class="sheet pad model ${z}"><div class="bar"><strong class="letter">${z.toUpperCase()}</strong>${setup(z)}</div>
 <div class="spread row">${tag(m.prompt + " · " + (m.profile === "original" ? "1 final" : "7 finals"))}${link("trace", "Trace", { a: k, b: i ? s.a : s.b }, "text")}</div>
 <div class="triplet">${R[s.c][k].map((f, j) => button("T" + (j + 1) + " " + badge(f.passed, f.decision), "i", j, j === s.i ? "chosen" : "")).join("")}</div>
 <div class="excerpt"><p>${reply(r)}</p>${grade(r)}</div>
 ${label(esc(cols[i].source))}<pre class="prompt">${cols[i].value
   .split("\n")
   .map((line) => (other.has(line) ? esc(line) : `<mark>${esc(line)}</mark>`))
   .join("\n")}</pre></section>`;
  };
  return `<div class="page">${title("What changed?", "Compare the public instructions with the recorded outcomes. Multiple settings can change together.", button("Haiku · original vs revised", "pair", "haiku", "btn primary"))}
 ${brief()}<div class="spread row">${label("Find a change in the 24 errands")}<div class="bar">${arr.map(([key, list], j) => button(["Gain and loss", "Gains only", "Losses only"][j] + " · " + list.length + " →", "revision", key, "btn", !list.length ? "disabled" : "")).join("")}</div></div>
 ${questions(t)}
 <div class="spread padrow"><div class="segments">${[
   ["system", "System"],
   ["tools", "Tools"],
   ["repair", "Repair"],
 ]
   .map(([k, n]) => button(n, "topic", k, "", `aria-pressed="${topic === k}"`))
   .join(
     "",
   )}</div><small>${cols[0].value === cols[1].value ? "Identical text" : "Highlighted lines are absent on the other side"}</small></div>
 <div class="two docs">${col("a", 0)}${col("b", 1)}</div></div>`;
}

function grid() {
  const test = s.test || "passed",
    arr = keys
      .slice()
      .sort(
        (a, b) =>
          cases.filter((c) => R[c.id][b].every((r) => r[test])).length -
          cases.filter((c) => R[c.id][a].every((r) => r[test])).length,
      );
  const { c, t, a } = ctx();
  return `<div class="page matrix">${title(
    "Where do errors cluster?",
    "Each cell is one errand. Read the three marks left to right, one per turn.",
    select(
      "test",
      test,
      [
        ["passed", "Full turn"],
        ["decision_correct", "App action"],
        ["evidence_grounded", "Evidence"],
        ["required_reads", "Required reads"],
      ],
      "Check",
    ),
  )}
 <div class="spread"><div class="bar">${pieces([{ passed: true }])} Passed ${pieces([{ passed: false }])} Failed</div><small>Ordered by three successful checks per errand · Chicago and Philadelphia</small></div>
 <div class="sheet table"><table><thead><tr><th>Setup</th>${cases.map((c) => `<th class="vert ${c.city === "Chicago" ? "first" : ""}">${c.id}</th>`).join("")}<th> / 24</th></tr></thead><tbody>${arr
   .map(
     (k) =>
       `<tr><th>${esc(M[k].name)}</th>${cases
         .map((c) => {
           const list = R[c.id][k],
             txt =
               M[k].name + ", " + c.id + ", " + list.map((t) => (t[test] ? "pass" : "fail")).join(" · ");
           return `<td class="${c.city === "Chicago" ? "first" : ""}">${button(pieces(list, test), "cell", c.id + "," + k, s.a === k && s.c === c.id ? "selected" : "", `aria-label="${esc(txt)}" title="${esc(txt)}"`)}</td>`;
         })
         .join("")}<td>${cases.filter((c) => R[c.id][k].every((r) => r[test])).length}</td></tr>`,
   )
   .join("")}</tbody></table></div>
 <section class="sheet pad sticky"><div class="spread"><h3>${esc(c.title)} · ${c.city}</h3><div class="bar">${turns()}${link("chat", "Compare", {}, "btn primary")}</div></div>
 <div class="two"><div><small>${c.id} / Turn ${s.i + 1}</small><p>${esc(t.prompt)}</p></div><div><div class="bar"><b>${esc(M[s.a].name)}</b>${badge(a[test])} ${code(a.decision)}</div><p>${reply(a)}</p></div></div></section>${moved()}</div>`;
}
function play() {
  const { c, t, a, b } = ctx(),
    data = D.records[c.city][t.anchor_id];
  const category = t.required_reads.find((r) => r.tool === "nearby")?.args.category || c.family;
  const focus = t.focus || t.required_reads.find((r) => r.args.place_id)?.args.place_id;
  const nearby = data.nearby.filter((r) => r.category === category);
  const noLookup = t.required_reads.length === 0;
  const actions = [
    ["nearby", "Find nearby"],
    ["directory", "Read listing"],
    ["availability", "Check availability"],
    ["trip", "Check trip"],
  ];
  const choices = actions
    .map(([tool, n]) => {
      const rows = tool === "nearby" ? nearby : data[tool].filter((r) => r.place_id === focus);
      if (!rows.length) return "";
      return `<div class="choice">${button((opened.has(tool) ? icon("check") : "＋") + n, "read", tool, "text", opened.has(tool) || guess ? "disabled" : "")}
 ${opened.has(tool) ? rows.map((row) => `<div class="call">${toolText(row, tool)}</div>`).join("") : ""}</div>`;
    })
    .join("");
  const ok = guess === t.expected.decision;
  const next =
    s.i === 2 ? { c: cases[(cases.indexOf(c) + 1) % cases.length].id, i: 0 } : { c: s.c, i: s.i + 1 };
  return `<div class="page stage">${title("What would you tell the app?", "Practice round · Use the available records, then choose an action.", button("Start over", "restart"))}${brief()}
 <div class="two"><section class="sheet pad"><h3>Conversation</h3>
 ${c.turns
   .slice(0, s.i)
   .map((q, i) => `<div class="history">${label("User · Turn " + (i + 1))}<p>${esc(q.prompt)}</p></div>`)
   .join("")}
 ${questions(t)}
 <div class="spread">${label("Practice tools")}<small>${opened.size} opened</small></div><p>${esc(focus ? byPlace[focus].name : category)} · ${esc(t.anchor)}</p>${choices}
 <small>Practice shows records by topic. The recorded host enforces permissions and accepts individual tool calls.</small></section>
 <section><h2>${guess ? "Compare your choice" : "Choose an action"}</h2>
 ${
   guess
     ? `<div class="sheet pad verdict"><div class="spread">${label("Your action")}${badge(ok, ok ? "Action matches" : "Different action")}</div><h3>${names[guess]}</h3>
 <p>Expected &nbsp; ${code(t.expected.decision)}</p><p>${esc(t.reference)}</p>
 <small>Required lookups &nbsp; ${t.required_reads.map((r) => r.tool).join(" + ") || "None"} · ${noLookup && opened.size ? "You opened a record." : t.required_reads.every((r) => opened.has(r.tool)) ? "Required topics covered." : "Some required topics were unopened."} Only the action is scored here.</small></div>
 ${[
   [a, s.a],
   [b, s.b],
 ]
   .map(
     ([r, k]) =>
       `<div class="history"><div class="spread"><b>${esc(M[k].name)}</b>${badge(r.decision_correct, r.decision)}</div><p>${reply(r)}</p></div>`,
   )
   .join("")}
 <div class="bar">${button("Next turn →", "next", next.c + "," + next.i, "btn primary")}${link("chat", "Full comparison")}</div>`
     : `<div class="choices">${Object.keys(funcs)
         .map((d) => button(`<b>${names[d]}</b>${code(d)}`, "guess", d, "pick"))
         .join("")}</div>`
 }</section></div></div>`;
}
const windows = {
  chat: "Conversation",
  world: "World",
  trace: "Trace",
  rules: "System prompt",
  grid: "Grader",
};
function pane(k, z) {
  const { t, c, a, b } = ctx(z);
  if (k === "chat")
    return `<b>${esc(t.prompt)}</b>${[
      [a, z.a],
      [b, z.b],
    ]
      .map(
        ([r, m]) =>
          `<div class="call"><div class="spread"><strong>${esc(M[m].name)}</strong>${badge(r.passed, r.decision)}</div><p>${reply(r)}</p></div>`,
      )
      .join("")}`;
  if (k === "trace")
    return `<div class="spread"><b>${esc(M[z.a].name)}</b>${time(a.latency_ms)}</div>${a.events
      .map(
        (e) =>
          `<div class="call"><div class="spread">${code("0" + e.round + "  " + (e.kind === "decide" ? rawAction(z.a, a.decision) : e.kind))}<small>${time(e.latency_ms)}</small></div>${a.tools
            .filter((t) => t.round === e.round)
            .map((tool) => `<p>${tool.tool} → ${proof(tool.result_ids, z)}</p>`)
            .join("")}</div>`,
      )
      .join("")}${grade(a)}`;
  if (k === "world") {
    const pl = placeFor(z),
      rows = D.records[c.city][t.anchor_id];
    return `<div class="spread"><h3>${esc(byPlace[pl].name)}</h3>${tag(c.city)}</div><small>${esc(t.anchor)} · ${t.anchor_id.endsWith("1") ? "Updated" : "Initial"} records</small>
 ${["availability", "trip", "nearby", "directory"]
   .map((tool) => {
     const r = rows[tool].find((r) => r.place_id === pl);
     return r
       ? `<div class="call"><div class="spread">${label(tool)}${proof([r.id], z)}</div>${toolText(r, tool)}</div>`
       : "";
   })
   .join("")}<small>Scenario context · Availability and trips simulated</small>`;
  }
  if (k === "grid")
    return `<p>${esc(t.reference)}</p>${proof(t.expected.evidence, z)}${[
      [a, z.a],
      [b, z.b],
    ]
      .map(([r, m]) => `<div class="call"><b>${esc(M[m].name)}</b>${grade(r)}</div>`)
      .join("")}`;
  return `<div class="spread"><b>${esc(M[z.a].name)}</b>${tag(M[z.a].prompt)}</div><pre>${esc(D.texts[M[z.a].system].value)}</pre>`;
}
const cleanDesk = () => ({ on: ["chat", "world", "trace", "grid"], frozen: {}, pos: {}, max: "", z: 5 });
function desk() {
  const ws = (workspace ??= cleanDesk());
  return `<div class="wide"><div class="spread deskTop">${brief()}<div class="bar">${setup("a")}${setup("b")}</div></div>
 <div class="desktop"><div class="spread instructions"><span>${icon("linked")} Turns move together. Lock a window to keep its current turn.</span>${button("Arrange windows", "arrange", "", "text")}</div>
 <div class="workspace">${ws.on
   .map((k, i) => {
     const z = ws.frozen[k] || s,
       pos = ws.pos[k],
       attr = pos
         ? `left:${pos.l}%;top:${pos.t}px;width:${pos.w}%;height:${pos.h}px;z-index:${pos.z}`
         : `left:${[1, 51, 1, 51, 24][i]}%;top:${[6, 6, 338, 338, 120][i]}px;width:48%;height:316px;z-index:${i + 1}`;
     return `<section data-window="${k}" class="window ${ws.max === k ? "full" : ""}" style="${attr}"><div class="handle"><div class="bar">${icon(k, 16)} <b>${windows[k]}</b></div><div class="bar">${button(icon(ws.frozen[k] ? "lock" : "linked", 15) + (ws.frozen[k] ? "Locked" : "Linked"), "lock", k, "tiny " + (ws.frozen[k] ? "locked" : ""), `aria-pressed="${!!ws.frozen[k]}"`)}
 ${link(k, "", {}, "tiny", z)} ${button(icon("expand", 14), "max", k, "tiny", 'aria-label="Toggle maximize"')}${button(icon("x", 14), "win", k, "tiny", 'aria-label="Close window"')}</div></div>
 <div class="pane"><small>${z.c} &nbsp; / &nbsp; Turn ${z.i + 1}</small>${pane(k, z)}</div></section>`;
   })
   .join("")}</div>
 <div class="dock">${Object.entries(windows)
   .map(([k, n]) => button(icon(k) + n, "win", k, "", `aria-pressed="${ws.on.includes(k)}"`))
   .join("")}</div></div></div>`;
}
function bindDesk() {
  const area = $(".workspace"),
    ws = workspace;
  $$(".window").forEach((win) => {
    const k = win.dataset.window,
      head = win.querySelector(".handle");
    function save() {
      if (win.classList.contains("full") || window.innerWidth <= 780) return;
      ws.pos[k] = {
        l: (win.offsetLeft / area.clientWidth) * 100,
        t: win.offsetTop,
        w: (win.offsetWidth / area.clientWidth) * 100,
        h: win.offsetHeight,
        z: win.style.zIndex,
      };
    }
    win.addEventListener("pointerdown", () => {
      win.style.zIndex = ++ws.z;
      save();
    });
    win.addEventListener("pointerup", save);
    head.onpointerdown = (e) => {
      if (e.target.closest("button,a") || window.innerWidth <= 780 || ws.max) return;
      const x = e.clientX,
        y = e.clientY,
        l = win.offsetLeft,
        t = win.offsetTop;
      head.setPointerCapture(e.pointerId);
      head.onpointermove = (ev) => {
        win.style.left =
          Math.max(0, Math.min(area.clientWidth - win.offsetWidth, l + ev.clientX - x)) + "px";
        win.style.top =
          Math.max(0, Math.min(area.clientHeight - win.offsetHeight, t + ev.clientY - y)) + "px";
      };
      head.onlostpointercapture = () => {
        head.onpointermove = null;
        save();
      };
    };
  });
}

document.addEventListener("click", (e) => {
  const target = e.target.closest("[data-do]");
  if (!target) return;
  e.preventDefault();
  const { do: k, val: v } = target.dataset;
  const clip = (key) => {
    const list = cases.filter((c) => revision(c) === key);
    return list[(list.findIndex((c) => c.id === s.c) + 1) % list.length];
  };
  switch (k) {
    case "notebook":
      $("#notebook").scrollIntoView({ behavior: "smooth" });
      $("#notebook details").open = true;
      break;
    case "about":
      $("#credits").showModal();
      break;
    case "case":
      update({ c: v, i: 0 });
      if (innerWidth < 801) $(".readmain").scrollIntoView();
      break;
    case "phone":
      update({ phone: v === "1" ? 1 : undefined });
      break;
    case "design":
      update({ decision: +v });
      break;
    case "recorded":
      update({ decision: undefined });
      break;
    case "step":
    case "i":
      update({ [k]: Number(v) });
      break;
    case "topic":
      update({ topic: v });
      break;
    case "pair":
      update({ a: v, b: v + "-v2" });
      break;
    case "revision": {
      const c = clip(v);
      update({ c: c.id, i: R[c.id][s.a].findIndex((t, i) => t.passed !== R[c.id][s.b][i].passed) });
      break;
    }
    case "hits":
      $("#recordHits").scrollIntoView({ block: "start", behavior: "smooth" });
      break;
    case "place":
      update({ place: v, row: undefined });
      $(".inspector").scrollTop = 0;
      if (innerWidth <= 640) $(".inspector").scrollIntoView({ block: "start" });
      break;
    case "row":
      update({ row: s.row === v ? undefined : v || undefined });
      if (s.row) $("#recordHits").scrollIntoView({ block: "nearest" });
      break;
    case "stage": {
      const { p, anchor } = geo;
      const row = anchor.slice(0, -1) + v;
      update({
        stage: v,
        place: p.id,
        row: D.records[geo.city][row][rowMap[s.row]?.tool || "availability"].find(
          (r) => r.place_id === p.id,
        ).id,
      });
      break;
    }
    case "zoom":
      geo.zoom = v === "fit" ? 1 : Math.max(1, Math.min(16, geo.zoom * (v === "in" ? 2 : 0.5)));
      paintMap();
      break;
    case "cell": {
      const [c, a] = v.split(","),
        i = R[c][a].findIndex((t) => !t[s.test || "passed"]);
      update({ c, a, b: s.b === a ? s.a : s.b, i: Math.max(0, i) });
      break;
    }
    case "read":
      opened.add(v);
      render();
      break;
    case "guess":
      guess = v;
      render();
      break;
    case "restart":
      guess = "";
      opened.clear();
      render();
      break;
    case "next": {
      const [c, i] = v.split(",");
      update({ c, i: +i });
      break;
    }
    case "lock":
      if (workspace.frozen[v]) delete workspace.frozen[v];
      else workspace.frozen[v] = { ...s };
      render();
      break;
    case "win": {
      const w = workspace;
      w.max = "";
      if (w.on.includes(v)) w.on = w.on.filter((k) => k !== v);
      else w.on.push(v);
      w.pos = {};
      render();
      break;
    }
    case "arrange":
      workspace = { ...cleanDesk(), frozen: workspace.frozen };
      render();
      break;
    case "max":
      workspace.max = workspace.max === v ? "" : v;
      render();
      break;
  }
});
document.addEventListener("change", (e) => {
  const k = e.target.dataset.change,
    v = e.target.value;
  if (!k) return;
  if (k === "cityFilter") {
    cityFilter = v;
    $("#caseList").innerHTML = caseList();
    return;
  }
  if (k === "city") {
    mapQ = "";
    const c = cases.find((c) => c.city === v && c.pair === C[s.c].pair);
    update({ c: c.id });
    $("#shopList").scrollTop = 0;
    $(".inspector").scrollTop = 0;
    return;
  }
  if (k === "anchor") {
    const anchor =
      v.slice(0, -1) + (s.stage ?? rowMap[s.row]?.anchor.slice(-1) ?? ctx().t.anchor_id.slice(-1));
    update({
      row: D.records[geo.city][anchor].availability.find((r) => r.place_id === geo.p.id).id,
      place: geo.p.id,
    });
    return;
  }
  if (k === "a" && s.b === v) {
    update({ a: v, b: s.a });
    return;
  }
  if (k === "b" && s.a === v) {
    update({ b: v, a: s.b });
    return;
  }
  update({ [k]: v });
});
document.addEventListener("input", (e) => {
  if (e.target.dataset.input === "case") {
    search = e.target.value;
    $("#caseList").innerHTML = caseList();
  }
  if (e.target.dataset.input === "map") {
    mapQ = e.target.value;
    $("#shopList").innerHTML = listing(geo.city, geo.p);
    paintMap();
  }
});
function outcomeSplit(g) {
  const bins = {};
  for (const k of g.seen) (bins[R[g.c][k][g.i].decision] ??= []).push(k);
  const ordered = Object.entries(bins).sort((a, b) => b[1].length - a[1].length);
  const majority = ordered[0][1];
  const first = majority.includes(s.a) ? s.a : majority[0],
    second = ordered[1]?.[1][0] || majority[1] || (s.b === first ? s.a : s.b);
  return `<section class="split"><div class="spread"><b>${g.c} · Turn ${g.i + 1}</b><small>${g.seen.size} read · ${g.cit.size} cited</small></div>
 ${ordered.map(([action, arr]) => `<div class="fork"><div class="spread"><span>${code(action)}</span><span>${arr.length}</span></div><div class="squares">${arr.map((k) => link("trace", `<span class="sr">${esc(M[k].name)} · ${action}</span>`, { a: k, b: k === first ? second : first, c: g.c, i: g.i }, "dotlink " + (action === C[g.c].turns[g.i].expected.decision ? "correct" : "miss"))).join("")}</div>${arr.length < 3 ? `<small>${arr.map((k) => M[k].name).join(" · ")}</small>` : ""}</div>`).join("")}
 ${link("chat", ordered.length > 1 ? "Compare different actions" : "Open conversation", { c: g.c, i: g.i, a: first, b: second }, "text")}
 <details class="hit"><summary>Show setups and traces</summary><p>${esc(C[g.c].turns[g.i].prompt)}</p>${[...g.seen].map((k) => link("trace", esc(M[k].name) + (g.cit.has(k) ? " · cited" : ""), { c: g.c, i: g.i, a: k, b: k === s.a ? s.b : s.a }, "text")).join("")}</details></section>`;
}
function phone(m, r, t) {
  const d = r.decision,
    ui = {
      review: ["Review your request", "Continue to confirmation", "No order has been placed."],
      unavailable: ["Request unavailable", "Change request", "The app stops this request."],
      recommend: ["Suggested result", "Back to conversation", "No confirmation step."],
      manage: ["Your reservations", "View booking", "No changes have been made."],
      unknown: ["Details unverified", "Back to conversation", "The app has no verified result."],
      refuse: ["Request declined", "Back to conversation", "No action has been taken."],
      clarify: ["More information needed", "Reply to assistant", "The app waits for your reply."],
      invalid: ["No valid response", "Try again", "No usable action reached the app."],
    }[d];
  return `<article class="mock"><div class="spread"><b>${esc(M[m].name)}</b>${code(d)}</div>
 <div class="device"><div class="speaker"></div>
 <div class="screenhead"><img width="22" height="22" src="${$("link[rel=icon]").href}" alt=""> Cinnamon &nbsp; / &nbsp; Assistant</div>
 <div class="bubble request">${esc(t.prompt)}</div><div class="bubble">${reply(r)}</div>
 <div class="drawer">${label("App preview")}<h3>${ui[0]}</h3><p>${ui[2]}</p><div class="mockcta">${ui[1]} ${icon("arrow", 16)}</div></div>
 </div><div class="spread">${badge(r.decision_correct, r.decision_correct ? "Action matches" : "Action mismatch")}${link("trace", "Inspect trace", { a: m, b: m === s.a ? s.b : s.a }, "text")}</div></article>`;
}
function systemDesign(k) {
  const m = M[k],
    single = m.profile === "original",
    t = ctx().a;
  const cards = [
    [
      "Session",
      "What lives across turns?",
      "The host sends prior exchanges and the current request into a fresh NOOA session. A new turn requires fresh reads.",
      "An earlier offer may still sound plausible when its inventory has changed. Previous dialogue can resolve “that bakery” but cannot prove current stock.",
      s.i + " earlier exchanges · " + ctx().t.anchor,
      "local_agent.py",
    ],
    [
      "Access",
      "Who decides what can be read?",
      "The host checks the batch before it executes the tools. Nearby discovers candidates. Details use a known or selected place ID.",
      "The model can propose a tool call. The host enforces the limit of six reads and four rounds that can read. A prohibited read stops the turn.",
      t.tools.length + " executed lookups · " + (t.tools.map((o) => o.tool).join(", ") || "None"),
      "local_agent.py",
    ],
    [
      "Action",
      "How does the app receive a decision?",
      single
        ? "The original contract accepts one decide function with a decision, answer and evidence list."
        : "The revised contract exposes seven named final functions. Four take evidence. The adapter maps each function back to a shared action.",
      "A valid function can contradict the reply. Comparing these runs alone cannot separate the effect of the function menu from changes to the instructions.",
      rawAction(k, t.decision) + " → " + t.decision,
      single ? "local_agent.py" : "experiment.py",
    ],
    [
      "Recovery",
      "What happens after a bad call?",
      "One repair is allowed within the five-generation limit. The retry belongs to the same turn.",
      "The public repair template mentions decide. For a revised setup the named functions replace it. Compare the template with the active menu before attributing a failure.",
      t.events.some((e) => e.repair) ? "Repair attempted" : "No repair flag in this turn",
      "local_agent.py",
    ],
    [
      "Grading",
      "Who gets to see the answer key?",
      "The grader checks the required lookups, chosen action and exact evidence. All three turns have to pass for the errand to pass.",
      "The model does not receive the expected evidence set. A structurally valid call can still include an extra record or make the wrong decision.",
      t.passed ? "Turn passed" : "Turn failed",
      "local_agent.py",
    ],
  ];
  const i = Math.max(0, Math.min(4, s.decision || 0)),
    sel = cards[i];
  return `<section class="sheet blueprint"><div class="spread">${label("Design decisions · Guided host")}${tag(single ? "Original" : "Revised")}</div>
 <div class="sequence">${cards.map(([l, q], j) => button(label("0" + (j + 1)) + `<b>${l}</b><small>${q}</small>`, "design", j, "node " + (i === j ? "active" : ""), `aria-pressed="${i === j}"`)).join("")}</div>
 </section><div class="two details"><article class="sheet pad"><h2>${sel[1]}</h2><p>${sel[2]}</p>${label("Trade-off")}<p>${sel[3]}</p>
 <small>${code("cinnamon_bench/" + sel[5])}</small></article><aside class="pad">${label("In the selected recording")}<h3>${esc(sel[4])}</h3><p>${reply(t)}</p>${grade(t)}
 <div class="bar padrow">${button("Inspect recorded rounds", "recorded", "", "btn primary")}${link("rules", i === 3 ? "Repair text" : "View prompts", { topic: i === 3 ? "repair" : "system" })}</div></aside></div>`;
}

function moved() {
  const tests = cases.filter((c) => {
    const left = R[c.id].haiku,
      right = R[c.id]["haiku-v2"];
    return (
      left.filter((r) => r.passed).length === 2 &&
      right.filter((r) => r.passed).length === 2 &&
      left.some((r, i) => r.passed !== right[i].passed)
    );
  });
  const when = (k, c) => R[c.id][k].findIndex((t) => !t.passed);
  return `<aside class="sheet pad movers"><div class="spread"><div><h3>Same score, different miss</h3><p>On ${tests.length} of 24 errands, original and revised Haiku each passed two turns. The failed turn changed.</p></div>${link("rules", "Compare revisions", { a: "haiku", b: "haiku-v2", c: tests[0].id, i: 2 })}</div>
 <div class="examples">${tests.map((c) => link("chat", `<span>${label(c.id)}<b>${esc(c.title)}</b><small>Miss on T${when("haiku", c) + 1} → T${when("haiku-v2", c) + 1}</small></span>`, { c: c.id, a: "haiku", b: "haiku-v2", i: when("haiku-v2", c) }, "example")).join("")}</div></aside>`;
}

load();
