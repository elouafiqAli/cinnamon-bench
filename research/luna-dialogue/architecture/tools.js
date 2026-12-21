const verbs=Object.fromEntries(Object.entries(K.decisions).map(([k,v])=>[v,k]));
const toolLabel=key=>key==='read'?'Inspect current records':key==='check'?'Check a proposed answer':pretty(verbs[key]);
const viewHint={search:'Directory, hours, features and identity',trip:'Routes, travel time and distances',availability:'Current stock, slots, prices and terms',my_reservations:'The user’s existing bookings'};
const toolUsed=(k,t,name)=>name==='read'?t.reads?.length>0:name==='check'?t.native:t.decision===verbs[name];
const exampleFor=(k,p)=>runs.filter(r=>r.arm===k).map(r=>[r,r.steps.findIndex(p)]).find(([,n])=>n>=0);
const jumpLink=(r,i,txt)=>btn('jump',esc(txt||`${r.case_id} · repeat ${r.repeat+1} · turn ${i+1} →`),[r.case_id,r.repeat,i].join(','),'link');
function tools(){
 const name=st.tool,tool=K.tools[name],term=has(verbs,name);
 const usage=k=>{
  const allowed=name!=='check'||A[k].checks;
  const used=s=>toolUsed(k,s,name);
  const hits=exampleFor(k,used);
  const count=modelSteps(k).filter(used).length;
  const view=name==='read'?'Turns with a read':term?'Delivered decisions':'Native checks';
  return `<article class="panel">
   ${label(k)}
   <p><strong>${!allowed?'Not available':term?'Terminal function':name==='read'?'One function · four views':'Available after a qualifying read'}</strong></p>
   <div class="row"><span>${esc(view)}</span><b>${!S.private&&name==='read'?'—':count+' / 240'}</b></div>
   ${name==='check'?`<p>${M[k].inline} inline host checks · ${S.debrief[k].checks.bound} host overrides across both check paths.</p>`:''}
   ${name==='read'&&S.private?`<ul class="counts">${group(K.views,v=>`<li>${code(v)} <strong>${modelSteps(k).filter(s=>s.reads.includes(v)).length}</strong></li>`)}</ul>`:''}
   ${hits?jumpLink(...hits):''}</article>`;
 };
 return `${section('Tool library',link('replay','Inspect a recorded turn'))}
 <p class="intro">One read function exposes four views. Seven final functions encode the decision. Only checked setups add a draft check. Select a function to compare its use.</p>
 <div class="toolgrid">
  <nav aria-label="Tool schemas">${group(['read','check',...K.terminals],(key,i)=>`${i===2?'<div class="overline">Terminal functions</div>':''}<button data-do="tool" data-arg="${key}" aria-pressed="${key===name}">${ico(i===0?'read':i===1?'check':'final',16)}<span>${key}</span></button>`)}</nav>
  <div>
    <article class="panel schema"><div class="row"><h3>${code(name)}</h3>${chip(toolLabel(name))}</div><p>${esc(tool.description)}</p>
    ${term?`<p>NOOA records ${code(verbs[name])}. ${tool.parameters.required.includes('evidence')?'Cite current evidence.':'This action takes no citations.'}</p>`:''}
    ${name==='read'?`<div class="viewList">${group(K.views,v=>`<div>${code(v)}<span>${esc(viewHint[v])}</span></div>`)}</div>`:''}
    ${name==='check'?'<p>Native feedback goes back to Luna. An inline check runs on the host and never sends its guidance back to the model.</p>':''}
    <div class="bits">${group(tool.parameters.required,f=>code(f+' · '+tool.parameters.properties[f].type))}</div>
    ${details('Exact function schema',source('wire',json(tool)))} </article>
    ${split(usage)}
  </div>
 </div>
 ${section('When the menu changes')}
 ${align([
  ['First dispatch',()=> 'Read or choose one of seven terminal functions.'],
  ['After a read',k=>A[k].checks?'If the request matches the risk pattern, only unread views and check remain available. Otherwise terminal functions remain available.':'Unread views and terminal functions remain available.'],
  ['After a native check',k=>A[k].checks?'Choose one of the seven terminal functions. No more reads.':'No native check.'],
  ['Direct decisions',k=>A[k].checks?'After valid reads the host also checks recommendations, unavailable results, review and management actions inline.':'A direct decision goes through standard NOOA validation.'],
  ['Host enforcement',k=>A[k].checks?'A host rule can replace a proposal. The agent may still return a wrong action.':'No additional check-based replacement.']
 ])}
 ${details('Trigger, repair and override rules',`<p>The adapter scans the rendered user message case-insensitively after a valid read. The wrapper for older requests includes the word “order”, which also matches the rule.</p>${raw(K.risk_pattern)}
 <p>A malformed call can trigger a repair, which changes the context used to choose tools. Check the event sequence in Decision replay, including the reconstructed offers.</p>${raw(K.repair)}
 <p>A check can warn about missing citations, execution claims, a booking’s status or an uncertified amount. A supported single-turn price quote may supply a verified result. The host preserves refusals, can replace unsafe prose with an unknown answer, can redirect a cancelled booking and can suppress unsupported management. A narrow set of negative answer patterns also changes a positive action to unavailable.</p><p>Warnings alone do not guarantee a correction. Required reads and exact proof sets are graded after delivery.</p>`)}
 <p class="fine">Schemas are extracted from the serving adapter. Read arguments narrow as views are consumed. Counts for terminal functions reflect the delivered action after enforcement.</p>`;
}
