(() => {
  'use strict';

  const shortNames = {
    'meta-ember': 'Ember',
    luna: 'Luna',
    haiku: 'Haiku',
    'gemini-31': 'Gemini 3.1',
    'gemini-35': 'Gemini 3.5',
    'tinker-mini': 'Inkling Mini',
    'tinker-small': 'Inkling Small',
    lightning: 'Nemotron'
  };
  const axes = {
    latency: ['Reply time', 'Median time per reply', 'Median'],
    task: ['Cost / task', 'Average cost per task', 'Per task'],
    request: ['Cost / request', 'Average cost per API request', 'Per request']
  };
  const percent = n => n.toFixed(1) + '%';
  const seconds = s => s.toFixed(3) + ' s';
  const money = amount => window.cents(amount, 5);
  const sum = (rows, key) => rows.reduce((n, r) => n + r[key], 0);
  const pass = r => r.passed && !r.review?.critical && r.turns.every(t => t.passed && !t.critical);

  // Check coverage for the whole run before taking a city or matched subset.
  function summarize(models, run, cases) {
    return models.flatMap(({key, name}) => {
      const results = run.results.filter(r => r.model === key);
      const byID = new Map(results.map(r => [r.case_id, r]));
      if (!cases.length || byID.size !== results.length || byID.size !== run.cases.length ||
        !run.cases.every(c => {
          const r = byID.get(c.id);
          return typeof r?.passed === 'boolean' && r.turns.length === c.turns.length;
        })) return [];
      const rows = cases.map(c => byID.get(c.id));
      const times = rows.flatMap(r => r.turns.map(t => t.latency_ms / 1000)).sort((a,b) => a - b);
      const n = times.length, passed = rows.filter(pass).length;
      const calls = sum(rows, 'calls'), cost = sum(rows, 'cost_usd');
      const label = shortNames[key] || name;
      return [{key, name: key === 'lightning' ? 'Nemotron 3.5 Lightning' : name, label,
        passed, total: cases.length, success: 100 * passed / cases.length, calls,
        latency: (times[Math.floor((n - 1) / 2)] + times[Math.floor(n / 2)]) / 2,
        p95: times[Math.ceil(n * .95) - 1], task: cost / cases.length, request: cost / calls}];
    }).sort((a,b) => b.passed - a.passed || a.name.localeCompare(b.name));
  }

  function scale(values, width) {
    const min = Math.min(...values), max = Math.max(...values);
    const span = max - min || max || 1;
    const rough = span / Math.max(2, Math.min(7, width / 94));
    const base = 10 ** Math.floor(Math.log10(rough));
    const step = [1, 2, 2.5, 5, 10].find(k => k * base >= rough) * base;
    const start = Math.max(0, Math.floor((min - span * .06) / step));
    const end = Math.ceil((max + span * .06) / step);
    return {
      ticks: Array.from({length: end - start + 1}, (_, i) => (start + i) * step),
      x: value => width * (value / step - start) / (end - start)
    };
  }

  // Keep the coordinates exact. Move only the labels when models nearly coincide.
  function placeLabels(points, left, right, top, bottom, attempt = 0) {
    const occupied = points.map(({x,y,r}) => ({x, y, w: r + 4, h: r + 4}));
    for (const p of points) {
      const w = p.text.getComputedTextLength() / 2 + 4, h = 10;
      const open = (x,y) => x >= left + w && x <= right - w && y >= top && y <= bottom &&
        occupied.every(b => Math.abs(x - b.x) >= w + b.w || Math.abs(y - b.y) >= h + b.h);
      const dx = w + p.r + 5;
      let best = Infinity, target;
      const steps = Math.ceil((bottom - top) / 21);
      for (let step = -steps; step <= steps; step++) {
        const offset = step * 21;
        for (const side of [dx, -dx, 0, dx + 30, -dx - 30, dx + 60, -dx - 60]) {
          const x = Math.min(right - w, Math.max(left + w, p.x + side)), y = p.y + offset;
          const anchor = Math.max(x - w, Math.min(x + w, p.x));
          const distance = Math.hypot(anchor - p.x, y - p.y);
          if (distance >= best || !open(x,y)) continue;
          // Prefer short leaders that do not cross a label already placed.
          const crossing = occupied.some(b => b.label &&
            Math.abs(2 * b.x - p.x - anchor) < 2 * b.w + Math.abs(anchor - p.x) &&
            Math.abs(2 * b.y - p.y - y) < 2 * b.h + Math.abs(y - p.y));
          const score = distance + (crossing ? 120 : 0);
          if (score < best) {
            target = {x, y, w, h, anchor, distance, label:true};
            best = score;
          }
        }
      }
      if (best >= 120 && attempt < 2) {
        // Give a crowded point first pick before accepting crossed labels.
        return placeLabels([p, ...points.filter(q => p !== q)], left, right, top, bottom, attempt + 1);
      }
      p.leader.removeAttribute('d');
      if (!target) {
        p.text.remove();
        continue;
      }
      occupied.push(target);
      p.text.setAttribute('x', target.x);
      p.text.setAttribute('y', target.y);
      if (target.distance > p.r + 9) {
        const start = (p.r + 1) / target.distance;
        p.leader.setAttribute('d', `M${p.x + (target.anchor - p.x) * start} ${p.y + (target.y - p.y) * start}L${target.anchor} ${target.y}`);
        // Reserve the space along this line for subsequent labels.
        for (let t = 8 / target.distance; t < 1; t += 8 / target.distance) {
          occupied.push({x:p.x + (target.anchor - p.x) * t, y:p.y + (target.y - p.y) * t, w:1, h:1});
        }
      }
    }
  }

  function plot(svg, models, axis) {
    const {clientWidth: width, clientHeight: height} = svg;
    if (!width || !height) return;
    const left = 45, right = width - 27, top = 24, bottom = height - 45;
    const maxRadius = Math.min(18, Math.max(10, (right - left) / 28));
    const maxCost = Math.max(...models.map(m => m.task)) || 1;
    const {ticks, x} = scale(models.map(m => m[axis]), right - left);
    const low = Math.min(...models.map(m => m.success));
    const high = Math.max(...models.map(m => m.success));
    const step = high - low > 80 ? 25 : high - low > 60 ? 20 : 10;
    const first = Math.floor(Math.max(0, low - 1) / step) * step;
    const last = Math.ceil(Math.min(100, high + 1) / step) * step;
    const levels = Array.from({length: 1 + (last - first) / step}, (_, i) => first + step * i);
    const y = value => bottom - (bottom - top) * (value - first) / (last - first);
    const tick = n => axis === 'latency' ? +n.toFixed(5) + ' s' : +(100*n).toFixed(5) + '¢';
    svg.innerHTML = `
      <g class="xp-grid">${levels.map(t => `
        <path d="M${left} ${y(t)}H${right}"/>
        <text x="${left - 10}" y="${y(t)}" text-anchor="end">${t}%</text>`).join('')}
        ${ticks.map(t => `<path d="M${left + x(t)} ${top}V${bottom}"/>
        <text x="${left + x(t)}" y="${bottom + 31}">${tick(t)}</text>`).join('')}
        <path class="xp-axis" d="M${left} ${top}V${bottom}H${right}"/>
      </g>`;
    const points = models.map((m, i) => {
      const cx = left + x(m[axis]), cy = y(m.success);
      // Radius follows the square root so area, not diameter, encodes the price.
      const r = maxRadius * Math.sqrt(m.task / maxCost);
      const group = document.createElementNS(svg.namespaceURI, 'g');
      group.setAttribute('class', 'xp-point');
      group.style.setProperty('--color', window.brandColor(m.key));
      group.dataset.index = i;
      group.innerHTML = `
        <path class="xp-guide" d="M${left} ${cy}H${cx}V${bottom}"/>
        <path class="xp-leader"/>
        <text></text>
        <circle class="xp-ring" cx="${cx}" cy="${cy}" r="${r + 4}"/>
        <circle class="xp-dot" cx="${cx}" cy="${cy}" r="${r}"/>`;
      const text = group.querySelector('text');
      const short = width < 560 ? m.label.replace('Inkling ', '') : m.label;
      text.textContent = width < 275 ? short.replace('Gemini ', 'G ') : short;
      return {x:cx, y:cy, r, group, text, leader:group.querySelector('.xp-leader')};
    });
    // Paint the smallest circles last. Keep model indices in legend order.
    for (const p of [...points].sort((a,b) => b.r - a.r)) svg.append(p.group);
    placeLabels(points, left + 2, width - 2, 13, bottom + 8);
    return points;
  }

  function nameWithLogo(m) {
    const name = document.createElement('span');
    name.className = 'xp-name';
    const logo = window.modelMark(m.key);
    if (logo) name.append(logo);
    name.append(m.name);
    return name;
  }

  function legend(host, models, axis) {
    host.innerHTML = `<div class="xp-columns"><span>Select a model</span><span>Success</span><span>${axes[axis][2]}</span></div>`;
    models.forEach((m,i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'xp-row';
      b.style.setProperty('--color', window.brandColor(m.key));
      b.dataset.index = i;
      b.setAttribute('aria-label', `${m.name}, passed ${m.passed} of ${m.total} tasks (${percent(m.success)}), median reply ${seconds(m.latency)}, ${money(m.task)} per task, ${money(m.request)} per request`);
      b.innerHTML = `<strong>${percent(m.success)}</strong><span>${axis === 'latency' ? seconds(m.latency) : window.cents(m[axis])}</span>`;
      b.prepend(nameWithLogo(m));
      host.append(b);
    });
  }

  function details(host, m) {
    host.className = 'xp-details';
    host.style.setProperty('--color', window.brandColor(m.key));
    host.innerHTML = `<div><small>${m.calls.toLocaleString('en-US')} API requests</small></div>
      <div><small>Tasks passed</small><b>${m.passed} / ${m.total}<span class="xp-rate"> · ${percent(m.success)}</span></b></div>
      <div><small>Median reply</small><b>${seconds(m.latency)}</b></div>
      <div><small>95th percentile</small><b>${seconds(m.p95)}</b></div>
      <div><small>Cost per task</small><b>${money(m.task)}</b></div>
      <div><small>Cost per request</small><b>${money(m.request)}</b></div>`;
    host.firstElementChild.prepend(nameWithLogo(m));
  }

  function tooltip(tip, svg, point, m) {
    tip.className = 'xp-tip';
    tip.style.setProperty('--color', window.brandColor(m.key));
    tip.innerHTML = `<strong></strong>
      <span>Passed <b>${m.passed} / ${m.total} · ${percent(m.success)}</b></span>
      <span>Median reply <b>${seconds(m.latency)}</b></span>
      <span>Cost per task <b>${money(m.task)}</b></span>
      <span>Per request <b>${money(m.request)}</b></span>`;
    tip.firstElementChild.textContent = m.name;
    tip.hidden = false;
    const {x,y,r} = point;
    const width = svg.clientWidth, height = svg.clientHeight;
    const dx = width - tip.offsetWidth, dy = height - tip.offsetHeight;
    // Keep the chosen circle visible. Use the opposite edge on small screens.
    const left = x < width / 2 ? dx - 12 : 48;
    const side = left > x + r + 10 || left + tip.offsetWidth < x - r - 10;
    const top = side ? Math.max(0, Math.min(dy - 30, y - tip.offsetHeight / 2)) :
      y < height / 2 ? dy : 0;
    tip.style.left = (side ? left : dx / 2) + 'px';
    tip.style.top = svg.getBoundingClientRect().top - tip.parentElement.getBoundingClientRect().top + top + 'px';
  }

  window.renderExplorer = (root, study, local, initial = 'guided', linkable = false) => {
    const mixes = {
      guided: {title:'Guided errands', cases:local?.cases, results:local?.results,
        note:'Guided errands give assistants more detail about shop services and tell them which records to check and cite.'},
      control: {title:'Control errands', cases:local?.controlCases, results:local?.control,
        note:'Control errands use a basic directory and general instructions.'},
      city: {title:'All city tasks', ...study,
        note:'The full city study ranges from single questions to conversations with 18 interruptions.'},
      matched: {title:'Matched city tasks', ...study,
        note:'Each four-turn conversation has a counterpart in the other city.'}
    };
    const section = document.createElement('section');
    section.className = 'board xp';
    section.setAttribute('aria-label', 'Task success, reply time and cost for the original models');
    section.innerHTML = `
      <div class="xp-head">
        <h2>Success vs. <em></em></h2>
        <div class="xp-filters">
          <select aria-label="Task set"></select>
          <select aria-label="City"></select>
        </div>
        <div role="group" aria-label="Horizontal axis" class="switcher">
          ${Object.entries(axes).map(([key, [label]]) =>
            `<button type="button" data-axis="${key}">${label}</button>`).join('')}
        </div>
      </div>
      <p class="xp-caption"></p>
      <div class="xp-body">
        <figure>
          <div class="xp-encoding"><span>Task success ↑</span><span>Circle area shows average cost per task</span></div>
          <svg role="img"></svg>
          <div class="xp-tip" aria-hidden="true" hidden></div>
          <figcaption></figcaption>
        </figure>
        <div class="xp-legend" role="group" aria-label="Choose a model"></div>
        <div class="xp-details" aria-live="polite" aria-atomic="true"></div>
      </div>
      <p class="xp-help">Select a circle or model name for details. Use ↑ and ↓ to preview models. One reply can take several API requests. Costs in US cents include failed tasks at list prices.</p>`;
    root.replaceChildren(section);
    const find = selector => section.querySelector(selector);
    const [mix, city] = section.querySelectorAll('select');
    const svg = find('svg'), key = find('.xp-legend'), info = find('.xp-details'), tip = find('.xp-tip');
    for (const [id, run] of Object.entries(mixes)) {
      if (run.cases && run.results) mix.add(new Option(run.title, id));
    }
    const linked = linkable && location.hash.startsWith('#errands/chart/');
    const [setID, modelID, metric, placeID] = linked ? location.hash.split('/').slice(2) : [];
    const start = setID || initial;
    mix.value = mixes[start]?.cases && mixes[start]?.results ? start : 'city';
    let axis = Object.hasOwn(axes, metric) ? metric : 'latency';
    let models = [], points = [], selected, active;

    function save() {
      if (!linkable || !models.length) return;
      const parts = [mix.value, models[selected].key, axis, city.value.toLowerCase() || 'all'];
      history.replaceState(null, '', '#errands/chart/' + parts.map(encodeURIComponent).join('/'));
    }

    function show(index, reveal = false) {
      if (!models.length) return;
      for (const el of section.querySelectorAll('[data-index]')) {
        const current = +el.dataset.index === index;
        el.classList.toggle('xp-active', current);
        if (el.matches('button')) el.setAttribute('aria-pressed', +el.dataset.index === selected);
      }
      if (active !== index) details(info, models[index]);
      if (reveal && points[index]) tooltip(tip, svg, points[index], models[index]);
      else tip.hidden = true;
      active = index;
    }

    function draw() {
      if (!models.length) return;
      points = plot(svg, models, axis) || [];
      show(active ?? selected, !tip.hidden);
    }

    function render() {
      const run = mixes[mix.value];
      const cases = run.cases.filter(c => (mix.value !== 'matched' || c.suite === 'matched') &&
        (!city.value || c.city === city.value));
      const previous = models[selected]?.key || modelID;
      models = summarize(study.models, run, cases);
      selected = Math.max(0, models.findIndex(m => m.key === previous));
      active = null;
      tip.hidden = true;
      find('em').textContent = axis === 'latency' ? 'reply time' : 'cost';
      for (const button of section.querySelectorAll('[data-axis]')) {
        button.setAttribute('aria-pressed', button.dataset.axis === axis);
      }
      find('.xp-body').hidden = !models.length;
      find('.xp-help').hidden = !models.length;
      const left = axis === 'latency' ? 'faster replies' : axis === 'task' ? 'lower cost per task' : 'lower cost per request';
      find('.xp-caption').textContent = models.length ?
        `${cases.length} tasks per model. ${run.note} Every turn must pass. Higher means more passes. Farther left means ${left}.` :
        'No model completed this set.';
      if (!models.length) return;
      const missing = study.models.filter(m => !models.some(row => row.key === m.key));
      if (missing.length) {
        const names = missing.map(m => m.name).join(', ');
        find('.xp-caption').textContent += ' ' + names + ' did not finish the full set.';
      }
      const title = axes[axis][1] + (axis === 'latency' ? ' (seconds)' : ' (US cents)');
      find('figcaption').textContent = title;
      svg.setAttribute('aria-label', `Task success by ${title}. Circle area shows average cost per task. Use the model buttons for exact results.`);
      legend(key, models, axis);
      draw();
    }

    function changeMix(previous = city.value) {
      const all = mix.value === 'city';
      city.replaceChildren(new Option(all ? 'All locations' : 'Both cities', ''));
      for (const place of ['Chicago', 'Philadelphia', ...(all ? ['Classic'] : [])]) {
        city.add(new Option(place === 'Classic' ? 'Single questions' : place, place));
        if (place.toLowerCase() === previous.toLowerCase()) city.value = place;
      }
      render();
    }

    mix.onchange = () => { changeMix(); save(); };
    city.onchange = () => { render(); save(); };
    for (const b of section.querySelectorAll('[data-axis]')) {
      b.onclick = () => {
        axis = b.dataset.axis;
        render();
        save();
      };
    }
    // Use the closest point for overlapping touch targets. Labels also act as targets.
    function target(event) {
      if (event.currentTarget === key || event.target.matches('text')) {
        const row = event.target.closest('[data-index]');
        if (row) return +row.dataset.index;
      }
      if (event.currentTarget !== svg) return;
      const rect = svg.getBoundingClientRect();
      const distances = points.map(p => Math.hypot(p.x - event.clientX + rect.left, p.y - event.clientY + rect.top));
      const nearest = Math.min(...distances);
      const index = distances.indexOf(nearest);
      if (nearest <= Math.max(18, points[index]?.r || 0)) return index;
    }
    for (const el of [svg, key]) {
      el.onpointermove = event => {
        if (event.pointerType === 'touch') return;
        const index = target(event);
        if (index !== undefined && (active !== index || tip.hidden)) show(index, true);
        if (index === undefined && !tip.hidden) show(selected);
      };
      el.onpointerleave = event => { if (event.pointerType !== 'touch') show(selected); };
      el.onclick = event => {
        const index = target(event);
        if (index !== undefined) {
          selected = index;
          show(index, true);
          save();
        } else show(selected);
      };
    }
    key.addEventListener('focusin', event => show(+event.target.dataset.index, true));
    key.addEventListener('focusout', () => show(selected));
    key.addEventListener('keydown', event => {
      if (event.key === 'Escape') show(selected);
      if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return;
      event.preventDefault();
      const next = (+event.target.dataset.index + (event.key === 'ArrowDown' ? 1 : -1) + models.length) % models.length;
      key.querySelector(`[data-index="${next}"]`).focus();
    });
    changeMix(placeID);
    if (linked && modelID !== models[selected]?.key) save();
    new ResizeObserver(draw).observe(svg);
    document.fonts.ready.then(() => {
      draw();
      if (linked && section.isConnected) section.scrollIntoView();
    });
  };
})();
