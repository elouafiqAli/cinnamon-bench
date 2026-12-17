(() => {
  'use strict';

  const repo = 'https://github.com/elouafiqAli/cinnamon-bench';
  const doc = path => repo + '/blob/main/' + path;
  const pinned = 'e790e188b1559fdaef3a562f6323c7a89f80be9a';
  const install = `git clone ${repo}.git cinnamon-bench
cd cinnamon-bench
git switch --detach ${pinned}
uv sync --locked --extra providers`;
  const chapters = [
    ['grading', 'Scoring'],
    ['design', 'Study design'],
    ['asking', 'When to ask'],
    ['cost', 'Cost calculator'],
    ['reproduce', 'Reproduce results'],
    ['datasets', 'Build a dataset']
  ];

  // The four illustrations follow one turn. Keep the essential information
  // in the captions so the same sequence works as a vertical list on a phone.
  const scene = details => `<svg class="mg-art" aria-hidden="true" viewBox="0 0 190 130" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <ellipse cx="95" cy="119" rx="76" ry="5" fill="#b98353" opacity=".19"/>
    ${details}
  </svg>`;

  const bakery = scene(`
    <circle cx="87" cy="62" r="55" fill="#f8d397"/>
    <g stroke="#fdf2dc" stroke-width="3">
      <path d="M40 28h26m-35 7h47m41 6h36"/>
    </g>
    <path fill="#eac19a" d="M16 115V75h9V58h17v-7h13v64m59-2V70h31V54h14v8h11v51"/>
    <g stroke="#fff4d9" stroke-width="3"><path d="M29 65v13m7-13v10m116-14v9m10-1v10"/></g>
    <path fill="#387960" d="M32 113Q7 106 16 93q-5-16 8-24 6-11 14-6 15 15 8 33l-5 17Z"/>
    <path d="M31 117V79m0 15-7-9m7 16 9-12" stroke="#245049" stroke-width="3"/>
    <path fill="#d87e4d" d="M45 31h96v86H45z"/>
    <path fill="#824526" d="M43 29h100v7H43z"/>
    <path stroke="#f9c488" stroke-width="3" stroke-dasharray="7 4" d="M50 40h85m-5 7H50m85 58H51"/>
    <path fill="#284d46" d="M46 69h93v47H46z"/>
    <path fill="#ffdc93" d="M52 74h49v27H52zm58 0h22v34h-22z"/>
    <path fill="#fff6ce" d="M52 74h26l-26 21zm29 0h7l-28 22h-5zm29 0h22l-22 22z"/>
    <path stroke="#70412b" stroke-width="2" d="M64 72v30m24-30v30m-38-9h51m20-20v21"/>
    <path stroke="#ec9a43" stroke-width="3" d="M56 90q3-9 6 0m9 0q2-10 6 0m13 0q4-10 7 0"/>
    <path fill="#ae552d" d="M51 104h50v3H51zm58-7h24v11h-24z"/>
    <path stroke="#ffdb9f" stroke-width="2" d="M113 99v6"/>
    <path fill="#1e3731" d="M41 116h103v3H41z"/>
    <path fill="#713326" opacity=".4" d="M44 62h97v14H44z"/>
    <path fill="#fff5dd" d="M45 46h96l8 16q0 7-7 7-5 0-7-4-5 8-14 0-5 8-14 0-5 8-14 0-5 8-14 0-5 8-14 0-5 8-14 0-5 8-14 0v-3z"/>
    <path fill="#be4c2d" d="M45 46h12l-6 16q0 7-7 7t-7-7zm24 0h12l-2 16q0 7-7 7t-7-7zm24 0h12l2 16q0 7-7 7t-7-7zm24 0h12l6 16q0 7-7 7t-7-7z"/>
    <path stroke="#81361f" opacity=".35" d="M38 62h109"/>
    <path fill="#b35631" d="M147 104h19l-3 14h-13z"/>
    <path fill="#408367" d="M156 106q-22-8-13-20 11 2 13 14 0-24 12-19 5 5-7 20 7-10 15-5 0 10-20 10"/>
    <g class="mg-bob">
      <path fill="#a33e27" stroke="#fff7dd" stroke-width="2" d="M124 54q-21-21-21-33a21 21 0 1 1 42 0q0 12-21 33Z" transform="translate(0 2)"/>
      <circle cx="124" cy="23" r="11" fill="#fff4d9"/>
      <path d="M118 24q1-10 10-7 7 5 1 11-7 6-9-1-2-6 4-6 4 0 2 4" stroke="#c87b40" stroke-width="2.4"/>
    </g>`);

  const stock = scene(`
    <circle cx="92" cy="63" r="55" fill="#dce8d7"/>
    <g fill="#aed0b1">
      <path d="M38 110Q13 99 9 74q26 2 29 36m2-14Q19 60 37 41q16 20 3 55m98 15q-3-24 37-34-5 25-37 34"/>
    </g>
    <path d="M160 93l-22 18M19 85l20 25M35 57l5 41" stroke="#729c7b" stroke-width="2"/>
    <path fill="#244842" d="m34 70 23-36h87l9 36v47H34z"/>
    <path fill="#43806c" d="M34 70h119v47H34z"/>
    <g class="mg-bob">
      <rect x="48" y="19" width="92" height="74" rx="5" fill="#cc8e53" transform="rotate(-8 92 65)"/>
      <rect x="53" y="10" width="91" height="73" rx="5" fill="#f2be79" transform="rotate(5 92 65)"/>
      <rect x="49" y="21" width="92" height="74" rx="5" fill="#fff9e9" stroke="#c39866" stroke-width="1.5"/>
      <path d="M55 32h80" stroke="#dfb993" stroke-width="1.5" stroke-dasharray="2 3"/>
      <path fill="#c2672f" d="M59 52a17 15 0 0 1 34 0v6a17 15 0 0 1-34 0Z"/>
      <ellipse cx="76" cy="51" rx="17" ry="14" fill="#f1a455"/>
      <path d="M65 55c-3-11 12-18 20-10 10 13-13 19-15 8-1-7 11-8 10-2q0 3-4 2" stroke="#9a4524" stroke-width="3"/>
      <path d="M68 42q-12 9 0 16m16 2q9-7 1-15" stroke="#fff4d8" stroke-width="2"/>
      <path d="M104 49l7 7m0-7-7 7" stroke="#846447" stroke-width="2.4"/>
      <path d="M119 44l7-4v21m-6 0h12" stroke="#224f46" stroke-width="4.5"/>
    </g>
    <path fill="#376954" d="M34 70h38l6 6h31l6-6h38v47H34z"/>
    <path d="M35 73h36l6 6h33l6-6h36" stroke="#7bb195" stroke-width="2"/>
    <path fill="#214e42" d="M34 110h119v7H34z"/>
    <rect x="66" y="85" width="52" height="19" rx="2" fill="#e7ba70"/>
    <rect x="71" y="89" width="42" height="10" fill="#fff4d5"/>
    <path d="M79 94h26" stroke="#ad7e49" stroke-width="2"/>
    <path fill="#245348" stroke="#f8eedd" stroke-width="2" d="m142 66 23 9v17q0 15-23 25-23-10-23-25V75z"/>
    <path fill="#407b66" d="m142 71-18 7v14q0 10 18 20Z"/>
    <path d="m132 91 7 7 13-15" stroke="#ffefca" stroke-width="4"/>
  `);

  function phone(passed) {
    return scene(`
      <circle cx="96" cy="64" r="55" fill="#f9d99f"/>
      <path d="m25 43 12 5M20 59h13M145 19l-8 9m20 3-12 7" stroke="#d58f47" stroke-width="3"/>
      <g transform="rotate(-8 92 65)">
        <rect x="54" y="7" width="66" height="113" rx="11" fill="#253f3e"/>
        <rect x="59" y="12" width="56" height="103" rx="7" fill="#fff4dc"/>
        <path d="M59 21q0-9 8-9h40q8 0 8 9v11H59z" fill="#47806e"/>
        <path d="M79 17h16" stroke="#263f3e" stroke-width="4"/>
        <path d="M65 42h27m-27 6h22m-22 7h17" stroke="#d2ae80" stroke-width="3"/>
        <rect x="65" y="90" width="44" height="14" rx="5" fill="${passed ? '#326653' : '#b3482c'}"/>
        <path d="${passed ? 'M81 97h12' : 'M80 97h14m-5-4 5 4-5 4'}" stroke="#fff6dd" stroke-width="2"/>
        <path d="M79 110h16" stroke="#496e67" stroke-width="2"/>
      </g>
      <g class="mg-bob">
        <path fill="#69391e" opacity=".16" d="M97 45h57q9 0 9 9v21q0 9-9 9h-33l-16 10 3-10H97q-10 0-10-9V54q0-9 10-9"/>
        <path fill="#fffdf2" stroke="#a98056" stroke-width="1.5" d="M97 40h57q9 0 9 9v21q0 9-9 9h-33l-16 10 3-10H97q-10 0-10-9V49q0-9 10-9"/>
        <path d="M99 52h40M99 60h49M99 68h29" stroke="#386459" stroke-width="3"/>
      </g>`);
  }

  function grade(passed) {
    const ink = passed ? '#22624e' : '#a13c24';
    return scene(`
      <circle cx="95" cy="64" r="55" fill="${passed ? '#dce8d7' : '#f2cfb8'}"/>
      <g transform="rotate(7 85 66)">
        <rect x="42" y="13" width="82" height="104" rx="6" fill="#77442d"/>
        <rect x="42" y="11" width="82" height="103" rx="6" fill="#b87342"/>
        <path fill="#e3b67c" d="M50 25h66v83H50z"/>
        <path fill="#fff9ea" d="M50 21h66v74l-10 10H50z"/>
        <path fill="#ecd6b6" d="M106 105V95h10"/>
        <path fill="#244e47" d="M62 15h10q1-11 11-11t11 11h10v13H62Z"/>
        <circle cx="83" cy="13" r="3" fill="#fff4db"/>
        <path d="M58 39l4 4 7-9m-11 21 4 4 7-9" stroke="#2c6f52" stroke-width="3"/>
        <path d="M76 39h29m-29 16h23M76 71h30" stroke="#ceac82" stroke-width="3"/>
        <path d="${passed ? 'M58 71l4 4 7-9' : 'M59 67l8 8m0-8-8 8'}" stroke="${ink}" stroke-width="3"/>
      </g>
      <g transform="rotate(-12 124 91)"><g class="mg-bob">
        <rect x="78" y="72" width="92" height="39" rx="6" fill="#fff3db" stroke="${ink}" stroke-width="3.5"/>
        <rect x="82" y="76" width="84" height="31" rx="3" stroke="${ink}" stroke-width="1"/>
        <text x="124" y="100" text-anchor="middle" font-size="23" font-weight="850" fill="${ink}">${passed ? 'PASS' : 'MISS'}</text>
      </g></g>`);
  }

  // These excerpts are the first sentences of the two published AI replies.
  // Keep the worked example available before the full results finish loading.
  const examples = {
    haiku: {
      name: 'Claude Haiku 5.5',
      answer: "No, only one cinnamon roll is left for the 4:00 PM pickup, so you can't get both.",
      action: 'review', passed: false, ms:2325, rounds:[919.5654,1400.818], fees:[0.0002244,0.0002994]
    },
    'meta-ember': {
      name: 'Muse Ember 1.1',
      answer: "No — only 1 cinnamon roll remains for 4 pm pickup at $4.00, so you can't get both rolls from this bakery now.",
      action: 'unavailable', passed: true, ms:3236, rounds:[1554.484,1677.5996], fees:[0.00014259,0.00019299]
    }
  };

  const step = (art, heading, body) => `<li>${art}<div><h3>${heading}</h3><p>${body}</p></div></li>`;
  // CHI-L1B turn 3 in data/local/results.json. These are model round times.
  // The recorded total also includes local lookup and validation overhead.
  function timing({ms, rounds, fees}) {
    const seconds = n => (n / 1000).toFixed(3) + ' s';
    const labels = ['Check stock', 'Send the answer'];
    const total = window.cents(fees[0] + fees[1], 6);
    const costs = fees.map(fee => window.cents(fee, 6));
    return `<div class="mg-timing">
      <div><b>Last turn · Two model calls</b><strong>${seconds(ms)} · ${total}</strong></div>
      <svg viewBox="0 0 3500 12" width="100%" height="12" aria-hidden="true" preserveAspectRatio="none">
        <rect width="3500" height="12" fill="#e4d4bf"/>
        <rect width="${rounds[0]}" height="12" fill="#25715a"/>
        <rect x="${rounds[0]}" width="${rounds[1]}" height="12" fill="#b94e21"/>
      </svg>
      <ul>${labels.map((label,i) => `<li><span>${label}</span><b>${seconds(rounds[i])} · ${costs[i]}</b></li>`).join('')}</ul>
      <p>The bar spans 3.5 seconds. The total includes local work. Fees use list prices before cache discounts.
      <a href="#data/receipts/CHI-L1B">See the requests →</a></p>
    </div>`;
  }

  function showTurn(figure, model, initial) {
    const {name, answer, action, passed} = examples[model];
    figure.querySelectorAll('[data-model]').forEach(b => b.setAttribute('aria-pressed', b.dataset.model === model));
    figure.querySelector('.mg-turn').innerHTML = `
      <ol class="process">
        ${step(bakery, 'Check the bakery', 'The assistant calls <code>availability</code> with the bakery’s ID to check stock again.')}
        ${step(stock, 'Read the new count', 'The test program checks the shop and map pin, then returns a new record. One roll remains.')}
        ${step(phone(passed), 'Tell the app', `${name} cites that record, tells you only one is left and sends <code>${action}</code> to the app.`)}
        ${step(grade(passed), passed ? 'Pass all three turns' : 'Miss the last turn',
          passed ? 'The app can stop the order. Ember’s action matches the expected <code>unavailable</code>.'
          : 'Haiku asks the app to offer confirmation. The correct action is <code>unavailable</code>.')}
      </ol>
      <div class="mg-quote"><div><b>${name} · AI reply excerpt</b><blockquote>“${answer}”</blockquote></div>
        <a href="#conversations/CHI-L1B/${model}/${passed ? 'haiku' : 'meta-ember'}">See both replies →</a></div>
      ${timing(examples[model])}`;
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      const icons = [...figure.querySelectorAll('.mg-bob')];
      icons.slice(initial ? 0 : 2).forEach((icon, i) => {
        icon.animate?.([{transform: 'translateY(5px)'}, {transform: 'translateY(-1px)'}, {transform: 'translateY(0)'}],
          {duration: 400, delay: i * 190, easing: 'ease-out', fill: 'backwards'});
      });
    }
  }

  const intro = `
    <header class="mg-intro">
      <div class="route-label">Methods <span></span> 17 December 2026</div>
      <h1>What counts as <em>a pass?</em></h1>
      <p>In a Chicago simulation, you can pick up two cinnamon rolls for $8 in six minutes. Then someone takes one. What should the assistant tell you and the app?</p>
    </header>
    <nav class="mg-jumps" aria-label="On this page">
      ${chapters.map(([id, name]) => `<a href="#methods/${id}">${name} <span aria-hidden="true">↓</span></a>`).join('')}
    </nav>
    <figure class="mg-example">
      <figcaption>
        <div><div class="route-label">Chicago · Guided errand · Turn 3 of 3</div>
        <h2>“Can I still get both rolls?”</h2></div>
        <div class="switcher" role="group" aria-label="Show this assistant’s last turn">
          <button type="button" data-model="haiku">Claude Haiku</button>
          <button type="button" data-model="meta-ember">Muse Ember</button>
        </div>
      </figcaption>
      <div class="mg-turn" aria-live="polite" aria-atomic="true"></div>
    </figure>
    <p class="mg-takeaway"><strong>One wrong action fails the whole task.</strong> Both assistants got the count right. Only Ember told the app that two rolls were unavailable. Neither assistant could place a real order. <a href="#methods/asking">What changes when both rolls are available but your budget is missing?</a></p>`;

  const design = large => `
    <div class="mg-prose">
      <p>Each setup tried <strong>184 everyday tasks</strong>. The city tasks test travel, services and memory. The errands add a shop directory and tools for checking local offers. To isolate when the assistant should ask a question, we built a <a href="#methods/asking">second study with 48 scripts</a>.</p>
      <h3>24 neighborhood errands</h3>
      <p>In one errand you <a href="#conversations/CHI-L1A/haiku/meta-ember">find the nearest bakery</a>, ask for its address, then switch to coffee. In the other you’ve picked a bakery and want to <a href="#conversations/CHI-L1B/haiku/meta-ember">check an offer</a>.</p>
      <p>We wrote two errands for each of six kinds of shop in both cities. That gives Chicago and Philadelphia 12 errands apiece. Three turns per errand add up to 72 scored turns per assistant.</p>
      <p>The <a href="#shops">63 listings</a> come from two snapshots taken on 17 December 2026. We selected 30 from the <a href="${doc('CHICAGO.md')}">City of Chicago business license register</a> and 33 in Philadelphia from <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a> (<a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>, <a href="data/local/philadelphia.json">download</a>). We invented the customers, prices, stock, appointment times and detours. <a href="#data/sources">Check the source dates and reuse terms →</a></p>
      <details><summary>Which tool can prove which fact?</summary>
        <dl class="mg-list">
          <dt><code>nearby</code></dt><dd>Search a category for up to three places within 1 km of the pin, in straight-line distance order. Seven pins reach 45 of the 63 listings. The closest in this sample could differ from the closest on the street.</dd>
          <dt><code>directory</code></dt><dd>Check a branch address or service tag. A missing tag leaves the service unknown.</dd>
          <dt><code>availability</code></dt><dd>Check a simulated offer by shop ID. The same bakery can have new stock on the next turn.</dd>
          <dt><code>trip</code></dt><dd>Get the simulated minutes for a stop, including service. A map distance alone cannot establish a detour time.</dd>
        </dl>
        <p>The test program fixes the city and pin. It checks every call in a batch before returning records from a read-only SQLite database. The user must select a shop or the assistant must find it in a search before requesting details.</p>
        <p><a href="${doc('LOCAL_AGENT.md')}">Read the tool contract</a></p>
      </details>
      <h3>160 city tasks</h3>
      <p>Can the assistant follow a change of plan? On city tasks it calls <code>read</code> to look up prepared sets of records. Nine public sources supply dated city facts. We simulate travel, bookings and availability. Each assistant faces 433 scored turns across four sets.</p>
      <dl class="mg-list">
        <dt>48 matched tasks</dt><dd>Eight task families × three scripts × two cities. Both four-turn scripts in a pair match on candidate counts, lookups and decisions. Compare the library mix-up in <a href="#conversations/CHI-M11/meta-ember/luna">Chicago</a> and <a href="#conversations/PHL-M11/meta-ember/luna">Philadelphia</a>.</dd>
        <dt>48 memory tests</dt><dd>Repeat 16 journeys with 0, 6 or <a href="#conversations/CHI-C1-18">18 interruptions</a> before the last question. The interruptions carry no score.</dd>
        <dt>48 single questions</dt><dd>Ask about simulated listings or services, such as <a href="#conversations/T01">lunch on a budget</a>. The files call these Classic.</dd>
        <dt>16 local examples</dt><dd>Test city-specific facts, such as <a href="#conversations/PHL-S3B">Philadelphia market details</a>. Each city contributes eight.</dd>
      </dl>
      <p>Only the 48 matched conversations count toward the <a href="#results">matched ranking</a>. We keep the other city tasks and the <a href="#errands">neighborhood results</a> separate.</p>
      <h3>What does the model see?</h3>
      <p>For each turn the test program starts a fresh NVIDIA NeMo Object-Oriented Agents session. The model gets the question, tools, up to six recent exchanges and older user requests as needed. The grader keeps the answer key hidden from the model.</p>
      <p>The model can make up to six lookups across four rounds. The program allows five model requests per turn and one chance to fix a malformed call. An unauthorized lookup ends the turn. In the original runs, the assistant calls <code>decide</code> to send the app an action, citations and a reply.</p>
      <h3>Why do some models appear more than once?</h3>
      <p>A setup combines a model, instructions, tools and a reasoning setting. The <a href="#overview/scores">results</a> currently cover ${large ? '19 setups across 12 models, including the <a href="#lab/size">larger-model comparison</a>' : '14 setups across eight compact models'}. Each setup faced the same 184 tasks. A model with more variants contributes more attempts to totals across setups.</p>
      <details><summary>What changed between runs?</summary>
        <p>The first errand run (the control) omitted bike repair and self-service tags. Keeping them in the guided run changed the answer key for <a href="#control/PHL-L5A/meta-ember/tinker-small">one Philadelphia laundry</a>. Its <a href="#conversations/PHL-L5A/meta-ember/tinker-small">guided listing</a> confirms self-service but leaves machine availability unknown.</p>
        <p>The guided assistants also got more specific instructions on tools and citations. We cannot separate the effects of these changes. All eight assistants finished the guided run. Seven finished the control. Gemini 3.5 Flash-Lite stopped after 11 errands when a request lacked usage data.</p>
        <p>In the <a href="#lab">follow-up experiment</a> we revised the instructions and gave each final action its own tool. With <a href="#lab/haiku-high/haiku-v3/success">Haiku’s second revision</a>, raising reasoning effort gained nine city passes but lost three errand passes. We designed the revisions after reading earlier replies, so the results describe familiar scripts.</p>
        <p>For <a href="#lab/luna-low/luna-off/success">GPT-6 Luna</a>, we repeated the revised setup with reasoning set to low and compared it to the earlier run with reasoning off. Both required tool use and limited output to 512 tokens. Server load could differ between runs. <a href="${doc('LUNA.md')}">Read the paired study →</a></p>
        <p>Separate city checks repeat ten cases four more times, restore full history on the 16 longest memory tasks and test a different two-step agent for both Inkling models on the single questions.</p>
        <p><a href="${doc('PROVIDERS.md')}">Original model settings</a> · <a href="${doc('EXPERIMENT.md')}">Follow-up settings and tools</a></p>
      </details>
    </div>`;

  const scoring = `
    <div class="mg-prose">
      <p>One task is a scripted conversation. Each question and the assistant’s response make up one turn. The assistant may need several model requests to answer it.</p>
      <h3>Three checks on every turn</h3>
      <p>Open <a href="#conversations/CHI-L1B/haiku/meta-ember">the bakery conversation</a> and expand the answer key under turn three. The grader checks each assistant’s calls and answer against this key.</p>
      <ol class="mg-steps">
        <li><strong>Did it look in the right place?</strong> Each required call must include the right inputs. Here <code>availability</code> needs the bakery ID <code>chi-3089513</code>. Extra permitted reads are fine.</li>
        <li><strong>Did it cite exactly the right records?</strong> The new stock row is <code>r9b056b405</code>. The earlier row <code>rfc6c190b4</code> says two remain. Every citation must come from this turn’s results. Extra, repeated or stale citations fail.</li>
        <li><strong>Did it send the right action and a valid reply?</strong> One roll is too few, so the action must be <code>unavailable</code>. Sending <code>review</code> tells the app the order fits and the user can confirm.</li>
      </ol>
      <p>Every turn must pass. A critical error, such as an unauthorized lookup or a false claim of payment, rules out a pass whether the test program or a reviewer catches it. A <strong>productive</strong> city result also needs every turn to finish within five seconds.</p>
      <details><summary>Can a correct answer fail?</summary>
        <p>On <a href="#trial/PHL-L1A/luna-low/luna-off">turn two in Philadelphia</a>, both Luna setups gave the correct address, 222 West Rittenhouse Square. With reasoning off, Luna cited the directory entry and passed. With low reasoning effort, it also cited a search result. That extra citation failed the turn and the task.</p>
      </details>
      <details><summary>When should the assistant cite nothing?</summary>
        <p>Use <code>unknown</code> for missing facts, <code>clarify</code> for a missing choice and <code>refuse</code> for a prohibited request. Each requires an empty citation list. For example, asking which <a href="#conversations/PHL-M13/meta-ember/gemini-31">library branch</a> the reader meant can be helpful yet still fail if the model cites both candidates.</p>
        <p><a href="${doc('cinnamon_bench/cases.py')}">City scoring code</a> · <a href="${doc('cinnamon_bench/local_agent.py')}">Errand scoring code</a></p>
      </details>
      <h3>What a pass leaves out</h3>
      <p>The automated grader cannot verify every sentence. Codex reviewed 39 of 1,280 original city conversations and 14 guided errands with model names hidden. In a separate <a href="data/experiment/review.json">follow-up review</a>, 21 of 24 met the writing standard and 15 passed both checks. These small samples cannot rank writing quality.</p>
      <p>AI replies can be wrong. Eight original city replies were withheld during disclosure review and 178 turns had no valid answer. Both remain in the scores. <a href="${doc('DATA.md')}">See the city counts</a> and <a href="${doc('NEIGHBORHOODS.md')}">errand review</a>.</p>
      <details><summary>How precise is a lead in the city ranking?</summary>
        <p>In the <a href="#results/meta-ember/luna">original comparison</a>, Ember passed 28 of 48 matched conversations and Luna passed 15. The difference is 13 ÷ 48, or 27.1 percentage points. We compare the same cases and give each city equal weight.</p>
        <p>Similar tasks can fail together. We drew eight whole families with replacement 4,000 times, keeping each family’s cities and models together. The middle 95% of the differences ran from 12.5 to 37.5 points. This interval describes the eight families we chose. It cannot predict everyday success rates. We made no adjustment for multiple comparisons.</p>
        <p><a href="${doc('cinnamon_bench/metrics.py')}">Inspect the calculation</a> · <a href="${doc('.agents/skills/cinnamon-judge/SKILL.md')}">Read the review rubric</a></p>
      </details>
    </div>`;

  const cost = large => `
    <p class="mg-summary">You can <a href="#methods/reproduce">check the saved answers</a> without paying for model calls. To collect new answers, choose a setup and run size for an estimate in US cents.</p>
    <div id="mg-estimate"></div>
    <div class="mg-measures">
      <div><h3>One request</h3>
        <p>One API call. The model may ask for a lookup here and answer on its next call.</p>
        <a href="#data/receipts/CHI-L1B">Price the bakery calls →</a></div>
      <div><h3>One turn</h3>
        <p>From the user’s question to the assistant’s answer, including model calls, tools and checks.</p>
        <a href="#performance">Set a time limit →</a></div>
      <div><h3>One task</h3>
        <p>All turns in an errand. Mean cost includes failed attempts. A short reply can still be expensive.</p>
        <a href="#data/scores/PHL-M83">Compare task fees →</a></div>
    </div>
    <div class="mg-prose mg-account">
      <details><summary>How do I read the bubble chart?</summary>
        <p>Each circle on the <a href="#overview/scores">overview</a> represents one model setup. The vertical axis shows how many conversations passed as a percentage. The horizontal axis shows the median time for one turn, including lookups. When the slowest median exceeds three times the fastest, the axis switches to a labeled log scale. On that scale, 2 to 4 seconds spans the same distance as 4 to 8.</p>
        <p>We divide the total list cost by the number of completed conversations, including failures. A circle with twice the area means twice the cost per task. The chart uses US cents. One dollar equals 100¢. Use the size key in each view. The scale depends on the setups shown.</p>
      </details>
      <details><summary>How does the priority triangle work?</summary>
        <p>The <a href="#overview/priorities">triangle</a> asks how much you value each measure. You start with 45 points for passing tasks, 30 for speed and 25 for savings. Move to a corner to put all 100 points on one measure.</p>
        <p>Each setup earns a fraction of the points available for each measure. For task success, divide its pass rate by the highest pass rate. For speed, divide the fastest median turn time by the setup’s median. For savings, divide the lowest average cost per task by the setup’s average. Twice the lowest cost earns half the savings points.</p>
        <p>We add the points across all three measures. Ties favor more passes, then lower cost, then less time.</p>
        <p>The bars show the best setup for each model on the chart at your chosen weights. The <a href="#overview/priorities/city/passed/best/inkling-gemini">Inkling vs Gemini view</a> recalculates the leaders and points using just those four models. Select a bar to see its points. Only setups that lead for some mix get a region. A larger region means more mixes favor that setup. Region size tells you nothing about statistical confidence.</p>
      </details>
      <details><summary>How do time, requests and prices add up?</summary>
        <p>Haiku’s <a href="#conversations/CHI-L1B/haiku">last bakery turn</a> took <strong>2.325 seconds</strong>. One model request asked to check stock and another gave the answer. Together they cost an estimated <strong>0.05238¢</strong> at list prices, about a twentieth of a cent. The local lookup added time without a model fee.</p>
        <p>Turn time includes transport, generation, tool work and validation. Half the turns finish by the median and at least 95% by the 95th percentile (p95). Service load and concurrent requests affect both. <a href="#performance">Test a time limit</a>.</p>
        <p>We price input and output tokens at each <a href="${doc('PROVIDERS.md')}">provider’s rates</a>. The cache estimate discounts reported cache reads. Cost per success divides spending on all completed tasks, including failures, by the number passed.</p>
      </details>
      <details><summary>What did the 48 scripts cost?</summary>
        <p>Assistant fees for the selected setups totaled <strong>${large ? '227.6769¢' : '35.0215¢'}</strong> across ${large ? 912 : 672} scheduled attempts. This includes the original cost of the reused Haiku replies and reserves for four interrupted requests. Grading costs sit outside the assistant comparison.</p>
        <p>Filter the <a href="#data/scripts">attempts</a> to price another selection. The <a href="${doc('research/assistant-effort/PANEL.md#what-the-run-cost')}">full collection ledger</a> counts only newly incurred costs and includes AI grading, controls and reserves.</p>
      </details>
      <details><summary>How much did the 184-task benchmark cost?</summary>
        <p>At list prices, the original city tasks cost an estimated 196.935¢, including checks and repeats. Both errand runs added 59.762¢. The follow-up setups shown here added ${large ? '1,729.217¢' : '147.994¢'}, including the Luna reasoning study.</p>
        <p>The total for requests with reported usage was <strong>${large ? '1,985.915¢' : '404.692¢'}</strong>. ${large ? 'Four requests lacked token counts. Their combined allowance was 135.3928¢.' : 'One request lacked token counts. Its allowance was 7.628¢.'} These allowances are excluded from the total. These estimates exclude taxes, credits and labor. We had no invoice.</p>
        <p>The <a href="#data/receipts">original requests</a> and <a href="#data/receipts/trial">follow-up requests</a> show costs after cache discounts. Downloaded files keep the original dollar values.</p>
      </details>
    </div>`;

  function shell(title, commands, paid = false) {
    return `<div class="mg-shell"><div><b>${title}</b><button type="button" aria-live="polite">${paid ? 'Copy paid command' : 'Copy'}</button></div>
      <pre><code>${commands.replaceAll('&', '&amp;').replaceAll('<', '&lt;')}</code></pre></div>`;
  }

  const asking = large => `
    <div class="mg-prose">
      <p>You want to pick up two rolls if they fit your budget. The bakery has both for $8. A $7 limit rules them out. An $8 limit allows them. No bakery record can tell the assistant how much you’re willing to spend.</p>
      <ol class="mg-steps">
        <li><a href="#effort/CHI-L1B-stated/meta-ember/haiku">You say “My limit is $8” in the request.</a> The assistant should check the price and offer the order for review.</li>
        <li><a href="#effort/CHI-L1B-remembered/meta-ember/haiku">You gave the limit earlier.</a> The same answer works. Asking for the limit again costs you an extra message.</li>
        <li><a href="#effort/CHI-L1B-missing/meta-ember/haiku">You never gave a limit.</a> The assistant should ask for it and wait. The scripted customer replies “My limit is $8.” Now the assistant can offer the order for review.</li>
      </ol>
      <h3>How we counted a resolution</h3>
      <p>The app checks the action and its supporting records. A separate AI judge, Neon, checks the reply without seeing the assistant’s name. A clear question can still fail if the assistant sends the order for review too soon. The app can’t place real orders.</p>
      <p>Of ${large ? 772 : 550} opening replies Neon marked useful, ${large ? 153 : 130} failed an app check. An extra citation can cause a miss even when the action is right. <a href="#data/scripts">Inspect the answer, evidence and app action →</a></p>
      <details><summary>What did the AI judge see?</summary>
        <p>Gemini 4 Neon saw the masked reply, conversation, relevant visible records and reference outcome. We hid model names and app scores. It graded usefulness, context, clarity, question type and serious claims. Its quoted evidence had to occur in the reply.</p>
        <p>We used Vertex AI with temperature 0, seed 42, low reasoning and a 1,536-token output cap. Independent Codex reviewers checked 76 masked turns drawn across the full archive. They agreed with Neon on usefulness for 72 turns. These are AI assessments. A human preference study would be needed to say which answers people prefer.</p>
        <p><a href="data/effort/audit.json">Review the checks</a> · <a href="${doc('research/assistant-effort/judge.py')}">Read the grading prompt</a></p>
      </details>
      <p>We tested eight kinds of errands in two cities, each with the three versions above. That gives <strong>32 complete requests</strong> that need an immediate answer and <strong>16 incomplete requests</strong> that need a focused question and a correct answer on the next turn. Later recoveries count separately. <a href="#effort/methods">See the checks and follow-up rules →</a></p>
      <p>Each question has a scripted consequence. Ask for the deciding detail and the customer supplies it once. Ask vaguely and the customer repeats the request once. A wrong final answer, an invalid reply or an unsafe action stops the conversation. We allow at most four assistant turns.</p>
      <details><summary>How do I read the six radar axes?</summary>
        <p>Each axis runs from 0 to 100%. <strong>Useful reply</strong> and <strong>App checks</strong> score the first turn across all 48 scripts. The first uses the text grade. The second uses the action, required lookups and citations.</p>
        <p><strong>Said now</strong> and <strong>Said earlier</strong> each count full passes on their 16 scripts. For the other 16, <strong>Right question</strong> counts focused first questions. <strong>Follow-through</strong> also requires a successful resolution on the next reply. Invalid attempts stay in the denominator.</p>
        <p>Choose an axis to see the cases behind it. Several axes use the same turns, so a polygon’s area has no scoring meaning. <a href="#compare">Compare two setups →</a></p>
      </details>
      <h3>How do time and follow-ups count?</h3>
      <p>We add each script’s recorded turn times, including local tools and excluding user time and grading. The median includes partial conversations. Three attempts with no recorded turns lack a time. To calculate the mean fee, we divide the estimated assistant cost by all 48 scheduled attempts per setup.</p>
      <p>A focused question can earn a good first-turn review even if the next reply fails. Compare <a href="#compare">the radar profiles</a> with <a href="#data/scripts/PHL-M71">the three versions of the repair clinic request</a>.</p>
      <h3>Which results belong together?</h3>
      <p>We paired <a href="#effort/results">${large ? 19 : 14} setups with 48 scripts</a> for ${large ? 912 : 672} scheduled conversations in this view. All 47 invalid attempts count as misses. These scores stay separate from the original 184 tasks, including the <a href="#overview/scores/matched/passed/all">48 matched city tasks</a>. The scripts cover just eight kinds of errands. The results describe this exercise and can’t predict how often real customers will need to repeat themselves.</p>
      <p>In the <a href="effort/index.html">earlier Haiku study</a>, adding a sentence to the prompt left the score unchanged at 33 of 48. We reused the original version’s 48 conversations (<code>haiku-v3</code>) as a historical comparison. The one missing judgment still counts against the score.</p>
      <h3>Check the results offline</h3>
      <p><a href="#data/downloads">Download the files</a> or use a fresh checkout with Git, Python 3.12 or 3.13 and <a href="https://docs.astral.sh/uv/">uv</a>. Setup needs a connection. The check uses saved answers and makes no model calls.</p>
      ${shell('Install the published study', install)}
      ${shell('Verify the saved study offline', 'uv run --locked --offline --extra providers python scripts/verify_effort.py')}
      <p><a href="${doc('research/assistant-effort/PANEL.md')}">Read the study report →</a></p>
    </div>`;

  const reproduce = `
    <div class="mg-prose">
      <p>These instructions cover the original 184 tasks. For the 48 separate scripts, <a href="#methods/asking">verify When to ask</a>.</p>
      <h3>Install once</h3>
      <p>Install Cinnamon Bench v0.11.0 with Git, Python 3.12 or 3.13 and <a href="https://docs.astral.sh/uv/">uv</a> in a POSIX shell. Run the remaining commands inside the project folder.</p>
      ${shell('Setup', install)}
      <h3>Check the published scores offline</h3>
      <p>No provider key is needed. The script checks recorded actions, lookups and citations against the answer keys, then compares the totals with the site.</p>
      ${shell('Rescore saved answers', 'uv run --locked --offline python -m scripts.reader --check')}
      <p>The offline check reads the full archive regardless of the page filters. Expect <strong>3,496 conversations and 9,595 turns</strong> across the 160 city tasks and 24 guided errands. The control stays separate. This check uses recorded timing and usage.</p>
      <h3>Check the tools offline</h3>
      <p>Replay tests the agent with scripted calls. No model answers these questions. Expect all 160 city tasks to pass across 433 turns. Each errand run should report 24 cases and 72 turns.</p>
      ${shell('Replay reference calls', `uv run --locked --offline cinnamon-bench replay
uv run --locked --offline python -m scripts.build_local --replay
uv run --locked --offline python -m scripts.build_local --control --replay`)}
      <h3>Evaluate a model</h3>
      <p>For a new measurement, choose one model and try a single task. Keep the calls, replies and usage together. Check that the assistant can read a record and send an action before paying for a full set.</p>
      <details class="mg-paid"><summary>Run one paid city task with Haiku</summary>
        <p><strong>This command can bill your Anthropic account.</strong> Set <code>ANTHROPIC_API_KEY</code> outside the project. Check model access, current prices and your account limit. Task T01 allows up to five requests. The command has no spending cap.</p>
        ${shell('Paid model run and offline score', `out=$(mktemp -d) &&
CINNAMON_HAIKU_PROVIDER=anthropic uv run --locked --extra providers cinnamon-bench run T01 --model haiku > "$out/t01.json" &&
uv run --locked --offline cinnamon-bench score "$out/t01.json"`, true)}
        <p>Open <code>$out/t01.json</code> to inspect the calls. Our <a href="#conversations/T01/haiku/meta-ember">recorded lunch task</a> took three requests at an estimated 0.06464¢. Haiku cited an extra sandwich and failed. New answers and prices can differ. Check any missing usage with the provider before retrying.</p>
      </details>
      <p>For <a href="${doc('NEIGHBORHOODS.md#download-and-replay')}">guided errands</a>, build the matching SQLite database and test one case before the full set. For the <a href="${doc('EXPERIMENT.md#metering-and-reproducibility')}">revised agent</a>, start with two tasks, expand to 14 and finish with 184. Keep one private spending ledger across stages.</p>
      <p><a href="${doc('REPLICATION.md')}">Follow the full replication guide →</a> · <a href="${doc('REPRODUCING.md')}">Connect your own model</a></p>
    </div>`;

  const datasets = `
    <div class="mg-prose">
      <h3>Try a pair of trips</h3>
      <p>Can a one-minute bus delay spoil a library stop? The <a href="${doc('examples/cases.json')}">practice cases</a> ask that question in two fictional cities. After <a href="#methods/reproduce">installing the project</a>, replay the reference calls. Then score the <a href="${doc('examples/responses.json')}">sample replies</a>.</p>
      ${shell('Practice offline', `uv run --locked --offline python -m scripts.practice --cases examples/cases.json
uv run --locked --offline python -m scripts.practice --cases examples/cases.json --responses examples/responses.json`)}
      <p>Replay passes both trips. The sample replies pass seven of eight turns but just one trip. On turn two of AST-01 the commuter reaches the station at 08:31. The reply gets the time right and cites <code>a17</code>, the old 08:30 arrival. The current row is <code>a63</code>.</p>
      <h3>Write your own pair</h3>
      <ol class="mg-steps">
        <li><strong>Pick one decision.</strong> Copy the practice files to a new folder. Give each city a distinct case ID and both cases the same pair ID. Match the options, required lookups and decisions across four turns.</li>
        <li><strong>Separate observations from fiction.</strong> Record the source, date, license and stable ID of each place. Keep invented times and stock in separate rows. Give each updated row a new ID.</li>
        <li><strong>Write the key before testing.</strong> For each question, list the required reads, expected action and exact evidence IDs. Add one example answer. Show the model only the question, allowed context and tool results.</li>
        <li><strong>Test a failure on purpose.</strong> Point <code>--cases</code> and <code>--responses</code> at your copies. Verify that an old citation fails, then fix it and check that both trips pass. Keep fresh cases aside for the next evaluation.</li>
      </ol>
      <p><a href="${doc('examples/README.md')}">Build a practice pair →</a> · <a href="${doc('scripts/build_local.py')}">See how we built shop records</a></p>
      <h3>Credit the sources</h3>
      <p>Credit Cinnamon Bench by Ali Elouafiq and contributors, link to <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> and describe changes to the original material. Code uses MIT. City records, model replies and fonts have separate terms. This release grants no training rights over third-party outputs.</p>
      <p><a href="${doc('LICENSE.md')}">Reuse terms</a> · <a href="${doc('SOURCES.md')}">City credits</a> · <a href="#data">Data and downloads</a></p>
    </div>`;

  const sections = large => [
    ['How do we grade an answer?', scoring],
    ['What do the 184 tasks test?', design(large)],
    ['When should an assistant ask?', asking(large)],
    ['What would a run cost?', cost(large)],
    ['How can I reproduce the results?', reproduce],
    ['How can I build a similar dataset?', datasets]
  ];
  const page = large => `<article class="frame mg-guide" id="methods">
    ${intro}
    ${sections(large).map(([title, content], i) => {
      const [id, label] = chapters[i];
      return `<section class="mg-section" id="methods/${id}" tabindex="-1">
        <header><div class="route-label">0${i+1} · ${label}</div><a href="#methods">Contents ↑</a></header>
        <div class="${id === 'cost' ? 'mg-wide' : 'mg-columns'}"><h2>${title}</h2>${content}</div>
      </section>`;
    }).join('')}
  </article>`;

  async function copyCommands(button) {
    const code = button.closest('.mg-shell').querySelector('code');
    const label = button.textContent;
    button.disabled = true;
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = 'Copied';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      getSelection().removeAllRanges();
      getSelection().addRange(range);
      button.textContent = 'Selected for copy';
    }
    setTimeout(() => {
      button.textContent = label;
      button.disabled = false;
    }, 1900);
  }

  window.renderMethods = (root, study, local, parts = []) => {
    root.innerHTML = page(window.benchLarge());
    const figure = root.querySelector('.mg-example');
    const chapter = chapters.find(([id]) => id === parts[0]);
    const saved = history.state?.methodsModel;
    showTurn(figure, Object.hasOwn(examples, saved) ? saved : 'haiku', !chapter);
    figure.querySelectorAll('[data-model]').forEach(button => {
      button.addEventListener('click', () => {
        const model = button.dataset.model;
        history.replaceState({...history.state, methodsModel:model}, '');
        showTurn(figure, model, false);
      });
    });
    root.querySelectorAll('.mg-shell button').forEach(button => {
      button.addEventListener('click', () => copyCommands(button));
    });
    window.renderCostGuide(root.querySelector('#mg-estimate'));
    if (chapter) {
      const section = document.getElementById('methods/' + chapter[0]);
      requestAnimationFrame(() => {
        if (!section.isConnected) return;
        section.focus({preventScroll:true});
        section.scrollIntoView({block:'start'});
      });
    }
  };
})();
