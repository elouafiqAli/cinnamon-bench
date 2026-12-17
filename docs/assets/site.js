(() => {
  'use strict';
  const root = document.querySelector('#main');
  const repo = 'https://github.com/elouafiqAli/commuter-bench';
  const doc = file => repo + '/blob/main/' + file;
  const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const dollars = (value, digits = 4) => '$' + value.toFixed(digits);
  const seconds = value => (value / 1000).toFixed(3) + ' s';
  const percent = value => (100 * value).toFixed(1) + '%';
  const word = key => key[0].toUpperCase() + key.slice(1);
  const head = (kicker, title, copy) => `<div class="section-title"><div class="route-label">${kicker}</div><h2>${title}</h2><p>${copy}</p></div>`;
  const models = s => s.models.map(m => ({...m, ...s.metrics.models[m.key]}))
    .filter(m => m.overall.completed).sort((a, b) => b.matched.passed - a.matched.passed || a.name.localeCompare(b.name));
  const short = m => m.key === 'lightning' ? 'Nemotron 3.5 Lightning' : esc(m.name);
  const reviewFailed = r => r.review?.critical || r.turns.some(t => t.critical);
  const passed = r => r.passed && !reviewFailed(r);
  const unavailable = s => s.models.filter(m => !s.metrics.models[m.key]?.overall.completed).map(m =>
    `<p class="aside-text">${short(m)} on ${esc(m.provider)} returned HTTP 429 on all four probes. No conversation completed, so it has no score.</p>`).join('');
  const palette = {haiku:'clay', 'meta-ember':'rust', luna:'seagreen','gemini-31':'lake','gemini-35':'iris',lightning:'gold','tinker-small':'berry','tinker-mini':'moss'};
  const dot = m => window.modelMark(m.key)?.outerHTML || `<span aria-hidden="true" class="pin ${palette[m.key] || 'lake'}"></span>`;
  const link = (c, ...keys) => '#conversations/' + [c, ...keys].map(encodeURIComponent).join('/');
  const chartOptions = {
    matched: ['Matched tasks', 'A pass takes four correct turns. Each model faces the same 24 tasks in each city.', 'Passed', 'Share passed', 'Chicago', 'Philadelphia'],
    overall: ['All tasks', 'All 160 conversations, including single questions, local examples and repeated tasks with interruptions.', 'Passed', 'Share passed', 'Turns passed', 'Within 5 s¹'],
    speed: ['Speed', 'Time from receiving a question to returning an answer, including tool calls. Shorter bars mean less waiting.', 'Median', 'Time per turn', '95th percentile', 'Turns'],
    cost: ['Cost', 'Estimated US dollars at uncached list prices for all 160 conversations. Each conversation can take several API requests.', 'Total', 'Total cost', 'Per request', 'Per success']
  };
  function chart(s, key) {
    const items = models(s);
    const [_, copy, label, barLabel, a, b] = chartOptions[key];
    const fraction = key === 'matched' || key === 'overall';
    const measure = m => fraction ? m[key].pass_rate : key === 'cost' ? m.overall.cost_usd : m.overall.turn_p50_ms;
    const top = fraction ? 1 : Math.max(...items.map(measure));
    if (key !== 'matched') items.sort((l, r) => (fraction ? -1 : 1) * (measure(l) - measure(r)));
    const html = items.map(m => {
      const d = m.overall;
      let value, extra, left, right;
      if (fraction) {
        value = percent(measure(m));
        extra = m[key].passed + ' / ' + m[key].completed;
        left = key === 'matched' ? m.cities.Chicago.passed + ' / 24' : percent(d.turn_pass_rate);
        right = key === 'matched' ? m.cities.Philadelphia.passed + ' / 24' : d.productive + ' / 160';
      } else if (key === 'speed') {
        value = seconds(measure(m)); left = seconds(d.turn_p95_ms); right = d.turns;
      } else {
        value = dollars(measure(m), 5);
        left = dollars(d.cost_per_call_usd, 7); right = dollars(d.cost_per_success_usd, 6);
      }
      return `<tr class="${palette[m.key] || 'lake'}"><th scope="row">${dot(m)}${short(m)}</th>
        <td><strong>${value}</strong></td><td><div class="track" aria-hidden="true"><div data-width="${100*measure(m)/top}"></div></div>${extra ? `<span>${extra}</span>` : ''}</td>
        <td data-label="${a}">${left}</td><td data-label="${b}">${right}</td></tr>`;
    }).join('');
    const details = {matched:'Both cities carry equal weight. Each bar spans 0 to 100%.',
      overall:'¹ Passed conversations with every turn completed within five seconds.',
      speed:'The 95th percentile is the time by which 95% of turns finished. Server load affects these results.',
      cost:'Per success divides the full cost, including failed conversations, by the number passed. Prices exclude cache savings.'};
    const target = document.querySelector('#comparison');
    target.innerHTML = `<p class="intro-copy">${copy}</p>
      <table class="rank"><thead><tr><th scope="col">Model</th><th scope="col">${label}</th><th scope="col">${barLabel}</th><th scope="col">${a}</th><th scope="col">${b}</th></tr></thead><tbody>${html}</tbody></table>
      <p class="aside-text">${details[key]}</p>`;
    target.querySelectorAll('[data-width]').forEach(el => el.style.width = el.dataset.width + '%');
  }

  function example(s, challenger) {
    const ids = ['meta-ember', challenger];
    const c = s.cases.find(c => c.id === 'CHI-M11');
    const box = ids.map(id => {
      const turn = s.results.find(r => r.case_id === c.id && r.model === id).turns[1];
      const model = s.models.find(m => m.key === id);
      return `<div class="sample-reply"><div>${dot(model)}${short(model)} <small class="${turn.passed ? 'yes' : 'no'}">${turn.passed ? 'Pass' : 'Miss'}</small></div>
        <blockquote>${esc(turn.answer || 'No public answer available.')}</blockquote></div>`;
    }).join('');
    return `<section class="field-note frame">
      <div>${head('Chicago · Library directory', 'Right address, wrong evidence.', 'Two Chicago libraries have Austin in their names. When the reader switches branches, both assistants give the right address. Luna cites a record it never received on that turn. Open the evidence to see why that matters.')}
        <a class="to" href="${link(c.id, ...ids)}">Read all four turns <span>→</span></a></div>
      <div class="sample"><div class="sample-question">${esc(c.turns[1].prompt)}</div>${box}
        <p>AI-generated replies · Turn 2 of 4</p></div></section>`;
  }

  function families(s) {
    const items = models(s);
    const tasks = s.cases.filter(c => c.suite === 'matched');
    const names = [...new Set(tasks.map(c => c.family))];
    const familyRows = names.map(family => {
      const group = tasks.filter(c => c.family === family);
      const cells = items.map(m => {
        const rows = group.map(c => s.results.find(r => r.case_id === c.id && r.model === m.key));
        const n = rows.filter(passed).length;
        const pick = rows.find(r => !passed(r)) || rows[0];
        return `<td><a href="${link(pick.case_id, m.key)}" class="level-${n}" aria-label="${short(m)}, ${family}, ${n} of 6 passed. Read ${pick.case_id}">${n}<small>/6</small></a></td>`;
      });
      return `<tr><th scope="row">${word(family)}</th>${cells.join('')}</tr>`;
    }).join('');
    return `<section class="block frame">${head('Task breakdown', 'Where did the assistants struggle?', 'Each cell counts six conversations, three per city. Darker cells mean more passes. Choose a cell to read a missed case, or a successful one if all six passed.')}
      <div class="table-scroll" tabindex="0" role="region" aria-label="Passes by task and model"><table class="matrix"><thead><tr><th scope="col">Task</th>${items.map(m => `<th scope="col">${short(m)}</th>`).join('')}</tr></thead><tbody>${familyRows}</tbody></table></div>
      <p class="aside-text">Distance questions require more than picking a nearby place. A short straight-line distance cannot establish a step-free path. <a href="#conversations/CHI-M41/meta-ember/luna">See the Chinatown example →</a></p>
    </section>`;
  }

  function interruptions(s) {
    return `<section class="frame block context-grid">
      <div>${head('Conversation memory', 'After a long detour', 'Sixteen tasks return to the original question after a gap. The assistant sees the six most recent exchanges and a reminder of earlier user requests. Each bar counts complete conversations out of 16.')}
      <a class="to" href="#conversations/CHI-C1-18/meta-ember/luna">Follow 18 interruptions →</a></div>
      <div class="table-scroll"><table class="history"><thead><tr><th>Model</th>${[0,6,18].map(n => `<th>${n} extra</th>`).join('')}</tr></thead>
      <tbody>${models(s).map(m => `<tr><th scope="row">${short(m)}</th>${[0,6,18].map(n => {
        const value = m.context[n].passed;
        return `<td><div><span data-width="${100*value/16}"></span><b>${value}</b></div></td>`;
      }).join('')}</tr>`).join('')}</tbody></table></div>
    </section>`;
  }
  function setupPair(s, parts) {
    const items = models(s);
    const target = root.querySelector('.pair-panel');
    const pick = (key, fallback) => items.find(m => m.key === key) || items.find(m => m.key === fallback);
    let first = pick(parts[0], 'tinker-small');
    let second = pick(parts[1], 'tinker-mini');
    if (second === first) second = items.find(m => m !== first);
    const options = items.map(m => `<option value="${esc(m.key)}">${short(m)}</option>`).join('');
    target.innerHTML = head('Head to head', 'Did they solve the same tasks?', 'Pick two assistants. Split the 48 matched conversations by who passed, then open a task to compare their answers.')
      + `<div class="pick-pair"><label>Assistant A<select>${options}</select></label><span>vs.</span><label>Assistant B<select>${options}</select></label></div>
        <div class="pair-summary" aria-live="polite"></div><div class="pair-groups"></div>`;
    const [left, right] = target.querySelectorAll('select');
    const rows = new Map(s.results.map(r => [r.case_id + '/' + r.model, r]));
    const cases = s.cases.filter(c => c.suite === 'matched');
    function update() {
      for (const [select,m,other] of [[left,first,second],[right,second,first]]) {
        select.value = m.key;
        for (const opt of select.options) opt.disabled = opt.value === other.key;
      }
      const groups = [[],[],[],[]];
      for (const c of cases) {
        const a = passed(rows.get(c.id + '/' + first.key));
        const b = passed(rows.get(c.id + '/' + second.key));
        groups[a ? (b ? 1 : 0) : (b ? 2 : 3)].push(c);
      }
      const names = [short(first) + ' only','Both passed',short(second) + ' only','Neither passed'];
      const p = s.metrics.paired.find(p => [p.a,p.b].includes(first.key) && [p.a,p.b].includes(second.key));
      const diff = groups[0].length - groups[2].length;
      const interval = p.a === first.key ? p.ci95 : [-p.ci95[1],-p.ci95[0]];
      const pp = n => (n * 100).toFixed(1).replace('-', '−');
      const line = diff === 0 ? 'They passed the same number of tasks.' :
        `${short(first)} passed ${Math.abs(diff)} ${diff > 0 ? 'more' : 'fewer'} ${Math.abs(diff)===1 ? 'task' : 'tasks'} than ${short(second)}.`;
      target.querySelector('.pair-summary').innerHTML =
        `<p><strong>${line}</strong> A minus B was ${pp(diff/48)} percentage points. The 95% interval runs from ${pp(interval[0])} to ${pp(interval[1])} points. <a href="#methods">How we estimated it</a></p>
          <div class="pair-bar" aria-hidden="true">${groups.map((g,i) => `<span class="pair-${i}" data-count="${g.length}"></span>`).join('')}</div>`;
      target.querySelectorAll('[data-count]').forEach(bar => bar.style.width = bar.dataset.count / 48 * 100 + '%');
      target.querySelector('.pair-groups').innerHTML = groups.map((g,i) => {
        const list = g.map(c => `<a href="${link(c.id,first.key,second.key)}"><b>${esc(c.city)} · ${word(c.family)}</b>${esc(c.turns[0].prompt)} <span>→</span></a>`).join('');
        return `<details><summary><span class="pin pair-${i}"></span><span>${names[i]}</span><strong>${g.length}</strong></summary>
          <div>${list || '<p>No conversations in this group.</p>'}</div></details>`;
      }).join('');
    }
    left.onchange = right.onchange = () => {
      first = pick(left.value, first.key);
      second = pick(right.value, second.key);
      history.replaceState(null, '', '#results/' + first.key + '/' + second.key);
      update();
    };
    update();
    if (parts.length >= 2) target.scrollIntoView();
  }

  function results(s, parts, local) {
    const items = models(s);
    const challenger = 'luna';
    const matched = s.metrics.paired.find(p => p.a === 'meta-ember' && p.b === 'luna');
    root.innerHTML = `<div class="article">
      <section class="hero frame">
        <div class="hero-copy"><div class="route-label"><i></i>Chicago<span></span>Philadelphia</div>
          <h1>Can AI keep up<br>when <em>plans change?</em></h1>
          <p>We gave ${['zero','one','two','three','four','five','six','seven','eight'][items.length] || items.length} AI assistants the same 160 conversations. Find a library, make a transfer, change a pickup. Could they follow the details all the way through?</p>
          <div class="actions"><a class="solid" href="${link('CHI-M11','meta-ember',challenger)}">Read a conversation <span>→</span></a><a href="#methods">How we tested</a></div></div>
        <img src="assets/line.svg" alt="An illustrated commuter train crosses a viaduct between Chicago and Philadelphia at sunset." width="820" height="350">
      </section>
      <div id="city-explorer" class="frame"></div>
      <section class="frame board">
        <div class="board-top"><h2>How the assistants did</h2><div role="group" aria-label="Chart metric" class="switcher">${Object.entries(chartOptions).map(([id,[name]]) => `<button type="button" data-option="${id}" aria-pressed="${id === 'matched'}">${name}</button>`).join('')}</div></div>
        <div id="comparison" aria-live="polite"></div>${unavailable(s)}
        <div class="headline"><strong>28 of 48</strong><p>Muse Ember completed the most matched conversations, 14 in each city. That still leaves 20 where at least one step went wrong. ${matched?.ci95 ? `Its lead over GPT-6 Luna was ${(matched.delta * 100).toFixed(1)} percentage points. The 95% interval spans ${(matched.ci95[0]*100).toFixed(1)} to ${(matched.ci95[1]*100).toFixed(1)} points across eight task families.` : ''} <a href="#methods">How to interpret this</a></p></div>
      </section>
      ${example(s, challenger)}<section class="block frame pair-panel"></section>${families(s)}${interruptions(s)}
      <div class="more frame"><div><div class="route-label">Philadelphia · Local example</div><h2>Which market takes SNAP?</h2><a href="#conversations/PHL-S3B/meta-ember/luna">See how two assistants answered →</a></div>
      <div><div class="route-label">Public data</div><h2>Check the evidence</h2><a href="#data">Browse questions, replies and records →</a></div></div>
    </div>`;
    root.querySelectorAll('[data-width]').forEach(el => el.style.width = el.dataset.width + '%');
    const buttons = root.querySelectorAll('[data-option]');
    buttons.forEach(button => button.addEventListener('click', () => {
      buttons.forEach(b => b.setAttribute('aria-pressed', b === button));
      chart(s, button.dataset.option);
    }));
    window.renderExplorer(root.querySelector('#city-explorer'),s,local,'matched');
    chart(s, 'matched');
    setupPair(s, parts);
  }

  function methods(s) {
    const items = models(s);
    const totals = k => s.results.reduce((sum,r) => sum + r[k], 0);
    const scored = s.results.reduce((n, r) => n + r.turns.length, 0);
    const replies = s.results.flatMap(r => r.turns).filter(t => t.answer).length;
    const reviewed = s.results.filter(r => r.review).length;
    const process = [
      ['Ask','A scripted user asks a question or changes a constraint.'],
      ['Look up','The assistant chooses tools. The host checks access and returns records.'],
      ['Answer','The model submits a decision, record IDs and a reply in one tool call.'],
      ['Check','The evaluator compares the decision and evidence with a hidden key.']
    ];
    root.innerHTML = `<article class="article method frame">
      <header><div class="route-label">Study guide · 17 December 2026</div>
        <h1>What does a <em>pass</em> mean?</h1>
        <p>Suppose a commuter changes their mind twice. An assistant must keep track of the right place, use the available evidence and say when the answer is unknown. One wrong step costs the conversation.</p>
      </header>
      <ol class="process">${process.map(([name,copy],i) => `<li><span>${i+1}</span><h3>${name}</h3><p>${copy}</p></li>`).join('')}</ol>
      <div class="essay">
        <section><h2>One task, two cities</h2><div>
        <p>We wrote pairs of four-turn conversations around real city records. Each pair has the same number of candidate records, the same required lookups and the same kind of decision. Both cities count equally. The matched chart covers only these 48 conversations.</p>
        <div class="pair-chart"><span>8 task families</span><b>×</b><span>3 scripts each</span><b>×</b><span>2 cities</span><b>=</b><strong>48</strong></div>
        <p>Try a pair in <a href="#conversations/CHI-M11/meta-ember/luna">Chicago</a> and <a href="#conversations/PHL-M11/meta-ember/luna">Philadelphia</a>. We picked tasks to expose likely mistakes. They do not estimate how often people ask these questions in daily life.</p>
        <p>To measure uncertainty we resampled all eight task families with replacement 4,000 times, keeping both cities and all models together. We report the middle 95% of differences. These intervals describe a small set of related tasks, without adjustment for multiple comparisons.</p></div></section>
        <section><h2>Inside the 160 conversations</h2><div>
        <p>Each assistant faced 433 scored questions. The other 112 conversations test complementary skills and stay separate from the matched ranking.</p>
        <ul class="suites">
          <li><strong>48</strong><span><a href="#conversations/CHI-M51">Matched city tasks</a><br>Follow a four-step plan, such as fitting a stop into a bus transfer.</span></li>
          <li><strong>48</strong><span><a href="#conversations/CHI-C1-18">Conversation memory</a><br>Repeat 16 three-turn tasks with 0, 6 or 18 scripted interruptions before the last question. The interruptions are unscored.</span></li>
          <li><strong>16</strong><span><a href="#conversations/PHL-S1B">Local examples</a><br>Eight per city. Explore Chicago library hours or Philadelphia market seasons.</span></li>
          <li><strong>48</strong><span><a href="#conversations/T01">Single questions</a><br>Independent errands with simulated listings, from lunch budgets to appointment changes. The files call these Classic.</span></li>
        </ul>
        <p>Nine public datasets anchor the city tasks. Registry dates vary. Some Chicago park data dates to 2022. Distances use a straight line along the globe. Transfers, inventory and appointment availability are simulated. No account was accessed and no reservation was made.</p>
        <p><a href="#data/sources">Browse the source registers →</a></p></div></section>
        <section><h2>What the assistant sees</h2><div>
          <p>A common agent built with NVIDIA OO Agents 0.0.13 gives each model the user’s question and the tools available for that turn. It keeps six recent exchanges and carries forward earlier requests. Each turn starts a fresh session. The reference answer stays with the evaluator.</p>
          <p>Independent lookups can run together. The agent allows up to four rounds of reads, six lookups and one repair within five calls. The host enforces read permissions and returns results to the matching call. Models can propose a next step, never execute a transaction.</p>
          <p>Claude Haiku 5.5 ran on the Anthropic Messages API with low effort and required tool use. Four earlier Vertex AI city probes returned HTTP 429. These attempts stay in the receipts and contribute no scored answers. Provider load and the time of measurement can affect speed.</p>
          <p>We also reran the 16 longest examples with full history and repeated ten cases four more times per assistant. Those checks have their own <a href="data/study.json">summary statistics</a> and stay outside the main scores.</p>
          <p>In a separate test, we changed how the two Inkling assistants prepared answers on the 48 single questions. A two-step setup passed 23 tasks for Mini and 33 for Small. The common agent passed 22 and 26 respectively. The two-step approach also made two forbidden lookups with Mini. Both the prompts and the way the agent wrote its answers changed, so we cannot isolate the effect of either choice.</p>
          <p><a href="${doc('PROVIDERS.md')}">Model versions, settings and request formats →</a></p></div></section>
        <section><h2>Checking the answers</h2><div>
        <p>Automated checks require a valid response, the expected action, the exact supporting records and the required authorized lookups. Every turn must pass. A critical error, including an unauthorized action or an invented transaction, disqualifies a conversation.</p>
        <p>These checks cannot establish that every sentence is true. A separate blind review by Codex covered ${reviewed} of ${s.results.length} conversations, with an emphasis on libraries and single questions. The reviewer considered completion, grounding, continuity, usefulness and clarity. Critical findings can veto a pass. The sample is too small to rank writing quality.</p>
        <p>The public reader shows ${replies.toLocaleString('en-US')} AI replies across ${scored.toLocaleString('en-US')} scored turns. ${s.withheld} replies were withheld during disclosure review. ${scored-replies-s.withheld} turns produced no valid public reply. Treat the answers as test artifacts. They may contain errors and are unsuitable for planning a real trip.</p>
        <p><a href="${doc('REPRODUCING.md')}">Run the checks yourself →</a></p></div></section>
        <section><h2>How much did it cost?</h2><div>
        <p>We multiplied the reported token counts by each provider’s prices in US dollars. The comparison uses uncached rates to hold the pricing rule constant. A second estimate uses the reported cache reads. Neither includes tax, discounts, local labor or credits. No invoice was available.</p>
        <table class="bill"><thead><tr><th>Included work</th><th>List price</th><th>With cache</th></tr></thead><tbody>
        <tr><th scope="row">${s.results.length} completed conversations</th><td>${dollars(totals('cost_usd'),5)}</td><td>${dollars(totals('cache_adjusted_usd'),5)}</td></tr>
        <tr><th scope="row">All city study requests</th><td>${dollars(s.budget.spent_usd,5)}</td><td>${dollars(s.budget.cache_adjusted_usd,5)}</td></tr></tbody></table>
        <p>The second row includes initial probes, repeats and full-history runs. Of ${s.budget.calls.toLocaleString('en-US')} requests, ${s.budget.settled.toLocaleString('en-US')} returned metered responses and ${s.budget.rejected} were rejected before inference. Timing includes tool handling and service delays. Provider load can change the result.</p>${unavailable(s)}
        <p><a href="#data/receipts">Inspect request costs →</a></p></div></section>
        <section><h2>Does size help?</h2><div><p>We ran the same scripts with seven explicit actions, larger models and two reasoning settings for Terra. We kept the original results separate because we designed the follow-up after reading those replies.</p><p><a href="#lab">Compare runs and model settings →</a> · <a href="${doc('EXPERIMENT.md')}">Read the protocol</a></p></div></section>
        <section><h2>Share and reuse</h2><div>
        <p>Commuter Bench is an independent publication by Ali Elouafiq. All assistant replies are AI-generated. Independently verify any factual claims before acting on them. We are responsible for the presentation and conclusions. No agency or provider endorses this study.</p>
        <p>Our original questions, reference writing, diagrams and dataset arrangement use <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Credit Commuter Bench, link the license and indicate changes. Code uses MIT. City records, fonts and model output have separate terms. This is an evaluation dataset. No license to train on third-party outputs is implied.</p>
        <p><a href="${doc('LICENSE.md')}">Read reuse conditions</a> · <a href="${doc('SOURCES.md')}">City credits</a> · <a href="data/commuter-bench.zip" download>Download the data</a></p></div></section>
      </div>
    </article>`;
  }

  function start(s, local) {
    const reader = local ? window.readerData(s, local) : s;
    function missing() {
      root.innerHTML = '<div class="loading frame"><h2>Neighborhood data could not load</h2><p>Reload the page or <a href="#results">explore the city study</a>.</p></div>';
    }
    let pending, revision = 0;
    async function labPage(parts, trial=false) {
      if (!local) return missing();
      const request = revision;
      root.innerHTML = '<p class="loading frame" role="status">Loading the agent comparison…</p>';
      root.setAttribute('aria-busy', 'true');
      try {
        pending ||= Promise.all(['models','results','spend'].map(async name => {
          const response = await fetch('data/experiment/' + name + '.json');
          if (!response.ok) throw Error('Study unavailable');
          return response.json();
        }));
        const [models, results, spend] = await pending;
        if (request !== revision) return;
        if (!trial) return window.renderLab(root, s, local, {models,results,spend}, parts);
        const keys = new Set(results.map(r => r.model));
        const comparison = window.readerData({
          ...s, models:models.filter(m => m.profile==='original' || keys.has(m.key)),
          results:[...s.results,...results.filter(r => r.phase==='city')]
        }, {...local, results:[...local.results,...results.filter(r => r.phase==='guided')]});
        window.renderConversations(root, {...comparison, isTrial:true}, parts);
      } catch (error) {
        pending = null;
        if (request === revision) {
          console.error(error);
          root.innerHTML = '<div class="loading frame"><h2>Comparison unavailable</h2><p>Reload to retry or <a href="data/experiment.zip">download the study</a>.</p></div>';
        }
      } finally {
        if (request === revision) root.removeAttribute('aria-busy');
      }
    }
    const routes = {
      lab: ['Agent lab', (_, parts) => labPage(parts)],
      trial: ['Compare conversations', (_, parts) => labPage(parts, true)],
      errands: ['Neighborhood errands', () => local ? window.renderErrands(root, s, local) : missing()],
      shops: ['Shops', (s, parts) => window.renderShops(root, s, parts)],
      performance: ['Performance', (s, parts) => window.renderPerformance(root, s, parts, local)],
      control: ['Control conversation', (s, parts) => local ? window.renderConversations(root, window.readerData(s, local, true), parts) : missing()],
      results: ['Results', (s, parts) => results(s, parts, local)],
      conversations: ['Conversations', (s, parts) => window.renderConversations(root, reader, parts)],
      data: ['Data', (s, parts) => window.renderData(root, reader, parts)],
      methods: ['Methods', s => { methods(s); if (local) window.extendMethods(root, local); }]
    };
    function show() {
      revision++;
      const [page, ...parts] = location.hash.slice(1).split('/').map(v => {
        try { return decodeURIComponent(v); } catch { return ''; }
      });
      const key = Object.hasOwn(routes, page) ? page : 'errands';
      document.querySelectorAll('.mast nav a').forEach(el => {
        if (el.hash === '#' + (key==='control'?'conversations':key==='trial'?'lab':key)) el.setAttribute('aria-current','page');
        else el.removeAttribute('aria-current');
      });
      document.title = routes[key][0] + ' · Commuter Bench';
      document.body.dataset.page = key==='trial' ? 'conversations' : key;
      root.replaceChildren();
      window.scrollTo(0, 0);
      if (!routes[key][1](s, parts)) root.removeAttribute('aria-busy');
    }
    document.querySelector('.skip').addEventListener('click', event => {
      event.preventDefault(); root.focus();
    });
    window.addEventListener('hashchange', () => { show(); root.focus({preventScroll:true}); });
    show();
  }
  Promise.all([fetch('data/study.json').then(r => {
    if (!r.ok) throw Error('Study unavailable');
    return r.json();
  }), window.localStudy().catch(() => null)]).then(([s,local])=>start(s,local)).catch(error => {
    console.error(error);
    root.removeAttribute('aria-busy');
    root.innerHTML = `<div class="loading frame"><h2>The interactive report could not load.</h2><p>Reload the page or <a href="${repo}">read the report on GitHub</a>.</p></div>`;
  });
})();
