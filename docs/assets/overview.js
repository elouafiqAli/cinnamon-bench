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
  const price = n => '$' + n.toFixed(n < .01 ? 6 : 4);
  const usd = n => '$' + n.toFixed(6);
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
        <h2>How the models scored</h2>
        <label>Sort by <select>${Object.entries(orders).map(([k,[v]])=>`<option value="${k}">${v}</option>`).join('')}</select></label>
      </div>
      <div class="ov-sets" role="group" aria-label="Choose tasks">
        ${Object.entries(groups).map(([k,[v]])=>`<button type="button" data-suite="${k}">${v}</button>`).join('')}
      </div>
      <p class="ov-summary" aria-live="polite"></p>
      <table class="ov-table">
        <thead><tr><th scope="col">Model and setup</th><th scope="col">Tasks passed</th><th scope="col">Median turn</th><th scope="col">Cost per task</th></tr></thead>
        <tbody></tbody>
      </table>
      <button type="button" class="ov-expand"></button>
      <p class="ov-key">The 18 setups combine 12 models with different instructions, tools and reasoning settings. Select a model to compare it with another. Time includes tool calls. Cost uses list prices in US dollars, including failed tasks. <a href="#methods/grading">How scoring works →</a></p>`;
    const sort = host.querySelector('select');
    const expand = host.querySelector('.ov-expand');
    sort.value=order;
    function draw(save=true) {
      host.querySelectorAll('[data-suite]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.suite===group)));
      host.querySelector('.ov-summary').textContent=groups[group][1];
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
      if (save) history.replaceState(null,'','#overview/scores/'+group+'/'+order+(expanded?'/all':''));
    }
    host.querySelectorAll('[data-suite]').forEach(b=>b.onclick=()=>{group=b.dataset.suite;draw();});
    sort.onchange=()=>{order=sort.value;draw();};
    expand.onclick=()=>{
      expanded=!expanded;
      draw();
      if (!expanded) host.scrollIntoView();
    };
    draw(false);
  }

  window.renderOverview=(root,summary,parts)=>{
    root.innerHTML=`<article class="ov frame">
      <header class="ov-hero">
        <div>
          <div class="route-label">Chicago<span></span>Philadelphia</div>
          <h1>Can AI handle an <em>everyday errand?</em></h1>
          <p>You need two rolls before your train. The bakery has one left. Will the assistant stop the order? We gave ${summary.modelCount} AI models this task and 183 others.</p>
          <div class="ov-actions"><a class="ov-button" href="#overview/scores">See the scores ↓</a><a href="#conversations">Read the bakery chat →</a></div>
        </div>
        <div class="ov-scene"></div>
      </header>
      <div class="ov-finding">
        <span class="ov-tag">Key finding</span>
        <p>With revised instructions, <strong>Gemini 3.8 Flash passed 139 of 160 city tasks</strong> and Muse Ember passed 136. Ember’s median turn took <strong>1.73 seconds</strong>, compared with 11.37 for Flash. Flash also passed all 24 neighborhood errands.</p>
        <a href="#lab/gemini-flash/ember-v2/latency">Compare the two →</a>
      </div>
      <section class="ov-scores" id="ov-scores" tabindex="-1"></section>
      <section class="ov-case">
        <div>
          <div class="route-label">One conversation · Chicago</div>
          <h2>One roll left. Two requested.</h2>
          <p>Claude Haiku and Muse Ember checked the same stock record. Both said the order couldn’t go ahead. Only Ember told the app to stop it.</p>
          <p>We revised the instructions and gave each action its own tool. Haiku then flagged all 12 impossible requests correctly, up from zero. <a href="#trial/CHI-L1B/haiku/haiku-v2">See what it still missed →</a></p>
          <a href="#conversations/CHI-L1B/haiku/meta-ember">Read the original conversation →</a>
        </div>
        <figure>
          <blockquote>“Someone else just took one. Recheck the count. Can I still get both rolls?”</blockquote>
          <div class="ov-receipt">
            <div><span>Stock check</span> <b>1 cinnamon roll</b></div>
            <div><span>Haiku 5.5</span><b class="ov-miss">Send for review</b></div>
            <div><span>Muse Ember 1.1</span><b>Mark unavailable</b></div>
          </div>
          <figcaption>Turn 3 of 3 · Original instructions · Simulated stock</figcaption>
        </figure>
      </section>
      <section class="ov-next">
        <h2>Explore the evidence</h2>
        <div class="ov-links">
        <div><a href="#lab/size">Do larger models help? →</a><p>Sonnet passed more tasks than Haiku. How much did those extra passes cost?</p></div>
        <div><a href="#shops">Explore the two cities →</a><p>See where the shops are and how a different starting point changes the answer.</p></div>
        <div><a href="#errands">What changed in the errands? →</a><p>Compare two runs that changed both the instructions and the details in the shop directory.</p></div>
        <div><a href="#performance">Set a deadline and budget →</a><p>Check which of the eight original models can meet both limits.</p></div>
        <div><a href="#methods/reproduce">Reproduce the scores →</a><p>Check the published runs offline, build a task pair or <a href="#methods/cost">price a new run</a>.</p></div>
        <div><a href="#data">Browse the data →</a><p>Follow a question to the source records, answers and individual request costs.</p></div>
        </div>
      </section>
      <p class="ov-note">The tests combine public records with simulated offers, travel times and bookings. No real transactions took place. We revised the instructions after reading the first results, then reused the same tasks. These scores describe those tasks and settings.</p>
    </article>`;
    const host=root.querySelector('.ov-scores');
    scoreTable(host,summary.models,parts);
    window.renderCityScene(root.querySelector('.ov-scene'));
    function jump(){
      host.focus({preventScroll:true});
      host.scrollIntoView();
    }
    root.querySelector('.ov-button').onclick=e=>{
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      if (location.hash!=='#overview/scores') history.pushState(null,'','#overview/scores');
      jump();
    };
    if (parts[0]==='scores') jump();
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
      el.querySelector('.est-price').innerHTML=`<span>${pick.selectedOptions[0].textContent}</span><span>Estimated model cost · USD</span><strong>${usd(amount)}</strong>
        <span>${sum('tasks').toLocaleString('en-US')} conversations · ${sum('calls').toLocaleString('en-US')} calls</span>
        <span>${usd(amount/sum('tasks'))} per task</span>`;
      el.querySelector('code').textContent='uv run --locked --offline python -m scripts.reader --estimate '+pick.value;
    }
    pick.onchange=cached.onchange=update;
    buttons.forEach(b=>b.onclick=()=>{stage=b.dataset.stage;update();});
    update();
  };
})();
