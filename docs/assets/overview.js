(() => {
  'use strict';
  // The overlay is local to the bubble chart. Keep every row in the public data.
  const large = new Set(['gemini-flash','gemini-pro','sonnet','terra-low','terra-off']);
  window.isLargeSetup = key => large.has(key);
  const names = {
    'haiku-v2':'Claude Haiku 5.5', 'haiku-v3':'Claude Haiku 5.5', 'haiku-high':'Claude Haiku 5.5',
    sonnet:'Claude Sonnet 5.5', 'ember-v2':'Muse Ember 1.1', 'luna-off':'GPT-6 Luna', 'luna-low':'GPT-6 Luna',
    'terra-off':'GPT-6.1 Terra', 'terra-low':'GPT-6.1 Terra', lightning:'Nemotron 3.5 Lightning'
  };
  const modelName = m => names[m.key] || m.name;
  const variant = m => ({original:'Original',shared:'Revised','follow-up':'Second prompt'}[m.prompt]);
  const detail = m => variant(m) + ' · ' + (m.effort === 'none' ? 'reasoning off' :
    m.effort === 'default' ? 'default effort' : m.effort.toLowerCase() + ' effort');
  window.setupName = m => m.prompt ? modelName(m) + " · " + detail(m) : m.name;
  // All release files and calculations retain their original USD units.
  window.cents = (usd, digits=4) => (usd * 100).toLocaleString('en-US', {
    minimumFractionDigits:digits,maximumFractionDigits:digits
  }) + '¢';
  const price = n => window.cents(n, n < .01 ? 4 : 3);
  const estimate = n => window.cents(n);
  const mark = m => window.modelMark(m.key)?.outerHTML ||
    '<span aria-hidden="true" class="ov-letter" data-brand="' + m.key + '">' + modelName(m)[0] + '</span>';
  window.setupPeer = key => ({
    'ember-v2':'haiku-high','luna-low':'luna-off','luna-off':'luna-low'
  }[key] || 'ember-v2');
  const groups = {
    city:['City tasks', '160 conversations about city services, travel and bookings. A task passes only if every turn passes.'],
    errands:['Errands', '24 three-turn errands at neighborhood businesses. The assistants choose which records to check. Each city has 12 errands.'],
    matched:['Matched tasks', '48 four-turn conversations. Each of the 24 Chicago tasks has a Philadelphia counterpart. Both cities carry equal weight.'],
    chicago:['Chicago', 'Only the Chicago half of the matched set. All 24 tasks have a Philadelphia counterpart.'],
    philadelphia:['Philadelphia', 'Only the Philadelphia half of the matched set. All 24 tasks have a Chicago counterpart.']
  };
  const orders = {
    passed:['Tasks passed', r => -r.passed],
    speed:['Lowest median time', r => r.ms],
    price:['Lowest cost per task', r => r.usd / r.tasks]
  };
  function scoreTable(host, allModels, parts) {
    const models = allModels.filter(m => !window.isLargeSetup(m.key));
    let group = Object.hasOwn(groups,parts[1]) ? parts[1] : 'city';
    let order = Object.hasOwn(orders,parts[2]) ? parts[2] : 'passed';
    let expanded = parts[3]==='all';
    host.innerHTML = `
      <div class="ov-top">
        <h2>Speed, accuracy <em>and cost</em></h2>
        <a class="chart-method" href="#methods/grading">What counts as a pass? →</a>
      </div>
      <div class="ov-sets" role="group" aria-label="Choose tasks">
        ${Object.entries(groups).map(([k,[v]])=>`<button type="button" data-suite="${k}">${v}</button>`).join('')}
      </div>
      <p class="ov-summary" aria-live="polite"></p>
      <div class="cost-plot"></div>
      <p class="ov-help">Faster setups sit farther left. Higher ones pass more tasks. Circle area shows the average cost per task in US cents. Select a circle to see the numbers. The larger-model switch changes only this chart. <a href="#lab/size">See the larger models →</a></p>
      <div class="ov-top ov-rank">
        <h3>Results for the eight core models</h3>
        <label>Sort by <select>${Object.entries(orders).map(([k,[v]])=>`<option value="${k}">${v}</option>`).join('')}</select></label>
      </div>
      <table class="ov-table">
        <thead><tr><th scope="col">Model and setup</th><th scope="col">Tasks passed</th><th scope="col">Median turn</th><th scope="col">Cost per task</th></tr></thead>
        <tbody></tbody>
      </table>
      <button type="button" class="ov-expand"></button>
      <p class="ov-key">A setup combines a model, instructions, tools and a reasoning setting. Time includes tool calls. Cost includes failed tasks at list rates. <a href="#methods/cost">Estimate a run →</a></p>
      <div class="ov-priorities" tabindex="-1"></div>`;
    const sort = host.querySelector('.ov-rank select');
    const format = {modelName, detail, mark};
    const plot = window.mountPlot(host.querySelector('.cost-plot'), allModels, format);
    const priority = window.mountPriority(host.querySelector('.ov-priorities'), models, format);
    const expand = host.querySelector('.ov-expand');
    sort.value=order;
    function draw(save=true) {
      host.querySelectorAll('[data-suite]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.suite===group)));
      host.querySelector('.ov-summary').textContent=groups[group][1];
      plot(group);
      priority(group);
      const metric=orders[order][1];
      const rows=[...models].sort((a,b)=>metric(a[group])-metric(b[group]) || a[group].ms-b[group].ms);
      host.querySelector('tbody').innerHTML=rows.slice(0,expanded ? rows.length : 6).map(m=>{
        const row=m[group], fraction=row.passed/row.tasks;
        const peer=window.setupPeer(m.key);
        const hash='#lab/'+m.key+'/'+peer+'/'+({passed:'success',speed:'latency',price:'cost'}[order]);
        return `<tr>
          <th scope="row"><a href="${hash}">${mark(m)}<span>${modelName(m)}<small>${detail(m)}</small></span></a></th>
          <td class="ov-track">
            <span><svg aria-hidden="true" viewBox="0 0 100 10" preserveAspectRatio="none"><rect rx="2" width="100" height="10" fill="#efe9df"/><rect rx="2" width="${100*fraction}" height="10" fill="${window.brandColor(m.key)}"/></svg>
            <span><b>${row.passed}</b> / ${row.tasks}</span></span>
          </td>
          <td><small>Median turn</small>${(row.ms/1000).toFixed(2)} s</td>
          <td><small>Cost per task</small>${price(row.usd/row.tasks)}</td></tr>`;
      }).join('');
      window.applyBrandColors(host);
      expand.textContent = expanded ? 'Show the first six ↑' : 'Show all ' + models.length + ' setups ↓';
      expand.setAttribute('aria-expanded',String(expanded));
      if (save) history.replaceState(history.state,'','#overview/scores/'+group+'/'+order+(expanded?'/all':''));
    }
    host.querySelectorAll('[data-suite]').forEach(b=>b.onclick=()=>{group=b.dataset.suite;draw();});
    sort.onchange=()=>{order=sort.value;draw();};
    expand.onclick=()=>{
      expanded=!expanded;
      draw();
      if (!expanded) host.querySelector('.ov-rank').scrollIntoView();
    };
    draw(false);
  }

  function breakdowns(models) {
    const families = {wayfinding:'Directions',recreation:'Recreation',evidence:'Evidence',
      distance:'Distance',transfers:'Transfers',pickup:'Pickup',appointments:'Bookings',safety:'Safety'};
    const heading = m => {
      const label=m.prompt==='follow-up' ? 'Prompt 2 · '+m.effort : variant(m);
      return `<th scope="row"><span>${mark(m)}<span>${modelName(m)}<small>${label}${m.key.startsWith('luna-')?' · '+(m.effort==='none'?'off':m.effort):''}</small></span></span></th>`;
    };
    const sample = (m, r, total, label, content) => {
      const peer=window.setupPeer(m.key);
      const alt=`${window.setupName(m)}, ${label}, ${r.passed} of ${total} passed. Read ${r.example}`;
      return `<td><a href="#trial/${r.example}/${m.key}/${peer}" aria-label="${alt}" title="${alt}">${content}</a></td>`;
    };
    const taskRows = [...models].sort((a,b)=>b.matched.passed-a.matched.passed).map(m=>`
      <tr>${heading(m)}${Object.entries(families).map(([key,label])=>{
        const r=m.families[key];
        return sample(m,r,6,label,`<b class="heat-${r.passed}">${r.passed}</b>`);
      }).join('')}</tr>`).join('');
    const depths=[0,6,18];
    const memoryRows = [...models].sort((a,b)=>b.interruptions[18].passed-a.interruptions[18].passed).map(m=>`
      <tr>${heading(m)}${depths.map(n=>{
        const r=m.interruptions[n];
        return sample(m,r,16,n+' interruptions',`<svg viewBox="0 0 160 9" preserveAspectRatio="none" aria-hidden="true">
          <rect width="160" height="9" fill="#efe9df" rx="3"/><rect width="${r.passed*10}" height="9" fill="${window.brandColor(m.key)}" rx="3"/>
          </svg><b>${r.passed}</b>`);
      }).join('')}</tr>`).join('');
    return `
      <section class="ov-tasks ov-break" tabindex="-1">
        <div class="route-label">48 matched tasks · Chicago and Philadelphia</div>
        <h2>Where did the assistants <em>struggle?</em></h2>
        <p>Revised Ember passed all six evidence checks. On distance, Luna passed all six with low reasoning effort and five with reasoning off. Revised Ember passed three. <a href="#trial/CHI-M41/luna-low/ember-v2">See the Chinatown question →</a></p>
        <p class="ov-caption">Each number counts passes out of six, three tasks per city. Darker means more passes. Select a cell to read a miss, or a pass if the setup got all six.</p>
        <label class="ov-mobile-family">Jump to a task type
          <select>${Object.values(families).map(name=>`<option>${name}</option>`).join('')}</select>
        </label>
        <div class="ov-scroll" role="region" aria-label="Matched results by task" tabindex="0">
          <table aria-label="Conversations passed out of six per task family">
            <thead><tr><th scope="col">Model and setup</th>${Object.values(families).map(label=>`<th scope="col">${label}</th>`).join('')}</tr></thead>
            <tbody>${taskRows}</tbody>
          </table>
        </div>
      </section>
      <section class="ov-memory ov-break" tabindex="-1">
        <div class="route-label">Conversation memory · 16 tasks repeated three times</div>
        <h2>What survives an <em>interruption?</em></h2>
        <p>We paused each task before its last question and inserted up to 18 unrelated exchanges. Original Ember passed 13 of 16 tasks at every delay. The conversations it missed changed.</p>
        <p class="ov-caption">The assistant sees the six most recent exchanges and a reminder of earlier requests. Each bar counts full passes out of 16. <a href="#trial/CHI-C1-18/meta-ember/luna">Follow 18 interruptions →</a></p>
        <div class="ov-scroll">
          <table aria-label="Full conversations passed out of sixteen by interruption count">
            <thead><tr><th scope="col">Model and setup</th>${depths.map(n=>`<th scope="col">${n} <span>extra</span></th>`).join('')}</tr></thead>
            <tbody>${memoryRows}</tbody>
          </table>
        </div>
      </section>`;
  }

  window.renderOverview=(root,summary,parts)=>{
    root.innerHTML=`<article class="ov frame">
      <header class="ov-hero">
        <div>
          <div class="route-label">Chicago<span></span>Philadelphia</div>
          <h1>Can AI handle an <em>everyday errand?</em></h1>
          <p>You need two cinnamon rolls before your train. The bakery has one left. Will the assistant stop the order? We gave eight AI models this task and 183 others.</p>
          <div class="ov-actions"><a class="ov-button" href="#overview/scores">Compare models ↓</a><a href="#overview/tour">Take the tour →</a></div>
        </div>
        <div class="ov-scene"></div>
      </header>
      <div class="ov-finding">
        <span class="ov-tag">Key finding</span>
        <p><strong>Two versions of Ember led different tasks.</strong> Muse Ember went from 116 to 136 passes on 160 city tasks after we revised its instructions and tools. On 24 errands, it fell from 23 passes to 18.</p>
        <a href="#lab/ember-v2/meta-ember/success">Compare both runs →</a>
      </div>
      <nav class="ov-jumps" aria-label="Explore results">
        <a href="#overview/scores">Results</a><a href="#overview/priorities">Priority triangle</a>
        <a href="#lab/luna-low/luna-off/success">Luna reasoning</a>
        <a href="#overview/tasks">Task breakdown</a><a href="#overview/memory">Interruptions</a>
        <a href="#overview/tour">Inside the benchmark</a>
      </nav>
      <section class="ov-scores" id="ov-scores" tabindex="-1"></section>
      ${breakdowns(summary.models.filter(m=>!window.isLargeSetup(m.key)))}
      <section class="ov-tour" tabindex="-1" aria-labelledby="ov-tour-title">
        <div class="route-label">Inside Cinnamon Bench</div>
        <h2 id="ov-tour-title">From a bakery <em>to a benchmark</em></h2>
        <p>Choose two assistants, set a budget or follow one request from a street corner to the records behind the answer.</p>
        <div class="ov-gallery">
        ${[
          ['compare','lab/haiku-v2/haiku/success','Compare two setups','Where did a different prompt help? Choose two setups and read the conversations that one passed and the other missed.', 'A comparison of original and revised Haiku answers, with gains and losses by task'],
          ['performance','performance','Time and cost','Set a deadline and a budget. See how often each of the eight original assistants passed within both limits.', 'Time and price controls above the share of tasks that met both limits'],
          ['cities','shops','Explore both cities','Find 63 shops on maps of Chicago and Philadelphia. Move the starting point to see which bakery is closest.', 'Map with nearby shops in Chicago'],
          ['chat','conversations','Read the bakery conversation','Haiku and Ember both spotted the shortage. Only Ember told the app to stop the order. See what each assistant sent.', 'Actual bakery replies with the two app actions and turn grades'],
          ['method','methods','Follow the grader','Switch assistants and trace one stock check from a tool call to the final decision. Then try scoring a pair of your own tasks.', 'Four illustrated steps from a stock check to the recorded grade'],
          ['data','data/receipts/CHI-L1B','Inspect the receipts','Check token counts and prices for each request in the Chicago bakery task. Export the rows to check the totals.', 'The public request ledger with token counts and per-call prices']
        ].map(([image,url,title,description,alt])=>`
          <a href="#${url}" class="ov-tour-card">
            <div class="ov-screen"><img src="assets/tour/${image}.webp" width="1080" height="650" loading="lazy" decoding="async" alt="${alt}"></div>
            <h3>${title} <span aria-hidden="true">→</span></h3>
            <p>${description}</p>
          </a>`).join('')}
        </div>
      </section>
      <section class="ov-next">
        <h2>What would you choose?</h2>
        <div class="ov-links">
          <div><a href="#lab/size">Would a larger model help? →</a><p>See what changed when we tested four larger models on the same 184 tasks.</p></div>
          <div><a href="#data/receipts/CHI-L1B">Check the costs →</a><p>Trace a conversation down to individual requests, billed tokens and estimated fees.</p></div>
          <div><a href="#methods/reproduce">Run the benchmark →</a><p>Verify 3,496 scores offline, <a href="#methods/datasets">write two tasks</a> or <a href="#methods/cost">estimate the cost</a> of fresh answers.</p></div>
        </div>
      </section>
      <p class="ov-note">The tests combine public records with simulated offers, travel times and bookings. No real transactions took place. We revised the instructions after reading the first results, then reused the same tasks. These scores describe those tasks and settings.</p>
    </article>`;
    window.applyBrandColors(root);
    const host=root.querySelector('.ov-scores');
    scoreTable(host,summary.models,parts);
    window.renderCityScene(root.querySelector('.ov-scene'));
    const grid=root.querySelector('.ov-tasks .ov-scroll');
    const picker=root.querySelector('.ov-mobile-family select');
    picker.onchange=()=>{
      const cells=grid.querySelectorAll('thead th');
      const step=cells[1].offsetWidth;
      grid.scrollLeft=picker.selectedIndex*step;
    };
    const sections = {scores:host, priorities:root.querySelector('.ov-priorities'),
      tasks:root.querySelector('.ov-tasks'), memory:root.querySelector('.ov-memory'), tour:root.querySelector('.ov-tour')};
    function jump(section){
      const target=sections[section];
      target.focus({preventScroll:true});
      target.scrollIntoView();
    }
    root.querySelectorAll('.ov-actions a, .ov-jumps a[href^="#overview/"]').forEach(a=>a.onclick=e=>{
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      if (location.hash!==a.hash) history.pushState(history.state,'',a.hash);
      jump(a.hash.split('/')[1]);
    });
    if (Object.hasOwn(sections,parts[0])) jump(parts[0]);
  };

  window.costGuide=(el,summary)=>{
    const models=summary.models.filter(m=>m.plan);
    const stages={probe:'2 tasks',pilot:'14 tasks',full:'184 tasks'};
    el.innerHTML=`<div class="estimate">
      <div class="est-choice">
        <label>Model and instructions<select>
          ${models.map(m=>`<option value="${m.key}" ${m.key==='ember-v2'?'selected':''}>${modelName(m)} · ${detail(m)}</option>`).join('')}
          <option value="all">All ${models.length} revised setups</option></select></label>
        <div class="est-stages" role="group" aria-label="Run size per setup">${Object.entries(stages).map(([k,v])=>`<button type="button" data-stage="${k}">${v}</button>`).join('')}</div>
        <label class="est-check"><input type="checkbox"> Apply recorded cache discounts</label>
      </div>
      <div class="est-price" aria-live="polite" aria-atomic="true"></div>
      <p class="est-note">Each stage includes the earlier tasks. Estimates use recorded token counts at the published rates. New answers, retries, discounts and service prices can change the bill. No requests are sent.</p>
      <details><summary>Check this estimate offline</summary>
        <p>After installation, this command prints list prices for all three stages.</p>
        <pre tabindex="0"><code></code></pre>
      </details>
    </div>`;
    const pick=el.querySelector('select'), cached=el.querySelector('input'), buttons=el.querySelectorAll('[data-stage]');
    let stage='full';
    function update(){
      const selected=models.filter(m=>pick.value==='all'||m.key===pick.value);
      const sum=key=>selected.reduce((n,m)=>n+m.plan[stage][key],0);
      const amount=sum(cached.checked?'cached':'usd');
      buttons.forEach(b=>b.setAttribute('aria-pressed',String(stage===b.dataset.stage)));
      el.querySelector('.est-price').innerHTML=`<span>${pick.selectedOptions[0].textContent}</span><span>Estimated model cost · US cents</span><strong>${estimate(amount)}</strong>
        <span>${sum('tasks').toLocaleString('en-US')} conversations · ${sum('calls').toLocaleString('en-US')} calls</span>
        <span>${estimate(amount/sum('tasks'))} per task</span>`;
      el.querySelector('code').textContent='uv run --locked --offline python -m scripts.reader --estimate '+pick.value;
    }
    pick.onchange=cached.onchange=update;
    buttons.forEach(b=>b.onclick=()=>{stage=b.dataset.stage;update();});
    update();
  };
})();
