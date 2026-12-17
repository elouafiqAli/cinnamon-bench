// Positions and areas always reflect the data. Only the labels move to avoid collisions.
(() => {
  'use strict';
  const labels = {
    'gemini-flash':'Gemini Flash', sonnet:'Sonnet', 'ember-v2':'Ember · revised',
    'gemini-pro':'Gemini Pro', 'terra-low':'Terra · low', 'terra-off':'Terra · off',
    'luna-low':'Luna · low', 'luna-off':'Luna · revised, off', 'haiku-high':'Haiku · high',
    'meta-ember':'Ember · original', 'tinker-small':'Inkling Small', lightning:'Lightning',
    'gemini-35':'3.5 Flash-Lite', 'tinker-mini':'Inkling Mini', 'haiku-v3':'Haiku · low',
    'gemini-31':'3.1 Flash-Lite', haiku:'Haiku · original', luna:'Luna · original',
    'haiku-v2':'Haiku · revised'
  };
  const sec = ms => (ms/1000).toFixed(4).replace(/0{1,2}$/,'')+' s';
  const rate = r => 100*r.passed/r.tasks;
  const price = r => window.cents(r.usd/r.tasks);
  const pct = r => rate(r).toFixed(1)+'%';
  const info = r => [pct(r),sec(r.ms),price(r)].join(' · ');
  const ink = m => window.brandColor(m.key);
  const limit = (n,a,b) => Math.max(a,Math.min(b,n));

  // Print has no hover target. Route labels around the dense cluster while
  // retaining the same observations, logarithmic time axis and area scale.
  function snapshotLabels(points,modelName) {
    const left = new Set(['haiku-high','haiku-v3','haiku-v2','luna','luna-low','tinker-mini','tinker-small']);
    const offset = {'luna-low':-19,'haiku-v2':-8,'gemini-31':-16,'gemini-35':8,'tinker-small':-12,luna:6};
    return points.map(({m,x,y,radius}) => {
      const dir = left.has(m.key) ? -1 : 1;
      const shift = offset[m.key] || 0;
      const name = m.prompt === 'follow-up' ? modelName(m).replace('Claude ','') : modelName(m);
      const setup = m.prompt === 'follow-up' ? 'prompt 2, '+m.effort+' effort'
        : m.key.startsWith('luna-') ? 'revised, '+(m.effort==='none'?'off':m.effort)
        : m.prompt === 'shared' ? 'revised'
        : points.some(p=>p.m!==m && modelName(p.m)===modelName(m)) ? 'original' : '';
      const end = x+dir*(radius+25);
      return `<g class="cp-caption">
        <path d="M${x+dir*radius} ${y}L${end} ${y+shift}" stroke="${ink(m)}"/>
        <text class="cp-label" x="${end+dir*7}" y="${y+shift+6}" text-anchor="${dir<0?'end':'start'}" fill="${ink(m)}">${name}${setup?' · '+setup:''}</text>
      </g>`;
    }).join('');
  }

  window.mountPlot = (host,models,format) => {
    const {modelName,detail,mark,units} = format;
    function shortName(m) {
      const choice = m.prompt === 'follow-up' ? 'Prompt 2 · '+m.effort
        : /^(terra|luna)-/.test(m.key) ? (m.effort==='none'?'Revised · off':'Revised · '+m.effort)
        : m.prompt === 'original' ? 'Original' : 'Revised';
      return modelName(m).replace('Claude ','').replace('Gemini 3.1 Pro Preview','Gemini 3.1 Pro') + ' · ' + choice;
    }
    const compact = models.filter(m=>!window.isLargeSetup(m.key));
    const sorted = [...models].sort((a,b)=>window.setupName(a).localeCompare(window.setupName(b)));
    host.innerHTML = `
      <aside class="cp-focus" aria-label="Selected setup">
        <label class="cp-picker">Inspect a setup
          <select id="cp-select"></select>
        </label>
        <div class="cp-stats" aria-live="polite" aria-atomic="true"></div>
      </aside>
      <div class="cp-main">
        <div class="cp-legend">
          <strong>Tasks passed ↑</strong>
          <span class="cp-guide"></span>
        </div>
        <div class="cp-figure">
          <svg id="cp-chart" class="cp-plot" role="group" aria-label="Median seconds per turn versus share of tasks passed. Bubble area represents mean cost per task in US cents. Choose any setup using the model selector."></svg>
          <div hidden role="tooltip" class="cp-tip"></div>
        </div>
        <div class="cp-axis"><span>← Faster</span><span class="cp-unit"></span></div>
      </div>`;
    const at = selector => host.querySelector(selector);
    const plot=at('.cp-plot'), tip=at('.cp-tip'), select=at('select');
    const expanded = window.benchLarge();
    const saved = history.state?.cinnamonPoint;
    let group, points=[], active='', width=0;
    let lastCompact=compact.some(m=>m.key===saved) ? saved : 'ember-v2';
    let current=models.some(m=>m.key === saved) ? saved : lastCompact;
    let visible;
    function setScope() {
      visible=expanded ? models : compact;
      if (!visible.some(m=>m.key===current)) current=lastCompact;
      select.innerHTML=sorted.filter(m=>visible.includes(m))
        .map(m=>`<option value="${m.key}">${shortName(m)}</option>`).join('');
      select.value=current;
      draw();
    }
    function inspect(key, popup=false) {
      const p = points.find(p=>p.m.key===key);
      if (!p) return;
      const {m,r,x,y,radius} = p;
      if (active!==key) {
        active=key;
        const labels=units(group);
        const peer=window.setupPeer(key);
        const link=group==='scripts'?`#compare/${key}/${peer}`:`#lab/${key}/${peer}/latency`;
        const comparison={'ember-v2':'Ember','haiku-high':'Haiku','luna-low':'Luna · low','luna-off':'Luna · off'}[peer];
        at('.cp-stats').innerHTML=`
          <div class="cp-name">${mark(m)}<div><strong>${modelName(m)}</strong><small>${detail(m)}</small></div></div>
          <dl>
            <div><dt>${labels.passed} <small>${r.passed} of ${r.tasks}</small></dt><dd>${pct(r)}</dd></div>
            <div><dt>${labels.time}</dt><dd>${sec(r.ms)}</dd></div>
            <div><dt>${labels.cost}</dt><dd>${price(r)}</dd></div>
          </dl>
          <a href="${link}">${['city','errands','scripts'].includes(group)?'Compare with '+comparison:'Compare on all tasks'} →</a>`;
        at('.cp-name').style.setProperty('--color',ink(m));
        plot.querySelectorAll('[data-dot]').forEach(g=>{
          g.classList.toggle('cp-lit',g.dataset.dot===key);
          g.setAttribute('aria-pressed',String(g.dataset.dot===current));
        });
      }
      tip.hidden = !popup;
      if (popup) {
        tip.innerHTML=`<b>${modelName(m)}</b><span>${detail(m)}</span><strong>${info(r)}</strong>`;
        tip.style.left=limit(x-tip.offsetWidth/2,0,width-tip.offsetWidth)+'px';
        const above=y-radius-tip.offsetHeight-10;
        tip.style.top=(above>0?above:y+radius+9)+'px';
      }
    }
    function choose(key, popup=false) {
      if (lastCompact!==key && !window.isLargeSetup(key)) {
        lastCompact=key;
        history.replaceState({...history.state, cinnamonPoint:key},'');
      }
      current=key;
      select.value=key;
      active='';
      inspect(key,popup);
    }
    function draw() {
      if (!host.isConnected || !group) return;
      width=plot.clientWidth;
      if (!width) return;
      const snapshot=host.classList.contains('cp-snapshot');
      const mobile=width<520, h=snapshot?540:mobile?326:342, left=snapshot?64:mobile?37:47, right=width-(mobile?17:28);
      const top=snapshot?22:mobile?44:52, bottom=h-(snapshot?42:34);
      // Use one area scale per view, including the reference circles. Keep a
      // consistent scale across task sets unless a new observation exceeds it.
      const maxCost=Math.max(...visible.map(m=>100*m[group].usd/m[group].tasks));
      const scale=(mobile ? .63 : 1)*Math.min(expanded?17.5:34,40/Math.sqrt(maxCost));
      const samples=expanded?[.1,.5,1]:[.05,.1,.2];
      const axis=units(group);
      at('.cp-legend strong').textContent=axis.passed+' ↑';
      plot.setAttribute('aria-label',`Median seconds per ${axis.interval} versus share of ${axis.unit}s passed. Bubble area represents mean cost per ${axis.unit} in US cents. Choose a setup using the model selector.`);
      at('.cp-guide').innerHTML=axis.cost+' '+samples.map(c=>{
        const r=scale*Math.sqrt(c), size=2*r+2;
        return `<svg aria-hidden="true" width="${size}" height="${size}"><circle fill="#ead8c2" stroke="#8e725e" r="${r}" cx="${r+1}" cy="${r+1}"/></svg>${c}¢`;
      }).join('');
      const low=Math.min(...visible.map(m=>rate(m[group]))) >= 20?20:0;
      const y=v=>top+(bottom-top)*(100-v)/(100-low);
      // A linear time axis spreads out small differences. For long tails,
      // switch to a labeled log axis so the fastest models stay legible.
      const times=visible.map(m=>m[group].ms/1000);
      const shortest=Math.min(...times), longest=Math.max(...times);
      const log=longest/shortest>3;
      const start=log ? shortest*(snapshot ? .61 : .8) : Math.max(0,Math.floor(shortest*10-1)/10);
      const end=log ? longest*1.2 : Math.ceil(longest*10+1)/10;
      const x=v=>left+(right-left)*(log?Math.log(v/start)/Math.log(end/start):(v-start)/(end-start));
      at('.cp-unit').textContent='Median seconds per '+axis.interval+(log?' · log scale':'');
      points=visible.map(m=>{
        const r=m[group];
        return {m,r,x:x(r.ms/1000),y:y(rate(r)),radius:scale*Math.sqrt(100*r.usd/r.tasks)};
      }).sort((a,b)=>b.radius-a.radius);
      const grid=[];
      for(let n=low;n<=100;n+=20) {
        grid.push(`<path d="M${left} ${y(n)}H${right}"/><text x="${left-8}" y="${y(n)+4}" text-anchor="end">${n}%</text>`);
      }
      const step=[.1,.2,.25,.5,1,2,5].find(v=>(end-start)/v<=(right-left)/43) || 10;
      const ticks=log ? (mobile?[1.5,2,3,5,8,12,20,30]:[1.5,2,3,4,6,8,12,16,20,30])
        : Array.from({length:Math.ceil(end/step)+1},(_,i)=>Number((i*step).toFixed(2)));
      if (snapshot && log) ticks.push(1,1.2,5);
      for (const n of ticks.filter(v=>v>=start && v<=end)) {
        grid.push(`<path class="cp-vertical" d="M${x(n)} ${top}V${bottom}"/><text x="${x(n)}" y="${bottom+22}" text-anchor="middle">${n}</text>`);
      }
      const dots=points.map(({m,r,x,y,radius})=>`
        <g class="cp-dot" data-dot="${m.key}" role="button" tabindex="0" transform="translate(${x},${y})"
           aria-label="${window.setupName(m)}, ${pct(r)} passed, median ${sec(r.ms)}, ${price(r)} per ${axis.unit}">
          <circle r="${Math.max(radius,12)}" fill="transparent"/>
          <circle class="cp-area" r="${radius}" fill="${ink(m)}" stroke="${ink(m)}"/>
          <circle class="cp-ring" r="${radius+4}" stroke="${ink(m)}" fill="none"/>
        </g>`);
      plot.setAttribute('viewBox',`0 0 ${width} ${h}`);
      const content = `<g class="cp-grid" aria-hidden="true">${grid.join('')}</g>${dots.join('')}`;
      if (snapshot) {
        at('.cp-legend strong').textContent = 'City tasks passed ↑';
        plot.innerHTML = content+snapshotLabels(points,modelName);
        return;
      }
      // Label the most useful landmarks. Every setup remains selectable by name.
      const boxes=points.map(p=>[p.x-p.radius-4,p.y-p.radius-4,p.x+p.radius+4,p.y+p.radius+4]);
      const annotations=[], shown=new Set();
      const font=mobile?11:13;
      const canvas=document.createElement('canvas').getContext('2d');
      canvas.font='650 '+font+'px DM, sans-serif';
      for (const [key,label] of Object.entries(labels)) {
        const p=points.find(p=>p.m.key===key);
        if (!p) continue;
        const icon=window.modelMark(key)?.getAttribute('src');
        const size=/^(terra|luna)/.test(key)?24:(mobile?14:17);
        const textWidth=Math.ceil(canvas.measureText(label).width)+3;
        // Keep names when adding the image would cover another point.
        const place=show=>{
          const gap=show?size+5:0, w=textWidth+gap, d=p.radius+10;
          const centre=limit(p.x-w/2,left+3,width-w-3);
          const positions=[[p.x+d,p.y],[p.x-d-w,p.y],[centre,p.y-d-8],[centre,p.y+d+8]];
          for (const [u,v] of positions) {
            const a=u-3,b=v-12,c=u+w+3,f=v+12;
            if (a<left || c>width || b<0 || f>bottom+5 || boxes.some(([l,t,r,s])=>a<r && c>l && b<s && f>t)) continue;
            // Avoid a name appearing closer to a neighboring bubble than its own.
            const gapTo=q=>Math.hypot(q.x-limit(q.x,u,u+w),q.y-v)-q.radius;
            if (points.some(q=>gapTo(q)+1<gapTo(p))) continue;
            boxes.push([a,b,c,f]);
            if (show) shown.add(icon);
            const image=show?`<image href="${icon}" x="${u}" y="${v-size/2}" width="${size}" height="${size}"/>`:'';
            annotations.push(image+`<text class="cp-label" x="${u+gap}" y="${v+4}" font-size="${font}" fill="${ink(p.m)}">${label}</text>`);
            return true;
          }
          return false;
        };
        if (!icon || shown.has(icon) || !place(true)) place(false);
        if (annotations.length>=(mobile?5:9)) break;
      }
      plot.innerHTML=content+`<g aria-hidden="true">${annotations.join('')}</g>`;
      plot.querySelectorAll('[data-dot]').forEach(g=>{
        const key=g.dataset.dot;
        g.onfocus=()=>inspect(key,true);
        g.onblur=()=>inspect(current);
        g.onkeydown=e=>{
          if (e.key==='Enter'||e.key===' ') { e.preventDefault(); choose(key,true); }
          if (e.key==='Escape') inspect(current);
        };
      });
      choose(current);
    }
    // Use the closest centre for overlapping targets. The visible positions stay exact.
    function hit(e) {
      const b=plot.getBoundingClientRect();
      const distance=p=>Math.hypot(p.x+b.left-e.clientX,p.y+b.top-e.clientY);
      return points.filter(p=>distance(p)<=Math.max(12,p.radius+2))
        .sort((a,b)=>distance(a)-distance(b))[0];
    }
    plot.onpointermove=e=>{
      if(e.pointerType==='touch') return;
      const p=hit(e);
      if (p) inspect(p.m.key,true);
      else if (!tip.hidden) inspect(current);
    };
    plot.onclick=e=>{
      // Assistive technology may activate a button without pointer coordinates.
      const target=e.target.closest('[data-dot]');
      if (e.detail===0 && target) return choose(target.dataset.dot,true);
      const p=hit(e);
      if(p) choose(p.m.key,true);
      else inspect(current);
    };
    plot.onpointerleave=()=>inspect(current);
    select.onchange=()=>choose(select.value);
    setScope();
    const observer=new ResizeObserver(()=>{
      if (!host.isConnected) observer.disconnect();
      else if (width!==plot.clientWidth) draw();
    });
    observer.observe(plot);
    document.fonts.ready.then(draw);
    return suite=>{ if (suite!==group) {group=suite;draw();} };
  };
})();
