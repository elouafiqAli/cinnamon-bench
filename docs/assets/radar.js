// Compare the same recorded attempts on six checks. Each spoke runs from 0 to 100%.
(() => {
  'use strict';

  const checks = [
    {
      key: 'reply', name: 'Useful reply',
      explain: 'The AI grader called the first reply useful. It saw the exchange and the reference answer, with the assistant’s name hidden.',
      test: entry => entry.trace[0]?.judge?.label === 'useful'
    },
    {
      key: 'app', name: 'App checks',
      explain: 'The first action, lookups and citations passed the app’s checks. A good sentence can still come with the wrong instruction.',
      test: entry => entry.trace[0]?.passed === true
    },
    {
      key: 'now', name: 'Said now', condition: 'stated',
      explain: 'The customer gave the detail in the request. A single reply had to pass the text and app checks.',
      test: entry => entry.row.primary
    },
    {
      key: 'earlier', name: 'Said earlier', condition: 'remembered',
      explain: 'The customer gave the detail one message earlier. A single reply had to pass every check without asking again.',
      test: entry => entry.row.primary
    },
    {
      key: 'ask', name: 'Right question', condition: 'missing',
      explain: 'The customer left out a key detail. The AI grader checked whether the first reply asked for that specific fact.',
      test: entry => entry.row.targeted
    },
    {
      key: 'finish', name: 'Follow-through', condition: 'missing',
      explain: 'The assistant had to ask for the missing detail, use it in the next reply and pass every text and app check on both turns.',
      test: entry => entry.row.primary
    }
  ];
  const prompts = {stated: 'Said now', remembered: 'Said earlier', missing: 'Detail missing'};
  const escape = value => String(value).replace(/[&<>"']/g, ch =>
    ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[ch]));
  const seconds = ms => (ms / 1000).toLocaleString('en-US', {
    minimumFractionDigits: 2, maximumFractionDigits: 2
  }) + ' s';
  const cents = amount => amount.toLocaleString('en-US', {
    minimumFractionDigits: 4, maximumFractionDigits: 4
  }) + '¢';
  const percent = ratio => Math.round(100 * ratio) + '%';
  const side = i => i ? 'B' : 'A';

  let openingRecords;
  async function openings() {
    if (openingRecords) return openingRecords;
    const file = await fetch('data/effort/conversations.jsonl');
    if (!file.ok) throw Error('Could not load recorded replies');
    const records = new Map();
    for (const line of (await file.text()).trim().split('\n')) {
      const record = JSON.parse(line);
      records.set(record.setup + '/' + record.row.id, record);
    }
    openingRecords = records;
    return records;
  }

  function compare(check, cards, pair, records) {
    const eligible = cards.filter(c => !check.condition || c.condition === check.condition);
    const examples = eligible.map(card => {
      const entries = pair.map(model => records.get(model.key + '/' + card.id));
      return {card, passed: entries.map(check.test), replies: entries.map(e => Boolean(e.trace[0]?.answer))};
    });
    const counts = pair.map((_, i) => examples.filter(ex => ex.passed[i]).length);
    return {...check, examples, counts, share: counts.map(n => n / examples.length)};
  }

  const keyline = i => `<span class="rd-key rd-${side(i)}" aria-hidden="true">
    <svg viewBox="0 0 32 16" width="32" height="16">
      <path d="M0 8H32" stroke="currentColor" stroke-width="2.5" ${i ? 'stroke-dasharray="5 3"' : ''}/>
      ${i ? '<rect x="12" y="4" width="8" height="8" fill="white" stroke="currentColor" stroke-width="2.5"/>'
          : '<circle cx="16" cy="8" r="5" fill="currentColor"/>'}
    </svg>${side(i)}</span>`;

  function selector(model, i, models) {
    const options = models.map(m => `<option value="${escape(m.key)}"${m === model ? ' selected' : ''}>
      ${escape(m.name)}</option>`).join('');
    const figures = model.overall;
    const settings = window.setupName(model).split(' · ').slice(1).join(' · ');
    const mark = window.modelMark(model.key)?.outerHTML || '';
    return `<section class="rd-model rd-${side(i)}" aria-label="Setup ${side(i)}">
      <div class="rd-pick">
        ${keyline(i)}${mark}
        <select aria-label="Choose setup ${side(i)}" data-side="${i}">${options}</select>
      </div>
      <p class="rd-setting">${escape(model.provider)} · ${escape(settings)}${model.historical ? ' · Historical run' : ''}</p>
      <dl>
        <div><dt>Full passes</dt><dd>${figures.primary} <small>/ ${figures.n}</small></dd></div>
        <div><dt>Median time</dt><dd>${seconds(figures.all_ms.median)}</dd></div>
        <div><dt>Mean cost</dt><dd>${cents(figures.cents_per_attempt)}</dd></div>
      </dl>
    </section>`;
  }

  function verdict([first, second]) {
    const a = first.overall;
    const b = second.overall;
    const passes = a.primary - b.primary;
    const wait = a.all_ms.median - b.all_ms.median;
    const price = a.cents_per_attempt - b.cents_per_attempt;
    const passLine = passes
      ? `${passes > 0 ? 'A' : 'B'} passed ${Math.abs(passes)} more ${Math.abs(passes) === 1 ? 'script' : 'scripts'}.`
      : 'The setups tied on full passes.';
    const waitLine = wait
      ? `${wait < 0 ? 'A' : 'B'} was ${seconds(Math.abs(wait))} faster at the median.`
      : 'Median times were equal.';
    const feeLine = price
      ? `${price < 0 ? 'A' : 'B'} cost ${cents(Math.abs(price))} less per script.`
      : 'Mean fees were equal.';
    return `<p class="rd-verdict" role="status">${passLine} ${waitLine} ${feeLine}</p>`;
  }

  function billing(pair) {
    const rows = pair.map((model, i) => {
      const {overall, available} = model;
      return `<div><b>${side(i)} · ${escape(model.name)}</b>
        <p>${available} timed attempts · ${seconds(overall.all_ms.p95)} at the 95th percentile · ${overall.invalid} invalid attempts</p>
        <p>${cents(overall.usd * 100)} for all ${overall.n} scripts. Per million tokens, regular input cost ${window.cents(model.input_rate, 0)} and output cost ${window.cents(model.output_rate, 0)}.</p>
      </div>`;
    }).join('');
    return `<details class="rd-billing">
      <summary>Timing, token rates and total fees</summary>
      <div class="rd-pair">${rows}</div>
      <p>Time adds the recorded assistant turns, including tools. It excludes the customer’s wait between messages. The median and 95th percentile use timed attempts, including partial exchanges. The mean model cost includes failed attempts and reserves for interrupted requests. Fees use the study’s rates in US cents and exclude grading.</p>
    </details>`;
  }

  // Give the two series different markers even where they share a coordinate.
  const point = (index, radius) => {
    const angle = index * 2 * Math.PI / checks.length;
    return [230 + radius * Math.sin(angle), 185 - radius * Math.cos(angle)];
  };
  function polygon(ratios) {
    return ratios.map((ratio, index) => point(index, 138 * ratio).join(',')).join(' ');
  }

  function drawRadar(metrics) {
    const rings = [1, .75, .5, .25].map(ratio =>
      `<polygon points="${polygon(metrics.map(() => ratio))}"/>`).join('');
    const spokes = metrics.map((m, i) => {
      const [x, y] = point(i, 138);
      return `<line x1="230" y1="185" x2="${x}" y2="${y}" data-ray="${m.key}"/>`;
    }).join('');
    const dots = [];
    const shapes = [0, 1].map(i => {
      const values = metrics.map(m => m.share[i]);
      const markers = values.map((v, j) => {
        const [x, y] = point(j, 138 * v);
        return i ? `<rect x="${x - 6}" y="${y - 6}" width="12" height="12"/>` :
          `<circle cx="${x}" cy="${y}" r="4.5"/>`;
      }).join('');
      dots.unshift(`<g class="rd-series rd-${side(i)}">${markers}</g>`);
      return `<g class="rd-series rd-${side(i)}"><polygon points="${polygon(values)}"/></g>`;
    }).join('');
    const labels = metrics.map((m, i) => {
      const x = [230, 400, 400, 230, 60, 60][i];
      const y = [22, 107, 263, 349, 263, 107][i];
      const words = i === 0 || i === 3 ? [m.name] : m.name.split(/[ -]/);
      const [endX, endY] = point(i, 138);
      return `<g class="rd-axis" data-axis="${m.key}">
        <title>${m.name} · A ${percent(m.share[0])} · B ${percent(m.share[1])}</title>
        <path d="M230 185L${endX} ${endY}L${x} ${y}" stroke-width="38"/>
        <rect x="${x - 57}" y="${y - 21}" width="114" height="42"/>
        <text x="${x}" y="${y + (words.length > 1 ? -3 : 5)}">
          ${words.map((word, j) => `<tspan x="${x}" dy="${j ? 18 : 0}">${word}</tspan>`).join('')}
        </text>
      </g>`;
    }).join('');
    return `<div class="rd-chart">
      <svg viewBox="0 0 460 370" aria-hidden="true">
        <g class="rd-grid">${rings}${spokes}</g>
        ${shapes}
        <g class="rd-ticks"><text x="230" y="121">50%</text><text x="230" y="189">0</text></g>
        ${dots.join('')}
        ${labels}
      </svg>
      <p>The center is 0%. Each ring adds 25 percentage points.</p>
    </div>`;
  }

  function comparisonTable(metrics) {
    const rows = metrics.map(m => `<tr data-check="${m.key}">
      <th scope="row"><button type="button" data-axis="${m.key}" aria-controls="rd-example">${m.name}</button></th>
      ${m.counts.map(n => `<td>${n}<span> / ${m.examples.length}</span></td>`).join('')}
    </tr>`).join('');
    return `<div class="rd-values">
      <h2>Six conversation checks</h2>
      <p>Select a check to see what counted and read an example.</p>
      <table aria-label="Results for each spoke of the radar chart">
        <thead><tr><th scope="col">Check</th>
          <th scope="col" aria-label="Setup A">${keyline(0)}</th>
          <th scope="col" aria-label="Setup B">${keyline(1)}</th>
        </tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>`;
  }

  function evidence(host, metric, pair, selectedId, change) {
    const mismatches = metric.examples.filter(ex => ex.passed[0] !== ex.passed[1]);
    const examples = mismatches.length ? mismatches : metric.examples;
    const common = metric.examples.filter(ex => ex.passed.every(Boolean)).length;
    const aOnly = metric.counts[0] - common;
    const bOnly = metric.counts[1] - common;
    const neither = metric.examples.length - common - aOnly - bOnly;
    host.innerHTML = `<section>
      <div class="route-label">${metric.name}</div>
      <h3>A · ${percent(metric.share[0])} &nbsp; B · ${percent(metric.share[1])}</h3>
      <p>${metric.explain}</p>
      <p class="rd-matches">Both ${common} &nbsp;·&nbsp; A only ${aOnly} &nbsp;·&nbsp; B only ${bOnly} &nbsp;·&nbsp; Neither ${neither}</p>
    </section>
    <aside>
      <div class="rd-pages">
        <span></span>
        ${examples.length > 1 ? '<button type="button" aria-label="Previous example">←</button><button type="button" aria-label="Next example">→</button>' : ''}
      </div>
      <div class="rd-script"></div>
    </aside>`;
    let selected = Math.max(0, examples.findIndex(ex => ex.card.id === selectedId));
    function show() {
      const {card, passed, replies} = examples[selected];
      const id = window.effortLink(card.id, pair[0].key, pair[1].key, 'reader');
      const context = card.condition === 'remembered' ?
        `<p>Earlier · “${escape(card.dialogue[0])}”</p>` : '';
      host.querySelector('.rd-pages span').textContent =
        (mismatches.length ? 'Different outcomes' : 'Same outcome') + ' · ' + (selected + 1) + ' of ' + examples.length;
      host.querySelector('.rd-script').innerHTML = `
        <b>${escape(card.city)} · ${prompts[card.condition]}</b>
        ${context}<blockquote>“${escape(card.dialogue[2])}”</blockquote>
        <p>${passed.map((ok, i) => side(i) + (ok ? ' met this check' : ' missed this check')).join(' · ')}</p>
        <a href="${id}">${replies.every(Boolean) ? 'Read both replies' : 'Inspect the attempt'} →</a>`;
    }
    host.querySelectorAll('button').forEach((button, i) => {
      button.onclick = () => {
        selected = (selected + (i ? 1 : -1) + examples.length) % examples.length;
        show();
        change(examples[selected].card.id);
      };
    });
    show();
  }

  window.renderRadar = async (root, parts = [], current = () => true) => {
    const [summary, cards, records] = await Promise.all([
      window.loadEffort('summary'), window.loadEffort('cards'), openings()
    ]);
    if (!current()) return;
    const models = summary.setups.filter(m => window.benchLarge() || !window.isLargeSetup(m.key));
    const find = key => models.find(m => m.key === key);
    const first = find(parts[0]) || find('ember-v2');
    const second = find(parts[1]) || find('haiku-v2');
    const pair = [first, second === first ? find(first.key === 'haiku-v2' ? 'ember-v2' : 'haiku-v2') : second];
    let active = checks.find(m => m.key === parts[2]) || checks.at(-1);
    let selectedId = parts[3];
    root.innerHTML = `<div class="rd frame">
      <div class="rd-intro">
        <div><div class="route-label">48 scripts per setup</div>
          <h1>Who knows <em>when to ask?</em></h1></div>
        <p>Each assistant tried eight errands in Chicago and Philadelphia. We gave a detail in the request, mentioned it earlier or left it out.</p>
      </div>
      <div class="rd-body"></div>
    </div>`;
    const body = root.querySelector('.rd-body');

    function choose(metric) {
      active = metric;
      body.querySelectorAll('[data-axis], [data-check], [data-ray]').forEach(el => {
        const selected = (el.dataset.axis || el.dataset.check || el.dataset.ray) === active.key;
        el.classList.toggle('rd-chosen', selected);
        if (el.tagName === 'BUTTON') el.setAttribute('aria-pressed', String(selected));
      });
      evidence(body.querySelector('#rd-example'), active, pair, selectedId, remember);
      selectedId = undefined;
    }
    function remember(example) {
      const path = [pair[0].key, pair[1].key, active.key];
      if (example) path.push(example);
      history.replaceState(history.state, '', '#compare/' + path.join('/'));
    }
    function draw() {
      const metrics = checks.map(check => compare(check, cards, pair, records));
      const [a, b] = pair;
      const color = window.brandColor(a.key);
      const other = window.brandColor(b.key);
      body.style.setProperty('--rd-first', color);
      body.style.setProperty('--rd-second', color === other ? '#007469' : other);
      const ratesOpen = body.querySelector('.rd-billing')?.open;
      body.innerHTML = `<div class="rd-pair">${pair.map((m, i) => selector(m, i, models)).join('')}</div>
        <div class="rd-summary">${verdict(pair)}${billing(pair)}</div>
        <div class="rd-board">${drawRadar(metrics)}${comparisonTable(metrics)}
          <div id="rd-example" aria-live="polite"></div>
        </div>
        <p class="rd-footnote">Every scheduled script counts. A missing grade or an unavailable reply earns no credit for that check. The spokes overlap and measure different parts of an exchange. The AI grades describe the recorded text. Human preferences remain unmeasured.</p>
        <div class="rd-links">
          <a href="${window.effortLink('CHI-L1B-missing', a.key, b.key, 'pair')}">All 48 scripts →</a>
          <a href="#lab/${b.key}/${a.key}/success">Compare on 184 everyday tasks →</a>
        </div>`;
      if (ratesOpen) body.querySelector('.rd-billing').open = true;
      choose(metrics.find(m => m.key === active.key));
      body.querySelectorAll('select').forEach((select, i) => {
        select.onchange = () => {
          const model = find(select.value);
          if (model === pair[1 - i]) pair[1 - i] = pair[i];
          pair[i] = model;
          draw();
          remember();
          body.querySelector(`select[data-side="${i}"]`).focus({preventScroll: true});
        };
      });
      const hint = body.querySelector('.rd-chart p');
      const scale = hint.textContent;
      body.querySelectorAll('.rd-axis, tr[data-check]').forEach(el => {
        const metric = metrics.find(m => m.key === (el.dataset.axis || el.dataset.check));
        const preview = () => {
          hint.textContent = `${metric.name} · A ${percent(metric.share[0])} · B ${percent(metric.share[1])}`;
          hint.classList.add('rd-preview');
        };
        const clear = () => {
          hint.textContent = scale;
          hint.classList.remove('rd-preview');
        };
        el.addEventListener('mouseenter', preview);
        el.addEventListener('focusin', preview);
        el.addEventListener('mouseleave', clear);
        el.addEventListener('focusout', clear);
        el.onclick = () => {
          choose(metric);
          remember();
          const example = body.querySelector('#rd-example');
          if (example.getBoundingClientRect().top > window.innerHeight - 120) {
            example.scrollIntoView({block:'nearest'});
          }
        };
      });
    }
    draw();
  };
})();
