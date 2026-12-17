(() => {
  'use strict';

  const mixes = {
    all: 'All 160 city tasks', errands: 'Errands · Guided', control: 'Errands · Control', matched: 'Matched city tasks', classic: 'Single questions',
    showcase: 'City showcases', context: 'All context lengths', context0: 'Context · 0 interruptions',
    context6: 'Context · 6 interruptions', context18: 'Context · 18 interruptions'
  };
  const units = {
    request: ['API request', 'One complete model call, including network and service time. The study did not measure the first token separately.'],
    turn: ['User turn', 'One question through the final reply, including every model call and tool read for that turn.'],
    conversation: ['Conversation', 'All scored turns from the first question to the final reply, excluding human pauses and scripted interruptions.']
  };
  const outcomes = ['Met both', 'Over time', 'Over cost', 'Over both', 'Failed task'];
  const colors = {haiku:'clay', 'meta-ember':'rust', luna:'seagreen', 'gemini-31':'lake', 'gemini-35':'iris',
    lightning:'gold', 'tinker-small':'berry', 'tinker-mini':'moss'};
  const sum = (list, field) => list.reduce((s, r) => s + r[field], 0);
  const number = n => n.toLocaleString('en-US');
  const fraction = (n, d) => d ? (100 * n / d).toFixed(1) + '%' : '—';
  const usd = (n, d = 1) => d ? '$' + (n / d).toFixed(7) : '—';
  const time = ms => (ms / 1000).toFixed(3) + ' s';
  const name = m => m.key === 'lightning' ? 'Nemotron 3.5 Lightning' :
    m.name.replaceAll('&', '&amp;').replaceAll('<', '&lt;');
  const label = m => (window.modelMark(m.key)?.outerHTML || `<span aria-hidden="true" class="pin ${colors[m.key]}"></span>`) + name(m);
  const pass = r => r.passed && !r.review?.critical && !r.turns.some(t => t.critical);
  const armFor = mix => ['errands', 'control'].includes(mix) ? mix : 'city';
  const selected = (c, mix) => armFor(mix) !== 'city' || mix === 'all' || c.suite === mix || c.suite === 'context' && mix === 'context' + c.depth;
  const choose = (s, min, max, step, fallback) =>
    s !== '' && +s >= min && +s <= max && +s % step === 0 ? +s : fallback;

  function percentiles(values) {
    const sorted = [...values].sort((a, b) => a - b);
    const n = sorted.length;
    return {median: (sorted[Math.floor((n-1)/2)] + sorted[Math.floor(n/2)]) / 2,
      p95: sorted[Math.ceil(.95 * n) - 1]};
  }

  // The release CSV contains flat, unquoted keys and numeric fields. Fail closed on a
  // different format or mixed releases. Attempts include the primary verification calls.
  function reconcile(study, csv) {
    const check = ok => { if (!ok) throw Error('Receipt mismatch'); };
    check(!csv.includes('"'));
    const [header, ...lines] = csv.trimEnd().split(/\r?\n/);
    const fields = header.split(',');
    const models = new Map(study.models.map(m => [m.key, m]));
    const groups = new Map(), rejected = new Map();
    let restarted = 0, controls = 0, list = 0, adjusted = 0;
    const local = !!study.arm;
    let held = 0, denials = 0;
    check(lines.length === study.budget.calls);
    for (const line of lines) {
      const cells = line.split(',');
      check(cells.length === fields.length);
      const item = Object.fromEntries(fields.map((k, i) => [k, cells[i]]));
      const m = models.get(item.model);
      const key = item.model + '/' + item.case_id;
      check(m && (local ? ['probe','full'].includes(item.phase) : item.attempt));
      if (local && item.status === 'held') {
        check(!item.cost_usd && +item.reserved_usd > 0);
        held += +item.reserved_usd;
        restarted += groups.get(key)?.length || 0;
        groups.delete(key);
        continue;
      }
      check(['settled', 'rejected'].includes(item.status));
      const primary = local || item.attempt.startsWith('primary/');
      if (item.status === 'rejected') {
        check(item.http_status === '429');
        denials++;
        rejected.set(m, (rejected.get(m) || 0) + 1);
        if (primary) {
          // A retry starts the entire case over. Keep earlier spend in campaign totals.
          restarted += groups.get(key)?.length || 0;
          groups.delete(key);
        }
        continue;
      }
      for (const field of ['latency_ms', 'input_tokens', 'cached_tokens', 'output_tokens',
        'cost_usd', 'cache_adjusted_usd']) {
        check(item[field] && Number.isFinite(+item[field]) && +item[field] >= 0);
        item[field] = +item[field];
      }
      const {input_tokens:input, output_tokens:output, cached_tokens:cached} = item;
      const cost = (input * m.input_rate + output * m.output_rate) / 1e6;
      check(input >= cached && Math.abs(item.cost_usd - cost) < 1e-9 &&
        Math.abs(item.cache_adjusted_usd - cost + cached * (m.input_rate - m.cached_rate) / 1e6) < 1e-9);
      list += item.cost_usd;
      adjusted += item.cache_adjusted_usd;
      if (!primary) { controls++; continue; }
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(item);
    }
    check(denials === study.budget.rejected && Math.abs(held - (study.budget.held_usd || 0)) < 1e-9);
    check(Math.abs(list - study.budget.spent_usd) < 1e-8 &&
      Math.abs(adjusted - study.budget.cache_adjusted_usd) < 1e-8);
    const completed = study.results.map(result => {
      const key = result.model + '/' + result.case_id, calls = groups.get(key);
      check(calls?.length === result.calls && Math.abs(sum(calls, 'cost_usd') - result.cost_usd) < 1e-9 &&
        Math.abs(sum(calls, 'cache_adjusted_usd') - result.cache_adjusted_usd) < 1e-9);
      groups.delete(key);
      return {...result, calls, success:pass(result)};
    });
    check(!groups.size && completed.reduce((n,r) => n + r.calls.length, controls + restarted) === study.budget.settled);
    return {completed, rejected, controls, restarted};
  }

  function cohort(study, ledger, mix) {
    const cases = study.cases.filter(c => selected(c, mix));
    const ids = new Set(cases.map(c => c.id));
    const models = study.models.map(m => {
      const results = ledger.completed.filter(r => r.model === m.key && ids.has(r.case_id));
      if (!results.length || (study.arm && results.length < ids.size)) return null;
      if (results.length !== ids.size) throw Error('Incomplete case coverage');
      const calls = results.flatMap(r => r.calls), turns = results.flatMap(r => r.turns);
      return {m, results, calls, turns, passed:results.filter(r => r.success).length,
        list:sum(results, 'cost_usd'), cache:sum(results, 'cache_adjusted_usd'),
        input:sum(calls, 'input_tokens'), cached:sum(calls, 'cached_tokens'), output:sum(calls, 'output_tokens')};
    }).filter(Boolean);
    return {models, cases};
  }

  const shell = `
    <header class="pf-hero">
      <div><div class="route-label"><span></span>Model performance</div>
      <h1>How fast, <em>at what cost?</em></h1>
      <p>Set a deadline and a price limit for one complete conversation. Choose a set of city tasks or neighborhood errands to see how often each assistant succeeds within both limits.</p></div>
      <svg class="pf-clock" viewBox="0 0 286 132" aria-hidden="true" fill="none" stroke-linecap="round">
        <path stroke="#e7b47f" stroke-width="9" d="M8 47h43q16 0 25 16l17 31q10 18 28 18h75"/>
        <path stroke="#467b66" stroke-width="9" d="M30 90h24q18 0 28-16l22-37q10-15 25-15h65"/>
        <path stroke="#b65533" stroke-width="9" d="M45 69h229"/>
        <g fill="#fffbf4" stroke="#30201c" stroke-width="3.5">
          <circle cx="76" cy="69" r="9"/><circle cx="124" cy="69" r="6"/>
          <circle cx="144" cy="22" r="6"/><circle cx="124" cy="112" r="6"/>
          <circle cx="201" cy="67" r="56" fill="#f9eadb"/><circle cx="201" cy="67" r="47" fill="#fffefa"/>
          <path d="M201 27v5m0 70v5m-40-40h5m70 0h5M179 49l22 18 21-27" stroke-width="5"/>
          <path d="M201 67l21 17" stroke="#b65533"/><circle cx="201" cy="67" r="5" fill="#b65533"/>
        </g>
      </svg>
    </header>
    <section class="pf-target" aria-label="Performance targets">
      <div class="pf-filters">
        <label>Case mix<select id="pf-mix">${Object.entries(mixes).map(([k,v]) => `<option value="${k}">${v}</option>`).join('')}</select></label>
        <label>Pricing<select id="pf-basis"><option value="list">List price</option><option value="cache">With cache</option></select></label>
        <label><span>Deadline <output for="pf-time"></output></span><input id="pf-time" aria-label="Conversation deadline" type="range" min=".5" max="15" step=".5"></label>
        <label><span>Cost limit <output for="pf-price"></output></span><input id="pf-price" aria-label="Conversation cost limit" type="range" min="0" max="4000" step="50"></label>
      </div>
      <div class="pf-panel">
        <div class="pf-top"><h2>Which runs qualify?</h2><button type="button" id="pf-reset">Reset limits</button></div>
        <p id="pf-coverage"></p>
        <div class="pf-key">${outcomes.map((s,i) => `<span><i class="pf-s${i}"></i>${s}</span>`).join('')}</div>
        <div id="pf-joint"></div>
        <p class="pf-note" id="pf-summary" aria-live="polite"></p>
        <p class="pf-note" id="pf-missing"></p>
        <details><summary>See the counts behind each bar</summary>
          <p>Each conversation appears once. Failed tasks stay in the last group regardless of speed or price. A passing conversation qualifies when its full duration and estimated cost are both at or below the limits.</p>
          <div id="pf-counts"></div>
        </details>
      </div>
    </section>
    <section class="pf-section">
      <div class="pf-top"><h2>Where does the time go?</h2>
        <div class="pf-switch" role="group" aria-label="Timing unit">${Object.entries(units).map(([key,[text]]) =>
          `<button type="button" data-unit="${key}">${text}</button>`).join('')}</div>
      </div>
      <p id="pf-unit"></p><div id="pf-times"></div>
      <p class="pf-note">Each bar shows the share of observations in a time interval on a shared scale. Half finish by the median. At least 95% finish by p95. These timings include failed tasks and depend on provider load.</p>
    </section>
    <section class="pf-section">
      <h2>What does a success cost?</h2>
      <p id="pf-cost-copy"></p><div id="pf-cost"></div>
      <p class="pf-note">Per success divides the full spend, including failed tasks, by all passing conversations. Per qualifier uses only passes within both limits as the divisor. A dash means none qualified.</p>
      <details class="pf-rates"><summary>Token rates and cache use</summary>
        <p>Rates are US dollars per million tokens at the time of the benchmark. Cached tokens are part of the input total. Cache pricing applies the discounted rate only to reported hits. Both estimates use the same output rate.</p>
        <div id="pf-tokens"></div>
      </details>
    </section>
    <section class="pf-methods" id="pf-accounting"></section>`;

  function table(caption, columns, rows) {
    return `<table class="pf-table" aria-label="${caption}"><thead><tr><th scope="col">Model</th>${columns.map(h =>
      `<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map(([m, ...cells]) =>
      `<tr data-model="${m.key}"><th scope="row">${label(m)}</th>${cells.map((value,i) =>
        `<td data-label="${columns[i]}">${value}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  }

  function targets(find, group, seconds, price, basis) {
    const rows = group.models.map(model => {
      const counts = [0,0,0,0,0];
      for (const r of model.results) {
        const late = r.latency_ms > seconds * 1000;
        const expensive = (basis === 'list' ? r.cost_usd : r.cache_adjusted_usd) > price / 1e6;
        counts[r.success ? +late + 2 * expensive : 4]++;
      }
      return {...model, counts, qualified:counts[0]};
    }).sort((a,b) => b.qualified - a.qualified || b.passed - a.passed || a.m.key.localeCompare(b.m.key));
    const n = group.cases.length;
    find('#pf-joint').innerHTML = table('Conversations meeting both limits',
      ['Qualified', 'Share of all conversations', 'Passed task'], rows.map(r => {
        const text = r.counts.map((v,i) => `${outcomes[i]} ${v}`).join(', ');
        let start = 0;
        const bar = `<svg viewBox="0 0 ${n} 1" preserveAspectRatio="none" role="img" aria-label="${text}"><title>${text}</title>${r.counts.map((v,i) => {
          start += v;
          return `<rect class="pf-s${i}" x="${start-v}" width="${v}" height="1"/>`;
        }).join('')}</svg>`;
        return [r.m, `<strong>${fraction(r.qualified,n)}</strong><small>${r.qualified} / ${n}</small>`, bar, `${r.passed} / ${n}`];
      }));
    const best = rows.filter(r => r.qualified === rows[0].qualified);
    const leaders = best.length > 2 ? best.length + ' models' : best.map(r => r.m.name).join(' and ');
    find('#pf-summary').textContent = rows[0].qualified ?
      `${leaders} ${best.length === 1 ? 'qualifies' : 'qualify'} most often, with ${rows[0].qualified} of ${n} conversations inside both limits.` :
      'No successful conversation meets both limits. Increase a limit to see when the first qualifies.';
    find('#pf-counts').innerHTML = table('Outcome counts', outcomes, rows.map(r => [r.m, ...r.counts]));
    find('#pf-cost-copy').textContent =
      `US dollars at ${basis === 'list' ? 'uncached list prices' : 'prices adjusted for reported cache hits'} for ${n} conversations per model. Estimates use the recorded token rates. Actual invoices may differ.`;
    find('#pf-cost').innerHTML = table('Estimated cost in US dollars',
      ['Total', 'Per request', 'Per turn', 'Per conversation', 'Per success', 'Per qualifier'],
      rows.map(r => [r.m, usd(r[basis]), usd(r[basis],r.calls.length), usd(r[basis],r.turns.length),
        usd(r[basis],n), usd(r[basis],r.passed), usd(r[basis],r.qualified)]));
  }

  function timings(find, group, unit) {
    const rows = group.models.map(({m, calls, turns, results}) => {
      const values = {request:calls, turn:turns, conversation:results}[unit].map(r => r.latency_ms);
      return {m, values, ...percentiles(values)};
    }).sort((a, b) => a.median - b.median || a.p95 - b.p95);
    const bins = 40;
    const end = Math.ceil(Math.max(...rows.map(r => Math.max(...r.values))) / 2000) * 2000;
    let peak = 0;
    for (const r of rows) {
      r.hist = Array(bins).fill(0);
      for (const ms of r.values) r.hist[Math.min(bins-1, Math.floor(ms * bins / end))]++;
      peak = Math.max(peak, ...r.hist.map(n => n / r.values.length));
    }
    function histogram(r) {
      const bars = r.hist.map((n,i) => {
        const h = 32 * n / r.values.length / peak;
        const range = `${time(i*end/bins)} – ${time((i+1)*end/bins)}`;
        return `<rect x="${i*10}" y="${36-h}" width="9" height="${h}" rx="1">
          <title>${range} · ${n} of ${r.values.length} (${fraction(n,r.values.length)})</title></rect>`;
      });
      return `<svg aria-hidden="true" viewBox="0 0 400 38" preserveAspectRatio="none">${bars.join('')}
        <path stroke="var(--green)" d="M${400*r.median/end} 0v36"/>
        <path stroke="var(--accent)" d="M${400*r.p95/end} 0v36"/></svg>
        <small><span>0 s</span><span>${end/2000} s</span><span>${end/1000} s</span></small>`;
    }
    find('#pf-unit').textContent = units[unit][1] + ' Changing this view keeps the deadline on the full conversation.';
    find('#pf-times').innerHTML = table(units[unit][0] + ' latency',
      ['Samples', 'Median', '95th percentile', 'Time distribution'],
      rows.map(r => [r.m, number(r.values.length), time(r.median), time(r.p95), histogram(r)]));
  }

  function describe(find, group) {
    const {models, cases} = group;
    const count = city => cases.filter(c => c.city === city).length;
    const mix = ['Chicago', 'Philadelphia', 'Classic'].filter(count).map(city => count(city) + ' ' + city).join(' · ');
    find('#pf-coverage').textContent = `${cases.length} conversations per model · ${mix}. Each case counts once.`;
    const rate = n => '$' + n.toFixed(3);
    find('#pf-tokens').innerHTML = table('US dollars per million tokens and measured usage',
      ['Input rate', 'Cached rate', 'Output rate', 'Input tokens', 'Cache share', 'Output tokens'],
      models.map(r => [r.m, rate(r.m.input_rate), rate(r.m.cached_rate), rate(r.m.output_rate),
        number(r.input), fraction(r.cached,r.input), number(r.output)]));
  }

  function accounting(study, ledger) {
    const {controls, restarted, rejected} = ledger, b = study.budget;
    if (study.arm) {
      const partial = study.arm === 'control' ? `<p>Claude Haiku 5.5 completed all 24 control tasks on the direct Anthropic API after an earlier Vertex AI probe returned HTTP 429. Gemini 3.5 completed 11 errands before a request with missing usage. Its $${b.held_usd} maximum is separate. The charts omit the incomplete Gemini 3.5 run.</p>` : '';
      return `<h2>How the requests add up</h2><div>
        <p>${mixes[study.arm]} · ${number(b.calls)} dispatches. Across ${number(b.settled)} metered requests, the estimate is $${b.spent_usd} at list prices or $${b.cache_adjusted_usd} with reported cache hits. This includes metered work on interrupted tasks.</p>
        ${partial}<a href="#data/receipts">Explore the request ledger →</a></div>`;
    }
    const primary = b.settled - controls - restarted;
    const failures = [...rejected].map(([m,n]) => {
      if (m.key === 'haiku' && m.prior_rejections)
        return `Claude Haiku 5.5 completed the city tasks on Anthropic’s API after ${n} rate-limited Vertex AI probes.`;
      const completed = ledger.completed.some(r => r.model === m.key);
      return `${name(m)} received ${n} HTTP 429 responses${completed ? ' before completing the suite on retry' :
        ' and completed no conversations, so it has no score'}.`;
    });
    return `<h2>How the requests add up</h2>
      <div><p>Across all city suites, the charts cover ${number(primary)} metered requests in ${number(ledger.completed.length)} completed primary runs. They measure the cases as run, including repeated tasks at different context lengths.</p>
      <p>Of ${number(b.calls)} dispatches, ${number(controls)} were controls and ${restarted} were metered calls in interrupted attempts. Both count toward the full study cost of $${b.spent_usd} at list prices or $${b.cache_adjusted_usd} with cache discounts.</p>
      <p>The other ${b.rejected} requests were rate limited. They have no measured inference time or cost. ${failures.join(' ')}</p>
      <a href="#data/receipts">Explore the request ledger →</a></div>`;
  }

  function mount(root, study, ledger, [mix, seconds, price, basis, unit]) {
    root.innerHTML = shell;
    const find = sel => root.querySelector(sel);
    const cases = find('#pf-mix'), pricing = find('#pf-basis');
    const deadline = find('#pf-time'), limit = find('#pf-price');
    cases.value = Object.hasOwn(mixes, mix) ? mix : 'all';
    pricing.value = basis === 'cache' ? 'cache' : 'list';
    deadline.value = choose(seconds, .5, 15, .5, 5);
    limit.value = choose(price, 0, 4000, 50, 1000);
    if (!Object.hasOwn(units, unit)) unit = 'turn';
    const buttons = root.querySelectorAll('[data-unit]');
    let group;
    function save() {
      history.replaceState(null, '', ['#performance', cases.value, deadline.value,
        limit.value, pricing.value, unit].join('/'));
    }
    function updateTargets() {
      const duration = deadline.value + ' s', cost = '$' + (limit.value / 1e6).toFixed(5);
      find('[for="pf-time"]').value = duration;
      find('[for="pf-price"]').value = cost;
      deadline.setAttribute('aria-valuetext', duration);
      limit.setAttribute('aria-valuetext', cost);
      targets(find, group, +deadline.value, +limit.value, pricing.value);
    }
    function updateTiming() {
      for (const b of buttons) b.setAttribute('aria-pressed', b.dataset.unit === unit);
      timings(find, group, unit);
    }
    function updateMix() {
      if (armFor(cases.value) !== (study.arm || 'city')) {
        location.hash = ['performance', cases.value, deadline.value, limit.value, pricing.value, unit].join('/');
        return;
      }
      group = cohort(study, ledger, cases.value);
      describe(find, group);
      updateTargets();
      updateTiming();
    }
    for (const el of [pricing,deadline,limit]) el.addEventListener('input', updateTargets);
    cases.addEventListener('input', updateMix);
    find('.pf-filters').addEventListener('change', save);
    for (const b of buttons) b.addEventListener('click', () => {
      unit = b.dataset.unit;
      updateTiming();
      save();
    });
    find('#pf-reset').addEventListener('click', () => {
      deadline.value = 5;
      limit.value = 1000;
      updateTargets();
      save();
    });
    find('#pf-accounting').innerHTML = accounting(study, ledger);
    find('#pf-missing').textContent = [...ledger.rejected]
      .filter(([m]) => !ledger.completed.some(r => r.model === m.key))
      .map(([m,n]) => `${m.name} is unscored after ${n} HTTP 429 responses.`).join(' ');
    if (study.arm) find('#pf-missing').textContent = study.arm === 'control' ?
      'Gemini 3.5 completed 11 of 24 control tasks and is excluded from this comparison.' : '';
    updateMix();
  }

  const receipts = new Map();
  window.renderPerformance = async (root, study, segments = [], local) => {
    const host = document.createElement('article');
    host.className = 'pf frame';
    host.innerHTML = '<p class="loading" role="status">Checking request times and costs…</p>';
    root.replaceChildren(host);
    const arm = armFor(segments[0]);
    const path = arm === 'city' ? 'data/receipts.csv' :
      arm === 'errands' ? 'data/local/receipts.csv' : 'data/local/control/receipts.csv';
    try {
      if (arm !== 'city') {
        const first = arm === 'control';
        const total = (first ? local.controlSpend : local.spend).total;
        study = {arm, models:study.models, budget:{...total,spent_usd:total.cost_usd},
          cases:first ? local.controlCases : local.cases, results:first ? local.control : local.results};
      }
      if (!receipts.has(path)) receipts.set(path, fetch(path).then(response => {
        if (!response.ok) throw Error('Receipt ledger unavailable');
        return response.text();
      }));
      const csv = await receipts.get(path);
      if (host.isConnected) mount(host, study, reconcile(study, csv), segments);
    } catch {
      receipts.delete(path);
      host.innerHTML = `<div class="loading" role="alert"><h2>Couldn’t verify request data</h2>
        <p>Reload this page or <a href="${path}">download the request ledger</a>.</p></div>`;
    }
  };
})();
