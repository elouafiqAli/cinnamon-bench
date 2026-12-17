(() => {
  'use strict';

  const measures = ['Task success', 'Speed', 'Savings'];
  const suites = {city:'City tasks', errands:'Errands', matched:'Matched tasks', chicago:'Chicago', philadelphia:'Philadelphia', scripts:'48 scripts'};
  const start = [45, 30, 25];
  const dot = (a,b) => a.reduce((total,v,i) => total + v*b[i], 0);
  const clamp = (v,lo,hi) => Math.min(hi,Math.max(lo,v));

  // Each pair of setups cuts the triangle with a straight line of equal scores.
  // Intersect the half-planes where this setup wins. The vertices stay in
  // barycentric coordinates so resizing the drawing never changes the decision.
  function region(row, rows) {
    let polygon = [[1,0,0],[0,1,0],[0,0,1]];
    for (const other of rows) {
      if (row === other) continue;
      const delta = row.ratios.map((v,i) => v-other.ratios[i]);
      if (delta.every(v => v===0) && rows.indexOf(other)<rows.indexOf(row)) return [];
      const next = [];
      polygon.forEach((a,i) => {
        const b = polygon[(i+1) % polygon.length];
        const from = dot(a,delta), to = dot(b,delta);
        if (from >= 0) next.push(a);
        if ((from >= 0) !== (to >= 0)) {
          next.push(a.map((v,k) => v+(b[k]-v)*from/(from-to)));
        }
      });
      polygon = next;
    }
    return polygon;
  }

  function measure(models, suite) {
    const rows = models.map(m => {
      const r = m[suite];
      return {m, r, pass:r.passed/r.tasks, price:r.usd/r.tasks};
    });
    const best = Math.max(...rows.map(x => x.pass));
    const fastest = Math.min(...rows.map(x => x.r.ms));
    const cheapest = Math.min(...rows.map(x => x.price));
    // Keep full-precision ratios. A tied point goes to the first sorted row.
    rows.sort((a,b) => b.pass-a.pass || a.price-b.price || a.r.ms-b.r.ms);
    for (const row of rows) row.ratios = [row.pass/best, fastest/row.r.ms, cheapest/row.price];
    for (const row of rows) row.polygon = region(row,rows);
    return rows;
  }

  function shortLabel(m) {
    const focus = {'gemini-31':['Gemini','3.1 Lite'], 'gemini-35':['Gemini','3.5 Lite'],
      'tinker-mini':['Inkling','2 Mini'], 'tinker-small':['Inkling','2 Small']};
    if (focus[m.key]) return focus[m.key];
    const names = {haiku:'Haiku', luna:'Luna', 'meta-ember':'Ember', ember:'Ember'};
    const setup = m.prompt === 'follow-up' ? (m.effort === 'high' ? 'High' : 'Low') :
      m.key === 'luna-low' ? 'Low' : m.key === 'luna-off' ? 'Off' : m.prompt === 'original' ? 'Original' : 'Revised';
    return [names[m.key] || names[m.key.split('-')[0]] || m.name.split(' ')[0], setup];
  }

  function drawMap(svg, rows) {
    const width = svg.clientWidth;
    const small = width < 410;
    const side = Math.min(355, width-(small ? 90 : 146));
    const height = side*Math.sqrt(3)/2, top = 36, mid = width/2;
    const point = ([a,b,c]) => [mid+(c-b)*side/2,top+(1-a)*height];
    const regions = [], guides = [], stops = [];
    for (const {m,polygon} of rows) {
      if (polygon.length < 3) continue;
      const points = polygon.map(point);
      const x = points.reduce((s,p) => s+p[0],0)/points.length;
      const y = points.reduce((s,p) => s+p[1],0)/points.length;
      const color = window.brandColor(m.key);
      const alpha = m.prompt === 'original' ? .25 : m.prompt === 'shared' ? .43 : m.effort === 'high' ? .68 : .53;
      regions.push(`<polygon points="${points.join(' ')}" fill="${color}" fill-opacity="${alpha}"/>`);
      stops.push({m,x,y,color,points});
    }
    for (let i=1; i<5; i++) {
      const t = i/5;
      const a = point([t,1-t,0]), b = point([t,0,1-t]), c = point([0,t,1-t]);
      guides.push(`M${a}L${b}M${a}L${point([0,1-t,t])}M${b}L${c}`);
    }
    // Distribute labels outside the triangle. Keep the route to each stop
    // visible even when a setup wins only a sliver close to one corner.
    const labels = [];
    stops.sort((a,b) => (a.x-mid)/(a.y-top)-(b.x-mid)/(b.y-top));
    const split = Math.ceil(stops.length/2);
    for (const [index,group] of [stops.slice(0,split),stops.slice(split)].entries()) {
      const left = index===0, anchor = left?'end':'start';
      const labelX = left ? (small ? 47 : 66) : width-(small ? 47 : 66);
      const end = labelX+(left?7:-7);
      const gap = small ? 33 : 43;
      const floor = top+height*(small ? .79 : .89);
      let prev = top-20-gap;
      group.sort((a,b) => a.y-b.y).forEach(({m,x,y,color,points},i) => {
        const labelY = clamp(y,prev+gap,floor-(group.length-i-1)*gap);
        prev = labelY;
        // Nudge each stop toward its label, away from the central handle.
        const [edgeX,edgeY] = points.reduce((a,b) => (left ? b[0]<a[0] : b[0]>a[0]) ? b : a);
        const cx = .74*x+.26*edgeX, cy = .74*y+.26*edgeY;
        const [name,variant] = shortLabel(m);
        labels.push(`<g class="priority-stop" data-region="${m.key}" text-anchor="${anchor}">
          <path d="M${cx} ${cy}L${end} ${labelY}" stroke="${color}"/>
          <circle cx="${cx}" cy="${cy}" r="3" stroke="${color}"/>
          <text x="${labelX}" y="${labelY-2}">${name}</text>
          <text x="${labelX}" y="${labelY+12}" class="priority-variant">${variant}</text>
        </g>`);
      });
    }
    svg.setAttribute('viewBox',`0 0 ${width} ${height+top*2}`);
    svg.innerHTML = `<g class="priority-tiles">${regions.join('')}</g>
      <path d="${guides.join('')}" class="priority-grid"/>
      ${labels.join('')}
      <g class="priority-corners">
        <text x="${mid}" y="16" text-anchor="middle">Task success</text>
        <text x="${mid-side/2}" y="${top+height+28}" text-anchor="middle">Speed</text>
        <text x="${mid+side/2}" y="${top+height+28}" text-anchor="middle">Savings</text>
      </g>
      <g class="priority-handle"><circle r="10"/><circle r="4"/></g>
      <polygon points="${mid},${top} ${mid-side/2},${top+height} ${mid+side/2},${top+height}" class="priority-hit"/>`;
    return {mid,side,height,top,point};
  }

  const seconds = ms => (ms/1000).toFixed(4).replace(/0$/,'')+' s';

  // Rank every setup before grouping. The best prompt and effort for the same
  // model can change with the weights. Stable sorting preserves the tie-breaks.
  function standings(rows,weights,modelName) {
    const ordered = rows.map(row => ({...row,name:modelName(row.m),score:dot(weights,row.ratios)}))
      .sort((a,b) => b.score-a.score);
    return ordered.filter((row,i) => ordered.findIndex(x => x.name===row.name)===i);
  }

  window.mountPriority = (host,models,{modelName,detail,mark,units},onScope) => {
    host.innerHTML = `<section class="priority" aria-label="Choose your priorities">
      <div class="priority-intro">
        <h3>Which model balances <em>accuracy, speed and cost?</em></h3>
        <a href="#overview/scores">Change tasks ↑</a>
      </div>
      <p class="priority-hint">Drag the dot toward what matters most. A model gets a region only where it leads. The bars show the score for every model in the comparison.</p>
      <div class="priority-scope" role="group" aria-label="Models in the triangle">
        <button type="button" data-scope="core">All ${new Set(models.map(modelName)).size} models</button>
        <button type="button" data-scope="focus">Inkling vs Gemini</button>
        <span aria-live="polite"></span>
      </div>
      <div class="priority-layout">
        <div class="priority-weights">
          <div class="priority-heading"><strong>Your priorities</strong><button type="button">Reset</button></div>
          ${measures.map((name,i) => `<label>${name}<span></span><input type="range" aria-label="${name} weight" min="0" max="100" value="${start[i]}"></label>`).join('')}
        </div>
        <svg class="priority-map" role="img" aria-label="Priority triangle. Use the three sliders to adjust the mix."></svg>
        <div class="priority-pick" aria-live="polite" aria-atomic="true"></div>
      </div>
      <h4>Scores out of 100</h4>
      <p class="priority-hint">Each bar shows that model’s best setup for your priorities. Select a model to see where it earned its points.</p>
      <div class="priority-ranking" role="group" aria-label="Scores for the selected priorities"></div>
      <details><summary>How the scores work</summary>
        <p>You have 100 points to split between success, speed and savings. We score each setup against the leader on each measure. Half the best pass rate earns half the success points. Taking twice as long as the fastest setup earns half the speed points. Spending twice as much as the cheapest earns half the savings points.</p>
        <p>The highest total wins for the selected models and tasks. Switching to Inkling vs Gemini recalculates all three measures using just those four models. Ties favor more passes, then lower cost, then less time. A larger region means more combinations of priorities favor that setup. We calculate gaps before rounding the scores.</p>
      </details>
    </section>`;
    const svg = host.querySelector('.priority-map');
    const result = host.querySelector('.priority-pick');
    const controls = [...host.querySelectorAll('.priority-weights input')];
    const ranking = host.querySelector('.priority-ranking');
    const inspection = document.createElement('aside');
    inspection.className = 'priority-inspect';
    inspection.id = 'priority-inspect';
    inspection.setAttribute('aria-label','Score breakdown');
    const buttons = [];
    const scope = host.querySelector('.priority-scope');
    const focusKeys = new Set(['tinker-mini','tinker-small','gemini-31','gemini-35']);
    scope.querySelectorAll('button').forEach(b => {
      b.onclick = () => onScope(b.dataset.scope==='focus');
    });
    let rows, suite, focused, geometry, drag, selected, weights = start;
    // Preserve the selected trade-off when a reader returns from Compare.
    const saved = history.state?.cinnamonPriorities;
    if (Array.isArray(saved?.weights) && saved.weights.length===3 &&
        saved.weights.every(n => Number.isInteger(n) && n>=0) && saved.weights.reduce((a,b) => a+b)===100) {
      weights = saved.weights;
      selected = saved.selected;
    }
    inspection.onclick = e => {
      if (e.target.closest('a')) history.replaceState({...history.state,cinnamonPriorities:{weights,selected}},'');
    };
    // Reuse the buttons as weights change, including their focus and images.
    function scoreBars(ranked) {
      const leader = ranked[0];
      const chosen = ranked.find(row => row.name===selected) || ranked[1];
      ranked.forEach(({m,name,score},i) => {
        if (!buttons[i]) {
          const button = document.createElement('button');
          button.className = 'priority-row';
          button.type = 'button';
          button.setAttribute('aria-controls',inspection.id);
          button.innerHTML = `<span class="priority-place">${i+1}</span><span class="priority-model"></span>
            <span class="priority-track"><span></span></span><span class="priority-score"></span>`;
          button.onclick = () => {
            selected = button.dataset.name;
            update();
            button.scrollIntoView({block:'nearest'});
          };
          ranking.append(button);
          buttons.push(button);
        }
        const button = buttons[i];
        if (button.dataset.model!==m.key) {
          button.dataset.name = name;
          button.dataset.model = m.key;
          button.style.setProperty('--color',window.brandColor(m.key));
          button.querySelector('.priority-model').innerHTML =
            `${mark(m)}<span>${name}<small>${detail(m)}</small></span>`;
        }
        button.setAttribute('aria-pressed',String(name===chosen.name));
        button.setAttribute('aria-label',`${i+1}. ${name}, ${detail(m)}, ${score.toFixed(1)} points`);
        button.style.setProperty('--score',score+'%');
        button.querySelector('.priority-score').textContent = score.toFixed(1);
      });
      const {m,r,price,name,score,ratios} = chosen;
      const other = chosen===leader ? ranked[1] : leader;
      const diff = score-other.score;
      const gap = diff===0 ? 'Tied with' : (Math.abs(diff)<.05 ? 'Under 0.1' : Math.abs(diff).toFixed(1)) +
        (diff>0 ? ' points ahead of' : ' points behind');
      const labels=units(suite);
      const metrics = [[labels.passed,r.passed+' of '+r.tasks],[labels.time,seconds(r.ms)],[labels.cost,window.cents(price)]];
      inspection.dataset.model = m.key;
      inspection.innerHTML = `
        <div class="priority-best">${suites[suite]} · ${score.toFixed(1)} points</div>
        <strong>${name}</strong><small>${detail(m)}</small>
        <p class="priority-gap">${gap} ${other.name}</p>
        <dl>${metrics.map(([label,val],i) => `<div><dt>${label}<b>${val}</b></dt>
          <dd>${weights[i] ? (weights[i]*ratios[i]).toFixed(1)+' / '+weights[i]+' pts' : 'No weight'}</dd></div>`).join('')}</dl>
        ${suite==='scripts' ?
          `<a href="#compare/${m.key}/${other.m.key}">Compare both on 48 scripts →</a>` :
          `<a href="#lab/${m.key}/${other.m.key}/success">Compare both on all tasks →</a>`}`;
      const active = buttons[ranked.indexOf(chosen)];
      if (active.nextElementSibling!==inspection) active.after(inspection);
    }
    function update() {
      controls.forEach((control,i) => {
        control.value = weights[i];
        control.style.setProperty('--weight',weights[i]+'%');
        control.previousElementSibling.textContent = weights[i]+'%';
        control.setAttribute('aria-valuetext', weights[i]+' percent');
      });
      const ranked = standings(rows,weights,modelName);
      scoreBars(ranked);
      const {m,r,price,pass} = ranked[0];
      if (geometry) {
        const [x,y] = geometry.point(weights.map(v => v/100));
        svg.querySelector('.priority-handle').setAttribute('transform',`translate(${x} ${y})`);
        svg.querySelectorAll('.priority-stop').forEach(stop => {
          stop.classList.toggle('priority-active',stop.dataset.region===m.key);
        });
      }
      if (result.dataset.model===m.key && result.dataset.group===suite) return;
      result.dataset.model = m.key;
      result.style.setProperty("--color",window.brandColor(m.key));
      result.dataset.group = suite;
      result.innerHTML = `
        <div class="priority-best">Best fit · ${suites[suite]}</div>
        <div class="priority-name">${mark(m)}<div><strong>${modelName(m)}</strong><small>${detail(m)}</small></div></div>
        <dl>
          <div><dt>${units(suite).passed} <small>${r.passed} of ${r.tasks}</small></dt><dd>${(100*pass).toFixed(1)}%</dd></div>
          <div><dt>${units(suite).time}</dt><dd>${seconds(r.ms)}</dd></div>
          <div><dt>${units(suite).cost}</dt><dd>${window.cents(price)}</dd></div>
        </dl>`;
    }
    function redraw() {
      if (!suite || !svg.clientWidth) return;
      geometry = drawMap(svg,rows);
      update();
    }
    const observer = new ResizeObserver(() => {
      if (!host.isConnected) observer.disconnect();
      else if (svg.clientWidth!==svg.viewBox.baseVal.width) redraw();
    });
    observer.observe(svg);
    controls.forEach((control,i) => {
      const j = (i+1)%3, k = (i+2)%3;
      let proportion;
      control.oninput = () => {
        const v = control.valueAsNumber;
        if (proportion == null) proportion = weights[i]===100 ? .5 : weights[j]/(100-weights[i]);
        weights = [...weights];
        weights[i] = v;
        weights[j] = Math.round((100-v)*proportion);
        weights[k] = 100-v-weights[j];
        update();
      };
      control.onchange = () => { proportion = null; };
    });
    host.querySelector('.priority-heading button').onclick = () => { weights = start; selected = null; update(); };
    host.querySelector('.priority-intro a').onclick = e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      const chooser = host.closest('.ov-scores')?.querySelector('[data-suite][aria-pressed="true"]');
      if (chooser) {
        e.preventDefault();
        chooser.focus({preventScroll:true});
        chooser.closest('.ov-scores').scrollIntoView();
      }
    };
    function move(e) {
      const {mid,side,height,top} = geometry;
      const {x,y} = new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
      const below = clamp((y-top)/height,0,1);
      const success = Math.round((1-below)*100);
      const speed = clamp(Math.round((below/2-(x-mid)/side)*100),0,100-success);
      weights = [success,speed,100-success-speed];
      update();
    }
    svg.onpointerdown = e => {
      if (!e.isPrimary || e.button!==0 || !e.target.classList.contains('priority-hit')) return;
      drag = e.pointerId;
      svg.setPointerCapture(drag);
      move(e);
    };
    svg.onpointermove = e => { if (drag===e.pointerId) move(e); };
    svg.onlostpointercapture = () => { drag = null; };
    return (group, focus) => {
      if (group===suite && focus===focused) return;
      if (focused!==focus) {
        if (focused!==undefined) selected = null;
        focused = focus;
        scope.querySelectorAll('button').forEach(b =>
          b.setAttribute('aria-pressed',String((b.dataset.scope==='focus')===focus)));
        scope.querySelector('span').textContent = focus ?
          'Scores use the leaders among these four models. The main results stay the same.' : '';
        ranking.replaceChildren();
        buttons.length = 0;
        ranking.classList.toggle('priority-four',focus);
      }
      suite = group;
      rows = measure(focus ? models.filter(m=>focusKeys.has(m.key)) : models,suite);
      redraw();
    };
  };
})();
