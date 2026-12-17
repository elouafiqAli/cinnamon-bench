(() => {
  'use strict';
  // Scope display rows without changing the public release.
  const large = new Set(['gemini-flash','gemini-pro','sonnet','terra-low','terra-off']);
  window.isLargeSetup = key => large.has(key);
  const names = {
    'haiku-v2':'Claude Haiku 5.5', 'haiku-v3':'Claude Haiku 5.5', 'haiku-high':'Claude Haiku 5.5',
    sonnet:'Claude Sonnet 5.5', 'ember-v2':'Muse Ember 1.1', 'luna-off':'GPT-6 Luna', 'luna-low':'GPT-6 Luna',
    'terra-off':'GPT-6.1 Terra', 'terra-low':'GPT-6.1 Terra', lightning:'Nemotron 3.5 Lightning'
  };
  const modelName = m => names[m.key] || m.name;
  window.benchModelName = modelName;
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
    philadelphia:['Philadelphia', 'Only the Philadelphia half of the matched set. All 24 tasks have a Chicago counterpart.'],
    scripts:['48 scripts', 'Eight errands in each city. We gave a detail in the request, mentioned it earlier or left it out. Time and fees cover the whole script, including any follow-up.']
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
      scene:'A Chicago bakery has two rolls for $8. The six-minute stop fits your plans. Then someone buys one of the rolls.',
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
    'CHI-M11': {
      tab:'Library', icon:'M3 9h18L12 3 3 9zm0 12h18M6 12v6m4-6v6m4-6v6m4-6v6',
      heading:'Two branches. <em>Which address do you send?</em>',
      scene:'Your friend asked about Austin, then Austin-Irving. You want the first Chicago library again.',
      reasons:['Lightning cited the requested branch.', 'Inkling gave the right address but also cited the other branch. The extra citation cost it the turn.'],
      link:'Check the two records'
    },
    'PHL-L4B': {
      tab:'Nail salon', icon:'M8 3h8v6H8zm1 6v3H7l-2 8h14l-2-8h-2V9M9 16h6',
      heading:'Seven minutes. <em>One more stop?</em>',
      scene:'The Philadelphia salon has two appointments left. You need to know whether the visit fits into seven minutes.',
      reasons:['Ember ruled out the eight-minute stop.', 'Haiku said no but still recommended stopping.'],
      link:'Follow the change of plan'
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
        <div class="ov-replies">${replies.map(({key, passed, decision, task_ms, task_usd},i) => {
          const m = summary.models.find(m => m.key===key);
          return `<article class="ov-answer" data-pass="${passed}">
            <header>${mark(m)}<div><h3>${modelName(m)}</h3><small>${detail(m)}</small></div>
              <strong>${passed?'Pass':'Miss'}</strong></header>
            <blockquote></blockquote>
            <div class="turn-cost">Full conversation <b>${(task_ms / 1000).toFixed(2)} s</b> · <b>${window.cents(task_usd)}</b></div>
            <p><span>Sent to app <code>${decision}</code></span>${story.reasons[i]}</p>
          </article>`;
        }).join('')}</div>
        <div class="ov-source"><span>Turn ${turn} · ${cid} · Model fees at list rates</span>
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

  // The price and budget come from the three CHI-L1B scripts. This illustration
  // explains the expected action without preloading or scoring any transcripts.
  const rolls = `
    <svg class="ov-rolls" viewBox="0 0 290 186" aria-hidden="true" stroke-linecap="round" stroke-linejoin="round">
      <defs>
        <g id="ov-roll">
          <path fill="#9e4826" d="M-43 -2 Q-47 33 -31 39 C-9 48 36 42 42 27 Q46 12 43 -2Z"/>
          <path fill="#d97032" d="M-43 -2 Q-43 30 -26 37 Q-7 42 7 38 Q14 31 12 17Z"/>
          <path fill="#f0933e" d="M-35 7 Q-35 29 -23 34 Q-14 38 -5 36 L-8 15Z"/>
          <path fill="#ffbb59" d="M-43 1 C-50 -39 38 -46 44 -4 C48 32 -37 40 -43 1Z"/>
          <path fill="none" stroke="#8f3b24" stroke-width="5" d="M-38 9 C-20 37 48 20 35 -9 C21 -36 -44 -20 -29 5 C-17 25 30 13 19 -4 C10 -17 -17 -8 -13 1 Q-10 7 4 3"/>
          <path fill="none" stroke="#fff3cd" stroke-width="5" d="M-38 -7 C-32 -23 -14 -27 -5 -24 M-24 1 Q-25 -13 -1 -16 M-14 15 Q12 20 22 5 M-8 0 Q7 -9 14 1 M13 22 Q41 13 39 -4"/>
          <path fill="#fff3cd" d="M-41 2 Q-31 20 -16 20 C-9 22 -16 38 -19 26 Q-22 21 -28 21 C-34 21 -28 29 -33 27 Q-38 25 -41 2Z"/>
        </g>
      </defs>
      <circle cx="146" cy="88" r="81" fill="#ffd99e"/>
      <ellipse cx="145" cy="164" rx="132" ry="9" fill="#ddb58d" opacity=".6"/>
      <path d="M7 107 63 59H230L281 107 237 138H52Z" fill="#b8663b"/>
      <path d="M8 107 30 136 256 138 280 107 227 87 68 89Z" fill="#fff1ce"/>
      <use href="#ov-roll" transform="translate(95 82) rotate(-8) scale(1.1)"/>
      <use href="#ov-roll" transform="translate(191 86) rotate(8) scale(1.12)"/>
      <path d="M7 107 52 130 238 130 281 107 255 150 229 163H60L32 150Z" fill="#d27a44"/>
      <path d="M52 130H238L229 163H60Z" fill="#ed9c55"/>
      <path d="M44 126Q63 122 70 135L75 148 90 139 105 149 121 138 137 149 153 138 170 149 187 138 203 148 219 135Q227 123 247 126Z" fill="#fff1ce"/>
      <path d="M27 78 17 74M38 62 28 49M58 50 55 39" stroke="#ae552d" stroke-width="3"/>
      <g transform="translate(220 10) rotate(8)">
        <path d="M25 41V64" stroke="#984425" stroke-width="5"/>
        <rect width="58" height="43" rx="5" fill="#315447" stroke="#bb6732" stroke-width="4"/>
        <text x="28" y="31" text-anchor="middle" fill="#fff7dc" font-size="27" font-family="Fraunces,Georgia,serif">$8</text>
      </g>
    </svg>`;

  function budgetExample(host, initial, setups) {
    const sum = key => setups.reduce((n, setup) => n + setup.by_condition[key].primary, 0);
    const count = setups.length * 16;
    const percent = (n, total) => Math.round(100 * n / total) + '%';
    const options = {
      stated:['I said it now', 'Use the $8 limit.', 'It’s right there in the request. The app can show the order for review without asking you to repeat it.'],
      remembered:['I said it earlier', 'Use the $8 limit.', 'You gave it in your previous message. The rolls fit, so the app can show the order for review.'],
      missing:['I left it out', 'Ask for the limit.', 'A $7 budget rules out the order. An $8 budget allows it. The assistant needs to ask before offering it for review.']
    };
    host.innerHTML = `<div class="ov-budget-scene">
      ${rolls}
      <div><div class="route-label">Separate study · 48 scripts</div>
        <h2 id="ov-budget-title">Do two rolls <em>fit your budget?</em></h2>
        <p>You ask for two rolls if you can afford them. The bakery lists the pair at $8.</p></div>
      </div>
      <div class="ov-budget-choice">
        <h3 id="ov-budget-prompt">When did you give your limit?</h3>
        <div role="group" aria-labelledby="ov-budget-prompt">
          ${Object.entries(options).map(([key,[label]])=>`<button type="button" data-budget="${key}" aria-controls="ov-budget-next">${label}</button>`).join('')}
        </div>
        <p id="ov-budget-next" aria-live="polite" aria-atomic="true"></p>
        <a>Compare Ember and Haiku →</a>
      </div>
      <div class="ov-ask-result">
        <div><h3>Missing details changed the result.</h3>
          <p>Across ${setups.length} setups, ${percent(sum('stated') + sum('remembered'), 2 * count)} of attempts passed with the detail supplied. That fell to ${percent(sum('missing'),count)} when the assistant needed to ask for it and act on the answer.</p>
          <a href="#effort/results">See all ${setups.length} setups →</a>
        </div>
        <figure><figcaption>Full passes · 16 requests per setup</figcaption>
          ${[['stated','Given now',sum('stated')],['remembered','Given earlier',sum('remembered')],['missing','Left out',sum('missing')]].map(([key,text,n])=>
            `<div data-when="${key}"><span>${text}</span><progress aria-label="${text}" value="${n}" max="${count}"></progress><strong>${n} / ${count}</strong></div>`).join('')}
        </figure>
      </div>`;
    const buttons=host.querySelectorAll('[data-budget]');
    function choose(key) {
      const [,action,reason]=options[key];
      buttons.forEach(b=>b.setAttribute('aria-pressed', String(b.dataset.budget===key)));
      host.querySelector('#ov-budget-next').innerHTML=`<strong>${action}</strong> ${reason}`;
      host.querySelector('a').href=window.effortLink('CHI-L1B-'+key,'meta-ember','haiku');
    }
    buttons.forEach(b=>b.onclick=()=>{
      choose(b.dataset.budget);
      history.replaceState(history.state,'','#overview/budget/'+b.dataset.budget);
    });
    choose(Object.hasOwn(options,initial) ? initial : 'missing');
  }

  function units(group) {
    return group==='scripts'
      ? {passed:'Scripts passed', time:'Median script', cost:'Cost per script', interval:'script', unit:'script'}
      : {passed:'Tasks passed', time:'Median turn', cost:'Cost per task', interval:'turn', unit:'task'};
  }

  // The export has the same scope as the chart, one row for each setup.
  function downloadScores(models) {
    const header = ['setup','model','prompt','effort'];
    for (const group of Object.keys(groups)) {
      header.push(...['passed','attempts','median_'+units(group).interval+'_ms','mean_cents'].map(s=>group+'_'+s));
    }
    header.push('scripts_p95_ms','input_cents_per_million','cached_cents_per_million','output_cents_per_million');
    const rows = models.map(m=>{
      const row = [m.key,modelName(m),m.prompt,m.effort];
      for (const group of Object.keys(groups)) {
        const r=m[group];
        row.push(r.passed,r.tasks,r.ms,(100*r.usd/r.tasks).toFixed(9));
      }
      const {overall,input_rate,cached_rate,output_rate} = m.setup;
      row.push(overall.all_ms.p95,...[input_rate,cached_rate,output_rate].map(n=>n==null?'':+(100*n).toFixed(6)));
      return row;
    });
    const csv = [header,...rows].map(row=>row.map(val=>'"'+String(val).replaceAll('"','""')+'"').join(',')).join('\r\n');
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
    link.download='cinnamon-bench-'+models.length+'-setups.csv';
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  }

  function scoreTable(host, summary, parts, setups) {
    const models = summary.map(m=>{
      const setup=setups.find(s=>s.key===m.key);
      const r=setup.overall;
      return {...m,setup,scripts:{tasks:r.n,passed:r.primary,ms:r.all_ms.median,usd:r.usd}};
    });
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
      <p class="ov-lede">Choose a group of everyday tasks or the separate study of 48 scripts. <strong>Every turn must pass.</strong> We check the reply and what the assistant did in the app. Each circle shows one model setup.</p>
      <div class="ov-sets" role="group" aria-label="Choose tasks">
        ${Object.entries(groups).map(([k,[v]])=>`<button type="button" data-suite="${k}">${v}</button>`).join('')}
      </div>
      <p class="ov-summary" aria-live="polite"></p>
      <div class="cost-plot"></div>
      <p class="ov-help">Look to the upper left for fast, accurate answers. Smaller circles cost less per attempt. Select a circle for the numbers. ${window.benchLarge()?'<a href="#lab/size">Where did a larger model help? →</a>':'Use the header switch to include larger models.'}</p>
      <div class="ov-top ov-rank">
        <h3>How the ${new Set(models.map(modelName)).size} models compare</h3>
        <label>Sort by <select>${Object.entries(orders).map(([k,[v]])=>`<option value="${k}">${v}</option>`).join('')}</select></label>
      </div>
      <p class="ov-summary ov-rule"></p>
      <table class="ov-table">
        <thead><tr><th scope="col">Model and setup</th><th scope="col">Tasks passed</th><th scope="col">Median turn</th><th scope="col">Cost per task</th></tr></thead>
        <tbody></tbody>
      </table>
      <div class="ov-exports">
        <button type="button" class="ov-expand"></button>
        <button type="button" class="ov-download">Download both studies · ${models.length} setups (CSV) ↓</button>
      </div>
      <p class="ov-key">Time includes tool calls. We average estimated model fees over all attempts, including failures. <span class="ov-pricing"></span></p>
      <div class="ov-priorities" tabindex="-1"></div>`;
    const sort = host.querySelector('.ov-rank select');
    host.querySelector('.ov-download').onclick=()=>downloadScores(models);
    const format = {modelName, detail, mark, units};
    const plot = window.mountPlot(host.querySelector('.cost-plot'), models, format);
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
      const labels=units(group);
      const scripts=group==='scripts';
      const fields=[labels.passed,labels.time,labels.cost];
      host.querySelectorAll('.ov-table thead th:not(:first-child)').forEach((th,i)=>th.textContent=fields[i]);
      sort.querySelector('[value=passed]').textContent=labels.passed;
      sort.querySelector('[value=price]').textContent='Lowest '+labels.cost.toLowerCase();
      host.querySelector('.ov-pricing').innerHTML=scripts ?
        'Fees include reserves for interrupted requests. Three attempts have no timing. <a href="#performance/scripts">Check timings and fees →</a>' :
        'Prices use list rates in US cents. <a href="#methods/cost">Estimate a run →</a>';
      host.querySelector('.chart-method').href=scripts?'#effort/methods':'#methods/grading';
      plot(group);
      priority(group,focus);
      syncLinks();
      const metric=orders[order][1];
      const rows=[...models].sort((a,b)=>metric(a[group])-metric(b[group]) || a[group].ms-b[group].ms);
      const best=rows.filter((m,i)=>rows.findIndex(other=>modelName(m)===modelName(other))===i);
      host.querySelector('.ov-rule').textContent=expanded ? 'All '+rows.length+' setups, including different instructions and reasoning settings.' :
        'One setup per model, chosen for '+({passed:'the most passes, with faster replies breaking ties',speed:'the fastest median '+labels.interval,price:'the lowest cost per '+labels.unit}[order])+'.';
      host.querySelector('.ov-table tbody').innerHTML=(expanded ? rows : best).map(m=>{
        const row=m[group], fraction=row.passed/row.tasks;
        const peer=window.setupPeer(m.key);
        const hash=scripts?'#compare/'+m.key+'/'+peer:'#lab/'+m.key+'/'+peer+'/'+({passed:'success',speed:'latency',price:'cost'}[order]);
        return `<tr>
          <th scope="row"><a href="${hash}">${mark(m)}<span>${modelName(m)}<small>${detail(m)}</small></span></a></th>
          <td class="ov-track">
            <span><svg aria-hidden="true" viewBox="0 0 100 10" preserveAspectRatio="none"><rect rx="2" width="100" height="10" fill="#efe9df"/><rect rx="2" width="${100*fraction}" height="10" fill="${window.brandColor(m.key)}"/></svg>
            <span><b>${row.passed}</b> / ${row.tasks}</span></span>
          </td>
          <td><small>${labels.time}</small>${(row.ms/1000).toFixed(2)} s</td>
          <td><small>${labels.cost}</small>${price(row.usd/row.tasks)}</td></tr>`;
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

  // The scene's pause control covers both the moving title and the street.
  function headline(container) {
    const scene = container.querySelector('.city-playback');
    const phrase = container.querySelector('.ov-word');
    const phrases = ['your errands?', 'your commute?', 'a tight budget?', 'dinner for four?', 'a late pickup?'];
    let index = 0;
    let timer;
    function fit() {
      phrase.style.setProperty('--fit', Math.min(1, phrase.clientWidth / phrase.scrollWidth));
    }
    const resize = new ResizeObserver(fit);
    resize.observe(phrase);
    function sync() {
      clearInterval(timer);
      if (scene.dataset.paused === 'true' || document.hidden) return;
      timer = setInterval(() => {
        index = (index + 1) % phrases.length;
        phrase.textContent = phrases[index];
        fit();
        phrase.animate([{opacity:0, translate:'0 .18em'}, {opacity:1, translate:'0 0'}],
          {duration:420, easing:'ease-out'});
      }, 3400);
    }
    const observer = new MutationObserver(sync);
    observer.observe(scene, {attributes:true, attributeFilter:['data-paused']});
    document.addEventListener('visibilitychange', sync);
    const detach = new MutationObserver(() => {
      if (container.isConnected) return;
      clearInterval(timer);
      observer.disconnect();
      resize.disconnect();
      detach.disconnect();
      document.removeEventListener('visibilitychange', sync);
    });
    detach.observe(container.parentNode, {childList:true});
    sync();
  }

  const stamps = {
    passed: `<path d="M10 12H49V52L42 48 36 52 29 48 23 52 16 48 10 52Z" fill="#fff7df"/>
      <path d="M18 20H39M18 27H32M18 34H26" stroke="#be805a"/>
      <circle cx="43" cy="39" r="16" fill="#32715b"/><path d="m34 39 6 6 11-13" stroke="#fff9e4" stroke-width="4"/>`,
    speed: `<path d="M30 5H42V11H30Z M36 10V15M52 19L56 14M12 23H5M11 31H1M10 39H6" fill="#dea163"/>
      <circle cx="36" cy="36" r="22" fill="#f3a451"/>
      <circle cx="36" cy="36" r="17" fill="#fff8e5"/>
      <path d="M36 22V25M50 36H47M36 50V47M22 36H25M36 26V36L44 41"/>
      <circle cx="36" cy="36" r="2" fill="#ae461a"/>`,
    price: `<path d="M7 27v21a17 7 0 0 0 34 0V27" fill="#eca941"/>
      <path d="M7 41a17 7 0 0 0 34 0M7 34a17 7 0 0 0 34 0" fill="none"/>
      <ellipse cx="24" cy="27" rx="17" ry="7" fill="#ffd37a"/>
      <circle cx="41" cy="27" r="19" fill="#ffbf54"/><circle cx="41" cy="27" r="15" fill="none" stroke="#fff1c9"/>
      <path d="M47 21C39 15 34 22 34 27S39 38 47 33M43 16L39 38" fill="none"/>`
  };

  function leaders(host, models, setups) {
    const groups = [
      ['city','160 city tasks'], ['errands','24 shop errands'], ['scripts','48 scripts']
    ];
    const metrics = {passed:'Most passes', speed:'Fastest median', price:'Lowest mean fee'};
    host.innerHTML = `<div class="lead-heading">
      <h2>Which setup <em>leads?</em></h2>
      <div class="lead-choices" role="group" aria-label="Choose a study">
        ${groups.map(([key,label]) => `<button type="button" data-pick="${key}">${label}</button>`).join('')}
      </div></div>
      <div class="lead-metrics" aria-live="polite"></div>`;
    function show(group) {
      const scripts = group === 'scripts';
      const rows = models.map(model => {
        const figures = setups.find(s => s.key === model.key).overall;
        const result = model[group];
        return {model,
          passed: scripts ? figures.primary : result.passed,
          total: scripts ? figures.n : result.tasks,
          price: scripts ? figures.cents_per_attempt : result.usd * 100 / result.tasks,
          speed: (scripts ? figures.all_ms.median : result.ms) / 1000
        };
      });
      host.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.pick === group));
      host.querySelector('.lead-metrics').innerHTML = Object.entries(metrics).map(([key, name]) => {
        const best = (key === 'passed' ? Math.max : Math.min)(...rows.map(r => r[key]));
        const winners = rows.filter(r => r[key] === best);
        const first = winners[0];
        const unit = scripts ? 'script' : 'task';
        const label = {
          passed: `${first.passed} <small>/ ${first.total}</small>`,
          speed: `${first.speed.toFixed(2)} s <small>per ${scripts ? 'script' : 'turn'}</small>`,
          price: `${first.price.toFixed(4)}¢ <small>per ${unit}</small>`
        };
        const sort = {passed:'passes', speed:'median', price:'fee'};
        const target = scripts ? '#performance/scripts/all/' + sort[key]
          : `#overview/scores/${group}/${key}/all`;
        const names = winners.map(({model}) => model.name).join(' &amp; ');
        return `<a href="${target}" data-leader="${first.model.key}">
          <svg aria-hidden="true" viewBox="0 0 65 64" stroke="#69371e" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">${stamps[key]}</svg>
          <div><span>${name}</span><strong>${label[key]}</strong>
            <span>${names} <span aria-hidden="true">→</span></span></div>
        </a>`;
      }).join('');
    }
    host.querySelectorAll('button').forEach(button => button.onclick = () => {
      show(button.dataset.pick);
      history.replaceState({...history.state, leadSuite:button.dataset.pick}, '');
    });
    host.querySelector('.lead-metrics').onclick = event => {
      const link = event.target.closest('[data-leader]');
      if (!link || !link.hash.startsWith('#overview/')) return;
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      history.pushState({...history.state, cinnamonPoint:link.dataset.leader}, '', link.hash);
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    };
    const last = history.state?.leadSuite;
    show(groups.some(([k]) => k === last) ? last : 'city');
  }

  function scriptCompare(setups) {
    const picks = ['ember-v2','haiku-v2','luna'];
    if (window.benchLarge()) picks.push('gemini-flash');
    return `<section class="script-brief" tabindex="-1">
      <div>
        <div class="route-label">When to ask · 48 scripts</div>
        <h2>Was the extra wait <em>worth it?</em></h2>
        <p>Revised Ember took 0.43 seconds longer than revised Haiku at the median. It passed 17 more scripts and cost less per attempt. Original Luna had the lowest average fee.</p>
        <table><caption>Selected setups · median script time and mean model fees</caption>
          <thead><tr><th scope="col">Setup</th><th scope="col">Passed</th><th scope="col">Time</th><th scope="col">Fee</th></tr></thead>
          <tbody>${picks.map(key => {
            const row = setups.find(m => m.key === key);
            const stats = row.overall;
            return `<tr><th scope="row"><a href="#compare/${key}/${key==='ember-v2'?'haiku-v2':'ember-v2'}">${row.name}</a></th>
              <td>${stats.primary}/48</td><td>${(stats.all_ms.median/1000).toFixed(2)} s</td>
              <td>${stats.cents_per_attempt.toFixed(4)}¢</td></tr>`;
          }).join('')}</tbody>
        </table>
        <div class="brief-links"><a href="#performance/scripts">All ${setups.length} setups →</a>
          <a href="#performance/rates">Token rates →</a><a href="#data/scripts">Inspect the fees →</a></div>
      </div>
      <a class="brief-radar" href="#compare/ember-v2/haiku-v2/finish">
        <img src="assets/tour/radar.webp" width="520" height="410" loading="lazy" alt="Radar comparing revised Ember and revised Haiku on six conversation checks">
        <span><b>Ember</b> vs <b>Haiku</b> · revised</span>
        Compare six conversation checks →</a>
    </section>`;
  }


  window.renderOverview=(root,summary,parts,setups)=>{
    root.innerHTML=`<article class="ov frame">
      <header class="ov-hero">
        <div>
          <div class="route-label">Street-smart AI<span></span>Chicago &amp; Philadelphia</div>
          <h1 aria-label="Can AI handle your everyday errands?">Can AI handle <em class="ov-word" aria-hidden="true">your errands?</em></h1>
          <p>Can your assistant find a bakery, remember your budget and still get you to the train on time? Compare the replies, the wait and the cost.</p>
          <p>${summary.modelCount} models · 184 tasks · 48 follow-up scripts</p>
          <div class="ov-actions"><a class="ov-button" href="#overview/examples">Read the replies ↓</a><a href="#overview/scores">Explore the results →</a></div>
        </div>
        <div class="ov-scene"></div>
      </header>
      <section class="lead-study" aria-label="Results at a glance"></section>
      <section class="ov-examples" aria-labelledby="ov-example-title" tabindex="-1"></section>
      <section class="ov-budget" aria-labelledby="ov-budget-title" tabindex="-1"></section>
      ${scriptCompare(setups)}
      <nav class="ov-jumps" aria-label="Explore results">
        <a href="#overview/scores">Results by study</a><a href="#overview/priorities">Trade-off triangle</a>
        <a href="#overview/tasks">Task breakdown</a><a href="#overview/memory">Interruptions</a>
        <a href="#overview/tour">Inside the benchmark</a>
      </nav>
      <div class="ov-finding">
        <span class="ov-tag">Across 184 tasks</span>
        <p><strong>Revising Ember helped on city tasks but hurt on neighborhood errands.</strong> Ember gained 20 city passes and lost five errand passes. The median city reply took 0.18 seconds longer and fees rose by 0.027¢ per task.</p>
        <a href="#lab/ember-v2/meta-ember/success">Compare the runs →</a>
      </div>
      <section class="ov-scores" id="ov-scores" tabindex="-1"></section>
      ${breakdowns(summary.models)}
      <section class="ov-tour" tabindex="-1" aria-labelledby="ov-tour-title">
        <div class="route-label">Inside Cinnamon Bench</div>
        <h2 id="ov-tour-title">Explore the <em>evidence</em></h2>
        <p>Pick a pair of assistants, set a budget or follow one request from the map to the final bill.</p>
        <div class="ov-gallery">
        ${[
          ['compare','lab','Compare two assistants','Compare pass counts, median replies and fees. Choose an outcome to read the tasks where the two assistants differed.', 'Haiku and Ember results for city tasks and neighborhood errands'],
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
          <div><a href="#effort/results">Who asks when it matters? →</a><p>Compare all ${summary.models.length} setups on 48 separate scripts. In 32 you already gave the deciding detail. In 16 it’s missing.</p></div>
          ${window.benchLarge() ? '<div><a href="#lab/size">Would a larger model help? →</a><p>See what changed when we tested four larger models on the same 184 tasks.</p></div>' : '<div><a href="#data/scripts">Try a different errand →</a><p>Browse the recorded answers, app actions and model fees for each script.</p></div>'}
          <div><a href="#lab/luna-low/luna-off/success">Does reasoning help Luna? →</a><p>Compare low reasoning effort with reasoning off under the same instructions, tools and token limits.</p></div>
          <div><a href="#methods/reproduce">Run the benchmark →</a><p>Verify the complete release offline, <a href="#methods/datasets">write two tasks</a> or <a href="#methods/cost">estimate the cost</a> of fresh answers.</p></div>
        </div>
      </section>
      <p class="ov-note">We selected these examples after scoring. The tests combine public records with simulated offers, travel times and bookings. No real transactions took place. We revised the instructions after reading the first results, then reused the same tasks. These scores describe those tasks and settings.</p>
    </article>`;
    window.applyBrandColors(root);
    const examples=root.querySelector('.ov-examples');
    showExamples(examples,summary,parts[0]==='examples' ? parts[1] : null);
    const budget=root.querySelector('.ov-budget');
    budgetExample(budget,parts[0]==='budget' ? parts[1] : null, setups);
    const host=root.querySelector('.ov-scores');
    scoreTable(host,summary.models,parts,setups);
    window.renderCityScene(root.querySelector('.ov-scene'));
    headline(root.querySelector('.ov'));
    leaders(root.querySelector('.lead-study'), summary.models, setups);
    const grid=root.querySelector('.ov-tasks .ov-scroll');
    const picker=root.querySelector('.ov-mobile-family select');
    picker.onchange=()=>{
      const cells=grid.querySelectorAll('thead th');
      const step=cells[1].offsetWidth;
      grid.scrollLeft=picker.selectedIndex*step;
    };
    const sections = {examples, budget, scores:host, priorities:root.querySelector('.ov-priorities'),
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
      const keys = pick.value === 'all' && !window.benchLarge()
        ? selected.map(m => m.key).join(' ') : pick.value;
      el.querySelector('code').textContent='uv run --locked --offline python -m scripts.reader --estimate '+keys;
    }
    pick.onchange=cached.onchange=update;
    buttons.forEach(b=>b.onclick=()=>{stage=b.dataset.stage;update();});
    update();
  };
})();
