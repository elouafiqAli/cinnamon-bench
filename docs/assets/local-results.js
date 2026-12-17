(() => {
  'use strict';

  const colors = {haiku:'clay', 'meta-ember':'rust', luna:'seagreen', 'gemini-31':'lake', 'gemini-35':'iris',
    lightning:'gold', 'tinker-small':'berry', 'tinker-mini':'moss'};
  const escape = v => String(v).replace(/[&<>"']/g, c => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  })[c]);
  const name = m => m.key === 'lightning' ? 'Nemotron 3.5 Lightning' : escape(m.name);
  const money = (cost, n) => n ? '$' + (cost / n).toFixed(7) : '—';
  const seconds = ms => (ms / 1000).toFixed(3) + ' s';
  const count = (n, total) => `${n} / ${total}`;
  const sum = (rows, field) => rows.reduce((n, r) => n + r[field], 0);
  const byName = (a,b) => a.model.name.localeCompare(b.model.name);

  // Align by case ID, never by completion order. Partial runs have coverage but no score.
  function summarize(models, cases, results, spend, controlSpend) {
    const complete = [], missing = [];
    for (const model of models) {
      const rows = results.filter(r => r.model === model.key);
      const index = new Map(rows.map(r => [r.case_id, r]));
      const ordered = cases.map(c => index.get(c.id)).filter((r,i) =>
        r && r.turns.length === cases[i].turns.length && typeof r.passed === 'boolean');
      const n = ordered.length;
      if (!n || n !== cases.length || n !== rows.length || n !== index.size) {
        const status = spend?.models?.[model.key];
        const reason = status?.held || status?.pending ? 'missing usage data' :
          status?.rejected ? 'request rejected' :
          !n && !status?.calls && controlSpend?.models?.[model.key]?.rejected ? 'skipped after control rejection' :
          !n ? 'no completed tasks' : 'incomplete run';
        missing.push(`${name(model)} ${count(n,cases.length)} (${reason})`);
        continue;
      }
      const turns = ordered.flatMap(r => r.turns);
      const times = turns.map(t => t.latency_ms).sort((a,b) => a-b);
      const mid = Math.floor(times.length / 2);
      const passed = ordered.map(r => r.passed && r.turns.every(t => t.passed && !t.critical));
      complete.push({model, passed, total:passed.filter(Boolean).length, turns,
        median:(times[mid] + times[Math.floor((times.length-1)/2)]) / 2,
        p95:times[Math.ceil(.95 * times.length)-1], calls:sum(ordered,'calls'),
        list:sum(ordered,'cost_usd'), cache:sum(ordered,'cache_adjusted_usd')});
    }
    complete.sort((a,b) => b.total - a.total || byName(a,b));
    return {complete, missing};
  }

  function table(title, headers, rows) {
    return `<table class="lr-table" aria-label="${title}">
      <thead><tr><th scope="col">Model</th>${headers.map(h => `<th scope="col">${h}</th>`).join('')}</tr></thead>
      <tbody>${rows.map(([m, ...cells]) => `<tr class="${colors[m.key] || 'lake'}">
        <th scope="row">${window.modelMark(m.key)?.outerHTML || '<span class="pin" aria-hidden="true"></span>'}${name(m)}</th>
        ${cells.map((v,i) => `<td data-label="${headers[i]}">${v}</td>`).join('')}
      </tr>`).join('')}</tbody>
    </table>`;
  }

  function success(cases, models) {
    const cities = ['Chicago','Philadelphia'];
    const cityCells = (r, city) => {
      const tasks = cases.map((c,i) => ({...c, pass:r.passed[i]})).filter(c => c.city === city);
      const tiles = tasks.map(c => `<i class="${c.pass ? 'lr-pass' : ''}"
        title="${escape(c.id)} · ${c.pass ? 'Passed' : 'Failed'}"></i>`).join('');
      return `<div class="lr-city"><span aria-hidden="true">${tiles}</span>${count(tasks.filter(c => c.pass).length,tasks.length)}</div>`;
    };
    return table('Errands passed by city', ['Passed', 'Success', ...cities],
      models.map(r => [r.model, `<strong>${count(r.total,cases.length)}</strong>`,
        (r.total * 100 / cases.length).toFixed(1) + '%', ...cities.map(city => cityCells(r, city))]));
  }

  function checks(models) {
    const score = (turns, field) => {
      const n = turns.filter(t => t[field] === true).length;
      return `${count(n,turns.length)}<svg viewBox="0 0 ${turns.length} 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${n}" height="1"/></svg>`;
    };
    return table('Individual checks on scored turns',
      ['Right action', 'Required lookups', 'Exact citations', 'Turn passed'],
      models.map(r => [r.model, ...['decision_correct','required_reads','evidence_grounded','passed']
        .map(field => score(r.turns,field))]));
  }

  function speed(models, price) {
    const rows = [...models].sort((a,b) => a.median - b.median || byName(a,b));
    return table('Reply times and estimated costs in US dollars',
      ['Median reply', '95th percentile', 'Requests', 'Per request', 'Per pass'],
      rows.map(r => [r.model, `<strong>${seconds(r.median)}</strong>`, seconds(r.p95), r.calls,
        money(r[price],r.calls), money(r[price],r.total)]));
  }

  function compare(guided, control, n) {
    const pairs = guided.flatMap(g => {
      const c = control.find(row => row.model.key === g.model.key);
      if (!c) return [];
      const gains = g.passed.filter((v,i) => v && !c.passed[i]).length;
      const losses = g.passed.filter((v,i) => !v && c.passed[i]).length;
      return [{model:g.model, guided:g.total, control:c.total, gains, losses, net:gains-losses}];
    }).sort((a,b) => b.net - a.net || byName(a,b));
    if (!pairs.length) return '<p>No model completed both versions.</p>';
    const signed = value => value > 0 ? '+' + value : String(value).replace('-', '−');
    const change = row => `<div class="lr-delta"><svg viewBox="0 0 ${2*n} 1" preserveAspectRatio="none" aria-hidden="true">
      <rect x="${n-row.losses}" width="${row.losses}" height="1" fill="var(--accent)"/>
      <rect x="${n}" width="${row.gains}" height="1" fill="var(--green)"/>
      <path d="M${n} 0v1" stroke="var(--ink)" vector-effect="non-scaling-stroke"/>
    </svg><strong>${signed(row.net)}</strong></div>`;
    return table('Change in successful tasks from control to guided', ['Control', 'Guided', 'Lost', 'Gained', 'Net change'],
      pairs.map(r => [r.model, count(r.control,n), count(r.guided,n), r.losses, r.gains, change(r)]));
  }

  function buttons(group, label, entries) {
    return `<div class="lr-${group}" role="group" aria-label="${label}">${Object.entries(entries)
      .map(([key, text]) => `<button type="button" data-${group}="${key}">${text}</button>`).join('')}</div>`;
  }

  window.renderLocalResults = (root, study, local) => {
    const {cases, results, control = []} = local;
    const guided = summarize(study.models, cases, results, local.spend, local.controlSpend);
    const baseline = summarize(study.models, cases, control, local.controlSpend);
    const hasControl = control.length > 0;
    const turns = cases.reduce((n,c) => n + c.turns.length, 0);
    const section = document.createElement('section');
    section.className = 'frame board lr';
    section.setAttribute('aria-label', 'Neighborhood task results');
    section.innerHTML = `
      <div class="lr-head"><h2>Did more guidance help?</h2>
        ${hasControl ? buttons('arm','Agent setup',{guided:'Guided',control:'Control',compare:'Compare'}) : ''}
      </div>
      <p class="lr-copy"></p>
      <div class="lr-controls">
        ${buttons('view','Measure',{success:'Task success',checks:'Turn checks',speed:'Time & cost'})}
        ${buttons('price','Token pricing',{list:'List price',cache:'Cache discounts'})}
      </div>
      <div class="lr-chart" aria-live="polite"></div>
      <p class="lr-note"></p>
      <p class="lr-missing"></p>
      <a class="lr-story"></a>`;
    const find = sel => section.querySelector(sel);
    const state = {arm:'guided', view:'success', price:'list'};
    const notes = {
      success:'Each tile represents one errand. A colored tile means the assistant passed all three turns.',
      checks:'We count each question and reply as one turn. Lookups must use the right inputs. Citations must match the records required for that turn. A pass also requires a valid reply and permission for every lookup.',
      speed:'Reply times include lookups. The 95th percentile shows how long it took to receive 95% of replies. For cost per pass, we divide the total cost in US dollars, including failures, by errands passed. A dash means none passed.',
      compare:'Gains are errands passed only with guidance. Losses are errands passed only in the control. Service tags and instructions changed together, so we can’t separate their effects. One tag changed the expected answer on the Philadelphia laundry question.'
    };
    function render() {
      const {arm, view, price} = state;
      const paired = arm === 'compare';
      const selected = arm === 'control' ? baseline : guided;
      const models = selected.complete;
      const profile = {
        guided:'The guided run added details about self-service laundry and bike repair, plus instructions on which records to check and cite.',
        control:'The control run used a basic directory and general instructions.',
        compare:'We ran the same errands twice. Only models that finished both sets appear here.'
      }[arm];
      find('.lr-copy').textContent = `${cases.length} errands · ${turns} turns per model. ${profile}`;
      const story = find('.lr-story');
      story.href = paired ? '#conversations/PHL-L5A/meta-ember/tinker-small' :
        (arm === 'control' ? '#control' : '#conversations') + '/CHI-L1A/meta-ember/haiku';
      story.textContent = paired ? 'Read the Philadelphia laundry conversation →' :
        `See how Ember and Haiku found a bakery in the ${arm} run →`;
      find('.lr-controls').hidden = paired;
      find('.lr-price').hidden = view !== 'speed';
      for (const b of section.querySelectorAll('button')) {
        const field = Object.keys(b.dataset)[0];
        b.setAttribute('aria-pressed', state[field] === b.dataset[field]);
      }
      section.dataset.chart = paired ? 'compare' : view;
      find('.lr-chart').innerHTML = paired ? compare(guided.complete,baseline.complete,cases.length) :
        !models.length ? '<p>No model has completed this set.</p>' :
        view === 'success' ? success(cases,models) : view === 'checks' ? checks(models) : speed(models,price);
      find('.lr-note').textContent = notes[section.dataset.chart] + (view === 'speed' && !paired ?
        (price === 'cache' ? ' Discounts apply to input the provider reported reusing.' : ' List prices exclude cache discounts.') : '');
      const excluded = (group, label) => group.missing.length ?
        `<span>Unscored in the ${label.toLowerCase()} run · ${group.missing.join(' · ')}</span>` : '';
      find('.lr-missing').innerHTML = paired ?
        excluded(guided,'Guided') + excluded(baseline,'Control') : excluded(selected,arm === 'control' ? 'Control' : 'Guided');
    }
    for (const b of section.querySelectorAll('button')) {
      b.addEventListener('click', () => {
        Object.assign(state, b.dataset);
        render();
      });
    }
    render();
    root.append(section);
  };
})();
