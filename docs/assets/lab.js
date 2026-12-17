(() => {
  'use strict';

  const docs = 'https://github.com/elouafiqAli/commuter-bench/blob/main/';
  const esc = value => String(value).replace(/[&<>"']/g, c => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  })[c]);
  const number = n => n == null ? '—' : n.toLocaleString('en-US', {maximumFractionDigits: 1});
  const percent = n => (n * 100).toFixed(1) + '%';
  const usd = n => '$' + n.toFixed(6);
  const seconds = n => (n / 1000).toFixed(3) + ' s';
  const sign = n => (n > 0 ? '+' : '') + String(n).replace('-', '−');
  const pass = r => r.passed && !r.review?.critical && r.turns.every(t => t.passed && !t.critical);
  const suites = {city:'City tasks', guided:'Guided errands'};
  const measures = {
    success: ['Task success', percent, 'A task passes only if every turn passes.'],
    latency: ['Turn latency', seconds, 'Median time from each question to the final reply, including tool calls. Shorter is faster.'],
    cost: ['Cost per task', usd, 'Average list cost in US dollars across all tasks, including failures.'],
    request: ['Cost per call', usd, 'Average list cost per metered API call in completed conversations. A single user turn can need several calls.'],
    value: ['Passes per dollar', number, 'Tasks passed divided by total list cost, including failures. This ratio describes the measured runs.']
  };
  const route = (id,a,b) => '#trial/' + [id,a,b].map(encodeURIComponent).join('/');
  const labels = {
    'haiku-v2':'Claude Haiku 5.5', 'ember-v2':'Muse Ember 1.1', 'luna-off':'GPT-6 Luna',
    'terra-off':'GPT-6.1 Terra', 'terra-low':'GPT-6.1 Terra', sonnet:'Claude Sonnet 5.5',
    lightning:'Nemotron 3.5 Lightning'
  };
  const display = m => labels[m.key] || m.name;
  const name = m => esc(display(m));
  const profile = m => m.prompt === 'follow-up' ? 'Tuned separately' : m.profile === 'original' ? 'Original' : 'Revised';
  const setup = m => `${profile(m)} · ${m.effort === 'none' ? 'effort off' : m.effort.toLowerCase() + ' effort'}`;
  const description = m => `${display(m)} · ${profile(m)}` + (m.key.startsWith('terra-') ? ' · ' + m.effort : '');
  const logo = m => {
    const family = {'haiku-v2':'haiku', 'haiku-v3':'haiku', 'luna-off':'luna', sonnet:'haiku',
      'gemini-flash':'gemini-35', 'gemini-pro':'gemini-35'};
    return window.modelMark?.(m.key)?.outerHTML || window.modelMark?.(family[m.key])?.outerHTML || '';
  };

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
      records, n, passed, success:passed/n, cost:total/n, request:total/runs.reduce((s,r) => s + r.calls,0), value:total ? passed/total : null,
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
      <table><thead><tr><th scope="col">Study</th><th scope="col">Original</th><th scope="col">First revision</th><th scope="col">Change</th></tr></thead>
      <tbody>${Object.entries(suites).map(([s,label]) => {
        const a = before[s], b = after[s], delta = b.passed - a.passed;
        return `<tr><th scope="row">${label}</th><td>${count(a)}</td><td>${count(b)}</td>
          <td>${b.passed == null ? '—' : `<b class="${delta < 0 ? 'no' : 'yes'}">${sign(delta)}</b>`}</td></tr>`;
      }).join('')}</tbody></table>
      <div class="lab-perf"></div>
    </aside>`;
  }

  function header(before, after) {
    const bakery = 'CHI-L1B';
    const sample = after.guided.records.has(bakery) ?
      `<a href="${route(bakery,before.key,after.key)}">Compare the bakery replies →</a>` : '';
    return `<header class="lab-hero">
      <div>
        <div class="route-label"><span></span>Agent lab · Follow-up study</div>
        <h1>Can we improve <em>Haiku?</em></h1>
        <p>One roll left, two requested. Haiku spotted the shortage but sent the order for review. Giving each action its own tool and revising the instructions fixed that turn. The bakery task still failed on an earlier step.</p>
        <div class="actions">${sample}<a href="${docs}DIAGNOSIS.md">Why Haiku missed tasks →</a></div>
      </div>
      ${ticket(before,after)}
    </header>`;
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
        if (!run.records.size) return '<span class="lab-absent">Unmeasured</span>';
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
          <rect y="3" width="${100 * amount / max}" height="12" rx="1.7" fill="currentColor"/>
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
    const title = `<h3>${label} <small>${cases.length} tasks</small></h3>`;
    if (a.passed == null || b.passed == null) {
      host.innerHTML = title + '<p>Both setups need a complete run for this comparison.</p>';
      return;
    }
    const groups = pairs(cases,a,b);
    const outcomes = ['Gained', 'Lost', 'Both passed', 'Both missed'];
    const delta = b.passed - a.passed;
    const shift = `${sign(delta)} ${Math.abs(delta) === 1 ? 'task' : 'tasks'}`;
    const figures = [
      ['Tasks passed', a.passed,b.passed],
      ['Median turn', seconds(a.latency),seconds(b.latency)],
      ['Cost per task', usd(a.cost),usd(b.cost)],
      ['Cost per call', usd(a.request),usd(b.request)],
      ['Passes per dollar', number(a.value),number(b.value)]
    ];
    host.innerHTML = `${title}
      <dl>${figures.map(([metric,x,y]) => `<div><dt>${metric}</dt><dd>${x} <span>→</span> <b>${y}</b></dd></div>`).join('')}</dl>
      <div class="lab-shift">Net change <b>${shift}</b></div>
      <div class="lab-outcomes" role="group" aria-label="${label} outcomes">
        ${groups.map((list,i) => `<button type="button" data-outcome="${i}" ${list.length ? '' : 'disabled'}>
          <strong>${list.length}</strong>${outcomes[i]}</button>`).join('')}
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
    function select(i,start = 0) {
      buttons.forEach((b,j) => b.setAttribute('aria-pressed', i===j));
      const list = groups[i], end = Math.min(start + 3, list.length);
      previous.disabled = start === 0;
      next.disabled = end === list.length;
      previous.onclick = () => select(i,start-3);
      next.onclick = () => select(i,end);
      host.querySelector('.lab-pages small').textContent = `${outcomes[i]} · ${start+1}–${end} of ${list.length}`;
      host.querySelector('.lab-links').innerHTML = list.slice(start,end).map(c => {
        const firstDifference = c.turns.findIndex((_,j) => a.records.get(c.id).turns[j].passed !== b.records.get(c.id).turns[j].passed);
        const turn = firstDifference >= 0 ? firstDifference : Math.max(0,a.records.get(c.id).turns.findIndex(t => !t.passed));
        return `<a href="${route(c.id,from.key,to.key)}">
          <span>${esc(c.id)}<small>Turn ${turn+1}</small></span>
          <span>${esc(c.turns[turn].prompt)}</span>
          <span aria-hidden="true">→</span>
        </a>`;
      }).join('');
    }
    buttons.forEach((b,i) => b.onclick = () => select(i));
    select(groups.findIndex(list => list.length));
  }

  function settings(models) {
    const rate = x => x == null ? '—' : '$' + esc(x);
    const field = v => v == null ? 'Not set' : esc(v);
    return `<table class="lab-settings" aria-label="Model configuration and list prices">
      <thead><tr><th>Model and provider</th><th>Effort</th><th>Temperature</th><th>Max output</th><th>Tool choice</th><th>Input / cached / output</th></tr></thead>
      <tbody>${models.map(m => `<tr><th scope="row">${logo(m)}${name(m)} · ${esc(m.provider)}<code>${esc(m.model_id)}</code></th>
        <td data-label="Effort">${field(m.effort)}</td><td data-label="Temperature">${field(m.temperature)}${m.seed == null ? '' : ' · seed ' + esc(m.seed)}</td>
        <td data-label="Max output">${field(m.limit)}</td><td data-label="Tool choice">${field(m.choice)}</td>
        <td data-label="Input / cached / output">${[m.input_rate,m.cached_rate,m.output_rate].map(rate).join(' / ')}</td>
      </tr>`).join('')}</tbody></table>`;
  }

  window.renderLab = (root, study, local, lab, parts = []) => {
    const models = prepare(study, local, lab);
    const original = models.find(m => m.key === 'haiku');
    const revised = models.find(m => m.key === 'haiku-v2');
    const large = ['sonnet','terra-low','terra-off'].map(k => models.find(m => m.key === k))
      .find(m => m && Object.keys(suites).some(s => m[s].passed != null && revised[s].passed != null));
    const candidates = models.filter(m => m === revised || m.city.passed != null || m.guided.passed != null);
    const pick = key => candidates.find(m => m.key === key);
    let to = pick(parts[0]) || revised;
    let from = pick(parts[1]) || original;
    if (from === to) from = to === original ? revised : original;
    let measure = Object.hasOwn(measures, parts[2]) ? parts[2] : 'success';
    const showOriginal = m => m.profile === 'original' && m !== original;
    root.innerHTML = `<article class="lab frame article">
      ${header(original,revised)}
      <section class="board lab-chart" aria-label="Model comparison">
        <div class="lab-top">
          <h2>How the setups compare</h2>
          ${controls('measure','Chart measure',measures)}
        </div>
        <div class="lab-caption">
          <p aria-live="polite"></p>
          <label><input type="checkbox"> Show all original models</label>
        </div>
        <div class="lab-chart-body"></div>
        <p class="lab-follow-up"><strong>Both blue Haiku rows</strong> use a second prompt revision. It distinguishes checking a booking’s status from changing it and explains when to recheck a city source. Raising effort with the same 512-token limit gained nine city passes but lost three errands overall.</p>
        <div class="lab-chart-note">
          <span>The vertical line marks the original Haiku result. Only complete sets receive scores.</span>
          <a href="${docs}EXPERIMENT.md">Read the full report →</a>
        </div>
      </section>
      <section class="lab-pair" aria-label="Compare two configurations">
        <div class="lab-top">
          <h2>Which tasks changed?</h2>
          <button type="button" class="lab-reset">Compare original and revised Haiku</button>
        </div>
        <div class="lab-select">
          <label>From<select></select></label>
          <span aria-hidden="true">→</span>
          <label>To<select></select></label>
        </div>
        <p>Gains count tasks that only the second setup passed. Losses count tasks that only the first passed. Select an outcome to read the conversations.</p>
        <p class="lab-disclaimer">AI-generated replies can be wrong. Merchant prices, stock, trip times and bookings are simulated. Verify real-world details independently.</p>
        <div class="lab-studies">
          <section class="lab-city"></section>
          <section class="lab-guided"></section>
        </div>
      </section>
      <section class="lab-notes">
        <div><h2>Why not go bigger?</h2>
          <div class="lab-bigger"></div>
          <button type="button" class="lab-compare-large"></button>
          <p><a href="#lab/gemini-flash/ember-v2/cost">Gemini 3.8 Flash passed 139 city tasks, Ember 136.</a> Flash gained 15 city tasks and lost 12. Its median city turn took 11.37 seconds against Ember’s 1.73. Flash also passed all 24 errands.</p>
          <p><a href="#lab/terra-low/terra-off/latency">Compare Terra’s reasoning settings</a>. Low effort gained 12 city tasks and lost 10 relative to off. Both passed the same 23 guided errands.</p>
          <p><a href="#trial/T13/haiku-v3/sonnet">Read the portrait appointment</a>. Both picked the 11:30 slot. Haiku first suggested 11:45, then caught its mistake in the reply. Sonnet explained the deadline directly.</p>
        </div>
        <div><h2>What the scores mean</h2>
          <p>The original agent used one tool to choose among seven actions. The revision gives each action its own tool and asks the model to check every constraint and cite only the records that support its answer.</p>
          <p>We revisited the same tasks after studying the first results. These scores cannot isolate a single change or predict performance on new questions.</p>
          <p>Two masked Codex reviewers read 24 conversations across three scripts. Twenty-one met the writing threshold. Fifteen also passed the automated checks. This small sample illustrates the gap between helpful wording and a correct action. <a href="data/experiment/review.json">Review counts →</a></p>
          <p>We score city tasks and guided errands separately. A pass requires the right action, lookups and evidence. See the original <a href="#results">city results</a> and <a href="#errands">errand results</a>.</p>
        </div>
      </section>
      <section class="lab-config" aria-label="Model settings">
        <div class="lab-top"><h2>Model settings</h2>
          ${controls('profile','Configuration list',{revised:['Revised'],original:['Original']})}
        </div>
        <p>Maximum output is in tokens per request. Prices are US dollars per million tokens. The charts use uncached list prices for completed conversations, including failures. The total below also includes interrupted attempts. Provider load and backoff affect timing.</p>
        <div class="lab-table"></div>
        <p class="lab-total"></p>
        <div class="lab-download">
          <a href="data/experiment.zip" download>Download the experiment (ZIP)</a>
          <a href="data/experiment/models.json">Model settings (JSON)</a>
          <a href="data/experiment/results.json">Follow-up results (JSON)</a>
          <a href="data/experiment/receipts.csv">Individual requests (CSV)</a>
          <a href="data/experiment/spend.json">Total costs (JSON)</a>
          <a href="data/experiment/analysis.json">Scores and paired outcomes (JSON)</a>
        </div>
      </section>
    </article>`;
    const find = selector => root.querySelector(selector);
    const total = lab.spend?.total;
    if (total) {
      find('.lab-total').textContent = `Across the follow-up runs, ${number(total.settled)} metered requests cost an estimated ${usd(total.cost_usd)} at list prices, or ${usd(total.cache_adjusted_usd)} with reported cache discounts.`
        + (total.held_usd ? ` The three timed-out requests have a separate combined maximum of ${usd(total.held_usd)}.` : '');
    }
    const [left,right] = root.querySelectorAll('.lab-select select');
    const include = find('.lab-caption input');
    include.checked = showOriginal(from) || showOriginal(to);

    function save() {
      const state = [to.key,from.key,measure].map(encodeURIComponent);
      history.replaceState(null, '', '#lab/' + state.join('/'));
    }

    function draw() {
      const rows = [original, ...models.filter(m => m.profile === 'revised')];
      if (include.checked) rows.push(...models.filter(showOriginal));
      for (const b of root.querySelectorAll('[data-measure]')) b.setAttribute('aria-pressed', b.dataset.measure === measure);
      find('.lab-caption p').textContent = measures[measure][2];
      find('.lab-chart-body').innerHTML = chart(rows, original, measure, to);
    }

    function update() {
      for (const [select,current,other] of [[left,from,to],[right,to,from]]) {
        select.value = current.key;
        for (const item of select.options) item.disabled = item.value === other.key;
      }
      for (const row of root.querySelectorAll('[data-compare]')) row.setAttribute('aria-pressed', row.dataset.compare === to.key);
      compare(find('.lab-city'), 'city', study.cases, from, to);
      compare(find('.lab-guided'), 'guided', local.cases, from, to);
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
      for (const model of candidates) {
        select.add(new Option(description(model), model.key));
      }
      select.onchange = () => choose(pick(left.value),pick(right.value));
    }
    find('.lab-reset').onclick = () => choose(original,revised);
    const example = Object.keys(suites).find(s => large?.[s].passed != null && revised[s].passed != null);
    const bigger = find('.lab-compare-large');
    bigger.hidden = !example;
    if (example) {
      const a = revised[example], b = large[example];
      const setupRow = (m,r) => `<tr><th scope="row">${name(m)}${m.key.startsWith('terra-') ? ' · ' + esc(m.effort) : ''}</th><td>${number(r.value)}</td><td>${seconds(r.latency)}</td></tr>`;
      find('.lab-bigger').innerHTML = `<p>On ${a.n} ${suites[example].toLowerCase()}, ${name(large)} passed <strong>${b.passed}</strong> tasks and revised Haiku passed <strong>${a.passed}</strong>. How many passes did each dollar buy?</p>
        <table><thead><tr><th>Revised agent</th><th>Passes / $1</th><th>Median turn</th></tr></thead>
        <tbody>${setupRow(revised,a)}${setupRow(large,b)}</tbody></table>`;
      bigger.textContent = `Compare Haiku and ${display(large)} →`;
      bigger.onclick = () => go(revised,large);
    } else {
      find('.lab-bigger').textContent = 'Check passes per dollar alongside success and median turn time. An additional pass can come at a higher price or a longer wait.';
    }
    function configure(profile) {
      for (const b of root.querySelectorAll('[data-profile]')) b.setAttribute('aria-pressed', b.dataset.profile === profile);
      find('.lab-table').innerHTML = settings(models.filter(m => m.profile === profile));
    }
    for (const b of root.querySelectorAll('[data-profile]')) b.onclick = () => configure(b.dataset.profile);
    configure('revised');
    draw();
    update();
  };
})();
