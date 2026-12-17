(() => {
  'use strict';
  const names = {
    'haiku-v2':'Claude Haiku 5.5', 'haiku-v3':'Claude Haiku 5.5', 'haiku-high':'Claude Haiku 5.5',
    sonnet:'Claude Sonnet 5.5', 'ember-v2':'Muse Ember 1.1', 'luna-off':'GPT-6 Luna',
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
    '<span aria-hidden="true" class="ov-letter">' + modelName(m)[0] + '</span>';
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
  function scoreTable(host, models, parts) {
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
      <p class="ov-help">Faster setups sit farther left. Higher ones pass more tasks. Circle area shows the average cost per task in US cents. Hover, tap or select a setup to see its results.</p>
      <div class="ov-top ov-rank">
        <h3>Results by model</h3>
        <label>Sort by <select>${Object.entries(orders).map(([k,[v]])=>`<option value="${k}">${v}</option>`).join('')}</select></label>
      </div>
      <table class="ov-table">
        <thead><tr><th scope="col">Model and setup</th><th scope="col">Tasks passed</th><th scope="col">Median turn</th><th scope="col">Cost per task</th></tr></thead>
        <tbody></tbody>
      </table>
      <button type="button" class="ov-expand"></button>
      <p class="ov-key">A setup combines a model, instructions, tools and a reasoning setting. Time includes tool calls. Cost includes failed tasks at list rates. <a href="#methods/cost">Estimate a run →</a></p>`;
    const sort = host.querySelector('.ov-rank select');
    const plot = window.mountPlot(host.querySelector('.cost-plot'), models, {modelName, detail, mark});
    const expand = host.querySelector('.ov-expand');
    sort.value=order;
    function draw(save=true) {
      host.querySelectorAll('[data-suite]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.suite===group)));
      host.querySelector('.ov-summary').textContent=groups[group][1];
      plot(group);
      const metric=orders[order][1];
      const rows=[...models].sort((a,b)=>metric(a[group])-metric(b[group]) || a[group].ms-b[group].ms);
      const best=metric(rows[0][group]);
      host.querySelector('tbody').innerHTML=rows.slice(0,expanded ? rows.length : 6).map(m=>{
        const row=m[group], fraction=row.passed/row.tasks;
        const peer=m.key==='ember-v2'?'gemini-flash':'ember-v2';
        const hash='#lab/'+m.key+'/'+peer+'/'+({passed:'success',speed:'latency',price:'cost'}[order]);
        return `<tr>
          <th scope="row"><a href="${hash}">${mark(m)}<span>${modelName(m)}<small>${detail(m)}</small></span></a></th>
          <td class="ov-track">
            <span><svg aria-hidden="true" viewBox="0 0 100 10" preserveAspectRatio="none"><rect rx="2" width="100" height="10" fill="#efe9df"/><rect rx="2" width="${100*fraction}" height="10" fill="${best===metric(row)?'#a54828':'#3b715d'}"/></svg>
            <span><b>${row.passed}</b> / ${row.tasks}</span></span>
          </td>
          <td><small>Median turn</small>${(row.ms/1000).toFixed(2)} s</td>
          <td><small>Cost per task</small>${price(row.usd/row.tasks)}</td></tr>`;
      }).join('');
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

  window.renderOverview=(root,summary,parts)=>{
    root.innerHTML=`<article class="ov frame">
      <header class="ov-hero">
        <div>
          <div class="route-label">Chicago<span></span>Philadelphia</div>
          <h1>Can AI handle an <em>everyday errand?</em></h1>
          <p>You need two cinnamon rolls before your train. The bakery has one left. Will the assistant stop the order? We gave ${summary.modelCount} AI models this task and 183 others.</p>
          <div class="ov-actions"><a class="ov-button" href="#overview/scores">Compare models ↓</a><a href="#overview/tour">Take the tour →</a></div>
        </div>
        <div class="ov-scene"></div>
      </header>
      <div class="ov-finding">
        <span class="ov-tag">Key finding</span>
        <p><strong>Three more passes at the cost of a longer wait.</strong> With revised instructions, Gemini 3.8 Flash passed 139 of 160 city tasks and Muse Ember passed 136. Median turn time was 11.37 seconds for Flash and 1.73 for Ember.</p>
        <a href="#lab/gemini-flash/ember-v2/latency">Compare the two →</a>
      </div>
      <section class="ov-scores" id="ov-scores" tabindex="-1"></section>
      <section class="ov-tour" tabindex="-1" aria-labelledby="ov-tour-title">
        <div class="route-label">Inside Cinnamon Bench</div>
        <h2 id="ov-tour-title">From a bakery <em>to a benchmark</em></h2>
        <p>Each score starts with a request. Follow one through the city, the conversation and the records the assistant used.</p>
        <div class="ov-gallery">
        ${[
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
          <div><a href="#lab/size">Try a larger model →</a><p>Sonnet passed 31 more city tasks than revised Haiku. Each task cost about 20 times as much.</p></div>
          <div><a href="#performance">Set a budget and deadline →</a><p>See which of the original eight assistants can meet both limits and still pass.</p></div>
          <div><a href="#methods/reproduce">Run the benchmark →</a><p>Verify 3,312 scores offline, <a href="#methods/datasets">write two tasks</a> or <a href="#methods/cost">estimate the cost</a> of fresh answers.</p></div>
        </div>
      </section>
      <p class="ov-note">The tests combine public records with simulated offers, travel times and bookings. No real transactions took place. We revised the instructions after reading the first results, then reused the same tasks. These scores describe those tasks and settings.</p>
    </article>`;
    const host=root.querySelector('.ov-scores');
    scoreTable(host,summary.models,parts);
    window.renderCityScene(root.querySelector('.ov-scene'));
    function jump(section){
      const target=section==='tour'?root.querySelector('.ov-tour'):host;
      target.focus({preventScroll:true});
      target.scrollIntoView();
    }
    root.querySelectorAll('.ov-actions a').forEach(a=>a.onclick=e=>{
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      if (location.hash!==a.hash) history.pushState(history.state,'',a.hash);
      jump(a.hash.split('/')[1]);
    });
    if (['scores','tour'].includes(parts[0])) jump(parts[0]);
  };

  window.costGuide=(el,summary)=>{
    const models=summary.models.filter(m=>m.plan);
    const stages={probe:'2 tasks',pilot:'14 tasks',full:'184 tasks'};
    el.innerHTML=`<div class="estimate">
      <div class="est-choice">
        <label>Model and instructions<select>
          ${models.map(m=>`<option value="${m.key}" ${m.key==='ember-v2'?'selected':''}>${modelName(m)} · ${detail(m)}</option>`).join('')}
          <option value="all">All ten configurations</option></select></label>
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
