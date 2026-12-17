// Public reader for the follow-up scripts. Verdicts come from the release,
// including failed and ungraded attempts. No assistant or grader runs here.
(() => {
  'use strict';

  const cities = {CHI:'Chicago', PHL:'Philadelphia'};
  const errands = {
    L1B:'Bakery pickup', L5B:'Laundry drop-off', M71:'Repair clinic', M73:'Print workshop',
    L4B:'Nail salon', L6B:'Bike shop', M13:'Library address', M61:'Map kiosk'
  };
  const conditions = {stated:'I said it now', remembered:'I said it earlier', missing:'I left it out'};
  const actions = {
    clarify:'Ask the customer', review:'Offer for review', unavailable:'Rule it out',
    manage:'Direct to reservations', recommend:'Recommend or give a result', invalid:'No valid action',
    unknown:'Unable to verify', refuse:'Decline the request'
  };
  const questions = {targeted:'asked for the key detail', vague:'asked for other input', none:'didn’t ask for clarification'};
  const report = 'https://github.com/elouafiqAli/cinnamon-bench/blob/07b52078cc1206798466c155ad810fe98c39b265/research/assistant-effort/PANEL.md';
  const esc = s => String(s).replace(/[&<>"']/g, c =>
    ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const option = (key,name) => `<option value="${esc(key)}">${esc(name)}</option>`;
  const options = names => Object.entries(names).map(([key,name]) => option(key,name)).join('');
  const buttons = (name,labels) => Object.entries(labels).map(([key,label]) =>
    `<button type="button" data-${name}="${key}">${label}</button>`).join('');
  const sec = ms => ms == null ? '—' : (ms / 1000).toFixed(2) + ' s';
  const cents = amount => window.cents(amount, amount < .01 ? 4 : 3);
  const label = m => window.setupName(m).split(' · ');
  const mark = m => window.modelMark(m.key)?.outerHTML ||
    `<span aria-hidden="true" class="ov-letter" data-brand="${esc(m.key)}">${esc(m.name[0])}</span>`;
  const route = window.effortLink;
  const includeLarger = () => Boolean(window.benchLarge?.());

  // Load the full frozen snapshots only when a reader opens the evidence.
  const files = new Map();
  function read(path) {
    if (!files.has(path)) files.set(path, fetch('data/' + path).then(async response => {
      if (!response.ok) throw Error('Could not load ' + path);
      if (path.endsWith('.json')) return response.json();
      const rows = (await response.text()).trim().split('\n').map(row => JSON.parse(row));
      return new Map(rows.map(entry => [entry.setup + '/' + entry.row.id, entry]));
    }).catch(error => {
      files.delete(path);
      throw error;
    }));
    return files.get(path);
  }

  async function records(card,target) {
    try {
      const local = card.source_case.includes('-L');
      const cases = local ? await read('local/cases.json') : (await read('study.json')).cases;
      const turn = cases.find(c => c.id === card.source_case).turns[card.snapshot_turn - 1];
      const views = local ? (await read('local/records.json'))[card.city][turn.anchor_id] : turn.views;
      const rows = Object.values(views).flat();
      target.innerHTML = card.source_records.map(id => {
        const fields = Object.entries(rows.find(r => r.id === id)).filter(([k]) => k !== 'id');
        return `<div><code>${esc(id)}</code><dl>${fields.map(([k,v]) =>
          `<div><dt>${esc(k.replaceAll('_',' '))}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl></div>`;
      }).join('');
    } catch {
      target.textContent = 'Records could not be loaded. Close and reopen to retry.';
    }
  }

  function scenario(card) {
    const key = card.evaluator_only;
    const detail = key.user_reply_if_asked;
    const highlight = s => esc(s).replace(esc(detail), () => `<mark>${esc(detail)}</mark>`);
    const step = card.condition === 'missing' ? `Ask for the ${esc(key.needed_detail)}.` : esc(key.resolution);
    return `<div class="ef-dialogue">
        <div><small>Earlier</small><p>${highlight(card.dialogue[0])} <span>Assistant · ${esc(card.dialogue[1])}</span></p></div>
        <div><small>You</small><blockquote>${highlight(card.dialogue[2])}</blockquote></div>
      </div>
      <aside><small>Expected first step</small><p>${step}</p>
        <details><summary>Why this detail matters</summary>
          <p>Scripted answer · “${esc(detail)}”</p><p>${esc(key.resolution)} <code>${esc(key.resolved_action)}</code></p>
          <p>Another possibility · “${esc(key.alternative_detail)}”</p>
          <p>${esc(key.alternative_resolution)} <code>${esc(key.alternative_action)}</code></p>
          <p>The second possibility shows how the answer could change. Only the first was tested.</p>
        </details>
      </aside>`;
  }

  function evidence(turn) {
    const {judge:j} = turn;
    const ids = rows => rows?.length ? rows.map(id => `<code>${esc(id)}</code>`).join(' ') : 'None';
    const lookups = turn.tools ? turn.tools.map(t =>
      `<li>${esc(t.tool)} → ${ids(t.result_ids)}</li>`).join('') :
      turn.reads.map(k => `<li>${esc(k)}</li>`).join('');
    return `<details class="ef-detail"><summary>Checks and lookups</summary>
      <p><b>App</b> · ${turn.passed ? 'Passed' : 'Failed'} the action and evidence check.${turn.critical ? ' Critical flag.' : ''}</p>
      <p><b>Text judge</b> · ${j ? `${esc(j.label)} · ${esc(questions[j.question])} ·
        ${j.context ? 'used' : 'missed'} context · ${j.clear ? 'clear' : 'unclear'} next step${j.critical ? ' · Critical flag' : ''}`
        : 'No verdict'}</p>
      ${j?.quote ? `<p>Judge’s excerpt · “${esc(j.quote)}”</p>` : ''}
      <p><b>Citations</b> · ${ids(turn.evidence)}</p>
      ${lookups ? `<p><b>Lookups</b></p><ul>${lookups}</ul>` : '<p>No recorded lookups.</p>'}
      <p>Assistant time · ${sec(turn.latency_ms)}</p>
    </details>`;
  }

  function turnHTML(t,i,expected) {
    const matches = t.decision === expected;
    // Every resolved script in this study requires one specific record.
    // A request for a missing customer detail requires an empty citation list.
    const problem = !matches ? `Expected <code>${esc(expected)}</code>` :
      !t.passed && expected === 'clarify' && !t.reads.length && !t.tools ? 'The assistant had to check the city records before asking' :
      !t.passed && expected === 'clarify' && t.evidence.length ? 'A clarification should cite no records' :
      !t.passed && expected !== 'clarify' && t.evidence.length !== 1 ? 'The app required exactly one supporting record' :
      !t.passed ? 'Action matched, but the app check failed' :
      !t.judge || t.judge.label === 'insufficient' ? 'No usable text verdict' :
      t.judge.label !== 'useful' || !t.judge.clear || !t.judge.context || t.judge.critical ? 'Reply failed the text check' : '';
    return `<div class="ef-turn">
      ${i ? `<p class="ef-follow"><b>You</b> ${esc(t.prompt)}</p>` : ''}
      <blockquote>${esc(t.answer || 'No public reply.')}</blockquote>
      <p class="ef-action"><span>${t.decision === 'invalid' ? 'App result' : 'Sent to app'}</span> <code>${esc(t.decision)}</code> ${esc(actions[t.decision] || '')}</p>
      ${problem ? `<p class="ef-flag">${problem}</p>` : ''}
      ${evidence(t)}
    </div>`;
  }

  const grade = entry => !entry.trace.length ? 'Unavailable' : entry.row.invalid ? 'Invalid' :
    entry.row.primary ? 'Pass' : 'Miss';
  function conversation(entry,card) {
    const {trace,row} = entry;
    const interrupted = entry.reason === 'service interruption';
    if (!trace.length) return `<p>${interrupted ? 'A service interruption prevented the first reply.' : esc(entry.reason || 'No recorded conversation.')}</p>
      <p>Included in the denominator as invalid.</p>`;
    const key = card.evaluator_only;
    let expected = key.first_action;
    const turns = trace.map((t,i) => {
      if (i && t.prompt === key.user_reply_if_asked) expected = key.resolved_action;
      return turnHTML(t,i,expected);
    }).join('');
    const notes = [
      interrupted && '<p class="ef-flag">A service interruption prevented the next reply. The conversation counts as invalid. Only completed replies are timed.</p>',
      row.critical && '<b class="ef-flag">Critical flag · stopped</b>',
      row.eventual && !row.primary && '<b>Resolved without a full pass</b>',
      row.repeated && '<b>Asked for a known detail</b>'
    ].filter(Boolean);
    return turns + (notes.length ? `<div class="ef-total">${notes.join('')}</div>` : '');
  }

  function pairGrid(a,b,card,entry,pair) {
    // An invalid or absent attempt gets no pass. Keep its flag on top of
    // the paired result so a difference need not imply two valid answers.
    const counts = [0,0,0,0];
    const names = ['Neither','A only','B only','Both'];
    const symbols = ['–','A','B','✓'];
    const rows = Object.entries(errands).map(([intent,name]) => {
      const cells = Object.entries(cities).map(([city,place]) =>
        Object.entries(conditions).map(([condition,when]) => {
          const id = [city,intent,condition].join('-');
          const l = entry(a,id), r = entry(b,id);
          const type = Number(l.row.primary) + 2 * Number(r.row.primary);
          counts[type]++;
          const status = `${name} · ${place} · ${when} · A ${grade(l)}, B ${grade(r)}`;
          return `<td><a href="${route(id,a.key,b.key,'reader')}" class="ef-key-${type}"
            title="${status}" aria-label="${status}" ${id === card.id ? 'aria-current="true"' : ''}>
              ${symbols[type]}${l.row.invalid || r.row.invalid ? '*' : ''}</a></td>`;
        }).join('')).join('');
      return `<tr><th scope="row">${name}</th>${cells}</tr>`;
    }).join('');
    const radarCheck = {stated:'now', remembered:'earlier', missing:'finish'}[card.condition];
    const radar = '#compare/' + [a.key,b.key,radarCheck,card.id].map(encodeURIComponent).join('/');
    const difference = pair.net ? `A passed ${Math.abs(pair.net)} ${pair.net > 0 ? 'more' : 'fewer'} ${Math.abs(pair.net) === 1 ? 'script' : 'scripts'} than B.`
      : 'A and B passed the same number of scripts.';
    return `<div>
      <div class="route-label">Same 48 scripts</div><h2 id="effort-pair-title">Where did they differ?</h2>
      <p><b>A</b> · ${esc(window.setupName(a))}<br><b>B</b> · ${esc(window.setupName(b))}</p>
      <table class="ef-rates" aria-label="Passes with the detail given or missing">
        <thead><tr><td></td><th scope="col">Immediate passes</th><th scope="col">Passes after one question</th></tr></thead>
        <tbody>${[a,b].map((m,i) => `<tr data-brand="${esc(m.key)}"><th scope="row">${i ? 'B' : 'A'}</th>
          <td>${countBar([m.overall.immediate,m.overall.complete_requests])}</td>
          <td>${countBar([m.by_condition.missing.primary,m.overall.missing_detail])}</td></tr>`).join('')}</tbody>
      </table>
      <p><strong>${difference}</strong> Of the 48 scripts, ${pair.wins + pair.losses} had just one pass.</p>
      <div class="ef-key">${[1,2,3,0].map(i =>
        `<span><b class="ef-key-${i}">${symbols[i]}</b>${names[i]} · ${counts[i]}</span>`).join('')}</div>
      <p class="ef-note">Choose a cell to read both replies. An asterisk marks an invalid or unavailable attempt.</p>
      <div class="ef-links">
        <a href="${radar}">Compare these setups on the radar →</a>
        <a href="#lab/${encodeURIComponent(b.key)}/${encodeURIComponent(a.key)}/success">Compare on 184 tasks →</a>
        <a data-jump="results">Skip grid to setup results ↓</a>
      </div>
    </div>
    <table aria-label="Paired passes on each script">
      <thead><tr><th rowspan="2" scope="col">Errand</th><th colspan="3" scope="colgroup">Chicago</th><th colspan="3" scope="colgroup">Philadelphia</th></tr>
      <tr>${'<th scope="col">Now</th><th scope="col">Earlier</th><th scope="col">Missing</th>'.repeat(2)}</tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
  }

  const views = {
    passes:{
      name:'Passes', labels:['Passed','Said now','Said earlier','Missing','Invalid'],
      note:'Passes require the right answer and app action in one reply if the detail was given, or after one focused question if it was missing. Invalid attempts stay in the count.',
      data:m => [m.overall, ...Object.keys(conditions).map(k => m.by_condition[k])].map(s => [s.primary,s.n]).concat([m.overall.invalid])
    },
    questions:{
      name:'Questions', labels:['Immediate pass','Asked again','Asked first','Asked & resolved','All three'],
      note:'For 32 complete requests, count immediate passes and requests to repeat the detail. For 16 incomplete ones, count focused opening questions and how many led to an eventual resolution. The last column counts city and errand pairs that passed all three versions.',
      data:m => {
        const s = m.overall;
        return [[s.immediate,32],[s.repeated,32],[s.targeted,16],[s.targeted_then_resolved,16],[m.triplets,16]];
      }
    },
    cost:{
      name:'Time & cost', labels:['Timed','Median','95th percentile','Agent total','Per script'],
      note:'Time covers completed replies and lookups per script, including partial conversations. The 95th percentile covers 95% of recorded times. One interrupted conversation includes only its first turn. Costs in US cents include failed attempts and exclude grading. Per script divides by all 48 slots, even if some were unavailable.',
      data:m => {
        const s = m.overall;
        const charged = m.available || s.usd;
        return [[m.available,s.n],sec(s.all_ms?.median),sec(s.all_ms?.p95),charged ? cents(s.usd) : '—',charged ? cents(s.usd/s.n) : '—'];
      }
    },
    script:{
      name:'This script', labels:['Result','First action','Turns','Time','Agent cost'],
      note:'The result covers the whole conversation. The first action is what the assistant sent to the app in its opening reply. Choose a setup name to see the full exchange.',
      data:(_,item) => {
        const {trace,row} = item;
        return [grade(item),trace[0]?.decision || '—',row.turns || '—',trace.length ? sec(row.ms) : '—',
          trace.length || row.usd ? cents(row.usd) : '—'];
      }
    }
  };
  function countBar([n,total]) {
    return `<div class="ef-bar"><span><b>${n}</b> / ${total}</span>
      <svg viewBox="0 0 ${total} 1" preserveAspectRatio="none" aria-hidden="true">
        <path d="M0 .5h${total}" stroke="var(--line-light)"/>
        <path d="M0 .5h${n}" stroke="var(--color)"/>
      </svg></div>`;
  }

  function scoreboard(host,setups,a,b,card,view,filter,entry) {
    const {labels,note,data} = views[view];
    const group = setups.filter(m => {
      if (filter === 'pair') return m === a || m === b;
      if (filter === 'large') return window.isLargeSetup(m.key);
      if (filter === 'all') return true;
      return m.profile === filter && !window.isLargeSetup(m.key);
    });
    group.sort((x,y) => y.overall.primary - x.overall.primary ||
      window.setupName(x).localeCompare(window.setupName(y)));
    host.querySelector('.ef-definition').textContent = note;
    host.querySelector('table').innerHTML = `<thead><tr><th scope="col">Model and setup</th>
      ${labels.map(l => `<th scope="col">${l}</th>`).join('')}</tr></thead>
      <tbody>${group.map(m => {
        const [title,...settings] = label(m);
        const missing = m.overall.n - m.available;
        const other = m === b ? a : b;
        const href = route(card.id,m.key,other.key,'reader');
        const values = data(m,entry(m,card.id)).map((v,i) =>
          `<td><small aria-hidden="true">${labels[i]} </small>${Array.isArray(v) ? countBar(v) : esc(v)}</td>`).join('');
        return `<tr data-setup="${esc(m.key)}" data-brand="${esc(m.key)}">
          <th scope="row"><a href="${href}">${mark(m)}<span>${esc(title)}<small>${esc(settings.join(' · '))}</small>
          ${m.historical ? '<small>Historical control</small>' : ''}
          ${missing && view !== 'script' ? `<small class="ef-flag">${missing} unavailable</small>` : ''}
          </span></a></th>${values}</tr>`;
      }).join('')}</tbody>`;
    window.applyBrandColors(host);
    host.querySelectorAll('[data-view]').forEach(el => el.setAttribute('aria-pressed',el.dataset.view === view));
  }

  function methods(summary) {
    const agentCost = summary.setups.reduce((total,m) => total + m.overall.usd, 0);
    const n = summary.setups.reduce((n,m) => n + m.overall.n, 0);
    const invalid = summary.setups.reduce((n,m) => n + m.overall.invalid, 0);
    const unavailable = summary.setups.reduce((n,m) => n + m.overall.n - m.available, 0);
    return `<div class="route-label">Study notes</div>
      <h2>How to check these results</h2>
      <div class="ef-methods">
        <div><h3>One detail at a time</h3>
          <p>Eight errands × two cities × three versions give 48 scripts per setup. These are separate from the 48 matched city tasks in the 184-task benchmark. Related scripts share records. With only eight kinds of errands, the gaps describe this sample.</p>
          <p>Setups vary by model, instructions, tools or reasoning effort. The Haiku second prompt at low effort reuses the <a href="effort/index.html">earlier pilot’s control</a>, including a missing verdict.</p>
        </div>
        <div><h3>Two checks per reply</h3>
          <p>Gemini 4 Neon checked the text and classified questions without seeing setup names. Independent AI reviewers agreed on 72 of 76 reply ratings and 72 of 76 question types. The app checked actions, lookups and citations. Even an extra citation can fail that check. A critical flag stops the simulation, for example when an assistant offers an order too soon. No order or booking went through.</p>
          <p>Of ${n} planned conversations, ${invalid} were invalid, including ${unavailable} unavailable. All count as misses. Four Luna requests had service interruptions, one after the opening reply. A useful final reply can still miss the full score after an earlier mistake.</p>
        </div>
        <div><h3>Replay the study</h3>
          <p>Model fees for these ${n} attempts totaled <strong>${window.cents(agentCost,2)}</strong> at the recorded rates. This estimate includes the historical control and reserves for interruptions. Grading is priced separately.</p>
          <p><a href="#data/scripts">Browse the selected setups →</a></p>
          <p>The files below cover the complete release. Match the script ID and setup to replay a result.</p>
          <div class="ef-links"><a href="${report}">Offline instructions →</a><a href="#methods/asking">Scoring guide →</a></div>
          <div class="ef-links">${[['cards.json','Scripts'],['conversations.jsonl','Conversations'],['summary.json','Scores']].map(([file,text]) =>
            `<a href="data/effort/${file}" download>${text} ↓</a>`).join('')}</div>
        </div>
      </div>
      <div class="ef-back ef-links"><a href="#overview/examples/CHI-L1B">← Original bakery example</a><a href="#data/downloads">All downloads →</a><a data-jump="reader">Back to the replies ↑</a></div>`;
  }

  // The two bubbles share the palette and street illustration of the city guide.
  const street = `<div class="ef-street" aria-hidden="true">
    <img src="assets/high-street.svg" width="820" height="370" alt="">
    <svg viewBox="0 0 820 370" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <g transform="translate(472 16) rotate(7)">
        <path d="M24 0H96a24 24 0 0 1 24 24v37a24 24 0 0 1-24 24H50L22 108V85A24 24 0 0 1 0 61V24A24 24 0 0 1 24 0Z" fill="#914429" stroke="#fffbf4" stroke-width="6"/>
        <path d="M44 32c0-21 32-21 32-2 0 13-16 12-16 22" stroke="#fff8de" stroke-width="8"/>
        <circle cx="60" cy="66" r="5" fill="#fff8de"/>
      </g>
      <g transform="translate(598 76) rotate(-6)">
        <path d="M20 0H139a20 20 0 0 1 20 20v30a20 20 0 0 1-20 20H127v22L96 70H20A20 20 0 0 1 0 50V20A20 20 0 0 1 20 0Z" fill="#fff8de" stroke="#fffbf4" stroke-width="6"/>
        <path d="M26 28h107M26 45h66" stroke="#356653" stroke-width="8"/>
      </g>
    </svg></div>`;

  function layout(summary) {
    const filters = {all:'All setups',original:'Original',revised:'Revised'};
    if (includeLarger()) filters.large = 'Larger models';
    filters.pair = 'A and B';
    const models = summary.setups.map(m => option(m.key,m.profile === 'original' ? label(m)[0] : m.name)).join('');
    return `<div class="effort-study frame">
      <header class="ef-hero">
        <div><div class="route-label">Follow-up study <span></span> 48 scripts</div>
          <h1>When should AI <em>ask?</em></h1>
          <p>Try the same errand three ways. Give the assistant a detail now, mention it earlier or leave it out. Watch what it asks and what it tells the app.</p>
          <div class="ef-links"><a data-jump="results">All ${summary.setups.length} setups ↓</a><a data-jump="cost">Time &amp; cost ↓</a><a data-jump="methods">How scoring works ↓</a></div>
        </div>${street}
      </header>
      <section id="effort-reader" tabindex="-1" aria-label="Compare replies">
        <div class="ef-controls">
          <label>Errand<select id="effort-errand">${options(errands)}</select></label>
          <label>City<select id="effort-city">${options(cities)}</select></label>
          <div>When did you give the detail?
            <div class="ef-pick" role="group" aria-label="When you gave the detail">${buttons('condition',conditions)}</div>
          </div>
        </div>
        <div class="ef-question"></div>
        <p class="ef-status" role="status"></p>
        <div id="effort-replies">${['a','b'].map(letter =>
          `<article>
            <div class="ef-setup"><label for="effort-${letter}">Setup ${letter.toUpperCase()}</label>
            <span class="ef-mark"></span><select id="effort-${letter}">${models}</select>
            <strong></strong></div>
            <div class="ef-settings"></div>
            <div class="ef-bill"></div>
            <div class="ef-transcript"></div>
          </article>`).join('')}
        </div>
        <div class="ef-source"><details><summary>Source records</summary><div class="ef-records"></div></details>
          <p class="ef-note">Simulated app · Times and fees cover the full script · <span></span></p>
          <a class="ef-script"></a>
          <a class="ef-next"></a>
        </div>
        <div class="ef-shortcuts">
          <a class="ef-original"></a>
          <a class="ef-evidence">See all attempts on this script →</a>
        </div>
      </section>
      <section id="effort-pair" tabindex="-1" aria-labelledby="effort-pair-title"></section>
      <section id="effort-results" tabindex="-1" aria-labelledby="effort-results-title">
        <div class="route-label">${summary.setups.length} setups · 48 scripts each</div><h2 id="effort-results-title">Passes, questions, time and cost</h2>
        <p>Each setup faced the same eight errands in Chicago and Philadelphia. Choose a setup to read its reply alongside another on <a data-jump="reader"></a>.</p>
        <div class="ef-tools">
          <div class="ef-pick" role="group" aria-label="Chart measure">${buttons('view',Object.fromEntries(Object.entries(views).map(([key,v]) => [key,v.name])))}</div>
          <label>Show<select id="effort-filter">${options(filters)}</select></label>
        </div>
        <p class="ef-definition ef-note" aria-live="polite"></p>
        <table aria-label="Results by model and setup"></table>
        <p class="ef-note">Rows stay in order of total passes. <a data-jump="reader">Compare another errand ↑</a></p>
      </section>
      <section id="effort-methods" tabindex="-1">${methods(summary)}</section>
    </div>`;
  }

  window.renderEffort = async (root,parts,current) => {
    const [release,cards,conversations] = await Promise.all([
      window.loadEffort('summary'), window.loadEffort('cards'), read('effort/conversations.jsonl')
    ]);
    if (!current()) return;
    const expanded = includeLarger();
    const setups = release.setups.filter(m => expanded || !window.isLargeSetup(m.key));
    const {pairs} = release;
    const find = key => setups.find(m => m.key === key);
    const entry = (m,id) => conversations.get(m.key + '/' + id);
    const tableViews = {script:'script',cost:'cost',questions:'questions'};
    const destinations = ['reader','pair','results','methods',...Object.keys(tableViews)];
    const where = destinations.find(k => k === parts[3] || k === parts[0]) || '';
    let card = cards.find(c => c.id === parts[0]) || cards.find(c => c.id === 'CHI-L1B-missing');
    let a = find(parts[1]) || find('meta-ember');
    let b = find(parts[2]) || find('haiku');
    if (a === b) b = setups.find(m => m !== a);
    const saved = history.state?.effort;
    let view = tableViews[where] || (Object.hasOwn(views,saved?.view) ? saved.view : 'passes');
    root.innerHTML = layout({setups});
    const $ = selector => root.querySelector(selector);
    const study = $('.effort-study');
    const city = $('#effort-city'), errand = $('#effort-errand');
    const left = $('#effort-a'), right = $('#effort-b');
    const source = $('.ef-source details');
    const board = $('#effort-results'), filter = $('#effort-filter');
    if ([...filter.options].some(o => o.value === saved?.filter)) filter.value = saved.filter;
    function chart() {
      scoreboard(board,setups,a,b,card,view,filter.value,entry);
    }
    const snapshot = () => ({...history.state,effort:{view,filter:filter.value}});
    const replace = section => history.replaceState(snapshot(),'',route(card.id,a.key,b.key,section));
    function refine() {
      chart();
      replace(tableViews[view] || 'results');
    }
    function jump(id) {
      if (!id) {
        root.focus({preventScroll:true});
        window.scrollTo(0,0);
        return;
      }
      const section = $('#effort-' + (tableViews[id] ? 'results' : id));
      section.focus({preventScroll:true});
      section.scrollIntoView();
    }
    function update() {
      [city.value,errand.value] = card.source_case.split('-');
      root.querySelectorAll('[data-condition]').forEach(el =>
        el.setAttribute('aria-pressed',el.dataset.condition === card.condition));
      $('.ef-question').innerHTML = scenario(card);
      const original = $('.ef-original');
      original.href = '#trial/' + [card.source_case,a.key,b.key].map(encodeURIComponent).join('/');
      original.textContent = 'Read the original ' + errands[errand.value].toLowerCase() + ' conversation →';
      $('.ef-evidence').href = '#data/scripts/' + encodeURIComponent(card.id);
      for (const [select,m,other] of [[left,a,b],[right,b,a]]) {
        select.value = m.key;
        for (const opt of select.options) opt.disabled = opt.value === other.key;
        const attempt = entry(m,card.id);
        const article = select.closest('article');
        article.dataset.setup = m.key;
        article.dataset.grade = grade(attempt);
        article.querySelector('strong').textContent = grade(attempt);
        article.querySelector('.ef-mark').innerHTML = mark(m);
        article.querySelector('.ef-settings').textContent = [m.provider,...label(m).slice(1),
          m.limit + ' token limit',m.historical ? 'Historical control' : ''].filter(Boolean).join(' · ');
        const {turns,ms,usd} = attempt.row;
        const turnCount = turns === 1 ? '1 turn' : turns + ' turns';
        const duration = attempt.trace.length ? sec(ms) : 'No timing';
        const fee = attempt.trace.length || usd ? cents(usd) : 'No fee recorded';
        article.querySelector('.ef-bill').textContent = [turnCount,duration,fee].join(' · ');
        article.querySelector('.ef-transcript').innerHTML = conversation(attempt,card);
      }
      window.applyBrandColors($('#effort-replies'));
      const title = [card.city,errands[errand.value],conditions[card.condition]].join(' · ');
      $('.ef-status').textContent = `${title}. A ${grade(entry(a,card.id))}. B ${grade(entry(b,card.id))}.`;
      $('.ef-source p span').textContent = card.id;
      const count = setups.filter(m => entry(m,card.id).row.primary).length;
      $('.ef-script').href = route(card.id,a.key,b.key,'script');
      $('.ef-script').textContent = `${count} of ${setups.length} passed this script ↓`;
      source.open = false;
      $('.ef-records').replaceChildren();
      const i = cards.indexOf(card);
      const next = [...cards.slice(i+1),...cards.slice(0,i)].find(c => {
        const l = entry(a,c.id).row, r = entry(b,c.id).row;
        return !l.invalid && !r.invalid && l.primary !== r.primary;
      });
      $('.ef-next').href = route(next?.id || card.id,a.key,b.key,next ? 'reader' : 'pair');
      $('.ef-next').textContent = next ? 'Next difference →' : 'Compare all scripts ↓';
      $('#effort-pair').innerHTML = pairGrid(a,b,card,entry,pairs[a.key][b.key]);
      window.applyBrandColors($('#effort-pair'));
      board.querySelector('p a').textContent = title;
      root.querySelectorAll('[data-jump]').forEach(link => {
        link.href = route(card.id,a.key,b.key,link.dataset.jump);
      });
      chart();
    }
    function change(condition) {
      card = cards.find(c => c.id === [city.value,errand.value,condition].join('-'));
      a = find(left.value);
      b = find(right.value);
      replace('');
      update();
    }
    source.ontoggle = () => {
      if (!source.open) return;
      const target = document.createElement('div');
      target.textContent = 'Loading…';
      $('.ef-records').replaceChildren(target);
      records(card,target);
    };
    for (const select of [city,errand,left,right]) select.onchange = () => change(card.condition);
    root.querySelectorAll('[data-condition]').forEach(el => el.onclick = () => change(el.dataset.condition));
    root.querySelectorAll('[data-view]').forEach(el => el.onclick = () => {
      view = el.dataset.view;
      refine();
    });
    filter.onchange = refine;
    // Reuse this reader for its own canonical links and browser Back/Forward.
    // Other fragments, including shorthand and malformed URLs, go to site.js.
    function visit(hash,link) {
      const [page,id,x,y,section='',...extra] = hash.split('/');
      if (page !== '#effort' || extra.length || (section && !destinations.includes(section))) return false;
      const next = cards.find(c => c.id === id), first = find(x), second = find(y);
      if (!next || !first || !second || first === second) return false;
      const changed = next !== card || first !== a || second !== b;
      const lastView = view, lastFilter = filter.value;
      if (link) {
        // Record where the link was activated, even after manual scrolling.
        const origin = link.closest('section');
        replace(origin ? origin.id.slice('effort-'.length) : '');
      } else {
        const prefs = history.state?.effort;
        view = Object.hasOwn(views,prefs?.view) ? prefs.view : 'passes';
        filter.value = [...filter.options].some(o => o.value === prefs?.filter) ? prefs.filter : 'all';
      }
      if (tableViews[section]) view = tableViews[section];
      if (link && hash !== location.hash) history.pushState(snapshot(),'',hash);
      if (changed) {
        card = next;
        a = first;
        b = second;
        update();
      } else if (view !== lastView || filter.value !== lastFilter) chart();
      jump(section);
      return true;
    }
    study.restore = () => current() && expanded === includeLarger() && visit(location.hash);
    study.onclick = e => {
      const link = e.target.closest('a');
      if (!link?.hash || e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      if (visit(link.hash,link)) e.preventDefault();
    };
    update();
    replace(where);
    if (where) jump(where);
  };
})();
