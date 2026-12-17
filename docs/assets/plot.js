// Positions and areas always reflect the data. Only the labels move to avoid collisions.
(() => {
  'use strict';
  const family = {
    gemini:['#306797','Gemini'], haiku:['#bd532d','Claude'], sonnet:['#bd532d','Claude'],
    ember:['#16735e','Muse'], meta:['#16735e','Muse'], tinker:['#a46105','Inkling'],
    luna:['#735697','OpenAI'], terra:['#735697','OpenAI'], lightning:['#64742c','NVIDIA']
  };
  const labels = {
    'ember-v2':'Ember', 'meta-ember':'Ember · original', 'gemini-flash':'Gemini Flash',
    'gemini-pro':'Gemini Pro', 'haiku-high':'Haiku · high', sonnet:'Sonnet', 'terra-low':'Terra · low',
    'terra-off':'Terra · off','luna-off':'Luna', 'tinker-mini':'Inkling Mini',lightning:'Lightning',
    'tinker-small':'Inkling Small', 'haiku':'Haiku · original', 'haiku-v3':'Haiku · low'
  };
  const sec = ms => (ms/1000).toFixed(3).replace(/0$/,'')+' s';
  const rate = r => 100*r.passed/r.tasks;
  const price = r => window.cents(r.usd/r.tasks);
  const pct = r => rate(r).toFixed(1)+'%';
  const info = r => [pct(r),sec(r.ms),price(r)].join(' · ');
  const ink = m => family[m.key.split('-')[0]][0];
  const limit = (n,a,b) => Math.max(a,Math.min(b,n));

  window.mountPlot = (host,models,format) => {
    const {modelName,detail,mark} = format;
    function shortName(m) {
      const choice = m.prompt === 'follow-up' ? 'Prompt 2 · '+m.effort
        : m.key.startsWith('terra-') ? (m.effort==='none'?'Off':'Low')
        : m.prompt === 'original' ? 'Original' : 'Revised';
      return modelName(m).replace('Claude ','').replace('Gemini 3.1 Pro Preview','Gemini 3.1 Pro') + ' · ' + choice;
    }
    const sorted = [...models].sort((a,b)=>window.setupName(a).localeCompare(window.setupName(b)));
    host.innerHTML = `
      <aside class="cp-focus" aria-label="Selected setup">
        <label>Inspect a setup
          <select>${sorted.map(m=>`<option value="${m.key}">${shortName(m)}</option>`).join('')}</select>
        </label>
        <div class="cp-stats" aria-live="polite" aria-atomic="true"></div>
      </aside>
      <div class="cp-main">
        <div class="cp-legend">
          <strong>Tasks passed ↑</strong>
          <span class="cp-guide"></span>
        </div>
        <div class="cp-figure">
          <svg class="cp-plot" role="group" aria-label="Median seconds per turn versus share of tasks passed. Bubble area represents mean cost per task in US cents. Choose any setup using the model selector."></svg>
          <div hidden role="tooltip" class="cp-tip"></div>
        </div>
        <div class="cp-axis"><span>← Faster</span><span>Median seconds per turn · log scale</span></div>
      </div>`;
    const at = selector => host.querySelector(selector);
    const plot=at('.cp-plot'), tip=at('.cp-tip'), select=at('select');
    const saved = history.state?.cinnamonPoint;
    let group, points=[], active='', width=0;
    let current=models.some(m=>m.key===saved) ? saved : 'ember-v2';
    function inspect(key, popup=false) {
      const p = points.find(p=>p.m.key===key);
      if (!p) return;
      const {m,r,x,y,radius} = p;
      if (active!==key) {
        active=key;
        const peer=key==='ember-v2'?'gemini-flash':'ember-v2';
        at('.cp-stats').innerHTML=`
          <div class="cp-name">${mark(m)}<div><strong>${modelName(m)}</strong><small>${detail(m)}</small></div></div>
          <dl>
            <div><dt>Tasks passed <small>${r.passed} of ${r.tasks}</small></dt><dd>${pct(r)}</dd></div>
            <div><dt>Median turn</dt><dd>${sec(r.ms)}</dd></div>
            <div><dt>Cost per task</dt><dd>${price(r)}</dd></div>
          </dl>
          <a href="#lab/${key}/${peer}/latency">${['city','errands'].includes(group)?'Compare with '+(peer==='ember-v2'?'Ember':'Flash'):'Compare on all tasks'} →</a>`;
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
      if (current!==key) history.replaceState({...history.state, cinnamonPoint:key},'');
      current=key;
      select.value=key;
      active='';
      inspect(key,popup);
    }
    function draw() {
      if (!host.isConnected || !group) return;
      width=plot.clientWidth;
      if (!width) return;
      const mobile=width<520, h=mobile?326:342, left=mobile?37:47, right=width-(mobile?17:28);
      const top=mobile?30:42, bottom=h-34;
      const scale=mobile?10.6:17.5;
      at('.cp-guide').innerHTML='Cost per task '+[.1,.5,1].map(c=>{
        const r=scale*Math.sqrt(c), size=2*r+2;
        return `<svg aria-hidden="true" width="${size}" height="${size}"><circle fill="#ead8c2" stroke="#8e725e" r="${r}" cx="${r+1}" cy="${r+1}"/></svg>${c}¢`;
      }).join('');
      const low=Math.min(...models.map(m=>rate(m[group]))) >= 20?20:0;
      const y=v=>top+(bottom-top)*(100-v)/(100-low);
      const x=v=>left+(right-left)*Math.log(v/1.15)/Math.log(14/1.15);
      points=models.map(m=>{
        const r=m[group];
        return {m,r,x:x(r.ms/1000),y:y(rate(r)),radius:scale*Math.sqrt(100*r.usd/r.tasks)};
      }).sort((a,b)=>b.radius-a.radius);
      const grid=[];
      for(let n=low;n<=100;n+=20) {
        grid.push(`<path d="M${left} ${y(n)}H${right}"/><text x="${left-8}" y="${y(n)+4}" text-anchor="end">${n}%</text>`);
      }
      for (const n of mobile?[1.5,2,3,5,8,12]:[1.5,2,3,4,6,8,12]) {
        grid.push(`<path class="cp-vertical" d="M${x(n)} ${top}V${bottom}"/><text x="${x(n)}" y="${bottom+22}" text-anchor="middle">${n}</text>`);
      }
      const dots=points.map(({m,r,x,y,radius})=>`
        <g class="cp-dot" data-dot="${m.key}" role="button" tabindex="0" transform="translate(${x},${y})"
           aria-label="${window.setupName(m)}, ${pct(r)} passed, median ${sec(r.ms)}, ${price(r)} per task">
          <circle r="${Math.max(radius,12)}" fill="transparent"/>
          <circle class="cp-area" r="${radius}" fill="${ink(m)}" stroke="${ink(m)}"/>
          <circle class="cp-ring" r="${radius+4}" stroke="${ink(m)}" fill="none"/>
        </g>`);
      // Label the most useful landmarks. Every setup remains selectable by name.
      const boxes=points.map(p=>[p.x-p.radius-4,p.y-p.radius-4,p.x+p.radius+4,p.y+p.radius+4]);
      const annotations=[];
      const font=mobile?11:13;
      const canvas=document.createElement('canvas').getContext('2d');
      canvas.font='650 '+font+'px DM, sans-serif';
      for (const [key,label] of Object.entries(labels)) {
        const p=points.find(p=>p.m.key===key);
        const w=Math.ceil(canvas.measureText(label).width)+3;
        const d=p.radius+10;
        for (const [u,v] of [[p.x+d,p.y],[p.x-d-w,p.y],[p.x-w/2,p.y-d-5],[p.x-w/2,p.y+d+5]]) {
          const a=u-3,b=v-10,c=u+w+3,f=v+10;
          if (a<left || c>width || b<0 || f>bottom+5 || boxes.some(([l,t,r,s])=>a<r && c>l && b<s && f>t)) continue;
          boxes.push([a,b,c,f]);
          annotations.push(`<text class="cp-label" x="${u}" y="${v+4}" font-size="${font}" fill="${ink(p.m)}">${label}</text>`);
          break;
        }
        if (annotations.length>=(mobile?4:8)) break;
      }
      plot.setAttribute('viewBox',`0 0 ${width} ${h}`);
      plot.innerHTML=`<g class="cp-grid" aria-hidden="true">${grid.join('')}</g>${dots.join('')}<g aria-hidden="true">${annotations.join('')}</g>`;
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
    const observer=new ResizeObserver(()=>{
      if (!host.isConnected) observer.disconnect();
      else if (width!==plot.clientWidth) draw();
    });
    observer.observe(plot);
    document.fonts.ready.then(draw);
    return suite=>{ if (suite!==group) {group=suite;draw();} };
  };
})();
