(() => {
  'use strict';
  const root = document.querySelector('#main');
  const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const cents = (value, digits = 4) => window.cents(value, digits - 2);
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
  const dot = m => window.modelMark(m.key)?.outerHTML || `<span aria-hidden="true" class="pin"></span>`;
  const link = (c, ...keys) => '#conversations/' + [c, ...keys].map(encodeURIComponent).join('/');
  const chartOptions = {
    matched: ['Matched tasks', 'Each city contributes 24 conversations. A model must pass all four turns to get credit for one conversation.', 'Passed', 'Share passed', 'Chicago', 'Philadelphia'],
    overall: ['All tasks', 'This set combines the 48 matched tasks with single questions, local examples and tests with interruptions.', 'Passed', 'Share passed', 'Turns passed', 'Within 5 s¹'],
    speed: ['Speed', 'Across all 160 tasks, how long did a reply take? The clock runs from the question to the final answer, including lookups.', 'Median', 'Time per turn', '95th percentile', 'Turns'],
    cost: ['Cost', 'Estimated cost of all 160 conversations in US cents at list prices. One reply can take several API requests.', 'Total', 'Total cost', 'Per request', 'Per success']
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
        value = cents(measure(m), 5);
        left = cents(d.cost_per_call_usd, 7); right = cents(d.cost_per_success_usd, 6);
      }
      return `<tr data-brand="${esc(m.key)}"><th scope="row">${dot(m)}${short(m)}</th>
        <td><strong>${value}</strong></td><td><div class="track" aria-hidden="true"><div data-width="${100*measure(m)/top}"></div></div>${extra ? `<span>${extra}</span>` : ''}</td>
        <td data-label="${a}">${left}</td><td data-label="${b}">${right}</td></tr>`;
    }).join('');
    const details = {matched:'Both cities count equally. The bars run from 0 to 100%.',
      overall:'¹ The last column counts passes where each reply took at most five seconds. <a href="#performance">Set a time limit for the whole conversation →</a>',
      speed:'The 95th percentile is the time by which 95% of turns finished. Server load affects these results.',
      cost:'Per success divides the full cost, including failed conversations, by the number passed. Prices exclude cache savings.'};
    const target = document.querySelector('#comparison');
    target.innerHTML = `<p class="intro-copy">${copy}</p>
      <table class="rank"><thead><tr><th scope="col">Model</th><th scope="col">${label}</th><th scope="col">${barLabel}</th><th scope="col">${a}</th><th scope="col">${b}</th></tr></thead><tbody>${html}</tbody></table>
      <p class="aside-text">${details[key]}</p>`;
    root.querySelector('.headline').hidden = key !== 'matched';
    window.applyBrandColors(target);
    target.querySelectorAll('[data-width]').forEach(el => el.style.width = el.dataset.width + '%');
  }

  function example(s, challenger) {
    const ids = ['meta-ember', challenger];
    const c = s.cases.find(c => c.id === 'CHI-M11');
    const box = ids.map(id => {
      const turn = s.results.find(r => r.case_id === c.id && r.model === id).turns[1];
      const model = s.models.find(m => m.key === id);
      return `<div class="sample-reply" data-brand="${esc(model.key)}"><div>${dot(model)}${short(model)} <small class="${turn.passed ? 'yes' : 'no'}">${turn.passed ? 'Pass' : 'Miss'}</small></div>
        <blockquote>${esc(turn.answer || 'No public answer available.')}</blockquote></div>`;
    }).join('');
    return `<section class="field-note frame">
      <div>${head('Chicago · Turn 2 of 4', 'Same address. One pass.', 'Both assistants gave the right address for Austin-Irving. Ember cited the branch record it had just looked up. Luna cited a record its search didn’t return. The app couldn’t verify Luna’s citation.')}
        <a class="to" href="${link(c.id, ...ids)}">See the searches in turn 2 <span>→</span></a></div>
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
    return `<section class="block frame">${head('Task breakdown', 'Where did the assistants struggle?', 'Each topic has six matched tasks, three per city. Darker cells mean more passes. Choose a cell to read a miss, or a success if the model passed all six.')}
      <div class="table-scroll" tabindex="0" role="region" aria-label="Passes by task and model"><table class="matrix"><thead><tr><th scope="col">Task</th>${items.map(m => `<th scope="col">${short(m)}</th>`).join('')}</tr></thead><tbody>${familyRows}</tbody></table></div>
      <p class="aside-text">A library can be close on the map. Does the record show a step-free route? <a href="#conversations/CHI-M41/meta-ember/luna">See the Chinatown example →</a></p>
    </section>`;
  }

  function interruptions(s) {
    return `<section class="frame block context-grid">
      <div>${head('Conversation memory', 'What survives an interruption?', 'We repeated 16 tasks with 0, 6 or 18 unrelated exchanges before the last question. Ember passed 13 of 16 at every length. Each assistant saw the last six exchanges and a reminder of earlier requests. Each bar counts full passes out of 16.')}
      <a class="to" href="#conversations/CHI-C1-18/meta-ember/luna">Follow 18 interruptions →</a></div>
      <div class="table-scroll"><table class="history"><thead><tr><th>Model</th>${[0,6,18].map(n => `<th>${n} extra</th>`).join('')}</tr></thead>
      <tbody>${models(s).map(m => `<tr data-brand="${esc(m.key)}"><th scope="row"><span class="history-name">${dot(m)}${short(m)}</span></th>${[0,6,18].map(n => {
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
    target.innerHTML = head('Head to head', 'Did they solve the same tasks?', 'Pick two assistants. Open a group to see which of the 48 matched tasks they passed, then select a task to compare replies.')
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
        `<p><strong>${line}</strong> The difference in pass rates (A minus B) was ${pp(diff/48)} percentage points. When we resampled the eight groups of related tasks, the middle 95% of gaps ran from ${pp(interval[0])} to ${pp(interval[1])} points. <a href="#methods/grading">How we estimated the gap</a></p>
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
    const challenger = 'luna';
    const matched = s.metrics.paired.find(p => p.a === 'meta-ember' && p.b === 'luna');
    root.innerHTML = `<div class="article">
      <section class="hero frame">
        <div class="hero-copy"><div class="route-label"><i></i>Chicago<span></span>Philadelphia</div>
          <h1>Which <em>Austin</em><br>library?</h1>
          <p>You ask for the address of Chicago’s Austin library. Your friend meant Austin-Irving. Can the assistant switch branches and show where the new address came from?</p>
          <div class="actions"><a class="solid" href="${link('CHI-M11','meta-ember',challenger)}">Read both replies <span>→</span></a><a href="#overview/scores/matched/passed/all">All setups →</a></div></div>
        <img src="assets/line.svg" alt="An illustrated commuter train crosses a viaduct between Chicago and Philadelphia at sunset." width="820" height="350">
      </section>
      ${example(s, challenger)}
      <div id="city-explorer" class="frame"></div>
      <section class="frame board">
        <div class="board-top"><h2>City results</h2><div role="group" aria-label="Chart metric" class="switcher">${Object.entries(chartOptions).map(([id,[name]]) => `<button type="button" data-option="${id}" aria-pressed="${id === 'matched'}">${name}</button>`).join('')}</div></div>
        <p class="aside-text">Each of the eight original models faced 160 tasks. To compare Chicago and Philadelphia, start with the 24 pairs of tasks that ask the same thing in both cities.</p>
        <div id="comparison" aria-live="polite"></div>${unavailable(s)}
        <div class="headline"><strong>28 of 48</strong><p>Muse Ember led the original models with 14 passes in each city. It missed at least one step in the other 20 tasks. ${matched?.ci95 ? `Its lead over GPT-6 Luna was ${(matched.delta * 100).toFixed(1)} percentage points. The 95% interval spans ${(matched.ci95[0]*100).toFixed(1)} to ${(matched.ci95[1]*100).toFixed(1)} points across eight task families.` : ''} <a href="#methods/grading">How scoring works</a></p></div>
      </section>
      <section class="block frame pair-panel"></section>${families(s)}${interruptions(s)}
      <div class="more frame"><div><div class="route-label">Philadelphia · Local example</div><h2>Which market takes SNAP?</h2><a href="#conversations/PHL-S3B/meta-ember/luna">See how two assistants answered →</a></div>
      <div><div class="route-label">Public data</div><h2>Check the evidence</h2><a href="#data">Browse questions, replies and records →</a></div></div>
    </div>`;
    window.applyBrandColors(root);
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

  // Fetch only the pages a reader visits. Keep the landing page independent
  // of the raw transcripts, and let a failed fetch be retried on navigation.
  const files = new Map();
  function once(key, load) {
    if (!files.has(key)) files.set(key, load().catch(error => {
      files.delete(key);
      throw error;
    }));
    return files.get(key);
  }
  function json(url) {
    return once(url, async () => {
      const r = await fetch(url);
      if (!r.ok) throw Error('Could not load ' + url);
      return r.json();
    });
  }
  function asset(name) {
    return once(name, () => new Promise((resolve,reject) => {
      const tag = document.createElement('script');
      tag.src = 'assets/' + name + '.js';
      tag.onload = resolve;
      tag.onerror = () => reject(Error('Could not load ' + name));
      document.head.append(tag);
    }));
  }
  function pageAssets(name) {
    const href = 'assets/' + name + '.css';
    const style = once(href, () => new Promise((resolve, reject) => {
      const link = document.createElement('link');
      link.rel = 'stylesheet';
      link.href = href;
      link.onload = resolve;
      link.onerror = () => {
        link.remove();
        reject(Error('Could not load ' + href));
      };
      document.querySelector('link[href="assets/guide.css"]').before(link);
    }));
    return Promise.all([style, asset(name)]);
  }
  const study = () => json('data/study.json');
  window.loadEffort = name => json('data/effort/' + name + '.json');
  window.effortLink = (id, a, b, section='') =>
    '#effort/' + [id, a, b, section].filter(Boolean).map(encodeURIComponent).join('/');
  const localStudy = () => once('local', async () => {
    await asset('errands');
    return window.localStudy();
  });
  const scope = document.querySelector('#include-large');
  scope.checked = false;
  window.benchLarge = () => scope.checked;
  const include = key => scope.checked || !window.isLargeSetup(key);
  const loadFullLab = () => once('followup', async () => {
    const loadRun = dir => Promise.all(['models','results','spend'].map(name =>
      json('data/' + dir + '/' + name + '.json')));
    const [[models,results,spend],[added,answers,lunaSpend]] =
      await Promise.all([loadRun('experiment'),loadRun('luna')]);
    return {models:[...models,...added], results:[...results,...answers],spend,lunaSpend};
  });
  window.loadLab = async () => {
    const lab = await loadFullLab();
    return {
      ...lab,
      models: lab.models.filter(m => include(m.key)),
      results: lab.results.filter(r => include(r.model))
    };
  };

  function visibleOverview(summary) {
    const models = summary.models.filter(m => include(m.key));
    const modelCount = new Set(models.map(window.benchModelName)).size;
    return {...summary, models, modelCount};
  }

  // The last edition used short links to the script reader. Keep shared
  // conversations and selected metrics in place when following those links.
  function route() {
    const [page, ...parts] = location.hash.slice(1).split('/').map(value => {
      try { return decodeURIComponent(value); } catch { return ''; }
    });
    if (page === 'try') return ['effort','PHL-L4B-remembered','meta-ember','haiku','reader'];
    if (page === 'method') return ['methods'];
    if (page === 'read') {
      const [id='PHL-L4B-missing',a='meta-ember',b='haiku'] = parts;
      return ['effort',id,a,b,'reader'];
    }
    if (page === 'compare') {
      if (parts[0] === 'tasks') return ['overview','scores'];
      if (parts[0] === 'speed') return ['performance','scripts'];
      if (parts[0] === 'rates') return ['performance','rates'];
    }
    const sections = {finding:'budget',snapshot:'scores',offramp:'examples'};
    if (Object.hasOwn(sections,page)) return ['overview',sections[page]];
    return [Object.hasOwn(titles,page) ? page : 'overview', ...parts];
  }

  function offerScope(key, parts) {
    const used = new Set(parts);
    const compact = parts.map(part => {
      if (include(part)) return part;
      const peer = ['ember-v2','haiku-v2','luna'].find(key => !used.has(key)) || 'meta-ember';
      used.add(peer);
      return peer;
    });
    if (key === 'lab' && parts[0] === 'size') compact.length = 0;
    root.innerHTML = `<section class="frame" id="scope-gate">
      <h1>Include larger models?</h1>
      <p>This link uses a larger model. Include all 19 setups to open it, or continue with the 14 compact setups.</p>
      <div class="ov-actions"><button class="solid" type="button">Include larger models</button>
      <a>Continue with compact models</a></div>
    </section>`;
    root.querySelector('a').href = '#' + [key, ...compact].map(encodeURIComponent).join('/');
    root.querySelector('button').onclick = () => {
      scope.checked = true;
      scope.dispatchEvent(new Event('change'));
      root.focus({preventScroll:true});
    };
  }

  const titles = {
    compare:'Behavior radar',
    overview:'Overview', lab:'Compare models', effort:'When to ask', trial:'Compare conversations',
    errands:'Neighborhood errands', shops:'Cities', performance:'Time and cost',
    control:'Control conversation', results:'City tasks', conversations:'Conversations',
    data:'Data', methods:'Methods'
  };
  const sections = document.querySelector('.sections');
  document.querySelector('.skip').addEventListener('click', e => {
    e.preventDefault();
    root.focus();
    root.scrollIntoView();
  });
  // Native fragment navigation has no target for a route already on screen.
  document.querySelectorAll('.mast a[href^="#"], .sections a').forEach(a => {
    a.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || a.hash !== location.hash) return;
      e.preventDefault();
      const target = a.hash === '#lab/size' ? root.querySelector('#size-title') : root;
      target?.focus({preventScroll:true});
      if (target === root) window.scrollTo(0,0);
      else target?.scrollIntoView();
    });
  });
  function navigation(key, parts) {
    const group = {
      control:'conversations', trial:'conversations', errands:'compare', lab:'compare',
      results:'compare', effort:'compare', overview: parts.length ? 'overview/scores' : 'overview'
    }[key] || key;
    const current = key === 'lab' && parts[0] === 'size' ? 'lab/size' : key;
    sections.hidden = group !== 'compare';
    sections.querySelector('a[href="#lab/size"]').hidden = !scope.checked;
    document.querySelectorAll('.mast nav a, .sections a').forEach(a => {
      const active = a.closest('.sections') ? current : group;
      if (a.hash === '#' + active) a.setAttribute('aria-current','page');
      else a.removeAttribute('aria-current');
    });
    document.title = titles[key] + ' · Cinnamon Bench';
    document.body.dataset.page = key === 'trial' ? 'conversations' : key;
  }
  const modules = {
    compare:['radar'], methods:['methods'], effort:['effort'], shops:['shops'], performance:['performance'],
    control:['conversations'], conversations:['conversations'], trial:['conversations'],
    lab:['lab'], data:['catalog'], results:['explore'], errands:['explore','local-results']
  };
  let revision = 0;
  async function show() {
    const n = ++revision;
    const [key, ...parts] = route();
    navigation(key, parts);
    root.setAttribute('aria-busy','true');
    root.innerHTML = '<p class="loading frame" role="status">Loading ' + titles[key].toLowerCase() + '…</p>';
    window.scrollTo(0,0);
    try {
      if (parts.some(part => !include(part)) || (!scope.checked && key === 'lab' && parts[0] === 'size')) {
        return offerScope(key, parts);
      }
      const overview = key === 'overview' || key === 'methods';
      const downloads = key === 'data' && parts[0] === 'downloads';
      const pricing = key === 'performance' && ['scripts','rates'].includes(parts[0]);
      const usePanel = !overview && !downloads && !pricing && !['shops','effort','compare'].includes(key);
      const trial = key === 'trial' || (key === 'conversations' && !parts.length);
      const [s, local, lab, summary, effort] = await Promise.all([
        usePanel && study(), usePanel && localStudy().catch(()=>null),
        (trial || key === 'lab') && window.loadLab(), overview && json('assets/overview.json'),
        key === 'overview' && window.loadEffort('summary'),
        ...(modules[key] || []).map(pageAssets)
      ]);
      if (n !== revision) return;
      if (usePanel && !local && !['results','performance','data'].includes(key)) throw Error('Missing neighborhood data');
      if (trial) {
        const keys = new Set(lab.results.map(r=>r.model));
        const comparison = window.readerData({
          ...s, models:lab.models.filter(m=>m.profile==='original' || keys.has(m.key)),
          results:[...s.results,...lab.results.filter(r=>r.phase==='city')]
        }, {...local, results:[...local.results,...lab.results.filter(r=>r.phase==='guided')]});
        return window.renderConversations(root,{...comparison,isTrial:true},parts.length ? parts : ['CHI-L1B','haiku','meta-ember']);
      }
      switch (key) {
        case 'overview': return window.renderOverview(root,visibleOverview(summary),parts,
          effort.setups.filter(m => include(m.key)));
        case 'compare': return await window.renderRadar(root,parts,() => n === revision);
        case 'effort': return await window.renderEffort(root,parts,() => n === revision);
        case 'methods':
          window.renderCostGuide = el => window.costGuide(el,visibleOverview(summary));
          return window.renderMethods(root,null,null,parts);
        case 'shops': return await window.renderShops(root,null,parts);
        case 'lab': return window.renderLab(root,s,local,lab,parts);
        case 'results': return results(s,parts,local);
        case 'errands': return window.renderErrands(root,s,local);
        case 'performance': return await window.renderPerformance(root,s,parts,local);
        case 'control': return window.renderConversations(root,window.readerData(s,local,true),parts);
        case 'conversations': return window.renderConversations(root,window.readerData(s,local),parts);
        case 'data': return await window.renderData(root,local ? window.readerData(s,local) : s,parts,local);
      }
    } catch(error) {
      if (n !== revision) return;
      console.error(error);
      const fallback = key === 'effort' ? '<a href="#data/downloads">open the downloads</a>' :
        '<a href="https://github.com/elouafiqAli/cinnamon-bench">read the report on GitHub</a>';
      root.innerHTML = `<div class="loading frame" role="alert"><h1>Couldn’t load ${titles[key]}</h1>
        <p><button type="button" class="retry-page">Try again</button> or ${fallback}.</p></div>`;
      root.querySelector('.retry-page').onclick = () => { show(); root.focus({preventScroll:true}); };
    } finally {
      if (n === revision) root.removeAttribute('aria-busy');
    }
  }
  scope.addEventListener('change', async () => {
    const activeSection = Array.from(root.querySelectorAll('.ov > section, .ov-priorities'))
      .filter(el => el.getBoundingClientRect().top < innerHeight / 2).pop();
    const targetClass = activeSection?.classList[0];
    const top = activeSection?.getBoundingClientRect().top;
    const id = revision + 1;
    await show();
    if (revision !== id || !targetClass) return;
    const target = root.querySelector('.' + targetClass);
    if (target) window.scrollBy(0, target.getBoundingClientRect().top - top);
  });
  window.addEventListener('labchange', () => navigation('lab', []));
  window.addEventListener('hashchange', () => {
    if (root.querySelector('.effort-study')?.restore?.()) return;
    show();
    root.focus({preventScroll:true});
  });
  show();
})();
