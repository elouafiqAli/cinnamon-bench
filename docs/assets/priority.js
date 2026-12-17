(() => {
  'use strict';

  const measures = ['Task success', 'Speed', 'Savings'];
  const suites = {city:'City tasks', errands:'Errands', matched:'Matched tasks', chicago:'Chicago', philadelphia:'Philadelphia'};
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

  window.mountPriority = (host,models,{modelName,detail,mark}) => {
    host.innerHTML = `<section class="priority" aria-label="Choose your priorities">
      <h3>Which setup fits <em>your priorities?</em></h3>
      <p class="priority-hint">Drag the dot toward what matters most. Each region shows which setup leads for that mix.</p>
      <div class="priority-layout">
        <div class="priority-weights">
          <div class="priority-heading"><strong>Your priorities</strong><button type="button">Reset</button></div>
          ${measures.map((name,i) => `<label>${name}<span></span><input type="range" aria-label="${name} weight" min="0" max="100" value="${start[i]}"></label>`).join('')}
        </div>
        <svg class="priority-map" role="img" aria-label="Priority triangle. Use the three sliders to adjust the mix."></svg>
        <div class="priority-pick" aria-live="polite" aria-atomic="true"></div>
      </div>
      <details><summary>How we pick a setup</summary>
        <p>You have 100 points to split between success, speed and savings. We score each setup against the leader on each measure. Half the best pass rate earns half the success points. Twice the fastest median turn or twice the lowest cost per task earns half the points for that measure.</p>
        <p>The highest total wins among the core setups for the selected tasks. Ties favor more passes, then lower cost, then less time. A larger region means more combinations of priorities favor that setup.</p>
      </details>
    </section>`;
    const svg = host.querySelector('.priority-map');
    const result = host.querySelector('.priority-pick');
    const controls = [...host.querySelectorAll('.priority-weights input')];
    let rows, suite, geometry, drag, weights = start;
    function update() {
      controls.forEach((control,i) => {
        control.value = weights[i];
        control.style.setProperty('--weight',weights[i]+'%');
        control.previousElementSibling.textContent = weights[i]+'%';
        control.setAttribute('aria-valuetext', weights[i]+' percent');
      });
      const winner = rows.reduce((a,b) => dot(weights,b.ratios)>dot(weights,a.ratios) ? b : a);
      const {m,r,price,pass} = winner;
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
          <div><dt>Tasks passed <small>${r.passed} of ${r.tasks}</small></dt><dd>${(100*pass).toFixed(1)}%</dd></div>
          <div><dt>Median turn</dt><dd>${(r.ms/1000).toFixed(4).replace(/0$/,'')} s</dd></div>
          <div><dt>Cost per task</dt><dd>${window.cents(price)}</dd></div>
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
    host.querySelector('.priority-heading button').onclick = () => { weights = start; update(); };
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
    return group => {
      if (group===suite) return;
      suite = group;
      rows = measure(models,suite);
      redraw();
    };
  };
})();
