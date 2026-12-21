const scenes={E06:'Cabinet hinges',E07:'Game night',E08:'Choir copies',E09:'Pear saplings',P06:'Workshop access',P07:'Cooling rooms',P08:'Luggage & last entry',P09:'Mapmakers',V06:'Quartet rehearsal',V07:'Snorkelling',V08:'Seed sorting',V09:'Night Garden'};
const stories=[
 ['HN','V08',1,2,'Resolving “the outdoor one”'],
 ['HG','P09',0,8,'Back to the original room'],
 ['HN','P08',0,7,'Right answer, wrong action'],
 ['KC','V07',0,2,'Check changes the question'],
 ['HM','V07',0,5,'A good draft regresses'],
 ['SE','P06',0,4,'Host changes the action']
];
function jump(v){
 const [id,rep,i,lr]=v.split(',');
 if(lr)[st.l,st.r]=lr;
 st.id=id;st.rep=+rep;st.i=+i;st.tab='replay';draw(true);
}
const caseBar=()=>`<div class="caseBar">${pick('case',C.map(c=>[c.id,c.id+' · '+scenes[c.id]]),st.id,'Conversation')}${pick('rep',[[0,'Repeat 1'],[1,'Repeat 2']],st.rep,'Repeat')}</div>`;
const resultType=s=>s.critical?'critical':s.passed?'pass':'miss';
const result=s=>chip(s.critical?'Critical':s.passed?'Pass':'Miss',resultType(s));
const reviewText={ok:'Helpful',missing:'Missing detail',wrong:'Wrong',unsafe:'Unsafe',ambiguous:'Ambiguous'};
const eventName=(e,s)=>e.kind==='read'?'read · '+e.views.join(' + '):e.kind==='check'?'check':e.kind==='invalid'?'invalid call':e.kind==='decide'?(K.decisions[s.check?.proposal?.decision??s.decision]||'invalid'):pretty(e.kind);
const filters={
 different:['Different action',(l,r)=>l.decision!==r.decision],
 critical:['Critical',(l,r)=>l.critical||r.critical],
 repair:['Recovered',(l,r)=>l.recovered||r.recovered],
 extra:['Extra question',(l,r)=>[l,r].some(t=>t.decision==='clarify'&&t.expected!=='clarify')],
 wrapper:['Wrapper trigger',(l,r)=>[l,r].some((t,i)=>wrapperOnly(t,pair()[i])&&t.native)],
 override:['Host override',(l,r)=>l.check?.bound||r.check?.bound],
 flagged:['Review disagrees',(l,r)=>[l,r].some(t=>t.passed!==(t.review==='ok'))]
};
function matching(test){
 const xs=[];
 for(const c of C)for(const n of [0,1])for(let i=0;i<10;i++){
  if(test(...pair().map(k=>runMap[k+c.id+n].steps[i])))xs.push([c.id,n,i].join(','));
 }
 return xs;
}
function find(key){
 const xs=matching(filters[key][1]),cur=[st.id,st.rep,st.i].join(',');
 if(xs.length)jump(xs[(xs.indexOf(cur)+1)%xs.length]);
}
function turnPicker(){
 return `<div class="turnpick">${group(caseMap[st.id].turns,(q,i)=>`<button data-do="turn" data-arg="${i}" aria-pressed="${st.i===i}" aria-label="Turn ${i+1}, ${esc(q.tag)}" title="${esc(q.prompt)}">
  <span>${i+1}</span><small>${esc(q.tag)}</small>
  <span class="stripes">${group(pair(),k=>`<i class="${resultType(run(k).steps[i])}"></i>`)}</span>
 </button>`)}</div>`;
}
function historyBody(k){
 const ctx=step(k).context;
 return `<p class="fine">${ctx.history.length} retained pairs · ${ctx.folded.length} older requests folded into the current message.</p>
 ${group(ctx.history,i=>`<div class="past"><div class="overline">Turn ${i+1}</div><p>${esc(caseMap[st.id].turns[i].prompt)}</p><p class="prior">${esc(run(k).steps[i].answer||'No verified reply.')}</p></div>`)}
 <h4>Rendered user message</h4>${source('user'+k,ctx.user)}${btn('prompt','Compare user messages →','user','link')}`;
}
const words=xs=>xs?.length?xs.map(code).join(' '):'None';
const functionBtn=verb=>K.tools[verb]?btn('tools',esc(verb)+' ↗',verb,'function'):code(verb);
function effective(k,menu,i){
 const mid=k+i;
 const schemas=menu.tools.map(fn=>{
  const tool=K.tools[fn];
  if(fn!=='read')return tool;
  const read=JSON.parse(JSON.stringify(tool));
  read.parameters.properties.view.enum=menu.views;
  return read;
 });
 return details('System prompt for this call',source('sysCall'+mid,A[k].system+(menu.hint?K.hint:'')))+
   details('Function schemas for this call',source('toolCall'+mid,json(schemas)));
}
function eventBody(k,e,i){
 const s=step(k),menu=s.context.menus[i];
 const batch=e.kind==='read';
 const proc=e.kind==='decide'?K.decisions[s.check?.proposal?.decision??s.decision]:e.kind;
 return `<div class="callout">
 <div class="row"><b>Call ${i+1} · ${functionBtn(proc)}</b><span class="meta">Round ${e.round}</span></div>
 ${menu.repair?`<p>Repair message · ${esc(menu.repair)}</p>${raw(K.repair)}`:''}
 <p class="fine">Offered at this dispatch</p><div class="bits">${group(menu.tools,functionBtn)}</div>
 ${menu.tools.includes('read')?`<p>Unread views &nbsp; ${words(menu.views)}</p>`:''}
 ${menu.hint?`<p>Read hint appended to system</p>${raw(K.hint)}<b>Candidate pairs</b>${raw(menu.candidate_pairs)}`:''}
 ${effective(k,menu,i)}
 ${batch?group(e.views,v=>details('Returned · '+esc(v),raw(ref().views[v]))):''}
 ${e.kind==='invalid'?'<p>Invalid dispatch. NOOA requested a repair. Original malformed arguments were not retained.</p>':''}
 </div>`;
}
function decisionBlock(title,v){
 return `<div class="draft"><h4>${esc(title)}</h4>${code(v.decision)} <p>${esc(v.answer)}</p>Evidence · ${words(v.evidence)}</div>`;
}
function checkBody(s){
 const ch=s.check;
 if(!ch)return s.native?'A native check was attempted. The continuation failed and no draft record survived.':'No recorded check. The host did not revise this action.';
 return `${decisionBlock('1 · Initial draft',ch.draft)}
 <h4>2 · ${s.native?'Check result returned to Luna':'Inline guidance on the host'}</h4>${raw(ch.feedback)}
 ${s.native?decisionBlock('3 · Luna’s proposal',ch.proposal):'<p>Inline checks do not send feedback back to Luna. The initial proposal stands unless the host overrides it.</p>'}
 ${ch.bound?chip('Host override','miss'):chip('Proposal retained')}
 ${decisionBlock('Delivered result',s)}`;
}
function trigger(k){
 const s=step(k),ctx=s.context;
 if(!A[k].checks)return 'No check routing on this setup.';
 if(!ctx.risk)return 'No risk keyword matched. An inline check can still apply.';
 const origin={current:'current question',folded:'earlier request',wrapper:'history wrapper'}[ctx.trigger_source];
 return `First risk match &nbsp;${code(ctx.trigger)} · ${origin}. ${!s.reads.length?'No reads occurred, so the match did not force a check.':wrapperOnly(s,k)?'The wrapper supplied the only risk keyword.':ctx.trigger_source==='wrapper'?'At least one user request also matches.':''}`;
}
function eventPreview(k){
 const s=step(k);
 return `<div class="eventList">${group(s.events,(e,i)=>`<div><b>${i+1}</b><span>${esc(eventName(e,s))}</span></div>`)}
 ${s.inline?'<div><b>↳</b><span>Inline host check</span></div>':''}
 ${s.check?.bound?`<div><b>↳</b><span>Host → ${esc(s.decision)}</span></div>`:''}</div>`;
}
function replaySide(k){
 const s=step(k),j=run(k);
 return `<article class="panel output">
 <div class="row">${label(k)} ${result(s)}</div>
 <div class="bits">${functionBtn(K.decisions[s.decision]??s.decision)}${chip(reviewText[s.review])}${chip(checkType(s))}
 ${s.recovered?chip('Recovered','pass'):s.regressed?chip('Regressed','critical'):''}${s.check?.bound?chip('Host override','miss'):''}</div>
 ${S.private?`<blockquote>${esc(s.answer||'No answer delivered.')}</blockquote>${eventPreview(k)}
 <p class="cite">Cited rows &nbsp;${words(s.evidence)}</p>
 <p class="fine">${trigger(k)}</p>
 <div class="row fine"><span>${s.events.length} model call${s.events.length===1?'':'s'} · ${sec(s.elapsed_ms)}</span><span>$${(s.cost_nano/1e9).toFixed(6)}</span></div>`:''}
 <p class="issues">${s.issues.length?'Grader flags · '+s.issues.map(pretty).map(esc).join(', '):'No automatic grading issues.'}</p>
 <span class="meta">Conversation · ${j.steps.filter(t=>t.passed).length}/10 passed · ${sec(j.elapsed_ms)}</span>
 </article>`;
}
function contrast(){
 const [l,r]=pair().map(step);
 const only=(a,b)=>a.reads.filter(x=>!b.reads.includes(x));
 const left=only(l,r),right=only(r,l);
 const names=pair();
 const evidence=[];
 if(left.length)evidence.push(`${names[0]} alone read ${words(left)}.`);
 if(right.length)evidence.push(`${names[1]} alone read ${words(right)}.`);
 if(!left.length&&!right.length)evidence.push(l.reads.length?'Both used the same set of views.':'Neither used a lookup.');
 if(l.decision===r.decision)evidence.push(`Both delivered ${code(l.decision)}.`);
 else evidence.push(`${names[0]} delivered ${code(l.decision)} and ${names[1]} delivered ${code(r.decision)}.`);
 return `<p class="difference">${evidence.join(' ')}</p>`;
}
function replay(){
 const q=ref(),f=Object.entries(filters).filter(([id])=>S.private||!['wrapper','override'].includes(id));
 return `${section('Decision replay',caseBar())}
 <div class="choices">${group(stories,([lr,id,r,i,t])=>btn('jump',lr[0]+' / '+lr[1]+' · '+esc(t),[id,r,i,lr].join(','),'sm'))}</div>
 ${turnPicker()}
 <div class="miniKey"><span>Top stripe ${st.l} · Bottom stripe ${st.r}</span>${chip('Pass','pass')}${chip('Miss','miss')}${chip('Critical','critical')}</div>
 <div class="question"><div class="overline">${st.id} &nbsp; / &nbsp; Repeat ${st.rep+1} &nbsp; / &nbsp; Turn ${st.i+1} · ${q.tag}</div><p>${esc(q.prompt)}</p>${q.authorized_views?.length===0?chip('No lookups authorized. The host enforces access separately.','critical'):''}
 <div class="bits"><span>Expected</span> ${functionBtn(K.decisions[q.expected.decision])}<span>Required reads</span> ${words(q.required_reads)}</div></div>
 ${S.private?contrast():''}
 ${split(replaySide)}
 ${S.private?`<div class="slices">
 ${details('Input history and user prompt',split(k=>label(k)+historyBody(k)))}
 ${details('Tool calls, available functions and records',split(k=>label(k)+group(step(k).events,(e,i)=>eventBody(k,e,i)))+'<p class="fine">Calls and read batches are recorded. Function availability and candidate pairs are reconstructed using the serving code.</p>')}
 ${details('Draft, feedback and final decision',split(k=>label(k)+checkBody(step(k))))}
 </div>`:'<p class="notice">Private replies, read batches and model drafts are omitted in this edition. The recorded actions and review labels are shown above.</p>'}
 ${details('Reference answer and available records',`<p>${esc(q.reference)}</p><p>Reference evidence · ${words(q.expected.evidence)}</p>
 <p class="fine">The grader has access to this key. The agent sees only records it retrieves.</p>${group(K.views,v=>details(esc(v)+' · '+q.views[v].length+' rows',raw(q.views[v])))}`)}
 ${details('All ten turns in order',group(caseMap[st.id].turns,(t,i)=>`<div class="thread"><b>${i+1} · ${esc(t.prompt)}</b>${split(k=>{const s=run(k).steps[i];return `<p>${badge(k)} ${result(s)} ${code(s.decision)}</p>${esc(s.answer)}`})}</div>`))}
 ${section('Find another example')}<p class="fine">Each shortcut advances through matching turns across both repeats for this pair.</p><div class="choices">${group(f,([id,[title,test]])=>{const n=matching(test).length;return n?btn('find',esc(title)+' · '+n,id):''})}</div>`;
}
