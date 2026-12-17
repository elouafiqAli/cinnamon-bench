(() => {
  'use strict';

  const docs = 'https://github.com/elouafiqAli/cinnamon-bench/blob/main/';
  const esc = value => String(value).replace(/[&<>"']/g, c => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  })[c]);
  const number = n => n == null ? '—' : n.toLocaleString('en-US', {maximumFractionDigits: 3});
  const percent = n => (n * 100).toFixed(1) + '%';
  const {cents} = window;
  const seconds = n => (n / 1000).toFixed(3) + ' s';
  const sign = n => (n > 0 ? '+' : '') + String(n).replace('-', '−');
  const pass = r => r.passed && !r.review?.critical && r.turns.every(t => t.passed && !t.critical);
  const suites = {city:'City tasks', guided:'Guided errands'};
  const measures = {
    success: ['Task success', percent, 'A task passes only if the assistant gets every turn right.'],
    latency: ['Reply time', seconds, 'Median time from question to reply, including lookups. At least 95% of replies arrived by the p95 time.'],
    cost: ['Cost per task', cents, 'Average cost per conversation in US cents at list prices, including failed tasks.'],
    request: ['Cost per request', cents, 'Average cost per API request in US cents at list prices. Answering one question can take several requests.'],
    value: ['Passes per 1¢', number, 'Tasks passed divided by the total list cost in US cents, including failed tasks.']
  };
  const route = (id,a,b) => '#trial/' + [id,a,b].map(encodeURIComponent).join('/');
  const labels = {
    'haiku-v2':'Claude Haiku 5.5', 'haiku-v3':'Claude Haiku 5.5', 'haiku-high':'Claude Haiku 5.5',
    'ember-v2':'Muse Ember 1.1', 'luna-off':'GPT-6 Luna',
    'terra-off':'GPT-6.1 Terra', 'terra-low':'GPT-6.1 Terra', sonnet:'Claude Sonnet 5.5',
    lightning:'Nemotron 3.5 Lightning'
  };
  const display = m => labels[m.key] || m.name;
  const name = m => esc(display(m));
  const profile = m => m.prompt === 'follow-up' ? 'Second prompt' : m.profile === 'original' ? 'Original' : 'Revised';
  const setup = m => `${profile(m)} · ${m.effort === 'none' ? 'reasoning off' : m.effort.toLowerCase() + ' effort'}`;
  const description = m => {
    if (m.prompt === 'follow-up') return `Haiku 5.5 · Second prompt · ${m.effort}`;
    if (m.key.startsWith('terra-')) return `${display(m)} · reasoning ${m.effort === 'none' ? 'off' : 'low'}`;
    return `${display(m)} · ${profile(m)}`;
  };
  const logo = m => {
    const family = {'haiku-v2':'haiku', 'haiku-v3':'haiku', 'haiku-high':'haiku', 'luna-off':'luna', sonnet:'haiku',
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

  function header(before, after) {
    const bakery = 'CHI-L1B';
    const sample = after.guided.records.has(bakery) ?
      `<a href="${route(bakery,before.key,after.key)}">Read both bakery conversations →</a>` : '';
    return `<header class="lab-hero">
      <div>
        <div class="route-label"><span></span>Tools and instructions</div>
        <h1>Compare <em>AI assistants</em></h1>
        <p>Claude Haiku told a customer the bakery had only one roll left. It still sent the two-roll order to the app for review.</p>
        <p>Originally, one tool handled seven actions. We gave each action its own tool and revised the instructions. Haiku then flagged the shortage in the app, but it had already failed the previous turn.</p>
        <div class="actions">${sample}<a href="#lab/size">Why not larger models?</a></div>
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
      host.innerHTML = title + '<p>Choose two setups that completed every task in this set.</p>';
      return;
    }
    const groups = pairs(cases,a,b);
    const outcomes = ['Gained', 'Lost', 'Both passed', 'Both missed'];
    const delta = b.passed - a.passed;
    const shift = `${sign(delta)} ${Math.abs(delta) === 1 ? 'task' : 'tasks'}`;
    const figures = [
      ['Tasks passed', a.passed,b.passed],
      ['Median reply time', seconds(a.latency),seconds(b.latency)],
      ['Cost per task', cents(a.cost),cents(b.cost)],
      ['Cost per call', cents(a.request),cents(b.request)],
      ['Passes per 1¢', number(a.value),number(b.value)]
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
    const models = prepare(study, local, lab);
    const original = models.find(m => m.key === 'haiku');
    const revised = models.find(m => m.key === 'haiku-v2');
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
          <h2>Results by model and setup</h2>
          ${controls('measure','Chart measure',measures)}
        </div>
        <p class="lab-intro">For <a href="#results">city tasks</a>, assistants choose from prepared records. For <a href="#errands">guided errands</a>, they search for shops and check offers. We scored each set separately and only after a model finished all its tasks.</p>
        <div class="lab-caption">
          <p aria-live="polite"></p>
          <label><input type="checkbox"> Include the other seven original models</label>
        </div>
        <div class="lab-chart-note">
          <span>Each vertical line marks Haiku’s original score. Choose a model to compare individual tasks.</span>
        </div>
        <div class="lab-chart-body"></div>
        <p class="lab-follow-up"><strong>Haiku’s second prompt</strong> explains when to recheck a source and how to tell a booking inquiry from a request to change it. With that prompt and the same 512-token limit, <a href="#lab/haiku-high/haiku-v3/success">raising reasoning effort from low to high</a> meant nine more city passes and three fewer errand passes.</p>
      </section>
      <section class="lab-pair" aria-label="Compare two configurations">
        <div class="lab-top">
          <h2>Which tasks did each assistant pass?</h2>
          <button type="button" class="lab-reset">Reset to original and revised Haiku</button>
        </div>
        <div class="lab-select">
          <label>From<select></select></label>
          <span aria-hidden="true">→</span>
          <label>To<select></select></label>
        </div>
        <p>A gain means only the second setup passed. A loss means only the first passed. Choose an outcome, then open a task to read both conversations.</p>
        <p class="lab-disclaimer">AI replies can contain errors. Prices, stock, trip times and bookings are simulated. Check current details before making plans.</p>
        <div class="lab-studies">
          <section class="lab-city"></section>
          <section class="lab-guided"></section>
        </div>
      </section>
      <section class="lab-size" id="lab-size" aria-labelledby="size-title">
        <h2 id="size-title" tabindex="-1">Why not larger models?</h2>
        <p>With the same revised instructions, Claude Sonnet passed <strong>31 more city tasks</strong> than Claude Haiku. Sonnet cost about <strong>20 times as much per task</strong>. Across all 160 city tasks, that came to 536.89¢ for Sonnet and 26.62¢ for Haiku at list prices.</p>
        <div class="lab-notes">
          <div class="lab-bigger">
            <h3>What did the extra cost buy?</h3>
            <p>At 10 am, Haiku listed a 9:30 pickup as next. <a href="#trial/T14/haiku-v2/sonnet">Sonnet found the 11 am pickup</a>. But when <a href="#trial/T15/haiku-v2/sonnet">a diner asked only for a time</a>, Sonnet sent the table for confirmation. Haiku just showed the time.</p>
            <table aria-label="City results with the revised instructions">
              <thead><tr><th scope="col">Model</th><th scope="col">City passes</th><th scope="col">Cost per task</th><th scope="col">Passes per 1¢</th></tr></thead>
              <tbody>${[revised,pick('sonnet')].filter(m => m?.city.passed != null).map(m => `<tr>
                <th scope="row">${m === revised ? 'Haiku 5.5' : 'Sonnet 5.5'}</th><td>${m.city.passed}</td>
                <td>${cents(m.city.cost)}</td><td>${number(m.city.value)}</td></tr>`).join('')}</tbody>
            </table>
            <p>Costs include all 160 tasks, even the ones that failed.</p>
            <a class="lab-compare-large" href="#lab/sonnet/haiku-v2/cost">See Sonnet’s 43 gains and 12 losses →</a>
          </div>
          <div>
            <h3>How long did replies take?</h3>
            <p>Gemini 3.8 Flash passed 139 city tasks and revised Muse Ember passed 136. The median reply took 11.37 seconds with Flash and 1.73 with Ember. <a href="#lab/gemini-flash/ember-v2/latency">Compare Flash and Ember →</a></p>
            <p>Flash passed all 24 guided errands, with a median of 7.61 seconds per reply. Sonnet passed 21 at 2.06 seconds. Revised Haiku passed 18 at 1.52 seconds. <a href="#lab/gemini-flash/sonnet/cost">Compare Flash and Sonnet →</a></p>
            <p>With <a href="#lab/terra-low/terra-off/latency">GPT-6.1 Terra’s reasoning set to low instead of off</a>, median city reply time rose from 4.21 to 4.57 seconds. Terra gained 12 city tasks and lost 10. Both settings passed the same 23 errands.</p>
          </div>
        </div>
        <p>We don’t have comparable parameter counts, and providers’ tool settings and output limits varied. These runs can’t isolate the effect of model size. Provider load can also affect reply times.</p>
      </section>
      <section class="lab-scope">
        <h2>What does a pass tell you?</h2>
        <div>
          <p>Each turn needs a valid reply, the right action, the required lookups and exactly the records that support the answer. <a href="#trial/T13/haiku-v3/sonnet">Two assistants passed the portrait booking</a> by choosing 11:30. With its second prompt, Haiku suggested 11:45 first, then corrected itself. Sonnet explained the noon deadline directly.</p>
          <p>Two Codex reviewers read 24 conversations without seeing the model names. Of the 21 that met the writing standard, 15 also passed the automated checks. This <a href="data/experiment/review.json">small review sample</a> covers just three scripts.</p>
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
      find('.lab-total').textContent = `The charts use list prices for completed conversations, including failures. Counting interrupted attempts too, the ${number(total.settled)} metered requests in the follow-up cost an estimated ${cents(total.cost_usd)} at list prices or ${cents(total.cache_adjusted_usd)} with reported cache discounts.`
        + (total.held_usd ? ` We kept the ${cents(total.held_usd)} maximum for three timed-out requests separate.` : '');
    }
    const [left,right] = root.querySelectorAll('.lab-select select');
    const include = find('.lab-caption input');
    include.checked = showOriginal(from) || showOriginal(to);

    function save() {
      const state = [to.key,from.key,measure].map(encodeURIComponent);
      history.replaceState(null, '', '#lab/' + state.join('/'));
      window.dispatchEvent(new Event('labchange'));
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
      if (!include.checked && (showOriginal(from) || showOriginal(to))) {
        include.checked = true;
        draw();
      }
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
    function configure(profile) {
      for (const b of root.querySelectorAll('[data-profile]')) b.setAttribute('aria-pressed', b.dataset.profile === profile);
      find('.lab-table').innerHTML = settings(models.filter(m => m.profile === profile));
    }
    for (const b of root.querySelectorAll('[data-profile]')) b.onclick = () => configure(b.dataset.profile);
    configure('revised');
    draw();
    update();
    // Wait for the table above to settle before jumping to a shared comparison.
    const destination = parts[0] === 'size' ? find('#size-title') :
      pick(parts[0]) && pick(parts[1]) ? find('.lab-pair') : null;
    if (destination) document.fonts.ready.then(() => {
      if (!destination.isConnected) return;
      (destination.matches('#size-title') ? destination : left).focus({preventScroll:true});
      destination.scrollIntoView();
    });
  };
})();
