(() => {
  'use strict';
  const repo = 'https://github.com/elouafiqAli/cinnamon-bench/blob/main/';
  async function readLocal(name) {
    const response = await fetch('data/local/' + name + '.json');
    if (!response.ok) throw Error('Neighborhood data unavailable');
    return response.json();
  }
  window.localStudy = async () => {
    const names = ['cases','results','records','spend','control/cases','control/results','control/records','control/spend'];
    const [cases,results,records,spend,controlCases,control,controlRecords,controlSpend] =
        await Promise.all(names.map(readLocal));
    return {cases,results,records,spend,controlCases,control,controlRecords,controlSpend};
  };

  // Supply a transcript with the rows its models actually saw and the rows needed
  // to verify the answer. Keep them out of the question fed to the models.
  window.readerData = (study, local, isControl=false) => {
    const cases = isControl ? local.controlCases : local.cases;
    const records = isControl ? local.controlRecords : local.records;
    const results = isControl ? local.control : local.results;
    const mapped = cases.map(c => {
      const runs = results.filter(r => r.case_id === c.id);
      const turns = c.turns.map((t,i) => {
        const db = records[c.city][t.anchor_id];
        const views = {};
        const lookups = [...t.required_reads, ...runs.flatMap(r => r.turns[i].tools)];
        for (const [name, rows] of Object.entries(db)) {
          const keys = lookups.filter(q => q.tool === name).map(q => q.args);
          const visible = rows.filter(row => keys.some(args => Object.entries(args).every(([k,v]) => row[k] === v)));
          if (visible.length) views[name] = visible;
        }
        return {...t, views, focus_name:db.directory.find(p => p.place_id === t.focus)?.name};
      });
      return {...c, turns};
    });
    return {...study, isControl, cases:isControl ? mapped : [...mapped,...study.cases],
      results:isControl ? results : [...study.results,...results]};
  };

  const credit = `<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a> · <a href="data/local/philadelphia.json">Philadelphia data</a> · <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>`;
  const labels = ['Bakeries','Coffee shops','Barbers','Nail salons','Laundry','Bike shops'];
  const shopTypes = ['bakery','coffee','barber','nails','laundry','bikes'];
  const scenarioTitle = ['Two rolls, one left','A new meeting place for coffee','Two haircuts at 4 pm','Which salon is closest now?','Room for two bags of laundry?','Can the second shop lend me a bike?'];
  const primer = `<div class="how-flow">
    <div class="route-label">How the assistant checks an offer</div>
    <h2>Can I get two iced lattes for $10?</h2>
    <p>Choosing a café on the map tells the assistant which shop you mean. To check your budget, it needs to look up both the price and the number of drinks left.</p>
    <figure><div role="region" aria-label="How the assistant looks up the offer and how we score the answer" tabindex="0">
      <img src="assets/agent-map.svg" alt="The assistant checks the selected café. After checking access, the app returns two iced lattes at $5 each. The scorer checks the lookup, action and citations against the hidden answer key." width="1040" height="460">
    </div><figcaption><a href="#conversations/CHI-L2B/meta-ember/tinker-small">See which records Ember and Inkling checked at the café →</a></figcaption></figure>
    </div>`;
  const creditNote = `<p class="aside-text">These historical listings come from <a href="${repo}CHICAGO.md">City of Chicago business licenses</a> and OpenStreetMap in Philadelphia. ${credit}. Prices, bookings, stock and trip times are simulated. AI replies can contain errors. Check current details before making plans.</p>`;
  function total(arm,key) { return arm.total[key]; }
  function costNote(local) {
    const sum = key => total(local.spend,key) + total(local.controlSpend,key);
    const count = key => sum(key).toLocaleString('en-US');
    return `<p>The guided and control runs made ${count('calls')} requests in total. Providers reported usage for ${count('settled')} of them. We estimate <strong>${window.cents(sum('cost_usd'), 3)}</strong> at list prices or <strong>${window.cents(sum('cache_adjusted_usd'), 3)}</strong> with discounts for reused input.</p>
      <p>One control request hit a rate limit. Another came back without usage data. We kept its maximum possible cost of ${window.cents(sum('held_usd'), 3)} separate. <a href="#methods/cost">How we estimated costs</a></p>`;
  }
  window.renderErrands = (root,study,local) => {
    root.innerHTML = `<article class="article errands">
      <section class="hero frame streets">
        <div class="hero-copy"><div class="route-label">Chicago<span></span>Philadelphia</div>
        <h1>Can I fit in <br><em>a bike repair?</em></h1>
        <p>A rider has 12 minutes. The stop takes 13. Muse Ember warned the rider, then told the app to recommend the stop. It passed the other 23 simulated errands in the guided run.</p>
        <div class="actions"><a class="solid" href="#conversations/CHI-L6B/meta-ember/gemini-35">Compare replies <span>→</span></a><a href="#shops">Explore 63 shops</a></div></div>
        <img src="assets/high-street.svg" width="820" height="370" alt="A train passes over a neighborhood block with a bakery, a café, a barber and a nail salon.">
      </section>
      <div id="local-explorer" class="frame"></div>
      <div id="local-board"></div>
      <div class="frame"><a class="to-lab" href="#lab"><span class="route-label">Follow-up</span><span>With revised tools and instructions, Haiku passed <b>18 of 24</b> guided errands, up from <b>7</b>.</span><b>See what changed →</b></a></div>
      <section class="frame block errand-choices">
        <div class="section-title"><div class="route-label">Six sample errands</div><h2>Try the same request in both cities</h2>
        <p>Choose a city to read two assistants’ replies and check the records they used. Select a shop category to see the Chicago listings.</p></div>
        <div class="errand-list">${labels.map((label,i)=>{
          const id = 'L'+(i+1)+(i%2 ? 'A' : 'B');
          return `<div><a href="#shops/chicago/${shopTypes[i]}" class="route-label">${label} ↗</a><h3>${scenarioTitle[i]}</h3><div>
          <a href="#conversations/CHI-${id}/meta-ember/tinker-small" aria-label="Chicago · ${scenarioTitle[i]}">Chicago →</a> <a href="#conversations/PHL-${id}/meta-ember/tinker-small" aria-label="Philadelphia · ${scenarioTitle[i]}">Philadelphia →</a></div></div>`;
        }).join('')}</div>${creditNote}
      </section>
      <section class="frame block mismatch"><div>
        <div class="route-label">Chicago · Guided errands</div>
        <h2>When the reply and the action disagree</h2>
        <div class="switcher" role="group" aria-label="Example conversation">
          <button type="button" data-example="haiku">Bakery</button>
          <button type="button" data-example="meta-ember">Bike repair</button>
        </div>
        <p class="explanation"></p>
        <a class="to">Read all three turns and check the evidence →</a></div>
        <div class="sample" aria-live="polite"><div class="sample-question"></div>
        <div class="sample-reply"><div><span class="author"></span><small class="no">Failed</small></div>
        <blockquote></blockquote><div class="verdict"><span>Sent to app <b></b></span><span>Expected <b></b></span></div></div><p></p></div>
      </section>
      <section class="frame block snapshot-note">
        <img width="420" height="235" alt="A place pin can establish location, while current availability requires a separate check." src="assets/evidence.svg">
        <div><div class="route-label">Philadelphia · Control and guided errands</div><h2>Does the laundromat have self-service machines?</h2>
        <p>OpenStreetMap listed Mifflin’s Laundromat as self-service. The control directory left that detail out, so Ember couldn’t confirm it. The guided directory included it, and Ember answered yes. Compare the second reply in each conversation.</p>
        <div class="actions"><a href="#control/PHL-L5A/meta-ember/tinker-small">Control · Basic directory →</a><a href="#conversations/PHL-L5A/meta-ember/tinker-small">Guided · Service tags →</a></div><p class="aside-text">${credit}</p></div>
      </section>
      <section class="frame block">${primer}<div class="supporting"><p>If a new question needs evidence, the assistant has to look up the records again. It can show you an offer to review but can’t confirm a purchase. All offers in this test are simulated.</p><a class="to" href="#methods/grading">How we check each answer →</a></div></section>
      <section class="frame block neighborhood-bill"><div><div class="route-label">Original errands</div><h2>What did both runs cost?</h2></div><div>${costNote(local)}
        <div class="actions"><a href="#data/receipts">Browse API requests →</a><a href="data/neighborhoods.zip" download>Download both runs (ZIP) ↓</a></div></div>
      </section>
      <div class="frame more"><div><div class="route-label">160 city tasks</div><h2>What if the destination changes?</h2><a href="#results">Compare city results →</a></div>
      <div><div class="route-label">Time and cost</div><h2>How long can you wait?</h2><a href="#performance/errands">Set a deadline and a budget →</a></div></div>
    </article>`;
    const examples = {
      haiku:['CHI-L1B', 2, 'meta-ember', 'Haiku tells the customer there’s only one cinnamon roll left. It still asks the app to show the two-roll order for review. The app needs to know that the order is unavailable.'],
      'meta-ember':['CHI-L6B', 1, 'gemini-35', 'Ember says the repair takes one minute too long, but it sends the app a recommendation. Of the eight original models, only Gemini 3.5 Flash-Lite marked the stop unavailable and passed the full errand.']
    };
    const pick = sel => root.querySelector('.mismatch ' + sel);
    const buttons = root.querySelectorAll('[data-example]');
    function showExample(key) {
      const [id, i, rival, story] = examples[key];
      const reply = local.results.find(r => r.model === key && r.case_id === id).turns[i];
      const turn = local.cases.find(c => c.id === id).turns[i];
      const model = study.models.find(m => m.key === key);
      buttons.forEach(b=>b.setAttribute('aria-pressed',b.dataset.example === key));
      pick('.explanation').textContent = story;
      pick('.to').href = '#conversations/' + [id,key,rival].join('/');
      pick('.sample-question').textContent = turn.prompt;
      pick('.author').replaceChildren(window.modelMark(key) || '',model.name);
      pick('blockquote').textContent = reply.answer;
      pick('.verdict span:first-child b').textContent = reply.decision;
      pick('.verdict span:last-child b').textContent = turn.expected.decision;
      pick('.sample p').textContent = 'AI-generated reply · Simulated errand · Turn ' + (i+1) + ' of 3';
    }
    buttons.forEach(b=>b.addEventListener('click',()=>showExample(b.dataset.example)));
    showExample('haiku');
    window.renderExplorer(root.querySelector('#local-explorer'),study,local,'guided',true);
    window.renderLocalResults(root.querySelector('#local-board'),study,local);
  };
})();
