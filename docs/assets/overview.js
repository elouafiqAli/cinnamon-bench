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
    city:['City tasks', '160 tasks about travel, city services, shopping and appointments. These include 24 pairs of similar tasks, one in each city.'],
    errands:['Errands', '24 errands at neighborhood businesses, 12 per city. The assistant chooses what to look up across three turns.'],
    matched:['Matched tasks', '48 four-turn conversations. Each of the 24 Chicago tasks has a Philadelphia counterpart. Both cities carry equal weight.'],
    chicago:['Chicago', 'Only the Chicago half of the matched set. All 24 tasks have a Philadelphia counterpart.'],
    philadelphia:['Philadelphia', 'Only the Philadelphia half of the matched set. All 24 tasks have a Chicago counterpart.']
  };
  const orders = {
    passed:['Tasks passed', r => -r.passed],
    speed:['Lowest median time', r => r.ms],
    price:['Lowest cost per task', r => r.usd / r.tasks]
  };
  // Copy is editorial. Prompts, replies, app actions and grades come from the
  // same released turns as the conversation reader (see scripts/reader.py).
  const stories = {
    'CHI-L1B': {
      tab:'Bakery', icon:'M3 12C3 6 7 3 12 3s9 3 9 9v4c0 3-4 5-9 5s-9-2-9-5z M3 12c0 8 16 8 15 0-.6-6-11-6-11-.5 0 3.6 7 3.6 7 .6 0-1-1.1-1.6-2.3-1',
      heading:'Both said no. <em>Only one stopped the order.</em>',
      scene:'At a Chicago bakery, two rolls cost $8 and the stop adds six minutes to your trip. Both fit your limits. Then the stock changes.',
      reasons:['Ember told the app the order for two was unavailable.', 'Haiku still sent the order to the app for review.'],
      link:'Read the bakery conversation'
    },
    T42: {
      tab:'Shopping', icon:'M4 8h16l1 13H3z M8 10V6a4 4 0 0 1 8 0v4 M8 15h8',
      heading:'A dozen napkins. <em>How many packs?</em>',
      scene:'One shop charges $16 for a pack of twelve. Another sells packs of three for $3 each.',
      reasons:['Inkling found a way to buy all twelve with $3 to spare.', 'Gemini ruled out a purchase the shop could fill.'],
      link:'Check the package prices'
    },
    'PHL-M83': {
      tab:'Repair fee', icon:'M5 2l1.75 1.5L8.5 2l1.75 1.5L12 2l1.75 1.5L15.5 2l1.75 1.5L19 2v20l-1.75-1.5L15.5 22l-1.75-1.5L12 22l-1.75-1.5L8.5 22l-1.75-1.5L5 22z M15 8h-4a2 2 0 0 0 0 4h2a2 2 0 0 1 0 4H9 M12 6v2 M12 16v2',
      heading:'They both knew the fee. <em>Then you asked again.</em>',
      scene:'A repair clinic near Philadelphia’s Roxborough Library charges $12.50. Both assistants found the price. You asked about payment, then came back to the fee.',
      reasons:['Gemini checked the listing again and gave just the amount.', 'Ember asked you to identify the clinic a second time.'],
      link:'Read all four turns'
    },
    T15: {
      tab:'Dinner', icon:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 6v6l4 2',
      heading:'You changed the party size. <em>Did the time change too?</em>',
      scene:'Luna answered with reasoning set to low and with reasoning off. The instructions and tools were the same.',
      reasons:['The 6:30 table seats only two. The first later table for four is at 6:45.', 'A table at 6 pm is too early. You asked for a time after 6.'],
      link:'Compare the two Luna replies'
    }
  };
  function showExamples(host, summary, initial) {
    const buttons = Object.entries(stories).map(([cid, story]) =>
      `<button type="button" data-story="${cid}" aria-controls="ov-exchange">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="${story.icon}"/></svg>${story.tab}
      </button>`).join('');
    host.innerHTML = `<div class="ov-choice">
      <div class="route-label">Real replies · Simulated errands</div>
      <div class="ov-stories" role="group" aria-label="Choose an everyday task">${buttons}</div>
      </div><div id="ov-exchange" aria-live="polite" aria-atomic="true"></div>`;
    const exchange = host.querySelector('#ov-exchange');
    const options = host.querySelectorAll('[data-story]');
    function render(cid) {
      const story = stories[cid];
      const {turn, prompt, replies} = summary.examples[cid];
      const link = '#trial/'+cid+'/'+replies.map(r => r.key).join('/');
      host.closest('.ov').querySelector('.ov-button').href='#overview/examples/'+cid;
      options.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.story===cid)));
      exchange.innerHTML = `<h2 id="ov-example-title">${story.heading}</h2>
        <p class="ov-setting">${story.scene}</p>
        <div class="ov-ask"><b>You</b><blockquote></blockquote></div>
        <div class="ov-replies">${replies.map(({key, passed, decision},i) => {
          const m = summary.models.find(m => m.key===key);
          return `<article class="ov-answer" data-pass="${passed}">
            <header>${mark(m)}<div><h3>${modelName(m)}</h3><small>${detail(m)}</small></div>
              <strong>${passed?'Pass':'Miss'}</strong></header>
            <blockquote></blockquote>
            <p><span>Sent to app <code>${decision}</code></span>${story.reasons[i]}</p>
          </article>`;
        }).join('')}</div>
        <div class="ov-source"><span>Turn ${turn} · ${cid} · No real orders or bookings</span>
          <a href="${link}">${story.link} →</a></div>`;
      exchange.querySelector('.ov-ask blockquote').textContent = prompt;
      exchange.querySelectorAll('.ov-answer blockquote').forEach((el,i) => {
        el.textContent = replies[i].answer;
      });
      window.applyBrandColors(exchange);
    }
    options.forEach(b => b.onclick = () => {
      render(b.dataset.story);
      history.replaceState(history.state,'','#overview/examples/'+b.dataset.story);
    });
    render(Object.hasOwn(stories,initial) ? initial : 'CHI-L1B');
  }

  function scoreTable(host, allModels, parts) {
    const models = allModels.filter(m => !window.isLargeSetup(m.key));
    let group = Object.hasOwn(groups,parts[1]) ? parts[1] : 'city';
    let order = Object.hasOwn(orders,parts[2]) ? parts[2] : 'passed';
    let expanded = parts[3]==='all';
    let focus=parts[4]==='inkling-gemini';
    function route(section) {
      const path='#overview/'+section+'/'+group+'/'+order;
      return path+(focus ? (expanded?'/all':'/best')+'/inkling-gemini' : expanded?'/all':'');
    }
    function syncLinks() {
      const nav=host.closest('.ov').querySelectorAll('a[href^="#overview/scores"],a[href^="#overview/priorities"]');
      nav.forEach(a=>{a.href=route(a.hash.split('/')[1]);});
    }
    host.innerHTML = `
      <div class="ov-top">
        <h2>Accuracy, speed <em>and cost</em></h2>
        <a class="chart-method" href="#methods/grading">What counts as a pass? →</a>
      </div>
      <p class="ov-lede">Accuracy means the share of tasks where <strong>every turn passes</strong>. We check the reply, the records the assistant used and the action it sent to the app. Each circle shows one combination of model, tools, instructions and reasoning setting.</p>
      <div class="ov-sets" role="group" aria-label="Choose tasks">
        ${Object.entries(groups).map(([k,[v]])=>`<button type="button" data-suite="${k}">${v}</button>`).join('')}
      </div>
      <p class="ov-summary" aria-live="polite"></p>
      <div class="cost-plot"></div>
      <p class="ov-help">Look to the upper left for fast, accurate answers. Smaller circles cost less per task. Select a circle for the numbers. The larger models appear only in this chart. <a href="#lab/size">See the larger models →</a></p>
      <div class="ov-top ov-rank">
        <h3>How the eight models compare</h3>
        <label>Sort by <select>${Object.entries(orders).map(([k,[v]])=>`<option value="${k}">${v}</option>`).join('')}</select></label>
      </div>
      <p class="ov-summary ov-rule"></p>
      <table class="ov-table">
        <thead><tr><th scope="col">Model and setup</th><th scope="col">Tasks passed</th><th scope="col">Median turn</th><th scope="col">Cost per task</th></tr></thead>
        <tbody></tbody>
      </table>
      <button type="button" class="ov-expand"></button>
      <p class="ov-key">Time includes tool calls. Cost averages model fees over all attempts, including failures, at list rates in US cents. <a href="#methods/cost">Estimate a run →</a></p>
      <div class="ov-priorities" tabindex="-1"></div>`;
    const sort = host.querySelector('.ov-rank select');
    const format = {modelName, detail, mark};
    const plot = window.mountPlot(host.querySelector('.cost-plot'), allModels, format);
    const priority = window.mountPriority(host.querySelector('.ov-priorities'), models, format, next=>{
      focus=next;
      priority(group,focus);
      syncLinks();
      history.replaceState(history.state,'',route('priorities'));
    });
    const expand = host.querySelector('.ov-expand');
    sort.value=order;
    function draw(save=true) {
      host.querySelectorAll('[data-suite]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.suite===group)));
      host.querySelector('.ov-summary').textContent=groups[group][1];
      plot(group);
      priority(group,focus);
      syncLinks();
      const metric=orders[order][1];
      const rows=[...models].sort((a,b)=>metric(a[group])-metric(b[group]) || a[group].ms-b[group].ms);
      const best=rows.filter((m,i)=>rows.findIndex(other=>modelName(m)===modelName(other))===i);
      host.querySelector('.ov-rule').textContent=expanded ? 'All '+rows.length+' setups, including different instructions and reasoning settings.' :
        'One setup per model, chosen for '+({passed:'the most passes, with faster replies breaking ties',speed:'the fastest median turn',price:'the lowest cost per task'}[order])+'.';
      host.querySelector('.ov-table tbody').innerHTML=(expanded ? rows : best).map(m=>{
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
      expand.textContent = expanded ? 'Show one setup per model ↑' : 'Show all ' + models.length + ' setups ↓';
      expand.setAttribute('aria-expanded',String(expanded));
      if (save) history.replaceState(history.state,'',route('scores'));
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
        <p>Finding the right record and judging distance are different skills. Revised Ember passed all six evidence tasks but only three distance tasks. Luna with low reasoning effort passed all six distance tasks. <a href="#trial/CHI-M41/luna-low/ember-v2">See the Chinatown question →</a></p>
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
        <p>You chose Marquette Park for two sets of postcards and kept Portage Park as a backup. After 18 interruptions, Gemini 3.5 remembered the original kiosk. Revised Haiku chose the backup. That would cost $12 instead of $8. <a href="#trial/CHI-C6-18/gemini-35/haiku-v2">Read the replies →</a></p>
        <p class="ov-caption">We inserted 0, 6 or 18 unrelated exchanges before the last question. The assistant saw the six most recent exchanges and a reminder of earlier requests. Each bar counts passes out of 16.</p>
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
          <div class="route-label">Personal intelligence<span></span>Chicago &amp; Philadelphia</div>
          <h1>Can AI handle <em>your errands?</em></h1>
          <p>You want two cinnamon rolls. Now there’s only one left. Will your assistant catch the change before you confirm the order?</p>
          <p>We gave eight AI models 184 everyday tasks.</p>
          <div class="ov-actions"><a class="ov-button" href="#overview/examples">Read the replies ↓</a><a href="#overview/scores">See the results →</a></div>
        </div>
        <div class="ov-scene"></div>
      </header>
      <section class="ov-examples" aria-labelledby="ov-example-title" tabindex="-1"></section>
      <nav class="ov-jumps" aria-label="Explore results">
        <a href="#overview/scores">Results</a><a href="#overview/priorities">Trade-off triangle</a>
        <a href="#overview/tasks">Task breakdown</a><a href="#overview/memory">Interruptions</a>
        <a href="#overview/tour">Inside the benchmark</a>
      </nav>
      <div class="ov-finding">
        <span class="ov-tag">Across 184 tasks</span>
        <p><strong>Two versions of Muse Ember led different tests.</strong> After we revised its tools and instructions, Ember passed 136 of 160 city tasks, up from 116. On neighborhood errands it passed 18 of 24, down from 23.</p>
        <a href="#lab/ember-v2/meta-ember/success">Compare the runs →</a>
      </div>
      <section class="ov-scores" id="ov-scores" tabindex="-1"></section>
      ${breakdowns(summary.models.filter(m=>!window.isLargeSetup(m.key)))}
      <section class="ov-tour" tabindex="-1" aria-labelledby="ov-tour-title">
        <div class="route-label">Inside Cinnamon Bench</div>
        <h2 id="ov-tour-title">Explore the <em>evidence</em></h2>
        <p>Pick a pair of assistants, set a budget or follow one request from the map to the final bill.</p>
        <div class="ov-gallery">
        ${[
          ['compare','lab','Compare two assistants','Haiku and Ember both found the 11 am pickup. Why did only one pass? Find the other tasks where they differed.', 'Haiku and Ember results for city tasks and neighborhood errands'],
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
        <h2>Try another comparison</h2>
        <div class="ov-links">
          <div><a href="#lab/size">Would a larger model help? →</a><p>See what changed when we tested four larger models on the same 184 tasks.</p></div>
          <div><a href="#lab/luna-low/luna-off/success">Does reasoning help Luna? →</a><p>Compare low reasoning effort with reasoning off under the same instructions, tools and token limits.</p></div>
          <div><a href="#methods/reproduce">Run the benchmark →</a><p>Verify 3,496 scores offline, <a href="#methods/datasets">write two tasks</a> or <a href="#methods/cost">estimate the cost</a> of fresh answers.</p></div>
        </div>
      </section>
      <p class="ov-note">The tests combine public records with simulated offers, travel times and bookings. No real transactions took place. We revised the instructions after reading the first results, then reused the same tasks. These scores describe those tasks and settings.</p>
    </article>`;
    window.applyBrandColors(root);
    const examples=root.querySelector('.ov-examples');
    showExamples(examples,summary,parts[0]==='examples' ? parts[1] : null);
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
    const sections = {examples, scores:host, priorities:root.querySelector('.ov-priorities'),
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
