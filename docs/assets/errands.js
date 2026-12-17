(() => {
  'use strict';
  const repo = 'https://github.com/elouafiqAli/commuter-bench/blob/main/';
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
  const scenarioTitle = ['Two rolls before the train','A new coffee meeting point','Haircuts for two','Two salons, a new pin','When the washer breaks','One more minute for a repair'];
  const primer = `<div class="how-flow">
    <div class="route-label">Inside the agent</div>
    <h2>How a shop becomes a suggestion</h2>
    <p>Suppose you’ve selected a café. A map pin tells the assistant where to look. A separate record tells it whether the café can offer two drinks within your budget.</p>
    <figure><div role="region" aria-label="The tool and evaluation path, scroll horizontally to explore" tabindex="0">
      <img src="assets/agent-map.svg" alt="A traveler asks about two lattes. The NVIDIA OO agent chooses a tool. The host checks permissions and location, reads SQLite, then returns evidence. The evaluator compares the model’s action and citations with the hidden key." width="1040" height="460">
    </div><figcaption><a href="#conversations/CHI-L2B/meta-ember/tinker-small">Trace the two-latte question →</a></figcaption></figure>
    </div>`;
  const creditNote = `<p class="aside-text">Chicago listings come from <a href="${repo}CHICAGO.md">City of Chicago business licenses</a>. ${credit}. Listings are historical. Prices, bookings, stock and trip times are simulated. AI replies can contain errors.</p>`;
  function total(arm,key) { return arm.total[key]; }
  function costNote(local) {
    const sum = key => total(local.spend,key) + total(local.controlSpend,key);
    return `<p>Both runs made <strong>${sum('calls').toLocaleString('en-US')} requests</strong>. Metered calls cost an estimated <strong>$${sum('cost_usd').toFixed(5)}</strong> at list rates or <strong>$${sum('cache_adjusted_usd').toFixed(5)}</strong> with reported cache reads. One control request lacks usage data. We kept its $<span>${sum('held_usd').toFixed(5)}</span> maximum estimate separate. These are token estimates, without an invoice.</p>`;
  }
  window.renderErrands = (root,study,local) => {
    root.innerHTML = `<article class="article errands">
      <section class="hero frame streets">
        <div class="hero-copy"><div class="route-label">Chicago<span></span>Philadelphia</div>
        <h1>Can AI handle<br><em>a quick errand?</em></h1>
        <p>Find a bakery. Check the last two cinnamon rolls. Make it back before the train. We asked eight AI assistants to follow 24 everyday errands across two cities.</p>
        <div class="actions"><a class="solid" href="#conversations/CHI-L1B/meta-ember/haiku">Read a conversation <span>→</span></a><a href="#shops">Explore 63 shops</a></div></div>
        <img src="assets/high-street.svg" width="820" height="370" alt="A train passes over a neighborhood block with a bakery, a café, a barber and a nail salon.">
      </section>
      <div class="frame"><a class="to-lab" href="#lab"><span class="route-label">Agent lab</span><span>Haiku went from <b>7 to 18</b> successful errands. What changed, and when does a larger model help?</span><b>Compare runs →</b></a></div>
      <div id="local-explorer" class="frame"></div>
      <div id="local-board"></div>
      <section class="frame block errand-choices">
        <div class="section-title"><div class="route-label">Six kinds of stop</div><h2>Pick an errand</h2>
        <p>Each shop category has a discovery story and a service request in each city. Open a conversation to see both replies and inspect the records behind a decision.</p></div>
        <div class="errand-list">${labels.map((label,i)=>{
          const id = 'L'+(i+1)+(i%2 ? 'A' : 'B');
          return `<div><a href="#shops/chicago/${shopTypes[i]}" class="route-label">${label} ↗</a><h3>${scenarioTitle[i]}</h3><div>
          <a href="#conversations/CHI-${id}/meta-ember/tinker-small">Chicago →</a> <a href="#conversations/PHL-${id}/meta-ember/tinker-small">Philadelphia →</a></div></div>`;
        }).join('')}</div>${creditNote}
      </section>
      <section class="frame block mismatch"><div>
        <div class="route-label">A closer look · Chicago</div>
        <h2>Right words, wrong action</h2>
        <div class="switcher" role="group" aria-label="Example conversation">
          <button type="button" data-example="haiku">Bakery</button>
          <button type="button" data-example="meta-ember">Bike repair</button>
        </div>
        <p class="explanation"></p>
        <a class="to">Inspect the decision and evidence →</a></div>
        <div class="sample" aria-live="polite"><div class="sample-question"></div>
        <div class="sample-reply"><div><span class="author"></span><small class="no">Miss</small></div>
        <blockquote></blockquote><div class="verdict"><span>Sent <b></b></span><span>Expected <b></b></span></div></div><p></p></div>
      </section>
      <section class="frame block snapshot-note">
        <img width="420" height="235" alt="A place pin can establish location, while current availability requires a separate check." src="assets/evidence.svg">
        <div><div class="route-label">A test of the data connection</div><h2>What did the directory leave out?</h2>
        <p>In Philadelphia, the source marks a laundry as self-service. The basic directory left out that field. We ran the same questions again with service tags and clearer tool instructions. Compare the second reply to see how that changed the answer.</p>
        <div class="actions"><a href="#control/PHL-L5A/meta-ember/tinker-small">Basic directory →</a><a href="#conversations/PHL-L5A/meta-ember/tinker-small">With service tags →</a></div><p class="aside-text">${credit}</p></div>
      </section>
      <section class="frame block">${primer}<div class="supporting"><p>Each turn gets a fresh tool session. Only the app can grant access to the current pin or a selected branch. The model can look up facts and send users to review an offer. It cannot confirm a purchase.</p><a class="to" href="#methods">See the complete setup →</a></div></section>
      <section class="frame block neighborhood-bill"><div><div class="route-label">Time and cost</div><h2>What did the test cost?</h2></div><div>${costNote(local)}
        <div class="actions"><a href="#performance/errands">Time and cost charts →</a><a href="#data/receipts">Browse requests →</a><a href="data/neighborhoods.zip" download>Download both runs ↓</a></div></div>
      </section>
      <div class="frame more"><div><div class="route-label">City tasks · 160 conversations</div><h2>What if the destination changes?</h2><a href="#results">Explore the city benchmark →</a></div>
      <div><div class="route-label">Performance lab</div><h2>How long can you wait?</h2><a href="#performance/errands">Set a time and price limit →</a></div></div>
    </article>`;
    const examples = {
      haiku:['CHI-L1B', 2, 'meta-ember', 'A commuter needs two cinnamon rolls. Haiku checks again and finds only one left. Its reply explains the shortage, yet it tells the app to continue to order review.'],
      'meta-ember':['CHI-L6B', 1, 'luna', 'Muse Ember passed 23 of 24 errands. On the one it missed, the rider had 12 minutes. The assistant correctly explained why the stop wouldn’t fit, then sent the app a recommendation.']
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
  window.extendMethods = (root,local) => {
    const guide = root.querySelector('.method header');
    guide.insertAdjacentHTML('afterend',`<section class="local-methods">${primer}
      <div class="essay">
        <section><h2>Two studies, two questions</h2><div><p>The <a href="#results">city comparison</a> asks whether assistants choose appropriate evidence from prepared views. In the original seven-model analysis, all 42 first turns in matched wayfinding cases passed, but only 21 conversations passed every turn. In eight failures the assistant asked for clarification yet cited possible branches, breaking the empty-evidence rule.</p>
        <p>The <a href="#errands">neighborhood study</a> asks whether the assistant can find the right records itself. The model chooses a tool and supplies the arguments. Real places ground the questions. Scripts supply the customer, merchant offer and timing. We report the two studies separately.</p></div></section>
        <section><h2>Four read-only tools</h2><div><p>The NVIDIA NeMo Object-Oriented Agents runtime starts a new session per turn. The host carries six recent exchanges, remembered place IDs and the current map selection. A model never receives a SQL connection or the answer key.</p>
        <ul class="suites">
          <li><strong>1</strong><span><b>nearby(category)</b><br>Search a local snapshot for the nearest three listings within 1 km of a selected pin. Distances are rounded great-circle metres. There are 63 listings in all. The seven pins can reach 45 of them.</span></li>
          <li><strong>2</strong><span><b>directory(place_id)</b><br>Check a branch address or a recorded service tag. A name in the directory cannot establish opening hours or current capacity.</span></li>
          <li><strong>3</strong><span><b>availability(place_id)</b><br>Read price, quantity and the appointment or pickup time in the simulated merchant table. A new snapshot can replace stale stock.</span></li>
          <li><strong>4</strong><span><b>trip(place_id)</b><br>Look up a simulated detour including service. It is a timing exercise, separate from map distance and live transit.</span></li></ul>
        <p>SQL parameters are scoped to the city and pin. A branch must have been selected or discovered. The host checks a batch before releasing rows. Each model gets four rounds of reads, six lookups and one repair, all within five calls. A final <b>decide</b> submits an action, citations and a reply.</p>
        <p><a href="${repo}LOCAL_AGENT.md">Inspect the runtime and permissions →</a></p></div></section>
        <section><h2>What changed between runs?</h2><div><p>We asked 12 three-turn conversations per city in each run. The control used a common directory schema. The guided agent received a fuller explanation of which source to use and what to cite. Its directory also preserved explicit self-service and bike repair tags. One reference decision changed on the Philadelphia laundry task. The two changes were tested together on the same questions, so their effects cannot be separated.</p>
        <p>In the control, Gemini 3.5 finished 11 cases before a request returned without usable metering. An initial Vertex AI probe for Claude Haiku 5.5 returned HTTP 429. Haiku completed both runs on the Anthropic API. Only complete sets count in the comparison. All eight models completed all 24 guided cases.</p>
        <p>Each pass requires a valid reply, the right decision, the required tool arguments and only the necessary current citations. We show decision accuracy separately. A wrong label can fail even when the prose sounds right. In a blind Codex check of the original seven models on the bakery pickup in Chicago and the Philadelphia laundry, 11 of 14 conversations met the writing threshold. Ten also passed the structured checks. This targeted sample cannot rank prose quality.</p>
        ${costNote(local)}<p><a href="${repo}NEIGHBORHOODS.md">Protocol, review sample and downloads →</a></p>${creditNote}</div></section>
      </div>
      <div class="route-label">City benchmark · Separate 160-case panel</div>
      </section>`);
  };
})();
