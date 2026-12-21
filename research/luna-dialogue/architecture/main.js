'use strict';
const $=id=>document.getElementById(id);
const {stats:S,cases:C,runs}=JSON.parse($('data').textContent);
const A=S.arms,K=S.catalog,T=S.training,M=S.metrics.arms,keys=Object.keys(A);
const iconPaths={
 map:'M9 4h6v5H9z M12 9v4M5 16v-3h14v3 M2 16h6v5H2z M16 16h6v5h-6z',
 prompt:'M5 2h10l4 4v16H5z M14 2v6h5M8 12h8m-8 4h6',
 tools:'M9 5H3v14h6M15 5h6v14h-6M14 7l-4 10',
 trace:'M3 5h18v12H9l-5 4v-4H3zM7 9h10M7 13h6',
 train:'M3 4v16h18M6 15l5-6 4 3 6-8M16 4h5v5',
 chart:'M4 20V10h3v10z M11 20V4h3v16z M18 20v-7h3v7z',
 swap:'M3 8h17l-4-4M21 16H4l4 4',down:'m6 9 6 6 6-6',go:'M4 12h16m-6-6 6 6-6 6',
 layers:'M2 8l10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5',
 model:'M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5M12 12v10',
 check:'M12 2 4 5v6q0 7 8 11 8-4 8-11V5zM8 12l3 3 5-6',
 final:'M20 11v9H4V4h11M9 11l3 3 9-10',
 read:'M3 6c0-5 18-5 18 0s-18 5-18 0v12c0 5 18 5 18 0V6M3 12c0 5 18 5 18 0',
 copy:'M8 8h12v13H8zM4 16H3V3h12v1',
 save:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 info:'M12 22a10 10 0 1 1 .01 0M12 10v6m0-10v.6',
 key:'M5 3v18m0-6h5l3 2h7V6h-7l-3-2H5'
};
const ico=(k,size=17)=>`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="${iconPaths[k]}"/></svg>`;
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const json=o=>JSON.stringify(o,null,2);
const pct=v=>v==null?'—':(v*100).toFixed(1)+'%';
const sec=ms=>(ms/1000).toFixed(2)+' s';
const money=n=>'$'+n.toFixed(3);
const pretty=s=>String(s).replaceAll('_',' ');
const group=(values,f)=>values.map(f).join('');
const has=(obj,k)=>Object.hasOwn(obj,k);
const tabs={overview:['map','Architecture'],prompts:['prompt','Prompts'],tools:['tools','Tools & rules'],training:['train','Training'],replay:['trace','Decision replay'],results:['chart','Outcomes']};
const presets=[['H','N','Astra vs MIPROv2'],['H','G','Astra vs GEPA'],['N','G','MIPROv2 vs GEPA'],['B','H','Isolate checks'],['C','R','Isolate memory'],['H','S','Primary test']];
const caseMap=Object.fromEntries(C.map(c=>[c.id,c]));
const runMap=Object.fromEntries(runs.map(r=>[r.arm+r.case_id+r.repeat,r]));
const st={l:'H',r:'N',tab:'overview',layer:'policy',part:'system',diff:true,tool:'check',id:'V08',rep:1,i:2};
let tx={},prop={},timer;
const pair=()=>[st.l,st.r];
const run=k=>runMap[k+st.id+st.rep];
const step=k=>run(k).steps[st.i];
const ref=()=>caseMap[st.id].turns[st.i];
const badge=k=>`<span class="idtag">${k}</span>`;
const lane=(k)=>k===st.l?'left':'right';
const split=(f,extra='')=>`<div class="split ${extra}">${group(pair(),(k,j)=>`<div class="${lane(k)}">${f(k,j)}</div>`)}</div>`;
const label=k=>`<div class="laneLabel">${badge(k)}<strong>${esc(A[k].title)}</strong></div>`;
const chip=(txt,c='')=>`<span class="chip ${c}">${esc(txt)}</span>`;
const code=x=>`<code>${esc(x)}</code>`;
const btn=(op,title,arg='',cls='')=>`<button class="${cls}" data-do="${op}" data-arg="${esc(arg)}">${title}</button>`;
const link=(tab,txt)=>btn('tab',esc(txt)+' '+ico('go',15),tab,'link');
const section=(s,tail='')=>`<div class="sectionTitle row"><h2>${esc(s)}</h2>${tail}</div>`;
const details=(title,body,open=false)=>`<details ${open?'open':''}><summary>${title}</summary><div class="detail">${body}</div></details>`;
const raw=(x,cls='')=>`<pre class="raw ${cls}">${esc(typeof x==='string'?x:json(x))}</pre>`;
const copyButton=(id,title='Copy')=>btn('copy',ico('copy',14)+title,id,'sm');
const source=(id,text)=>`<div class="source">${copyButton(id)}<pre id="${id}"><span>${esc(text)}</span></pre></div>`;
const seg=(options,active,op)=>`<div class="seg">${group(Object.entries(options),([v,t])=>`<button data-do="${op}" data-arg="${v}" aria-pressed="${v===active}">${esc(t)}</button>`)}</div>`;
const align=(rows)=>`<div class="compare">${group(rows,([name,f])=>`<div class="cmpRow"><div class="cmpName">${esc(name)}</div>${group(pair(),k=>`<div class="${lane(k)}"><span class="mobileKey">${k} · </span>${f(k)}</div>`)}</div>`)}</div>`;
const pick=(id,values,choice,title)=>`<select id="${id}" aria-label="${esc(title)}">${group(values,([val,txt])=>`<option value="${esc(val)}" ${val==choice?'selected':''}>${esc(txt)}</option>`)}</select>`;
const checkType=s=>s.native?'Native':s.inline?'Inline':'No check';
const routeNames=k=>A[k].full_history?'Full history':'6 recent pairs';
const method=k=>T.arms[k]?.method||(A[k].astra?'Astra design':'Engineering');
const screens=()=>({overview,prompts,tools,training,replay,results});
function restore(){
 const p=new URLSearchParams(location.hash.slice(1));
 for(const [key,pool] of Object.entries({l:keys,r:keys,tab:Object.keys(tabs),layer:Object.keys(layers),part:Object.keys(parts),id:Object.keys(caseMap),tool:Object.keys(K.tools)})){
  if(pool.includes(p.get(key)))st[key]=p.get(key);
 }
 if(st.l===st.r)st.r=st.l==='N'?'H':'N';
 if(/^[01]$/.test(p.get('rep')))st.rep=Number(p.get('rep'));
 if(/^\d$/.test(p.get('i')))st.i=Number(p.get('i'));
 st.diff=p.get('diff')!=='false';
}
function serialize(){
 const h='#'+new URLSearchParams(st);
 try{history.replaceState(null,'',h)}catch{ /* sandboxed HTML embeds can disallow navigation */ }
}
function notice(s){
 clearTimeout(timer);$('toast').textContent=s;$('toast').classList.add('on');
 timer=setTimeout(()=>$('toast').classList.remove('on'),2400);
}
async function copy(id){
 const t=$(id).textContent;
 try{await navigator.clipboard.writeText(t);notice('Copied to clipboard')}
 catch{
  const ta=document.createElement('textarea');ta.value=t;ta.style.cssText='position:fixed;top:0;opacity:0';
  ($('modal').open?$('modal'):document.body).append(ta);ta.select();
  let copied=false;try{copied=document.execCommand('copy')}catch{}ta.remove();
  if(copied)notice('Copied to clipboard');
  else{const r=document.createRange();r.selectNodeContents($(id));window.getSelection().removeAllRanges();window.getSelection().addRange(r);notice('Text selected. Press Ctrl+C or ⌘C.')}
 }
}
function download(){
 const out={model:K.model,reasoning:K.effort,study:'Luna dialogue',setups:pair().map(k=>({id:k,...A[k],training:T.arms[k]?.config??null,metrics:M[k]})),tools:K.tools,conditional_hint:K.hint,scenarios:C.length};
 const url=URL.createObjectURL(new Blob([json(out)],{type:'application/json'}));
 const a=document.createElement('a');a.href=url;a.download='nooa-'+st.l+'-vs-'+st.r+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
function modal(title,html){
 $('modalTitle').textContent=title;$('dialogBody').innerHTML=html;
 if(!$('modal').open)$('modal').showModal();
 $('modal').scrollTop=0;
}
function library(){
 modal('All 11 setups',`<p>Pick the left or right side. Selecting the setup on the opposite side swaps the pair.</p>${group(keys,k=>`<div class="librow"><div class="${pair().includes(k)?lane(k):''}">${badge(k)}</div><div><b>${esc(A[k].title)}</b> <span class="meta">${esc(A[k].origin)}</span><p>${esc(A[k].goal)}</p></div>${btn('libL',st.l===k?'✓ Left':'Left',k,'sm '+(st.l===k?'sel':''))}${btn('libR',st.r===k?'✓ Right':'Right',k,'sm '+(st.r===k?'sel':''))}</div>`)}`);
}
function guide(){
 modal('Reader guide',`<h3>Compare two NOOA agents</h3><p>All 11 setups run GPT-6 Luna at low reasoning. Astra Ultra 6.3 developed the original city instructions through a coding harness. Engineers wrote the replacements and chose the checks and memory. DSPy used Luna to rewrite four policies. No model weights changed.</p>
 <h3>Start with one change</h3>${shortcutButtons()}
 <p>Use B → H to inspect checks or C → R to isolate memory. H → S is the preselected comparison. The initial H → N view illustrates an exploratory difference.</p>
 <h3>What the reader shows</h3>
 <p>Prompts contains the exact base system string and its parts. Tools shows the full schema library. Decision replay separates model proposals, host edits and delivered outcomes. The serving agent never saw the fresh answer key or review labels.</p>
 <p>${S.private?'Private offline file. It includes recorded replies, tool events and training feedback. History and tool availability are reconstructed from the host code. It contains no hidden model reasoning.':'Public edition. Private replies, per-call context and GEPA feedback have been omitted.'}</p>
 <p>Export pair saves the two policies, notes, metrics and tool definitions as JSON. It omits conversation replies and writer feedback. The address fragment stores the comparison, view and selected turn when the browser supports it.</p>
 <h3>Measurement</h3><p>12 fresh scripted situations × 2 repeats × 11 setups. Each has 10 turns. Six agents reviewed masked replies, with 357 of 360 duplicate ratings in agreement. Results describe this study only.</p>
 <p class="meta">Study sources in Cinnamon Bench</p>${raw('research/luna-dialogue/{protocol.md, policies.json, metrics.json}\nscripts/luna_dialogue.py · luna_recovery_agent.py\nscripts/luna_dialogue_search.py · luna_dialogue_run.py\ncinnamon_bench/agent.py · experiment.py')}`);
}
function shortcutButtons(){
 return `<div class="choices">${group(presets,([l,r,t])=>btn('pair',esc(t),l+r,st.l===l&&st.r===r?'sel':''))}</div>`;
}
function pickers(){
 const picker=(k,id)=>`<div class="pick ${lane(k)}">
  ${badge(k)}<div class="picktext"><strong>${esc(A[k].title)}</strong><small>${esc(A[k].origin)}<span class="pickHistory"> · ${routeNames(k)}</span></small></div>
  <span class="pickstat" title="Whole conversations passed"><strong>${M[k].passed}/24</strong><small>full passes</small></span>
  ${ico('down',19)}
  <select aria-label="${id==='l'?'Left':'Right'} setup" id="pick-${id}">${group(keys,x=>`<option ${x===k?'selected':''} value="${x}">${x} · ${esc(A[x].title)}</option>`)}</select></div>`;
 $('pickers').innerHTML=picker(st.l,'l')+`<button aria-label="Swap setups" title="Swap setups" class="swap" data-do="swap">${ico('swap',20)}</button>`+picker(st.r,'r');
 $('tabs').innerHTML=group(Object.entries(tabs),([id,[icon,title]])=>`<button data-do="tab" data-arg="${id}" ${id===st.tab?'aria-current="page"':''}>${ico(icon)}${title}</button>`);
}
function draw(reset=false){
 const focus=document.activeElement,id=focus?.id,doer=focus?.dataset?.do,arg=focus?.dataset?.arg;
 const x=$('tabs').scrollLeft;
 pickers();
 $('tabs').scrollLeft=x;
 $('stage').innerHTML=screens()[st.tab]();
 if(id&&$(id))$(id).focus({preventScroll:true});
 else if(doer)Array.from(document.querySelectorAll('button[data-do]')).find(b=>b.dataset.do===doer&&b.dataset.arg===arg)?.focus({preventScroll:true});
 if(reset)window.scrollTo(0,0);
 const active=$('tabs').querySelector('[aria-current]');
 if(active.offsetLeft+active.offsetWidth>$('tabs').clientWidth+x||active.offsetLeft<x)$('tabs').scrollLeft=active.offsetLeft-6;
 serialize();
}
function choose(side,k){
 if(st[side==='l'?'r':'l']===k)[st.l,st.r]=[st.r,st.l];else st[side]=k;
 draw(true);
}
function route(op,v){
 switch(op){
  case 'swap':[st.l,st.r]=[st.r,st.l];break;
  case 'tab':st.tab=v;break;
  case 'pair':if($('modal').open)$('modal').close();[st.l,st.r]=v;break;
  case 'layer':{
   st.layer=v;draw();
   const target=document.querySelector('#stage .sectionTitle');
   if(target&&target.getBoundingClientRect().top>innerHeight-100)window.scrollBy(0,target.getBoundingClientRect().top-document.querySelector('.dock').offsetHeight-12);
   return;
  }
  case 'part':st.part=v;return draw();
  case 'diff':st.diff=!st.diff;return draw();
  case 'tool':st.tool=v;return draw();
  case 'tools':st.tool=v;st.tab='tools';break;
  case 'copy':return copy(v);
  case 'guide':return guide();
  case 'library':return library();
  case 'libL':case 'libR':$('modal').close();return choose(op==='libL'?'l':'r',v);
  case 'close':return $('modal').close();
  case 'export':return download();
  case 'top':return window.scrollTo(0,0);
  case 'turn':st.i=Number(v);return draw();
  case 'jump':return jump(v);
  case 'find':return find(v);
  case 'trial':tx[v[0]]=Number(v.slice(1));prop[v[0]]=T.arms[v[0]].validation[tx[v[0]]].proposal??0;return draw();
  case 'parent':[st.l,st.r]=[A[v].parent,v];st.tab='prompts';st.part='system';break;
  case 'prompt':st.part=v;st.tab='prompts';break;
  default:return;
 }
 draw(true);
}
function boot(){
 restore();
 $('library').innerHTML=ico('grid')+'All 11 setups';
 $('export').innerHTML=ico('save')+'Export pair';
 $('guide').innerHTML=ico('info')+'Guide';
 $('foot').textContent=(S.private?'Private · Offline':'Public · Offline')+'   /   Cinnamon Bench   /   12 situations · 264 conversations';
 $('modal').addEventListener('click',e=>{if(e.target===$('modal')&&e.clientX<$('modal').getBoundingClientRect().left)$('modal').close()});
 document.addEventListener('click',e=>{
  const b=e.target.closest('[data-do]');if(b&&!b.disabled)route(b.dataset.do,b.dataset.arg);
 });
 document.addEventListener('change',e=>{
  const {id,value}=e.target;
  if(id.startsWith('pick-'))return choose(id.at(-1),value);
  if(id==='case')st.id=value;
  else if(id==='rep')st.rep=Number(value);
  else if(id.startsWith('prop-'))prop[id.at(-1)]=Number(value);
  else return;
  draw();
 });
 window.addEventListener('hashchange',()=>{restore();draw(true)});
 draw();
}
