'use strict';
const el=id=>document.getElementById(id);
const {models,cases}=JSON.parse(el('release').textContent);
const lookup=Object.fromEntries(models.map(m=>[m.key,m]));
const text=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const cents=v=>Number(v).toFixed(4)+'¢';
const rate=v=>Number(v.toFixed(3))+'¢';
const sec=v=>v?(Math.round((v+0.0001)/10)/100).toFixed(2)+' s':'No timing';
const pct=(a,n)=>Math.round(a/n*100)+'%';
const act={clarify:'Asked for the missing detail',review:'Offered for review',unavailable:'Marked unavailable',unknown:'Couldn’t establish it',recommend:'Recommended',invalid:'No valid action',manage:'Showed which booking to manage'};
const labels={L1B:'Bakery',L4B:'Nail salon',L5B:'Laundry',L6B:'Bike shop',M13:'Library',M61:'Map kiosk',M71:'Bike clinic',M73:'Print workshop'};
const when={stated:'Given now',remembered:'Given earlier',missing:'Left out'};
const defaults=['PHL-L4B-remembered','meta-ember','haiku'];
let condition='remembered', comparison=[...defaults],tab='tasks',order='editor',active='home';
let expanded=false;
const group=()=>models.filter(m=>!m.large||expanded);
const groupLabel=()=>expanded?'Compact and larger models':'Compact models';
const records=()=>Object.entries(cases).flatMap(([id,c])=>group().map(({key})=>({id,key,...c.records[key]})));
const caseLink=(id,a='meta-ember',b='haiku')=>'#read/'+id+'/'+a+'/'+b;
const turns=(key,id)=>cases[id].records[key];
const summary=(key,id)=>turns(key,id).turns[0];
const tags=(s)=>`<span class="tag ${s.passed?'good':'bad'}">${s.passed?'Pass':s.invalid?'Invalid · miss':'Miss'}</span>`;
function numbers(){
 const rows=records(), n=group().length*16;
 const passes=Object.keys(when).map(name=>rows.filter(r=>r.id.endsWith(name)&&r.passed).length);
 const missing=rows.filter(r=>r.id.endsWith('missing'));
 const asked=missing.filter(r=>r.targeted);
 const known=passes[0]+passes[1],count=passes.reduce((x,y)=>x+y);
 let nowOnly=0,earlierOnly=0;
 for(const r of rows.filter(r=>r.id.endsWith('stated'))){
   const earlier=turns(r.key,r.id.replace('stated','remembered')).passed;
   if(r.passed&&!earlier)nowOnly++;if(earlier&&!r.passed)earlierOnly++;
 }
 return {n,passes,known,count,rows,asked:asked.length,missed:asked.filter(r=>!r.passed).length,
   invalid:rows.filter(r=>r.invalid).length, nowOnly,earlierOnly};
}
function showExample(){
 const id='PHL-L4B-'+condition, c=cases[id];
 el('context').textContent=expanded?'12 models · 5–200¢ per million regular input tokens':'8 compact models · 5–30¢ per million regular input tokens';
 let lines={
  remembered:'Both said the stop wouldn’t fit. Haiku still recommended it to the app.',
  missing:'Ember asked for your time limit. Haiku recommended the stop before it knew how much time you had.',
  stated:'Both saw that eight minutes was too long. Only Ember ruled out the stop in the app.'
 };
 document.querySelectorAll('[data-cond]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.cond===condition));
 el('demo').innerHTML=`<p class="request">${condition==='remembered'?'<b>Earlier</b> “'+text(c.dialogue[0])+'” &nbsp; ':''}<b>You</b> “${text(c.dialogue[2])}”</p>
  <div class="two">${['meta-ember','haiku'].map(k=>{
   const t=summary(k,id),r=turns(k,id);
   const excerpt=k==='haiku'?(condition==='remembered'?t.reply.split('. ').slice(0,2).join('. '):t.reply.split('. ')[0])+'.':t.reply;
   const action=t.action==='clarify'?'Asked, then ruled it out':t.action==='recommend'?'Recommended stopping':'Ruled out the stop';
   return `<article><div class="line"><b>${text(lookup[k].name)}</b><span class="unit">${sec(r.ms)} · ${cents(r.fee)}</span></div><blockquote>“${text(excerpt)}”</blockquote><span class="tag ${r.passed?'good':'bad'}">${action}</span></article>`;
  }).join('')}</div><div class="line end"><strong>${lines[condition]}</strong><a href="${caseLink(id)}">Read both replies →</a></div>
 <p class="small">Opening excerpts · Full script time and estimated model fee. The stop takes eight minutes including service.</p>`;
}
function drawFinding(stats){
 const {n,known,passes,asked,missed,nowOnly,earlierOnly}=stats;
 el('finding').innerHTML=`<div class="two"><div><p class="eyebrow">When to ask · ${group().length} setups</p>
 <h2>One missing detail<br><em>changes the result.</em></h2><p>With the detail supplied, ${known} of ${n*2} attempts passed. Leave it out and the pass rate falls from <b>${pct(known,n*2)} to ${pct(passes[2],n)}</b>.</p>
 <p>Assistants asked for the right detail ${asked} times. In ${missed} of those attempts they still missed a check.</p></div>
 <div><h3>Full passes across both cities</h3>
 ${passes.map((v,i)=>`<div class="bar"><span>${Object.values(when)[i]}</span><i><u style="width:${v/n*100}%"></u></i><b>${v} / ${n}</b></div>`).join('')}
 <p class="small">Each row covers 8 errands × 2 cities × ${group().length} setups. Each turn must pass the AI text review and the app’s checks.</p>
 <details><summary>Did they remember every time?</summary><p>${nowOnly} pairs passed only when the detail was given now. ${earlierOnly} passed only when it came earlier. ${nowOnly+earlierOnly} of ${n} pairs changed outcomes. This tests one previous message.</p></details></div></div>`;
}
function table(items,view){
 const fields={
 tasks:[['city','City','/ 160'],['errands','Errands','/ 24'],['all','All','/ 48'],['missing','Missing','/ 16']],
 speed:[['all','Passes','/ 48'],['time','Time','median'],['fee','Cost','mean']],
 rates:[['input','Input','regular'],['cached','Input','cached'],['output','Output','generated']]
 }[view];
 const format=(v,f)=>f==='fee'?cents(v):f==='time'?sec(v):view==='rates'?rate(v):v;
 const head=view==='tasks'?'<tr class="groups"><th scope="col">Study</th><th scope="colgroup" colspan="2">Everyday tasks</th><th scope="colgroup" colspan="2">When to ask</th></tr>':'';
 return `<table class="${view}"><caption class="visually">${view==='rates'?'US cents per million tokens':view==='tasks'?'Full passes on two separate studies':'Recorded time and fees for 48 scripts'}</caption><thead>${head}<tr><th scope="col">Setup</th>${fields.map(([,name,n])=>`<th scope="col">${name}<small>${n}</small></th>`).join('')}</tr></thead>
 <tbody>${items.map(m=>`<tr data-key="${m.key}"><th scope="row"><a href="${caseLink('PHL-L4B-missing',m.key,m.key==='meta-ember'?'haiku':'meta-ember')}">${text(m.name)}</a>${m.large?'<small>Larger</small>':''}</th>
 ${fields.map(([f,,n])=>`<td>${format(m[f],f)}${n.startsWith('/')?`<i><u style="width:${100*m[f]/Number(n.slice(2))}%"></u></i>`:''}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
}
function larger(){
 return expanded?`<aside class="box scale"><p class="eyebrow">Optional comparison · Five larger setups</p><h3>When did paying more help?</h3>
 <p>Gemini 3.8 Flash passed all 24 guided errands. Revised Ember passed 18. On the 48 scripts, both passed 47. Flash took a median 15.52 seconds and cost 0.5742¢ per attempt. Ember took 2.13 seconds and cost 0.0340¢.</p>
 <p>Across the five larger setups, 42 of 80 attempts passed with a detail missing. Compact setups passed 83 of 224. All 47 invalid attempts were in the compact group. Different settings, repeated models and a small set of errands make this an uneven test of size alone.</p>
 <a href="${caseLink('PHL-L4B-missing','ember-v2','gemini-flash')}">Inspect the same salon request →</a></aside>`:'';
}
function drawSnapshot(){
 const examples=['ember-v2','meta-ember','luna','haiku-v2'];
 if(expanded)examples.push('gemini-flash');
 el('snapshot').innerHTML=`<p class="eyebrow">Cost and speed · 48 scripts per setup</p>
 <h2>How much for <em>one errand?</em></h2><p>Among compact setups, original Luna cost the least per attempt. Revised Ember passed nine more scripts for about 0.01¢ extra per attempt.</p>
 ${table(examples.map(k=>lookup[k]),'speed')}<p class="small">Selected examples. Prices include failed attempts and exclude grading. Time adds all recorded replies in a script, including tool use.</p>
 <div class="actions"><a class="btn" href="#compare">See all ${group().length} setups →</a><a href="#compare/rates">Cents per million tokens →</a></div>${larger()}`;
}
function drawTable(){
 const g=group(),s=numbers();
 const sorting={editor:'Featured first',all:'Most scripts passed',fee:'Lowest script cost',time:'Shortest wait',input:'Lowest input rate',city:'Most city passes'};
 if(order!=='editor')g.sort((a,b)=>(a[order]-b[order])*(order==='all'||order==='city'?-1:1));
 el('resultScope').textContent=groupLabel()+' · '+g.length+' setups';
 const blurb={
  tasks:'The everyday study covers 160 city tasks and 24 guided errands. The separate study uses 48 scripts. Its 16 missing-detail scripts are part of the 48.',
  speed:'Median seconds per timed script and mean US cents per scheduled attempt, across 48 scripts. All model requests count. Grading is excluded.',
  rates:'US cents per million tokens at the rates recorded for these runs. Input, cached input and generated output are priced separately. Your bill depends on how many of each you use.'
 };
 el('compare').innerHTML=`<div class="toolbar"><div class="choices" role="group" aria-label="Results view">
 ${[['tasks','Passes'],['speed','Time & cost'],['rates','Token rates']].map(([k,n])=>`<button data-view="${k}" aria-pressed="${k===tab}">${n}</button>`).join('')}</div>
 <label>Order <select id="sorter">${Object.entries(sorting).map(([k,v])=>`<option value="${k}" ${k===order?'selected':''}>${v}</option>`).join('')}</select></label></div>
 <p id="units">${blurb[tab]}</p><p class="small">Select a setup to check its reply to the salon request. A setup combines a model, instructions, tools and a reasoning setting.</p>
 ${table(g,tab)}
 <p class="small">${s.count} of ${s.rows.length} script attempts passed. All ${s.invalid} invalid attempts count as misses. ${tab==='speed'?'Luna off has 47 timed attempts and Luna low has 46. All other setups have 48. Four interrupted requests use reserved fees.':''}</p>
 <div class="actions"><button id="csv" class="btn">Save these ${g.length} rows ↓</button><a href="#method">How the checks work →</a></div>
 ${larger()}<section><h3>A score needs a story.</h3><p>Revised Ember passed 20 more city tasks and five fewer errands than original Ember. In all six errand misses, the address and app action were correct. An extra citation broke the evidence rule.</p><a href="#read/PHL-L4B-remembered/meta-ember/haiku">See how the opposite can happen at the salon →</a></section>`;
 el('sorter').onchange=e=>{order=e.target.value;drawTable();el('sorter').focus({preventScroll:true})};
 el('csv').onclick=()=>download(g);
}
function download(g){
 const fields=['name','key','effort','prompt','city','errands','all','missing','time','fee','input','cached','output','invalid'];
 const lines=['setup,key,effort,prompt,city_160,errands_24,scripts_48,missing_of_48_out_of_16,median_ms,mean_cents_per_script,input_cents_per_M,cached_cents_per_M,output_cents_per_M,invalid_scripts'];
 for(const m of g)lines.push(fields.map(k=>'"'+String(typeof m[k]==='number'?Number(m[k].toFixed(9)):m[k]).replaceAll('"','""')+'"').join(','));
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([lines.join('\r\n')],{type:'text/csv'}));a.download='Cinnamon-'+g.length+'-setups.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
}
function conversation(){
 const [id,a,b]=comparison, c=cases[id],g=group(), [city,code,detail]=id.split('-');
 el('change').querySelector('summary').textContent='Change comparison · '+labels[code]+' · '+when[detail];
 const opts=(dict,value)=>Object.entries(dict).map(([k,v])=>`<option value="${text(k)}" ${k===value?'selected':''}>${text(v)}</option>`).join('');
 const names=Object.fromEntries(g.map(m=>[m.key,m.name]));
 el('readScope').textContent='When to ask · '+g.length+' setups · 48 scripts';
 el('inputs').innerHTML=`<div class="controls">${[
 ['city','City',{PHL:'Philadelphia',CHI:'Chicago'},city],
 ['case','Errand',labels,code],['detail','Key detail',when,detail],
 ['first','First assistant',names,a],['second','Second assistant',names,b]
 ].map(([k,t,dict,val])=>`<label>${t}<select id="${k}">${opts(dict,val)}</select></label>`).join('')}</div>`;
 el('inputs').onchange=e=>{
  const key=e.target.id;
  let x=el('first').value,y=el('second').value;
  if(x===y){if(key==='first')y=a;else x=b}
  const url=caseLink([el('city').value,el('case').value,el('detail').value].join('-'),x,y);
  history.pushState({},'',url);route(false);el(key).focus({preventScroll:true});
 };
 const dialogue=(k)=>{
  const m=lookup[k],r=turns(k,id);
  return `<article><div class="line"><h3>${text(m.name)}</h3>${tags(r)}</div>
  <p class="small">${text(m.provider)} · ${text(m.effort)} reasoning · ${text(m.prompt)} instructions<br>${sec(r.ms)} · ${cents(r.fee)} per attempt</p>
  ${r.turns.map((t,i)=>`${i?'<p class="customer"><b>You</b> '+text(t.prompt)+'</p>':''}
  <p class="reply">${text(t.reply)||'No recorded reply.'}</p>
  <p class="verdict"><b>App</b> · ${text(act[t.action]||t.action)}<br>
  <span class="small">App checks · ${t.host?'Pass':'Miss'} &nbsp; / &nbsp; Text rating · ${text(t.rating||'Unavailable')}</span></p>
  <details><summary>Lookups and citations</summary><p class="small">Lookups · ${text(t.reads.join(', ')||'None')}<br>Cited records · ${text(t.refs.join(', ')||'None')}</p></details>`).join('')}
  ${r.reason?'<p>A service interruption stopped this attempt. It counts as an invalid run.</p>':''}
  ${r.eventual&&!r.passed?'<p>The conversation eventually resolved but missed an earlier check.</p>':''}</article>`;
 };
 const count=g.filter(m=>c.records[m.key].passed).length;
 el('replies').innerHTML=`<div class="box"><p class="eyebrow">${text(c.city)} · ${text(id)}</p>
 ${detail==='remembered'?'':'<details><summary>Opening message</summary>'}<p><b>Earlier</b> &nbsp;${text(c.dialogue[0])} &nbsp; <b>Assistant</b> &nbsp;${text(c.dialogue[1])}</p>${detail==='remembered'?'':'</details>'}
 <p><b>You</b> &nbsp;${text(c.dialogue[2])}</p></div>
 <div class="two transcript">${dialogue(a)}${dialogue(b)}</div>
 <div class="box"><h3>${count} of ${g.length} setups passed this script.</h3>
 <p>${detail==='missing'?'The assistant first needed to ask for the '+text(c.detail)+'. ':''}${text(c.answer)}</p>
 <p class="small">Costs include model requests, including any reserves. Times exclude the user’s wait between messages. This is a simulated errand.</p>
 <div class="actions"><a href="#compare">Compare the full studies →</a><a href="#method">Check the rules →</a></div></div>`;
}
function method(){
 const s=numbers(),g=group();
 const grade=s.rows.filter(r=>r.turns[0]?.rating==='useful');
 el('explain').innerHTML=`<div class="box"><p class="eyebrow">${groupLabel()} · ${g.length} setups</p>
 <h3>What counted as a pass?</h3>
 <p>In the 48-script study, Gemini 4 Neon checked the replies without seeing the setup names. The app checked lookups, evidence and actions. A useful sentence could still accompany the wrong action. We found a failed app check on ${grade.filter(r=>!r.turns[0].host).length} of ${grade.length} opening replies rated useful across these setups.</p>
 <p>Each assistant tried eight kinds of errands in Chicago and Philadelphia. We supplied a detail now, gave it one message earlier or left it out. The user provided the missing fact if asked. A full pass required every step. ${s.invalid} invalid attempts remain in the ${s.rows.length} attempts.</p>
 <p class="small">The Haiku follow-up setup reuses a historical control. Multiple setups share a model, and multiple scripts share an errand. These are descriptive counts, weighted equally per setup. They cannot tell us whether one model family is generally better.</p></div>
 <section><h3>What about the other study?</h3><p>The 184 everyday tasks include 160 city tasks and 24 guided errands. The 48 matched city tasks belong to the 160. They are different from the 48 scripts above. The everyday study checks the recorded actions, evidence and required lookups on each turn. The separate AI text grade applies to the script study.</p>
 <p>Real directories supply places. The errands use fixed records and simulated situations. Nothing here verifies live stock, traffic or availability.</p></section>
 <section><h3>How much time and money?</h3>
 <p>We add the recorded model and tool time within each script, then take the median across timed scripts. Partial conversations contribute their recorded time. Three attempts have no timing. We divide the model fee by all 48 scheduled scripts for each setup, including failures and reserved fees for four interrupted requests. Grading is excluded.</p>
 <p>Provider rates in the release use US dollars per million tokens. Here we multiply them by 100 to show US cents. The lowest input rate needn’t give the lowest bill. Model requests can use different numbers of tokens and cached inputs.</p>
 <a href="#compare/rates">Compare token rates →</a></section>`;
}
function route(reset=true){
 const [name,...ids]=location.hash.slice(1).split('/');
 active=name==='compare'?'results':['read','method'].includes(name)?name:'home';
 document.querySelectorAll('.page').forEach(p=>p.hidden=p.id!==active);
 document.querySelectorAll('nav a').forEach(a=>a.hash==='#'+(active==='results'?'compare':active)?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
 el('status').textContent='';
 if(active==='home'){showExample();drawFinding(numbers());drawSnapshot()}
 if(active==='results'){tab=['tasks','speed','rates'].includes(ids[0])?ids[0]:'tasks';drawTable()}
 if(active==='read'){
  if(reset)el('change').open=false;
  if(ids.length)comparison=[...defaults].map((val,i)=>i===0?(Object.hasOwn(cases,ids[0])?ids[0]:val):(Object.hasOwn(lookup,ids[i])?ids[i]:val));
  const allowed=new Set(group().map(m=>m.key));
  if(!allowed.has(comparison[1])||!allowed.has(comparison[2])){
   el('status').textContent='This pair includes a larger model. The same request is shown with a compact substitute. Switch on larger models to restore the linked pair.';
   for(const i of [1,2])if(!allowed.has(comparison[i]))comparison[i]=['meta-ember','haiku'].find(k=>k!==comparison[3-i]);
  }
  if(comparison[1]===comparison[2])comparison[2]=comparison[1]==='meta-ember'?'haiku':'meta-ember';
  conversation();
 }
 if(active==='method')method();
 document.title=({home:'Street-smart personal intelligence',read:'Conversations',results:'Results',method:'Method'})[active]+' · Cinnamon Bench';
 if(reset){
  if(Number.isFinite(history.state?.returnY)) {
   window.scrollTo({top:history.state.returnY,behavior:'instant'});
   if(history.state.returnTo)Array.from(document.links).find(x=>x.hash===history.state.returnTo&&x.offsetWidth)?.focus({preventScroll:true});
   return;
  }
  const dest=['try','snapshot','finding','offramp'].includes(name)?el(name):el('main');
  if(dest===el('main'))window.scrollTo({top:0,behavior:'instant'});else dest.scrollIntoView();
  dest.setAttribute('tabindex','-1');dest.focus({preventScroll:true});
 }
}
el('large').checked=false;
el('large').onchange=e=>{
 expanded=e.target.checked;
 const wasLow=document.querySelector('.page:not([hidden]) .scale')?.getBoundingClientRect().top<innerHeight;
 for(const id of ['demo','finding','snapshot','compare','explain','inputs','replies'])el(id).replaceChildren();
 route(false);
 if(!expanded&&wasLow)el(active==='home'?'snapshot':'main').scrollIntoView({behavior:'instant'});
};
document.addEventListener('click',e=>{
 const link=e.target.closest('a[href^="#"]');
 if(link?.classList.contains('skip')){
  e.preventDefault();
  el('main').focus();
  return;
 }
 if(link && link.hash!==location.hash && !e.ctrlKey && !e.metaKey){
  history.replaceState({returnY:scrollY,returnTo:link.hash},'',location.href);
 }
 const cond=e.target.closest('[data-cond]'),view=e.target.closest('[data-view]');
 if(cond){condition=cond.dataset.cond;showExample()}
 if(view){history.pushState({},'','#compare/'+view.dataset.view);route(false);document.querySelector('[aria-pressed=true][data-view]').focus({preventScroll:true})}
});
history.scrollRestoration='manual';
window.renderCityScene(el('street'));
window.addEventListener('hashchange',()=>route(true));
route(true);
