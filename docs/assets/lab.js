(() => {
  'use strict';

  const docs = 'https://github.com/elouafiqAli/cinnamon-bench/blob/main/';
  const esc = value => String(value).replace(/[&<>"']/g, c => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  })[c]);
  const number = n => n == null ? '—' : n.toLocaleString('en-US', {maximumFractionDigits: 3});
  const percent = n => (n * 100).toFixed(1) + '%';
  const {cents, brandColor, isLargeSetup} = window;
  const seconds = n => (n / 1000).toFixed(3) + ' s';
  const comparisonPresets = [
    ['haiku','meta-ember','Haiku vs Ember'],
    ['meta-ember','ember-v2','Ember’s revision'],
    ['luna-off','luna-low','Luna’s reasoning'],
    ['tinker-mini','tinker-small','Inkling Mini vs Small'],
    ['haiku-high','luna','Fastest vs cheapest city setup']
  ];
  const sign = n => (n > 0 ? '+' : '') + String(n).replace('-', '−');
  const pass = r => r.passed && !r.review?.critical && r.turns.every(t => t.passed && !t.critical);
  const suites = {city:'City tasks', guided:'Guided errands'};
  const measures = {
    success: ['Tasks passed', percent, 'Higher is better. Every turn must pass the checks for actions, lookups and evidence.'],
    latency: ['Reply time', seconds, 'Shorter is faster. The bar shows the median including lookups. At least 95% of replies arrived by the p95 time.'],
    cost: ['Cost per task', cents, 'Average cost per conversation in US cents at list prices, including failed tasks.'],
    request: ['Cost per request', cents, 'Average cost per API request in US cents at list prices. Answering one question can take several requests.'],
    value: ['Passes per 1¢', number, 'Tasks passed divided by the total list cost in US cents, including failed tasks.']
  };
  const route = (id,a,b) => '#trial/' + [id,a,b].map(encodeURIComponent).join('/');
  const labels = {
    'haiku-v2':'Claude Haiku 5.5', 'haiku-v3':'Claude Haiku 5.5', 'haiku-high':'Claude Haiku 5.5',
    'ember-v2':'Muse Ember 1.1', 'luna-off':'GPT-6 Luna', 'luna-low':'GPT-6 Luna',
    'terra-off':'GPT-6.1 Terra', 'terra-low':'GPT-6.1 Terra', sonnet:'Claude Sonnet 5.5',
    lightning:'Nemotron 3.5 Lightning'
  };
  const display = m => labels[m.key] || m.name;
  const name = m => esc(display(m));
  const profile = m => m.prompt === 'follow-up' ? 'Second prompt' : m.profile === 'original' ? 'Original' : 'Revised';
  const setup = m => `${profile(m)} · ${m.effort === 'none' ? 'reasoning off' : m.effort.toLowerCase() + ' effort'}`;
  const description = m => {
    if (m.prompt === 'follow-up') return `Haiku 5.5 · Second prompt · ${m.effort}`;
    if (m.key.startsWith('luna-')) return 'GPT-6 Luna · Revised · reasoning '+(m.effort==='none'?'off':m.effort);
    if (m.key.startsWith('terra-')) return `${display(m)} · reasoning ${m.effort === 'none' ? 'off' : 'low'}`;
    return `${display(m)} · ${profile(m)}`;
  };
  const logo = m => window.modelMark?.(m.key)?.outerHTML ||
    `<span aria-hidden="true" class="ov-letter model-mark" data-brand="${esc(m.key)}">${name(m)[0]}</span>`;

  // Never extrapolate a partial run. Keep its completed cases available to the reader.
  function summarize(cases, rows) {
    const records = new Map();
    for (const c of cases) {
      const r = rows.get(c.id);
      if (typeof r?.passed === 'boolean' && r.turns.length === c.turns.length) records.set(c.id, r);
    }
    const n = cases.length;
    if (!n || records.size !== n) return {records, n};
    const runs = [...records.values()];
    const passed = runs.filter(pass).length;
    const times = runs.flatMap(r => r.turns.map(t => t.latency_ms)).sort((a,b) => a-b);
    const count = times.length;
    const total = runs.reduce((s,r) => s + r.cost_usd, 0);
    return {
      records, n, passed, success:passed/n, cost:total/n, request:total/runs.reduce((s,r) => s + r.calls,0), value:total ? passed/(100*total) : null,
      latency:(times[Math.floor((count-1)/2)] + times[Math.floor(count/2)]) / 2,
      p95:times[Math.ceil(.95*count)-1]
    };
  }

  function prepare(study, local, lab) {
    const original = [...study.results, ...local.results];
    return lab.models.map(m => {
      const source = m.profile === 'original' ? original : lab.results;
      const rows = new Map(source.filter(r => r.model === m.key).map(r => [r.case_id,r]));
      return {...m, city:summarize(study.cases, rows), guided:summarize(local.cases, rows)};
    });
  }

  function ticket(before, after) {
    const count = r => r.passed == null ? '—' : `${r.passed}<small> / ${r.n}</small>`;
    return `<aside class="lab-ticket" aria-label="Changes to Haiku task success">
      <header>
        <svg aria-hidden="true" viewBox="0 0 36 36" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round">
          <rect x="6" y="3" width="24" height="24" rx="5"/><path d="M6 18h24M6 9h24m-12 0v9m-5-12h10M12 27l-5 6m17-6 5 6m-20-2h18"/>
          <circle cx="12" cy="22" r="1"/><circle cx="24" cy="22" r="1"/>
        </svg>
        <strong>Claude Haiku 5.5</strong><span>Tasks passed</span>
      </header>
      <table><thead><tr><th scope="col">Task set</th><th scope="col">Original</th><th scope="col">Revised</th><th scope="col">Change</th></tr></thead>
      <tbody>${Object.entries(suites).map(([s,label]) => {
        const a = before[s], b = after[s], delta = b.passed - a.passed;
        return `<tr><th scope="row">${label}</th><td>${count(a)}</td><td>${count(b)}</td>
          <td>${b.passed == null ? '—' : `<b class="${delta < 0 ? 'no' : 'yes'}">${sign(delta)}</b>`}</td></tr>`;
      }).join('')}</tbody></table>
      <div class="lab-perf"></div>
    </aside>`;
  }

  function revisions(before, after) {
    return `<section class="lab-hero">
      <div>
        <h2>Do new tools and instructions help?</h2>
        <p>Haiku told a customer the bakery had only one roll left. It still sent an order for two to the app for review.</p>
        <p>We split one tool into seven, one per action, and changed the instructions. Haiku flagged the shortage correctly on turn three. The errand still failed because Haiku had sent no valid decision on turn two.</p>
        <div class="actions"><a href="${route('CHI-L1B',before.key,after.key)}">Read both bakery replies →</a>
          <a href="#lab/${after.key}/${before.key}/success">Compare both setups →</a></div>
      </div>
      ${ticket(before,after)}
    </section>
    <section class="lab-reasoning">
      <h2>Is more reasoning worth the wait?</h2>
      <div class="lab-notes">
        <div>
          <h3>GPT-6 Luna</h3>
          <p>With reasoning off, Luna passed 104 city tasks and 18 errands. At low effort it passed 111 and 20. The median city reply took 4.80 seconds, up from 1.97.</p>
          <p>The grader also flagged more critical errors on city turns, 25 versus 21. We ran the tests at different times, so service load could account for some of the delay.</p>
          <p><a href="#lab/luna-low/luna-off/latency">Compare Luna’s replies →</a> · <a href="${docs}LUNA.md">Read the study →</a></p>
        </div>
        <div>
          <h3>Claude Haiku 5.5</h3>
          <p>We tried a second prompt that explains when to check a source again and how to tell a booking question from a request to change it.</p>
          <p>With that prompt and a limit of 512 output tokens, Haiku passed nine more city tasks at high effort than at low effort. It passed three fewer errands, even though <a href="#trial/CHI-L1B/haiku-v2/haiku-high">it got all three bakery turns right</a>.</p>
          <p><a href="#lab/haiku-high/haiku-v3/latency">Compare Haiku’s replies →</a></p>
        </div>
      </div>
    </section>`;
  }

  function controls(group, title, entries) {
    return `<div role="group" aria-label="${title}" class="switcher">${Object.entries(entries)
      .map(([k,[label]]) => `<button type="button" data-${group}="${k}">${label}</button>`).join('')}</div>`;
  }

  function chart(rows, reference, metric, target) {
    const format = measures[metric][1];
    const max = metric === 'success' ? 1 :
      Math.max(...rows.flatMap(m => Object.keys(suites).map(s => m[s][metric] ?? 0))) || 1;
    function bar(m,s) {
      const run = m[s], amount = run[metric];
      if (run.passed == null) {
        if (!run.records.size) return '<span class="lab-absent">No results</span>';
        const links = [...run.records.keys()].map(id =>
          `<a href="${route(id,m.key,'haiku')}">${esc(id)}</a>`).join(' ');
        return `<details class="lab-partial">
          <summary>${run.records.size} / ${run.n} complete · Cases</summary>
          <div>${links}</div>
        </details>`;
      }
      if (amount == null) return '—';
      const x = 100 * reference[s][metric] / max;
      const extra = metric === 'success' ? `${run.passed} / ${run.n}` :
        metric === 'latency' ? 'p95 ' + seconds(run.p95) : '';
      return `<div class="lab-result">
        <svg viewBox="0 0 100 18" aria-hidden="true" preserveAspectRatio="none">
          <rect y="3" width="100" height="12" rx="1.7" fill="var(--line-light)"/>
          <rect y="3" width="${100 * amount / max}" height="12" rx="1.7" fill="${brandColor(m.key)}"/>
          <path d="M${x} 0v18" stroke="var(--surface)" stroke-width="3.6" vector-effect="non-scaling-stroke"/>
          <path d="M${x} 0v18" stroke="var(--ink)" stroke-width="1.6" vector-effect="non-scaling-stroke"/>
        </svg><strong>${format(amount)}</strong>${extra ? `<small>${extra}</small>` : ''}
      </div>`;
    }
    return `<table class="lab-bars" data-chart="${metric}" aria-label="${measures[metric][0]} by configuration">
      <thead><tr><th scope="col">Model and setup</th>
        ${Object.entries(suites).map(([s,label]) => `<th scope="col">${label} · ${reference[s].n}</th>`).join('')}</tr></thead>
      <tbody>${rows.map(m => {
        const label = `${logo(m)}<span>${name(m)}</span>`;
        const compare = m.city.passed != null || m.guided.passed != null;
        return `<tr class="lab-${m.prompt === 'follow-up' ? 'tuned' : m.profile === 'original' ? 'original' : 'revised'}">
          <th scope="row">
            ${compare ? `<button type="button" data-compare="${esc(m.key)}" aria-label="Compare ${esc(description(m))}" aria-pressed="${m === target}">${label}</button>` : label}
            <small>${esc(setup(m))}</small>
          </th>
          ${Object.entries(suites).map(([s,title]) => `<td data-label="${title}">${bar(m,s)}</td>`).join('')}
        </tr>`;
      }).join('')}</tbody></table>`;
  }

  function pairs(cases, before, after) {
    const outcomes = [[],[],[],[]];
    for (const c of cases) {
      const a = before.records.get(c.id), b = after.records.get(c.id);
      const i = pass(b) ? (pass(a) ? 2 : 0) : (pass(a) ? 1 : 3);
      outcomes[i].push(c);
    }
    return outcomes;
  }

  function compare(host, suite, cases, from, to) {
    const label = suites[suite], a = from[suite], b = to[suite];
    const title = `<h3>${label}<small>${cases.length} tasks</small></h3>`;
    if (a.passed == null || b.passed == null) {
      host.innerHTML = title + '<p>Choose two setups that completed every task in this set.</p>';
      return;
    }
    const groups = pairs(cases,a,b);
    const outcomes = ['Only B', 'Only A', 'Both', 'Neither'];
    const figures = [
      ['Tasks passed', 'passed', number],
      ['Median reply', 'latency', seconds],
      ['Cost per task', 'cost', cents]
    ];
    const extras = [
      ['Slow replies (p95)', 'p95', seconds],
      ['Cost per request', 'request', cents],
      ['Passes per 1¢', 'value', number],
    ];

    function metricRow([title, key, format], withBars = false) {
      const max = key === 'passed' ? cases.length : Math.max(a[key], b[key]);
      function cell(m) {
        const value = m[suite][key];
        if (value == null) return '<td>—</td>';
        const ratio = max > 0 ? 100 * value / max : 0;
        const percentLabel = key === 'passed' ? `<small>${percent(m[suite].success)}</small>` : '';
        const bar = withBars ? `<svg aria-hidden="true" viewBox="0 0 100 5" preserveAspectRatio="none">
          <rect width="100" height="5" rx="2.5" fill="var(--line-light)"/>
          <rect width="${ratio}" height="5" rx="2.5" fill="${brandColor(m.key)}"/>
        </svg>` : '';
        return `<td>${percentLabel}<strong>${format(value)}</strong>${bar}</td>`;
      }
      return `<tr><th scope="row">${title}</th>${cell(from)}${cell(to)}</tr>`;
    }

    function difference() {
      const passed = b.passed-a.passed;
      const wins = passed === 0 ? 'Both passed the same number of tasks' :
        `B passed ${Math.abs(passed)} ${passed > 0 ? 'more' : 'fewer'} ${Math.abs(passed) === 1 ? 'task' : 'tasks'}`;
      const delta = key => {
        if (b[key] === a[key]) return 'the same';
        if (a[key] === 0) return 'more';
        const pct = 100 * Math.abs(b[key] / a[key] - 1);
        const amount = pct < 1 ? 'under 1%' : Math.round(pct) + '%';
        return `${amount} ${b[key] > a[key] ? 'more' : 'less'}`;
      };
      return `${wins}. B’s median reply took ${delta('latency')} time. Each task cost ${delta('cost')} on average.`;
    }
    // Lead with the two examples from this page when they belong to the selected group.
    const example = suite === 'city' ? 'T14' : 'CHI-L1B';
    for (const list of groups) {
      const i = list.findIndex(c => c.id === example);
      if (i > 0) list.unshift(...list.splice(i,1));
    }
    function column(letter,m) {
      const short = display(m).replace(/^(Claude |Muse |GPT-[\d.]+ |Nemotron [\d.]+ )/,'');
      const label = display(from) !== display(to) ? short :
        profile(from) !== profile(to) ? profile(m) : m.effort === 'none' ? 'Off' : m.effort + ' effort';
      return `<th scope="col" title="${esc(description(m))}">${logo(m)}${letter} · ${esc(label)}</th>`;
    }
    host.innerHTML = `${title}
      <table class="lab-metrics" aria-label="${label} for setups A and B">
        <thead><tr><th scope="col">Measure</th>${column('A',from)}${column('B',to)}</tr></thead>
        <tbody>${figures.map(row => metricRow(row,true)).join('')}</tbody>
      </table>
      <p class="lab-verdict" aria-live="polite">${difference()}</p>
      <details class="lab-extra" ${host.querySelector('.lab-extra')?.open ? 'open' : ''}>
        <summary>Slow replies, request fees and passes per 1¢</summary>
        <table class="lab-metrics" aria-label="${label} request details">
          <thead><tr><th scope="col">Measure</th>${column('A',from)}${column('B',to)}</tr></thead>
          <tbody>${extras.map(row => metricRow(row)).join('')}</tbody>
        </table>
        <p>95% of replies arrived within the p95 time. A task can take several API requests.</p>
      </details>
      <h4>Read the conversations</h4>
      <div class="lab-outcomes" role="group" aria-label="${label} outcomes">
        ${[1,0,2,3].map(i => `<button type="button" data-outcome="${i}" ${groups[i].length ? '' : 'disabled'}>
          <strong>${groups[i].length}</strong>${outcomes[i]}</button>`).join('')}
      </div>
      <div class="lab-cases">
        <div class="lab-pages">
          <small aria-live="polite"></small>
          <button type="button" aria-label="Previous ${label.toLowerCase()}">←</button>
          <button type="button" aria-label="Next ${label.toLowerCase()}">→</button>
        </div>
        <div class="lab-links"></div>
      </div>`;
    const buttons = host.querySelectorAll('[data-outcome]');
    const [previous,next] = host.querySelectorAll('.lab-pages button');
    const stateKey = [from.key,to.key].join('/');
    function select(i,start = 0) {
      const saved = history.state?.lab;
      const lab = saved?.key === stateKey ? saved : {key:stateKey};
      history.replaceState({...history.state,lab:{...lab,[suite]:{i,start}}},'');
      buttons.forEach(b => b.setAttribute('aria-pressed', i===Number(b.dataset.outcome)));
      const list = groups[i], end = Math.min(start + 3, list.length);
      previous.disabled = start === 0;
      next.disabled = end === list.length;
      previous.onclick = () => select(i,start-3);
      next.onclick = () => select(i,end);
      host.querySelector('.lab-pages small').textContent = `${outcomes[i]} · ${start+1}–${end} of ${list.length}`;
      host.querySelector('.lab-links').innerHTML = list.slice(start,end).map(c => {
        const firstDifference = c.turns.findIndex((_,j) => a.records.get(c.id).turns[j].passed !== b.records.get(c.id).turns[j].passed);
        const turn = firstDifference >= 0 ? firstDifference : Math.max(0,a.records.get(c.id).turns.findIndex(t => !t.passed));
        const city = c.id.startsWith('CHI-') ? 'Chicago' : c.id.startsWith('PHL-') ? 'Philadelphia' : c.id;
        return `<a href="${route(c.id,from.key,to.key)}" title="${esc(c.id)} · ${esc(c.turns[turn].prompt)}">
          <span>${esc(city)}<small>Turn ${turn+1}</small></span>
          <span>${esc(c.turns[turn].prompt)}</span>
          <span aria-hidden="true">→</span>
        </a>`;
      }).join('');
    }
    buttons.forEach(b => b.onclick = () => select(Number(b.dataset.outcome)));
    const saved = history.state?.lab;
    const previousSelection = saved?.key === stateKey && saved[suite];
    if (previousSelection && groups[previousSelection.i]?.[previousSelection.start]) {
      select(previousSelection.i, previousSelection.start);
    } else {
      select(groups.findIndex(list => list.length));
    }
  }

  function largeTable(models, reference) {
    // Prices and turn times come from the same records as the paired comparison.
    function row(m) {
      const label = m.key.startsWith('terra-') ? description(m) : display(m);
      const title = m === reference ? esc(label) :
        `<a href="#lab/${esc(m.key)}/${reference.key}/success" aria-label="Compare ${esc(label)} with revised Ember">${esc(label)}&nbsp;<span aria-hidden="true">→</span></a>`;
      return `<tr>
        <th scope="row"><div>${logo(m)}${title}</div></th>
        ${Object.entries(suites).map(([key,suite]) => {
          const r = m[key];
          return `<td data-label="${suite}"><strong>${r.passed ?? '—'}</strong> / ${r.n}</td>
            <td data-label="Median turn">${r.latency == null ? '—' : seconds(r.latency)}</td>
            <td data-label="Cost / task">${r.cost == null ? '—' : cents(r.cost)}</td>`;
        }).join('')}
      </tr>`;
    }
    return `<div class="lab-large">
      <table class="lab-large-table" aria-label="Larger models and revised Ember, with the same instructions">
        <thead><tr><th scope="col" rowspan="2">Model and setup</th>
          ${Object.values(suites).map(s => `<th scope="colgroup" colspan="3">${s}</th>`).join('')}
        </tr><tr>${Object.keys(suites).map(() => `<th scope="col">Passed</th><th scope="col">Median turn</th><th scope="col">Cost / task</th>`).join('')}</tr></thead>
        <tbody>${models.filter(m => isLargeSetup(m.key)).sort((a,b) => b.city.passed - a.city.passed).map(row).join('')}</tbody>
        <tfoot>${row(reference)}</tfoot>
      </table>
      <p>All six setups used the revised instructions. Costs include failed tasks at list prices. Choose a model to compare its answers with Ember’s.</p>
    </div>`;
  }

  function settings(models) {
    const rate = x => x == null ? '—' : cents(x, 1);
    const field = v => v == null ? 'Not set' : esc(v);
    return `<table class="lab-settings" aria-label="Model configuration and list prices">
      <thead><tr><th>Model and provider</th><th>Effort</th><th>Temperature</th><th>Max output</th><th>Tool choice</th><th>Input / cached / output</th></tr></thead>
      <tbody>${models.map(m => `<tr><th scope="row">${logo(m)}${name(m)} · ${esc(m.provider)}${m.prompt === 'follow-up' ? ' · Second prompt' : ''}<code>${esc(m.model_id)}</code></th>
        <td data-label="Effort">${field(m.effort)}</td><td data-label="Temperature">${field(m.temperature)}${m.seed == null ? '' : ' · seed ' + esc(m.seed)}</td>
        <td data-label="Max output">${field(m.limit)}</td><td data-label="Tool choice">${field(m.choice)}</td>
        <td data-label="Input / cached / output">${[m.input_rate,m.cached_rate,m.output_rate].map(rate).join(' / ')}</td>
      </tr>`).join('')}</tbody></table>`;
  }

  window.renderLab = (root, study, local, lab, parts = []) => {
    const expanded = window.benchLarge?.() === true;
    const models = prepare(study, local, lab).filter(m => expanded || !isLargeSetup(m.key));
    const original = models.find(m => m.key === 'haiku');
    const revised = models.find(m => m.key === 'haiku-v2');
    const candidates = models.filter(m => m === revised || m.city.passed != null || m.guided.passed != null);
    const pick = key => candidates.find(m => m.key === key);
    const ember = pick('meta-ember');
    let to = pick(parts[0]) || ember;
    let from = pick(parts[1]) || original;
    if (from === to) from = to === original ? revised : original;
    let measure = Object.hasOwn(measures, parts[2]) ? parts[2] : 'success';
    const scope = expanded ? 'all setups' : 'compact setups';
    const presets = comparisonPresets.filter(([a,b]) => pick(a) && pick(b));
    root.innerHTML = `<article class="lab frame article">
      <header class="lab-intro">
        <div class="route-label"><span></span>Head to head · 184 tasks</div>
        <h1>How much does a <em>better answer</em> cost?</h1>
        <p>Pick two setups. Check how fast they replied, what each task cost and which answers passed.</p>
      </header>
      <section class="lab-pair" aria-label="Compare two configurations">
        <div class="lab-select">
          <label><span class="lab-avatar"></span><span><span class="lab-prefix">Setup </span>A</span><select aria-label="Setup A"></select></label>
          <button type="button" class="lab-swap" aria-label="Swap setups" title="Swap setups">⇄</button>
          <label><span class="lab-avatar"></span><span><span class="lab-prefix">Setup </span>B</span><select aria-label="Setup B"></select></label>
        </div>
        <div class="lab-presets" role="group" aria-label="Examples to compare">
          ${presets.map(([a,b,label]) => `<button type="button" data-a="${a}" data-b="${b}">${label}</button>`).join('')}
          <label>Examples
            <select>
              <option value="">Choose a pairing</option>
              ${presets.map(([, ,label],i) => `<option value="${i}">${label}</option>`).join('')}
            </select>
          </label>
        </div>
        <div class="lab-studies">
          <section class="lab-city"></section>
          <section class="lab-guided"></section>
        </div>
        <p class="lab-disclaimer">Pass bars run to 100%. For time and cost, the longer bar marks the higher value in each pair. Reply times include lookups. Task costs average all attempts in US cents at list prices, including failures. Shops and bookings use simulated offers.</p>
        <div class="lab-next">
          <h2>How does this pair handle <em>missing details?</em></h2>
          <p>In a separate study we moved one detail across 48 scripts, such as the budget for two cinnamon rolls.</p>
          <div class="actions">
            <a class="solid lab-radar">Compare on the radar →</a>
            <span class="lab-ask"><a>Read both bakery replies →</a></span>
          </div>
        </div>
      </section>
      <section class="board lab-chart" aria-label="Model comparison">
        <div class="lab-top">
          <h2>Rank ${scope}</h2>
          ${controls('measure','Chart measure',measures)}
        </div>
        <p>Revised Ember passed 20 more city tasks and five fewer errands. <a href="#lab/ember-v2/meta-ember/success">Compare the two versions →</a></p>
        <div class="lab-caption">
          <p aria-live="polite"></p>
          <div class="lab-sort">
            <label>Rank by <select>${Object.entries(suites).map(([key,text]) => `<option value="${key}">${text}</option>`).join('')}</select></label>
            <label><input type="checkbox" checked> Include original setups</label>
          </div>
        </div>
        <div class="lab-chart-note">
          <span></span>
          ${expanded ? '<a href="#lab/size">Explore larger models →</a>' : '<a href="#performance">Set a deadline and a budget →</a>'}
        </div>
        <div class="lab-chart-body"></div>
      </section>
      ${revisions(original,revised)}
      ${expanded ? `<section class="lab-size" id="lab-size" aria-labelledby="size-title">
        <h2 id="size-title" tabindex="-1">Why not larger models?</h2>
        <p>Gemini 3.8 Flash passed <strong>three more city tasks</strong> than revised Muse Ember. The median turn took <strong>11.37 seconds</strong> with Flash and <strong>1.73</strong> with Ember. Flash cost about <strong>11.5 times as much</strong> per city task. On errands, Flash passed all 24 and Ember passed 18.</p>
        ${largeTable(models,models.find(m => m.key === 'ember-v2'))}
        <div class="lab-notes">
          <div>
            <h3>What does a three-task lead hide?</h3>
            <p><a href="#lab/gemini-flash/ember-v2/latency">Flash passed 15 city tasks that Ember missed</a>. Ember passed 12 that Flash missed. In all, 27 tasks had different outcomes.</p>
            <p><a href="#lab/gemini-pro/gemini-flash/cost">Gemini 3.1 Pro</a> replied faster than Flash on city tasks. It passed 14 fewer and cost more than twice as much per task. On errands, Flash was faster and passed two more.</p>
          </div>
          <div>
            <h3>What did the extra cost buy?</h3>
            <p><a href="#lab/sonnet/haiku-v2/cost">Sonnet passed 31 more city tasks than revised Haiku</a> at about 20 times the cost per task. At 10 am, Haiku listed a 9:30 pickup first. <a href="#trial/T14/haiku-v2/sonnet">Sonnet found the 11 am pickup</a>. On another task, Sonnet asked for confirmation when <a href="#trial/T15/haiku-v2/sonnet">the diner only asked for a time</a>.</p>
            <p><a href="#lab/terra-low/terra-off/latency">Switching Terra’s reasoning from off to low</a> changed 12 city failures to passes and 10 passes to failures. Both settings passed the same 23 errands.</p>
          </div>
        </div>
        <p>“Larger” describes the comparison group we chose. We don’t have comparable parameter counts. Tool settings, output limits and service load also varied, so these runs can’t isolate the effect of size.</p>
      </section>` : ''}
      <section class="lab-scope">
        <h2>What does a pass tell you?</h2>
        <div>
          <p>Each turn needs a valid reply, the right action, the required lookups and just the records that support the answer. In the <a href="#trial/T14/haiku/meta-ember">pickup example</a>, both assistants mentioned 11:00. Haiku also cited the past pickup, a cancellation and an eye exam. Only Ember passed.</p>
          ${expanded ? `<p>A pass can still leave a reader confused. For a <a href="#trial/T13/haiku-v3/sonnet">portrait session before noon</a>, both assistants chose 11:30. Haiku suggested 11:45 first, then corrected itself. Sonnet explained the deadline directly.</p>` : ''}
          ${expanded ? `<p>Two Codex reviewers read 24 conversations without seeing the model names. Of the 21 that met the writing standard, 15 also passed the automated checks. This <a href="data/experiment/review.json">small review sample</a> covers just three scripts.</p>` :
            `<p>At a <a href="#trial/CHI-L5B/haiku-v2/ember-v2">Chicago laundry</a>, both revised assistants noticed when only one spot remained. Haiku still missed the task. One message earlier it had recommended the drop-off when it should have asked the customer to review it.</p>`}
          <p>We designed the revisions after <a href="${docs}DIAGNOSIS.md">studying the original errors</a> and reused the same questions. A gain here may disappear on new tasks. <a href="${docs}EXPERIMENT.md">Read the experiment report →</a></p>
        </div>
      </section>
      <section class="lab-config" aria-label="Model settings">
        <div class="lab-top"><h2>Model settings</h2>
          ${controls('profile','Configuration list',{revised:['Revised'],original:['Original']})}
        </div>
        <p>Effort is the reasoning setting we requested. Maximum output is in tokens per request. Rates are US cents per million input, cached input and output tokens. <a href="#methods/cost">Calculate the cost of a run →</a></p>
        <div class="lab-table"></div>
        <p class="lab-total"></p>
        <h3>Source files</h3>
        <p>These research archives include the complete published runs across both model groups.</p>
        <div class="lab-download">
          <a href="data/luna.zip" download>Luna reasoning study (ZIP)</a>
          <a href="data/experiment.zip" download>Earlier ten setups (ZIP)</a>
          <a href="data/experiment/models.json">Model settings (JSON)</a>
          <a href="data/experiment/results.json">Follow-up results (JSON)</a>
          <a href="data/experiment/receipts.csv">Individual requests (CSV)</a>
          <a href="data/experiment/spend.json">Total costs (JSON)</a>
          <a href="data/experiment/analysis.json">Scores and paired outcomes (JSON)</a>
        </div>
      </section>
    </article>`;
    const find = selector => root.querySelector(selector);
    const spending = {...lab.spend?.models,...lab.lunaSpend?.models};
    const runs = models.map(m => spending[m.key]).filter(Boolean);
    if (runs.length) {
      const sum = key => runs.reduce((total,run) => total + run[key],0);
      const held = sum('held_usd');
      find('.lab-total').textContent = `The ${runs.length} revised setups made ${number(sum('settled'))} metered requests. We estimate ${cents(sum('cost_usd'))} at list prices or ${cents(sum('cache_adjusted_usd'))} with reported cache discounts.`
        + (held ? ` Timed-out requests carry a further ${cents(held)} maximum reserve.` : '');
    }
    const revisedTotal = find('.lab-total').textContent;
    const originals = models.filter(m => m.profile === 'original');
    const originalRuns = originals.flatMap(m => [...m.city.records.values(),...m.guided.records.values()]);
    const originalFees = originalRuns.reduce((sum,run) => sum + run.cost_usd,0);
    const originalTotal = `The ${originals.length} original setups completed ${number(originalRuns.length)} conversations at an estimated ${cents(originalFees)} in list fees. This total covers the scored conversations, including failed tasks.`;
    const [left,right] = root.querySelectorAll('.lab-select select');
    const include = find('.lab-caption input');
    const sortBy = find('.lab-sort select');

    function save() {
      const state = [to.key,from.key,measure].map(encodeURIComponent);
      history.replaceState(history.state, '', '#lab/' + state.join('/'));
      window.dispatchEvent(new Event('labchange'));
    }

    function draw() {
      const rows = models.filter(m => include.checked || m.profile === 'revised');
      const direction = ['success','value'].includes(measure) ? -1 : 1;
      rows.sort((a,b) => {
        const x = a[sortBy.value][measure], y = b[sortBy.value][measure];
        if (x == null || y == null) return Number(x == null) - Number(y == null);
        return direction * (x-y);
      });
      const reference = rows.includes(from) ? from : rows[0];
      find('.lab-chart-note span').textContent = `The line marks ${description(reference)}. Select a model to use it as B.`;
      for (const b of root.querySelectorAll('[data-measure]')) b.setAttribute('aria-pressed', b.dataset.measure === measure);
      find('.lab-caption p').textContent = measures[measure][2];
      find('.lab-chart-body').innerHTML = chart(rows, reference, measure, to);
      window.applyBrandColors(root);
    }

    function update() {
      for (const [select,current,other] of [[left,from,to],[right,to,from]]) {
        select.value = current.key;
        select.parentElement.querySelector('.lab-avatar').innerHTML = logo(current);
        for (const item of select.options) item.disabled = item.value === other.key;
      }
      compare(find('.lab-city'), 'city', study.cases, from, to);
      compare(find('.lab-guided'), 'guided', local.cases, from, to);
      const selected = presets.findIndex(([a,b]) => a === from.key && b === to.key);
      find('.lab-presets select').selectedIndex = selected+1;
      root.querySelectorAll('.lab-presets button').forEach((button,index) => {
        button.setAttribute('aria-pressed',index === selected);
      });
      find('.lab-radar').href = '#compare/' + from.key + '/' + to.key;
      find('.lab-ask a').href = window.effortLink('CHI-L1B-missing',from.key,to.key,'reader');
      draw();
    }

    function choose(a,b) {
      from = a;
      to = b;
      update();
      save();
    }

    function go(a,b) {
      choose(a,b);
      left.focus({preventScroll:true});
      find('.lab-pair').scrollIntoView();
    }

    include.onchange = draw;
    sortBy.onchange = draw;
    for (const button of root.querySelectorAll('[data-measure]')) {
      button.onclick = () => {
        measure = button.dataset.measure;
        draw();
        save();
      };
    }
    find('.lab-chart-body').onclick = event => {
      const button = event.target.closest('[data-compare]');
      if (!button) return;
      const chosen = pick(button.dataset.compare);
      go(chosen === from ? to : from,chosen);
    };
    for (const select of [left,right]) {
      for (const large of [false,true]) {
        const group = document.createElement('optgroup');
        group.label = large ? 'Larger models' : 'Compact models';
        for (const m of candidates.filter(m => isLargeSetup(m.key) === large)) {
          group.append(new Option(description(m), m.key));
        }
        if (group.children.length) select.append(group);
      }
      select.onchange = () => choose(pick(left.value),pick(right.value));
    }
    find('.lab-swap').onclick = () => choose(to,from);
    for (const button of root.querySelectorAll('.lab-presets button')) {
      button.onclick = () => choose(pick(button.dataset.a),pick(button.dataset.b));
    }
    find('.lab-presets select').onchange = event => {
      const pair = presets[event.target.value];
      if (pair) choose(pick(pair[0]),pick(pair[1]));
    };
    function configure(profile) {
      for (const b of root.querySelectorAll('[data-profile]')) b.setAttribute('aria-pressed', b.dataset.profile === profile);
      find('.lab-table').innerHTML = settings(models.filter(m => m.profile === profile));
      find('.lab-total').textContent = profile === 'original' ? originalTotal : revisedTotal;
      window.applyBrandColors(find('.lab-table'));
    }
    for (const b of root.querySelectorAll('[data-profile]')) b.onclick = () => configure(b.dataset.profile);
    configure('revised');
    update();
    // Finish layout before jumping to the section of a shared comparison.
    const destination = parts[0] === 'size' ? find('#size-title') :
      pick(parts[0]) && pick(parts[1]) ? find('.lab-pair') : null;
    if (destination) document.fonts.ready.then(() => {
      if (!destination.isConnected) return;
      (destination.matches('#size-title') ? destination : left).focus({preventScroll:true});
      destination.scrollIntoView();
    });
  };
})();
