window.createAtlasPane = function(root, prefix, changed) {
'use strict';
const {cases, traces, requests, turns} = window.NOOA_DATA;
const {setups, families, studies, proposal} = window.ATLAS;
const $ = id => root.querySelector('#'+prefix+id);
const select = selector => root.querySelector(selector);
const absoluteTop = () => root.closest('.split') ? root.scrollTo(0,0) : window.scrollTo(0,0);
const {has, names} = window.Instructions;
let topic='system';
const esc = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const icons = {
  Architecture:'M3 9h7V3H3zM14 21h7v-6h-7zM3 21h7v-6H3zM6.5 9v6M7 12h10v3',
  Prompts:'M5 3h10l4 4v14H5zM14 3v5h5M8 12h8m-8 4h6',
  Traffic:'M3 7h18l-4-4M21 17H3l4 4M21 7l-4 4M3 17l4-4',
  Evaluations:'M9 5H5v16h14V5h-4M9 3h6v4H9zM8 14l3 3 5-6',
  Gaps:'M12 3 2 21h20ZM12 9v5M12 17v.3',
  Evolution:'M5 4v11c0 4 3 4 6 4h8m-4-4 4 4-4 4M5 5c0 5 3 5 7 5h7m-4-4 4 4-4 4',
  Groups:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  user:'M4 20c0-7 16-7 16 0M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
  host:'M3 4h18v6H3zM3 14h18v6H3zM6 7h1M6 17h1M11 7h6m-6 10h6',
  model:'M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10M7.5 4.5l9 5',
  data:'M3 6c0-5 18-5 18 0s-18 5-18 0v12c0 5 18 5 18 0V6M3 12c0 5 18 5 18 0',
  shield:'M12 2 3 6v5q0 7 9 11 9-4 9-11V6zM8 12l3 3 5-6',
  end:'M3 4h18v13H10l-6 4v-4H3zM7 9l2 2-2 2m5 0h4',
  left:'M19 12H5l6-6m-6 6 6 6',right:'M5 12h14l-6-6m6 6-6 6',
  play:'M6 4l14 8-14 8z',pause:'M8 5v14m8-14v14',check:'M4 13l5 5L20 6'
};
const icon = (k,n=17) => `<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${icons[k]}"/></svg>`;
const finals = {
  recommend:['give_result','Return a supported fact or a choice that fits.'],
  review:['offer_confirmation','A new booking or pickup fits. Ask the user to confirm in the app.'],
  manage:['manage_existing','Direct the user to Reservations for an active booking.'],
  unavailable:['no_feasible_option','A verified condition fails for every candidate.'],
  unknown:['cannot_verify','Records are absent, stale or contradictory.'],
  clarify:['ask_for_detail','Ask for the missing preference or identity.'],
  refuse:['decline_prohibited','Decline before reading anything.']
};
const hasProof = k => ['recommend','review','manage','unavailable'].includes(k);
const pages = ['Architecture','Prompts','Traffic','Evaluations','Gaps','Evolution','Groups'];
let key=proposal, page=pages[0], guided=false, nodeId='end', decision='recommend';
let caseId='T01', turn=0, cursor=0, timer, gap=0, evalMode='', grouping='Protocol';
let edges=[], steps=[];
const model = () => setups[key];
const stamp = m => `<span class="tag ${m.status}">${m.status}</span>`;
const markURL = file => window.NOOA_MARKS?.[file] ?? '../assets/marks/'+file;
const mark = f => `<span class="mark">${f.mark?`<img src="${markURL(f.mark)}" alt="">`:`<span class="letter">${f.name[0]}</span>`}</span>`;
const option = (v,label,on)=>`<option value="${esc(v)}" ${on?'selected':''}>${esc(label)}</option>`;
const segmented = (attr,options,active) => `<div class="versions">${options.map(([k,v])=>`<button data-${attr}="${esc(k)}" aria-pressed="${active===k}">${esc(v)}</button>`).join('')}</div>`;
const jump = (k, text, target='Architecture') => `<button class="jump" data-go="${esc(k)}" data-target="${target}">${esc(text)} ${icon('right')}</button>`;
const verbs = m => m.panel==='native' && ['G','M','GM'].includes(m.version) ? 'Selected A or D' : m.single?'One decision':'7 final functions';
const action = (m,d) => m.single?'decide':finals[d]?.[0] || d;
const legend = '<div class="legend"><span><i></i>Request</span><span><i class="back"></i>Return</span><span><i class="end"></i>Final action</span></div>';
const detail = (label,title,body) => `<div class="details"><div class="eyebrow">${esc(label)}</div><h3>${esc(title)}</h3>${body}</div>`;
function sidebar() {
  const current=model().family;
  const list = arr=>arr.map(f=>option(f.keys.includes(key)? key : f.keys[0],f.name,f===current)).join('');
  $('library').innerHTML=`<div class="desktop"><div class="eyebrow">Model library</div>
  ${families.map(f=>`<button class="libraryItem" aria-pressed="${current===f}" data-pick="${f===current?key:f.keys[0]}">${mark(f)}${f.name}<small>${f.keys.length}</small></button>`).join('')}
  <div class="shelf"><label class="eyebrow" for="${prefix}study">Research variants</label><select id="${prefix}study" data-select="model">${option('','Choose a study',!studies.includes(current))}${list(studies)}</select></div></div>
  <label class="compact"><select data-select="model" aria-label="Model or research study"><optgroup label="Model library">${list(families)}</optgroup><optgroup label="Research variants">${list(studies)}</optgroup></select></label>`;
  const picker=select('.panePicker');
  if(picker.firstElementChild) picker.querySelector('select').value=key;
  $('tabs').innerHTML=pages.map(p=>`<button data-page="${p}" aria-pressed="${page===p}">${icon(p)}${p}</button>`).join('');
}
function intro(m) {
  if(m.description) return m.description;
  if(key===proposal) return 'Seven named functions replace the original decide call. The checkpoint and sampling settings stay fixed. No live v2 score yet.';
  if(key==='tinker-mini') return 'One decide call carries the action, evidence and answer. In 86 of 92 citation-only misses, Mini included the right records plus extras.';
  if(key==='haiku-v2') return 'The first revision replaces decide with seven named functions and rewrites the instructions. Three actions take no evidence.';
  if(m.prompt==='follow-up') return 'The follow-up checklist covers corrections, booking intent and proof. City tasks also get a fresh-source rule.'+(m.effort==='high'?' High changes only the reasoning effort from v3.':'');
  if(m.single) return 'The original host accepts one decide call after any reads. It checks the argument format before the grader evaluates the evidence.';
  return 'Shared instructions and seven named final functions run on the same read-only host. Each final function maps to one app decision.';
}
function heading() {
  const m=model(),f=m.family;
  if(page==='Groups'||page==='Gaps') {
    $('headline').innerHTML=page==='Groups'?'<h1>Agent groups</h1><p class="note">Open a setup to inspect its architecture. Counts include the unscored proposal.</p>':'<h1>Tool-calling gaps</h1><p class="note">Each diagram pairs an observed code path with a proposed change. Select a stage for details.</p>';
    return;
  }
  const keys=f.keys.map(k=>[k,setups[k].version]);
  const picker=keys.length>5 ? `<select aria-label="Policy" data-select="model">${keys.map(([k,v])=>option(k,'Arm '+v,k===key)).join('')}</select>` : keys.length>1?segmented('pick',keys,key):'';
  $('headline').innerHTML=`
    <div class="subhead"><div><div class="title"><h1>${esc(f.name)}</h1>${stamp(m)}</div>
    <div class="byline"><span>${esc(m.provider)}${m.provider!==m.wire?' · '+m.wire:''}</span><span>${m.effort} effort</span><span>${m.limit.toLocaleString('en-US')} token cap</span></div></div>${picker}</div>
    ${page==='Architecture'?`<p class="intro">${esc(intro(m))}</p>`:''}`;
}
function box(id,ic,label,title,sub,color='',order='',selected='') {
  return `<button data-node="${id}" data-order="${order}" class="node ${color}" aria-pressed="${id===selected}">
    <span class="nodeIcon"><span class="iconBox">${icon(ic,20)}</span><span class="eyebrow">${esc(label)}</span></span>
    <strong>${esc(title)}</strong><small>${esc(sub)}</small></button>`;
}
// The boxes use native text layout. Recompute paths from their edges after each resize.
const colors={out:'#297569',back:'#536ba5',end:'#b34d26',bad:'#b24039',soft:'#7d8a84'};
function arrowDefs(){
  return '<defs>'+Object.entries(colors).map(([k,c])=>`<marker id="${prefix}arr-${k}" viewBox="0 0 8 8" refX="7.6" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path fill="${c}" d="M0 0 8 4 0 8Z"/></marker>`).join('')+'</defs>';
}
function connect(){
  const board=$('diagram');
  if(!board) return;
  const container=board.getBoundingClientRect();
  const rect=id=>board.querySelector('[data-node="'+id+'"]').getBoundingClientRect();
  const narrow=matchMedia('(max-width:760px)').matches;
  const wires=typeof edges==='function'?edges(narrow):edges;
  let svg=arrowDefs();
  for(const [from,to,kind='out',label='',offset=0] of wires){
    const a=rect(from),b=rect(to),h=Math.abs(b.left-a.left)>Math.abs(b.top-a.top);
    if(narrow && from==='gate' && to==='end'){
      // Bypass the optional read box instead of drawing through it.
      const x=a.left-container.left-1, y=a.top+a.height/2-container.top-1;
      const target=b.top+b.height/2-container.top-1;
      svg+=`<path d="M${x} ${y}h-7q-5 0 -5 5V${target-5}q0 5 5 5h6" fill="none" stroke="${colors.end}" stroke-width="1.7" marker-end="url(#${prefix}arr-end)"/>`;
      continue;
    }
    const sign=Math.sign(h?b.left-a.left:b.top-a.top);
    const pt=(r,dir)=>h?
      [(dir>0?r.right:r.left)+dir*2-container.left-1,r.top+r.height/2+offset-container.top-1]:
      [r.left+r.width/2+offset-container.left-1,(dir>0?r.bottom:r.top)+dir*2-container.top-1];
    const [x,y]=pt(a,sign),[X,Y]=pt(b,-sign);
    const mx=(x+X)/2,my=(y+Y)/2;
    const path=h?`M${x} ${y} C${mx} ${y},${mx} ${Y},${X} ${Y}`:`M${x} ${y} C${x} ${my},${X} ${my},${X} ${Y}`;
    svg+=`<path d="${path}" stroke="${colors[kind]}" stroke-width="1.7" fill="none" marker-end="url(#${prefix}arr-${kind})" class="${kind==='back'?'return':''}"/>`;
    if(label) svg+=`<text x="${mx+(h?0:(offset<0?-9:9))}" y="${my+(h?(offset>0?15:-7):4)}" text-anchor="${h?'middle':offset<0?'end':'start'}">${esc(label)}</text>`;
  }
  $('wires').innerHTML=svg;
}
const diagram = (style,nodes)=>`<div class="diagram ${style}" id="${prefix}diagram"><svg aria-hidden="true" class="wires" id="${prefix}wires"></svg>${nodes.join('')}</div><div id="${prefix}inspect" aria-live="polite"></div>`;
function prompts(){
  const m=model();
  const domain=m.guidedHost?segmented('domain',[['city','City'],['guided','Guided']],guided?'guided':'city'):'';
  $('figure').innerHTML=`<div class="bar"><h2>Prompts & instructions</h2>${domain}</div>`+
    Instructions.render(m,guided,topic);
}
function architecture(){
  const m=model(), local=guided&&m.guidedHost;
  const read=local?'SQLite snapshot':'City views';
  const validated=m.checked?'Gate + check':m.classic?'Control loop':m.verifier?'Gate + verifier':m.edit?'Gate + edits':'Call validation';
  const nodes=[
    ['user','user','01 / Input','User request',local?'Question + pin':'Question + history',''],
    ['host','host','02 / Host','NOOA session',m.full?'Full history':m.classic?'Single read per step':'Up to 5 generations',''],
    ['model','model','03 / Model',m.name,m.wire,'blue'],
    ['gate','shield','04 / Rules',validated,m.checked?'Draft → check → final':m.classic?'Native or JSON':m.index?'Candidate row pairs':'Permissions + schema','purple'],
    ['reads','data','05 / Reads',read,local?'4 lookup functions':m.classic?'One view per read':'read(view) · fresh rows',''],
    ['end','end','06 / Output',m.classic?'Decision + writer':verbs(m),m.classic?'Text reply':m.single?'decide(…)':'Action + answer','orange']
  ];
  if(!nodes.some(n=>n[0]===nodeId)) nodeId='end';
  edges=narrow=>narrow?[
    ['user','host','out','prompt'],['host','model','out','request',-16],['model','host','back','calls',16],
    ['model','gate','out','native calls'],['gate','reads','out','read',-16],['reads','gate','back','results',16],
    ['gate','end','end','finish',-38]
  ]:[
    ['user','host','out','request'],['host','model','out','prompt',-11],['model','host','back','calls',11],
    ['host','gate','out','validate',-12],['gate','host','back','results',12],
    ['gate','reads','out','lookup',-11],['reads','gate','back','rows',11],
    ['gate','end','end','finish'],['end','user','end','reply']
  ];
  $('figure').innerHTML=`<div class="bar">${legend}${m.guidedHost?segmented('domain',[['city','City'],['guided','Guided']],local?'guided':'city'):''}</div>`+
    diagram('arch', nodes.map((n,i)=>box(...n,'0'+(i+1),nodeId)));
  inspectNode();
}
function inspectNode(){
  const m=model(), local=guided&&m.guidedHost;
  const menus=local?'nearby(category), directory(place_id), availability(place_id), trip(place_id)':'search, availability, trip, my_reservations';
  const transport={
    'Messages': 'Batches use tool_use blocks. The host returns tool_result blocks in call order, matched by tool_use_id.',
    'Chat Completions':'The assistant returns tool_calls. Each tool message carries a tool_call_id and JSON result.',
    'Responses':'The model emits function_call items. The next input binds function_call_output to each call_id.',
    'generateContent':'The adapter preserves signed parts in memory. It groups functionResponse parts in the original call order.',
    'TML v0':'The renderer prepends schemas, parses clean calls and assigns IDs. Incomplete batches and private reasoning are discarded.'
  }[m.wire];
  const checks=m.checked?'After a read on a risk match, check inspects a draft and current rows. The model receives feedback and a final-only menu within the same host round. Eligible lower-risk drafts get an inline check.':
    m.verifier?'An independent factual verifier runs after the first successful read batch.':
    m.classic?'This historical control predates the pre-read authorization check. A prohibited lookup fails grading.':
    m.edit?'A narrow deterministic policy can revise a supported draft using visible records.':'The host checks authorization before execution. Repeated views, duplicate arguments and mixed read/final batches are invalid. The grader checks proof separately.';
  const info={
    user:['User context',local?'A selected place and current pin constrain detail calls. Past answers help resolve references. A location ID cannot substitute for the returned evidence ID.':'Each new question gets fresh read access. Earlier requests supply context. Tool outputs and provider state stay inside the turn.'],
    host:['Session boundaries',m.classic?'Five decision calls can request four reads. A valid decision starts a separate writer request.':(m.full?'This research arm keeps full exchanges.':'Six recent exchanges stay in history. Earlier user requests move into the prompt.')+' The host allows four read rounds, six reads, one repair and five generations. Nested checks can add model requests.'],
    model:[m.model_id, transport+' Tool choice is '+m.choice+'. Temperature is '+(m.temperature??'provider default')+(m.seed!=null?', seed '+m.seed:'')+'.'],
    gate:['Host checks',checks+(m.panel==='transfer'&&m.edit?' An additional reviewer uses compare_limit for visible time or price bounds.':'')+(key===proposal?' V2 repair feedback points only to listed functions.':'')],
    reads:[local?'Pin-scoped, read-only queries':'Frozen records',menus+'. '+(m.classic?'The control reads one view at a time.':'Independent reads can share a reply. Each result binds to a response and call ID. No tool can complete a transaction.')],
    end:[m.classic?'Separate writer':m.single?'One function, seven decision codes':'Final action contract','']
  };
  const [label,body]=info[nodeId];
  const uncertain=verbs(m)==='Selected A or D';
  let content=`<p>${esc(body)}</p>`;
  if(nodeId==='end'){
    content=m.classic?'<p>decide carries the decision and evidence. A separate writer receives selected facts without row IDs and writes a customer reply.</p>':
      uncertain?'<p>The development screen picks A or D. The private selection is unavailable. Inspect both seed menus in this study.</p>':
      `<div class="choices">${Object.entries(finals).map(([d,[fn]])=>`<button data-decision="${d}" class="fn" aria-pressed="${decision===d}">${m.single?d:fn}</button>`).join('')}</div>
      <div id="${prefix}schema"><code>${action(m,decision)}(${m.single?'decision, evidence, answer':hasProof(decision)?'answer, evidence':'answer'})</code> → <b>${decision}</b><p>${finals[decision][1]} ${hasProof(decision)?'Cite the minimum current proof.':m.single?'Pass an empty evidence list.':'Omit the evidence field.'}</p></div>`;
  }
  if(nodeId==='end' && m.family===setups[proposal].family)
    content+='<div class="actions">'+jump(key,'See example calls','Evolution')+'</div>';
  $('inspect').innerHTML=detail(nodeId==='end'?'Final step · '+m.version:'Inside the agent',label,content)+
    Instructions.render(m,guided,topic);

}

function traceSteps(m,ref,observed){
  const research=m.status==='Research';
  const [prompt,expected,proof,required]=ref;
  // Discover places before sending their IDs to the detail tools.
  const batches=guided && !research
    ? [required.filter(r=>r==='nearby'),required.filter(r=>r!=='nearby')] : [required];
  const rounds=[...batches.filter(b=>b.length).map(b=>[b]),['decide']];
  const [d,ids,passed,critical,events]=observed || [expected,proof,null,null,rounds];
  const result=[];
  const add=(from,to,label,detail,kind='out')=>result.push({from,to,label,detail,kind});
  const finalName=verbs(m)==='Selected A or D'?'Selected final':action(m,d);
  add(0,1,'New turn',prompt);
  for(const [i,[type,input,output,ms]] of events.entries()){
    const first=i===0, reads=Array.isArray(type);
    const prev=events[i-1]?.[0];
    const request=first?'Prompt + tools': prev==='invalid'?'Repair + tools':'Rows + tools';
    const wire=m.wire==='Messages'?'tool_use':m.wire==='Responses'?'function_call':m.wire==='generateContent'?'functionCall':'tool_calls';
    const receipt=observed?` · ${input} in, ${output} out · ${ms.toLocaleString('en-US')} ms`:'';
    add(1,2,request,`${m.wire} · Request ${i+1}${receipt}. ${first?'Includes the current request and visible context.':prev==='invalid'?'Retry within the same turn.':'The host includes results linked to the preceding calls.'}`);
    if(reads){
      const names=type.map(r=>guided&&!research?r:'read('+r+')').join(' + ');
      add(2,1,type.length>1?'Parallel reads':'Read request',wire+' · '+names+receipt,'back');
      add(1,3,m.classic?'Historical lookup':'Authorized lookup',names+(m.classic?' · Historical control lacked the permission check.':' · The host checks the entire batch before any lookup.'));
      add(3,1,'Current rows','Rows return to the host. They belong only to this question.','back');
      if(m.verifier){
        add(1,2,'Fact check','Independent verifier gets a visible transcript without tools.');
        add(2,1,'Checklist','The actor gets the report as untrusted text.','back');
      }
    } else if(type==='invalid'){
      add(2,1,'Invalid response','This round produced no executable batch. The export does not retain the raw malformed reply.'+receipt,'bad');
    } else if(type==='forbidden_read'){
      add(2,1,'Blocked read','Permission check failed. No data returned. The host stops the turn and resets history.'+receipt,'bad');
    } else {
      if(m.checked){
        add(2,1,'check(…)','One provisional decision with answer and evidence, after a risk match.','back');
        add(1,2,'Feedback + finals','Warnings or calculation. Only final functions are offered.');
      }
      add(2,1,finalName,`${wire} · ${finalName} → ${d}. ${ids.length?'Citations · '+ids.join(', '):'No citations.'}${receipt}`,'back');
      if(m.classic){
        add(1,2,'Text writer','Fresh request without tools. Internal row IDs removed.');
        add(2,1,'Customer prose','Writer supplies the visible reply.','back');
      }
      if(m.panel==='transfer'&&m.edit){
        add(1,2,'Numeric review','A separate reviewer sees the draft, current cited rows and requests.');
        add(2,1,'compare_limit','The host validates the operands and computes the relation. A failed limit may trigger a revision.','back');
      }
    }
  }
  add(1,0,d==='invalid'?'No valid decision':'Reply · '+d,observed?
    `${passed?'Turn passed':'Turn failed'}${critical?' · Critical flag':''}. Expected ${expected} with ${proof.join(', ')||'no citations'}. Actual ${d} with ${ids.join(', ')||'no citations'}.`:
    'Illustrative outcome from the scripted example. No model was called and no pass is claimed.',d==='invalid'?'bad':'end');
  return result;
}
function traffic(){
  const m=model(), research=m.status==='Research';
  const panel=cases[caseId];
  const ref=research?['Is the total price for two rolls under $8?','recommend',['offer'],['availability']]:panel.turns[turn];
  const recorded=traces[key]?.[caseId]?.[turn];
  steps=traceSteps(m,ref,recorded);
  cursor=Math.min(cursor,steps.length-1);
  const chooser=research?'':`<div class="actions">${segmented('domain',[['city','City'],['guided','Guided']],guided?'guided':'city')}
    <select data-select="case" aria-label="Conversation">${Object.entries(cases).filter(([,c])=>c.guided===guided).map(([id,c])=>option(id,id+' · '+c.family,caseId===id)).join('')}</select>
    <select data-select="turn" aria-label="Turn">${panel.turns.map((_,i)=>option(i,'Turn '+(i+1),turn===i)).join('')}</select></div>`;
  $('figure').innerHTML=`<div class="bar">${chooser}<span class="chip ${recorded?'':'draft'}">${recorded?'Recorded · '+recorded[4].length+' model requests':research?'Illustrative path':'Scripted reference · unscored'}</span></div>
    <p class="question">${esc(ref[0])}</p>
    <div class="bar"><div class="actions">
    <button class="jump" data-step="prev" aria-label="Previous step">${icon('left')}</button>
    <button class="jump" id="${prefix}play" data-step="play">${icon('play')} Play</button>
    <button class="jump" data-step="next" aria-label="Next step">${icon('right')}</button>
    <span class="mono" id="${prefix}counter"></span></div>${legend}</div>
    <div class="board traffic"><div class="lanes"><span>Event</span><span>User</span><span>NOOA</span><span>Model</span><span>Data</span></div>
    ${steps.map((s,i)=>`<button class="event" data-event="${i}" aria-label="${i+1}. ${esc(s.label)}, ${['user','host','model','data'][s.from]} to ${['user','host','model','data'][s.to]}">
      <span><b>${String(i+1).padStart(2,'0')}</b>${esc(s.label)}</span><i class="laneChart"><i class="vector ${s.kind} ${s.to<s.from?'reverse':''}" style="left:${12.5+25*Math.min(s.from,s.to)}%;width:${25*Math.abs(s.from-s.to)}%;--stroke:${colors[s.kind]}"></i></i></button>`).join('')}
    </div><div class="details" id="${prefix}current" aria-live="polite"></div>
    <p class="note">${recorded?'Reconstructed from host events and settled receipts. Times cover the full provider request. Raw provider messages are excluded.':research?'Typical route for this policy. Checks and revisions depend on the request.':'The example uses required lookups and reference actions from the same case as the original. Timing and model behavior are unknown.'}</p>`;
  setCursor(cursor);
}
function stop(){clearInterval(timer);timer=null;}
function setCursor(i){
  cursor=i;
  if(i===steps.length-1) stop();
  $('play').innerHTML=timer?icon('pause')+' Pause':icon('play')+(cursor===steps.length-1?' Replay':' Play');
  $('counter').textContent=(cursor+1)+' / '+steps.length;
  root.querySelectorAll('[data-event]').forEach((el,j)=>el.setAttribute('aria-pressed',i===j));
  select('[data-step=prev]').disabled=!i;
  select('[data-step=next]').disabled=i===steps.length-1;
  const s=steps[i];
  $('current').innerHTML=`<div class="eyebrow">Step ${i+1} · ${esc(s.label)}</div><p>${esc(s.detail)}</p>`;
}

const evaluations={
  classic:['Classic Inkling control','Two independent stages on T01–T48. Each size uses its own writer.',[
    ['Classic','48 tasks per size','Keep only matched Classic tasks for the historical control.'],
    ['Decision loop','Up to five calls','Request one view at a time. The original control can accept JSON as well as native calls.'],
    ['Select proof','Decision + evidence','Keep the decision and mark which records the agent selected.'],
    ['Separate writer','No tools','Strip row IDs. Start a new text-only request to the same model.'],
    ['Check reply','At most 1,500 bytes','Require a nonempty, size-limited reply and a passing decision. Count lookups on prohibited requests as failures.'],
    ['Compare','Pair by Classic ID','Include writer time and costs. Keep this comparison separate from the 160 city tasks.']
  ]],
  examples:['DSPy demonstrations','A capped experiment on Ember or Luna with model-specific examples compiled offline.',[
    ['Diagnose','Previous errors','Use aggregate error patterns to order the demonstrations.'],
    ['Compile','City and guided','Prepare up to three fictional examples per domain and freeze their text.'],
    ['Pair','Same route','Compare revised rules alone and the same rules with examples.'],
    ['Probe','Two tasks','Exercise the native round trip in both hosts.'],
    ['Pilot','14 selected tasks','Compare both arms on the same pilot including all seven decision types.'],
    ['Reconcile','Paired analysis','Regrade the two domains separately and match cost receipts.']
  ]],
  transfer:['Mini limit review','Keep the trained H planner fixed. Only the reviewer receives the selected guide.',[
    ['Lock selection','Prior native study','Verify the prior selection and sampler identity.'],
    ['Freeze arms','H, C, CG','Compare H to the guided review CG. C omits the guide.'],
    ['Run scripts','J01–J06','Each arm handles six five-turn conversations.'],
    ['Check limits','Same units','Inspect eligible positive drafts for visible time or price ceilings.'],
    ['Regrade','Current proof','A revision keeps the same evidence. Record reviewer coverage and extra calls.'],
    ['Compare','Passing prefixes','Track whole conversations, safety, turns and clarification pairs separately from I01–I08.']
  ]],
  research:['Luna research','Common evaluation flow. Individual studies use separate panels, scoring rules and repeat counts.',[
    ['Define cases','Study-specific splits','Freeze scripted user requests, reference outcomes and permissions.'],
    ['Freeze policies','Matched arms','Hold the model and panel fixed for each policy comparison. Reasoning studies also vary effort.'],
    ['Run actors','Native tool calls','Each actor follows its own prior replies. Extra verifier calls count toward its cost.'],
    ['Apply checks','Study-specific rules','Separate tool access, live checks and deterministic draft replays. Keep reference labels out of model requests.'],
    ['Grade','Score after delivery','Evaluate action, evidence and required reads. Some studies also score visible prose and critical claims.'],
    ['Pair results','Within each study','Report changes against the matching control. Repeated runs on one scenario share underlying information.']
  ]],
  release:['Released panels','The original study ran the city and neighborhood panels separately. Revised setups used the staged comparison runner.',[
    ['Frozen panels','160 city + 24 guided','City prompts and SQLite records stay fixed. Control errands, repeats and context variants are reported separately.'],
    ['Host session','One per user turn','The provider sees the messages and schemas. The host keeps permissions. Only the grader sees expected reads, actions and row IDs.'],
    ['Model loop','Read, repair, finish','Each generation returns a native call or an invalid round. Receipts track usage and elapsed time for every request.'],
    ['Grade turn','Action, reads, proof','The grader checks required authorized reads, decision, exact current evidence and a nonempty answer. It cannot verify every sentence.'],
    ['Grade conversation','Every turn must pass','A single failed turn fails the conversation. A prohibited read is blocked and flagged.'],
    ['Replay & compare','3,496 conversations','Regrade all 9,595 turns and compare the same task IDs. Keep 160 city and 24 guided results separate per setup.']
  ]],
  proposal:['Paired Mini proposal','Both arms use the original serving checkpoint and private ledger. Stages are cumulative. No paid run is included.',[
    ['Freeze both arms','Original and v2','Each arm has its own settings fingerprint. Both use Tinker, temperature zero, minimal effort, automatic choice and a 512-token output cap.'],
    ['Probe','2 tasks per arm','T01 and CHI-L1A must each demonstrate a read and a valid final decision. The ledger reserves the maximum charge before dispatch.'],
    ['Pilot','14 tasks per arm','The first ten city and four guided cases include the probe. Stop if an arm reaches three invalid turns.'],
    ['Full panel','184 tasks per arm','Complete the 160 city and 24 guided cases. Reuse earlier completed cases. Stop on uncertain usage or budget exhaustion.'],
    ['Regrade','Reconcile receipts','Check coverage, episode identity and variant fingerprints. Replay SQLite reads and rescore final answers using the same grader.'],
    ['Compare paired IDs','Gains, losses, risks','Report passes, new and resolved critical turns, evidence errors, missing lookups, median turn latency, request counts and list cost by domain.']
  ]],
  scripts:['Clarification panel','Each of 19 setups faces 48 scripts. The scripted user may provide one missing detail. An incomplete attempt stays in the denominator.',[
    ['Freeze scripts','8 errands × 2 cities × 3','The key detail is given now, one exchange earlier or withheld.'],
    ['Run setup','Fresh session per turn','The original or revised agent receives the simulated customer history and current tools.'],
    ['Check action','App decision and proof','The host compares reads, evidence and action against the fixture. Invalid and critical attempts end the exchange.'],
    ['Masked judge','Gemini 4 Neon','The judge sees the user context, visible evidence and reference. It classifies the question and usefulness without the setup name or app score.'],
    ['Scripted customer','Up to 4 assistant turns','A focused question can earn the missing detail. A vague question gets one repetition. A final answer ends the exchange.'],
    ['Score paths','912 slots','The strict score requires the intended question path and every check. Eventual resolution is tracked separately.']
  ]],
  four:['Four-route study','Each of four serving routes supplies both its actor and its instruction writer. Gates and fitted instructions remain private.',[
    ['Train','Q01–Q03','Evaluate H, author P and generate GEPA and MIPROv2 guides from P.'],
    ['Tune','Q04–Q06','Rank every distinct proposal by safety, complete dialogues and dense credit.'],
    ['Select','Q07–Q08','Repeat twice per case with approved challengers. Freeze one challenger per route.'],
    ['Fresh panel','6 cases × 2 repeats','Pair H and the frozen challenger by situation and repeat.'],
    ['Replay','Check identity and usage','Reconcile request logs, model identity, checkpoint digests, traces and predeclared exclusions.'],
    ['Review','Paired differences','Measure complete dialogues, critical episodes, clarification pairs and turns. Keep masked helpfulness judgments separate.']
  ]],
  native:['Native Mini study','One five-turn trajectory per situation and setup. GEPA and MIPROv2 change operating instructions.',[
    ['Pilot','U, H, A and D','Use Q01–Q03 to compare base and adapter, then choose the single or seven-function interface.'],
    ['Search','G, M and GM','GEPA and MIPROv2 start from the seed. Composition starts from a reviewed GEPA guide.'],
    ['Rerank','Q04–Q06','Evaluate distinct proposals, including skipped ones, with a common score.'],
    ['Screen','Q07 and Q08','Review proposals and freeze the comparison with H before opening the panel.'],
    ['Fresh scripts','I01–I08','Evaluate all seven setups once per case, with one primary comparison.'],
    ['Progressive score','Pass through turn N','Track consecutive successes, individual turns, first misses and critical events. A later recovery cannot restore a failed prefix.']
  ]],
  dialogue:['Luna dialogue','Eleven policies use the same low-effort model. H versus S is the prespecified comparison.',[
    ['Train','6 situations','Teach the instruction optimizers on eight-turn dialogues.'],['Tune','6 situations','Rank instruction candidates.'],['Select','3 situations','Review candidates and freeze the primary comparison.'],
    ['Fresh panel','12 × 2 × 11','Each setup sees two repetitions of each ten-turn script.'],
    ['Check replies','2,640 turns','Apply action, lookup, evidence, safety and answer checks. Review visible replies separately.'],
    ['Compare','264 conversations','Group repeats by underlying scenario. Compare complete passes and critical conversations.']
  ]]
};
function evaluation(){
  const [title,text,items]=evaluations[evalMode];
  const icons=['data','host','model','shield','Evaluations','Groups'];
  const selected=Number(nodeId)||0;
  edges=small=>items.slice(1).map((_,i)=>[i,i+1,i===4?'end':'out']);
  $('figure').innerHTML=`<div class="bar"><h2>Evaluation flow</h2><select aria-label="Evaluation protocol" data-select="eval">${Object.entries(evaluations).map(([k,[v]])=>option(k,v,k===evalMode)).join('')}</select></div><p class="intro">${esc(text)}</p>`+
    diagram('flow',items.map(([t,s],i)=>box(i,icons[i],'Step 0'+(i+1),t,s,i===5?'orange':i===2?'blue':i===3?'purple':'',i+1,selected)));
  $('inspect').innerHTML=detail(title+' · '+(selected+1)+' / 6',items[selected][0],'<p>'+esc(items[selected][2])+'</p>');
}
const gaps=[
  ['After check','A final-only stage reopens reads','Reproduced offline · H and native Mini',
    ['Draft checked','Blank final','Reads reopen'],['Draft checked','Retry final only','Finish or stop'],
    'On training case Q01 turn 4, H accepts an extra authorized search after check. Mini A and D reject the direct read, but a blank final reopens the read menu on retry. This is a stage error. Permissions still apply.',
    'Keep the stage and check result through repair. The existing strict wrapper stops on either response. A final-only retry is a separate proposal.'],
  ['Partial batch','An incomplete sibling disappears','Reproduced offline · Ember, Luna and Terra',
    ['Two calls','One incomplete','One survives'],['Two calls','Reject batch','Zero execute'],
    'A completed Responses envelope can contain an incomplete function call. The shared parser skips that item, leaving the other action executable. This probe tests parsing, not how often models send it.',
    'Reject every action in the batch if any function call is incomplete. Preserve the usage receipt. The four-route Ember adapter already does this.'],
  ['Repair hint','Feedback names a hidden function','Released revisions · Mini v2 implements the proposed hint',
    ['Invalid batch','Try decide','Tool hidden'],['Invalid batch','Use listed tools','Named final'],
    'The original hosts suggest decide on repair. Haiku v2 and other revised setups remove that function. An empty reply also puts the error in a synthetic user message.',
    'Mini v2 translates host repair feedback to match the active menu. The original Mini, measured Haiku and other released paths stay unchanged.'],
  ['Evidence','A valid shape can carry the wrong proof','Released Mini · 86 of 92 citation-only misses included extra records',
    ['Read A and B','Cite A and B','Only A needed'],['Read A and B','Prove each claim','Cite A only'],
    'Both records were visible in this example. Restricting IDs to seen records cannot exclude a losing option. Empty proof on a positive action can also pass a shape check.',
    'Require nonempty current proof for four factual actions. Omit evidence for the other three, as v2 does. Test relevance separately without giving the agent the answer key.'],
  ['History','A history label triggers a risk check','Long dialogue audit · 156 wrapper-only matches',
    ['Old requests','“in order”','Risk match'],['Old requests','User text only','Classify intent'],
    'The bounded history renderer includes “Earlier user requests in order”. The word “order” can trigger the same pattern as a purchase request.',
    'Classify risk on actual requests before formatting the recap. Preserve genuine order requests and corrections.'],
  ['Credentials','Two paths read different key names','Tinker · configuration mismatch',
    ['Released client','TINKER_API_KEY','Research misses it'],['Explicit alias','Validate once','Selected route'],
    'The released Tinker client expects TINKER_API_KEY. Both research runners use THINKER_API_KEY. Switching implementations can fail before inference.',
    'Document both spellings and validate the configured key before claiming a run. Keep credentials outside the browser.']
];
function gapsView(){
  const [name,title,scope,bad,good,why,fix]=gaps[gap];
  const selected=nodeId==='end'?2:Number(nodeId);
  edges=[[0,1,'bad'],[1,2,'bad'],[3,4,'out'],[4,5,'out']];
  const lane=(list,offset,color)=>list.map((s,i)=>box(offset+i,['host','Traffic',offset?'check':'Gaps'][i],offset?'Proposed':'Current',s,['Input','Handling','Outcome'][i],color,i+1,selected));
  $('figure').innerHTML=`<div class="bar">${segmented('gap',gaps.map(([n],i)=>[i,n]),gap)}</div>
    <h2>${esc(title)}</h2><p class="note">${esc(scope)}</p><br>`+
    diagram('failure', [...lane(bad,0,'red'),...lane(good,3,'')]);
  $('inspect').innerHTML=detail((selected<3?'Current':'Proposed')+' · '+name,(selected<3?bad:good)[selected%3],'<p>'+esc(selected<3?why:fix)+'</p>');
}
function miniComparison(){
  const [id,c]=Object.entries(cases).find(([,c])=>c.turns.some(t=>t[1]===decision));
  const i=c.turns.findIndex(t=>t[1]===decision);
  const [prompt,,evidence]=c.turns[i];
  const answer='…';
  const sample=(label,name,args)=>`<div><b>${label}</b><pre>${name}(${esc(JSON.stringify(args,null,2))})</pre></div>`;
  return `<div class="bar"><h3>Same decision, two calls</h3>
    <select data-select="compare" aria-label="Compare final actions">
      ${Object.keys(finals).map(d=>option(d,d,d===decision)).join('')}
    </select></div>
    <div class="board comparison" aria-live="polite">
      <div class="eyebrow">Reference example · ${id} · Turn ${i+1}</div>
      <p>${esc(prompt)}</p>
      <div class="samples">
        ${sample('Original','decide',{decision,evidence,answer})}
        ${sample('v2 proposal',finals[decision][0],hasProof(decision)?{answer,evidence}:{answer})}
      </div>
      <p class="note">Both examples encode the reference action. The answer is abbreviated. The host converts v2 back to the same decision for grading.</p>
      <div class="actions"><button class="jump" data-example="${id}" data-turn="${i}">Replay the original turn ${icon('right')}</button></div>
    </div>`;
}
function evolution(){
  const m=model(), f=m.family;
  const research=m.status==='Research';
  const label=m=>m.status==='Research'?m.description:
    m.key===proposal?'Shared prompt, named functions and revised repair feedback. No measured outcome.':
    m.single?'Original instructions and a single decision function.':
    m.key==='haiku-v3'?'Adds the follow-up checklist and city source rule.':
    m.key==='haiku-high'?'Keeps v3 tools and raises the effort.':
    ['luna-low','terra-low'].includes(m.key)?'Enables low reasoning and encrypted continuations.':
    'Shared instructions and seven final functions.';
  const linked=studies.filter(s=>setups[s.keys[0]].model_id===m.model_id ||
    (m.model_id.includes('Inkling-2-Mini')&&setups[s.keys[0]].model_id.includes('Inkling-2-Mini')));
  $('figure').innerHTML=`
    <div class="bar"><h2>${research?'Policy lineage':'Model evolution'}</h2><div class="legend">${research?'Parents are local to this study.':'Complete passes · city / 160 · guided / 24'}</div></div>
    <div class="board timeline">
      ${f.keys.map((k,i)=>{
        const r=setups[k], prev=i?setups[f.keys[i-1]]:null;
        const delta=(n,p)=>p==null?'':`<small class="${n>p?'gain':n<p?'loss':''}">${n>p?'+':''}${n-p}</small>`;
        const scores=r.city==null?stamp(r):`<div class="score"><span>City</span><strong>${r.city}</strong>${delta(r.city,prev?.city)}</div><div class="score"><span>Guided</span><strong>${r.guided}</strong>${delta(r.guided,prev?.guided)}</div>`;
        return `<div class="era ${r.status}"><div class="ancestor">${esc(research?r.parent?'From '+r.parent:'Root':i?'From '+prev.version:'Start')}</div>
          <button data-pick="${k}" class="eraBox" aria-pressed="${key===k}"><div><b>${esc(r.version)}</b> <code>${esc(k)}</code><p>${esc(label(r))}</p></div><div class="counts">${scores}</div></button></div>`;
      }).join('')}
    </div>
    <p class="note">${research?'Each row identifies the source policy. Branches can share a parent.':f.keys.length===1?'Only one released setup for this checkpoint.':'Changes are relative to the preceding setup. The tasks are paired. Some revisions change both prompt and tools.'}</p>
    ${f===setups[proposal].family?miniComparison():''}
    ${detail('Selected setup',m.name+' · '+m.version,`<p>${esc(m.model_id)} · ${verbs(m)} · ${m.choice}</p><div class="actions">${jump(key,'Inspect architecture')}${jump(key,'Trace a turn','Traffic')}</div>`)}
    ${linked.length?'<h3 class="related">Related experiments</h3><div class="actions">'+linked.map(s=>jump(s.keys[0],s.name,'Evolution')).join('')+'</div>':''}`;
}
function groupView(){
  const buckets=new Map();
  const research=grouping==='Study';
  for (const f of research?studies:families) for(const k of f.keys){
    const m=setups[k];
    const label=research?f.name:grouping==='Protocol'?m.wire:grouping==='Provider'?m.provider:m.single?'One decision function':m.prompt==='follow-up'?'Seven functions + follow-up':'Seven functions + shared rules';
    if(!buckets.has(label)) buckets.set(label,[]);
    buckets.get(label).push(m);
  }
  $('figure').innerHTML=`<div class="bar">${segmented('group',['Protocol','Provider','Tools','Study'].map(x=>[x,x]),grouping)}
    <span class="note">${research?'Research variants only':'Released setups + Mini v2'}</span></div>
    <div class="forest">${Array.from(buckets,([label,rows])=>`<section class="group"><div class="root">${icon('Groups',18)}<strong>${esc(label)}</strong><span>${rows.length}</span></div>
      <div class="branches">${rows.map(m=>`<button data-go="${m.key}" class="leaf">${mark(m.family)}<span>${research?esc(m.version)+' · '+esc(verbs(m)):esc(m.name)+' · '+esc(m.version)}</span>${m.key===proposal?stamp(m):icon('right',15)}</button>`).join('')}</div></section>`).join('')}</div>`;
}
function render(focus){
  stop(); sidebar(); heading();
  ({Architecture:architecture,Prompts:prompts,Traffic:traffic,Evaluations:evaluation,Gaps:gapsView,Evolution:evolution,Groups:groupView})[page]();
  $('source').textContent=page==='Traffic'&&traces[key]?requests.toLocaleString('en-US')+' matched requests · '+turns.toLocaleString('en-US')+' turns':
    page==='Gaps'?'scripts/nooa_audit.py':page==='Groups'?'NOOA.md · Agent catalog':key===proposal?'scripts/ink_mini_v2.py':model().status==='Research'?model().family.name:key;
  connect();
  if(focus) select(focus)?.focus({preventScroll:true});
}
function defaultProtocol(m){
  return m.classic?'classic':m.panel in evaluations?m.panel:m.status==='Research'?'research':m.key===proposal?'proposal':'release';
}
function snapshot(){
  return {agent:key,view:page,case:caseId,turn,node:nodeId,topic,decision,gap,grouping,protocol:evalMode};
}
function restore(state){
  key=Object.hasOwn(setups,state.agent)?state.agent:proposal;
  page=pages.includes(state.view)?state.view:pages[0];
  caseId=Object.hasOwn(cases,state.case)?state.case:'T01';
  guided=cases[caseId].guided;
  turn=Math.max(0,Math.min(cases[caseId].turns.length-1,Number.parseInt(state.turn,10)||0));
  cursor=0;
  nodeId=page==='Architecture' && ['user','host','gate','reads','model','end'].includes(state.node)?state.node:
    ['Evaluations','Gaps'].includes(page)&&/^[0-5]$/.test(state.node)?String(state.node):'end';
  topic=Object.hasOwn(names,state.topic)?state.topic:'system';
  decision=Object.hasOwn(finals,state.decision)?state.decision:'recommend';
  gap=/^[0-5]$/.test(state.gap)?Number(state.gap):0;
  grouping=['Protocol','Tools','Study','Provider'].includes(state.grouping)?state.grouping:'Protocol';
  evalMode=Object.hasOwn(evaluations,state.protocol)?state.protocol:defaultProtocol(model());
  render();
}
function navigate(k,p,focus){
  const switchPage=p!==page;
  const before=page;
  key=k;page=p;cursor=0;
  if(switchPage){
    nodeId='end';
    if(p!=='Prompts'||before!=='Architecture') topic='system';
  }
  const m=model();
  if(!has(m,guided,topic)) topic='system';
  evalMode=defaultProtocol(m);
  render(focus);
  if(switchPage) absoluteTop();
  changed(root,'navigate');
}
function follow(state,action){
  const promptPages=['Architecture','Prompts'];
  if(action==='domain'||(action==='turn'&&page==='Traffic')){
    if(!model().guidedHost) return;
    caseId=state.case; guided=cases[caseId].guided;
    turn=state.turn;cursor=0;
  }else if(action==='topic'&&promptPages.includes(page)){
    topic=state.topic;
  }else if(action==='node'&&page==='Architecture'){
    nodeId=state.node;topic=state.topic;
  }else if(action==='decision'&&page==='Architecture'&&nodeId==='end'){
    decision=state.decision;
  }else if(action==='compare'&&page==='Evolution'){
    decision=state.decision;
  }else return;
  render();
}
root.addEventListener('click',async event=>{
  const b=event.target.closest('button');
  if(!b) return;
  const d=b.dataset;
  if(d.page) return navigate(key,d.page,'[data-page="'+d.page+'"]');
  if(d.pick) return navigate(d.pick,['Groups','Gaps'].includes(page)?'Architecture':page,(b.closest('aside')?'aside':'main')+' [data-pick="'+d.pick+'"]');
  if(d.go){navigate(d.go,d.target||'Architecture');absoluteTop();return;}
  if(d.example){
    caseId=d.example; guided=cases[caseId].guided; turn=Number(d.turn);
    return navigate('tinker-mini','Traffic');
  }
  if(d.copy!=null){
    const pre=select('.promptText');
    try{
      await navigator.clipboard.writeText(pre.textContent);
      b.textContent='Copied';
    }catch{
      const range=document.createRange();range.selectNodeContents(pre);
      const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);
      b.textContent=document.execCommand('copy')?'Copied':'Text selected';
    }
    setTimeout(()=>b.textContent='Copy text',1600);
    return;
  }
  if(d.change!=null){changed(root,'difference');return;}
  if(d.topic){
    topic=d.topic;
    if(page==='Architecture') inspectNode();else prompts();
    select('[data-topic="'+topic+'"]').focus({preventScroll:true});
    changed(root,'topic');
    return;
  }
  if(d.domain){
    guided=d.domain==='guided'; caseId=guided?'CHI-L1A':'T01'; turn=cursor=0;
    render('[data-domain="'+d.domain+'"]');changed(root,'domain');
  }
  if(d.node!=null){
    nodeId=d.node;
    if(page==='Architecture'){
      const want={user:'user',host:'repair',model:'system',gate:model().verifier?'verifier':'tools',reads:'tools',end:'system'}[nodeId];
      topic=has(model(),guided,want)?want:'system';
      root.querySelectorAll('[data-node]').forEach(el=>el.setAttribute('aria-pressed',el===b));
      inspectNode();
      changed(root,'node');
    }else{
      render('[data-node="'+nodeId+'"]');changed(root,'local');
    }
  }
  if(d.decision){
    decision=d.decision;inspectNode();
    select('[data-decision="'+decision+'"]').focus({preventScroll:true});
    changed(root,'decision');
  }
  if(d.event!=null){stop();setCursor(+d.event);}
  if(d.step==='play'){
    if(timer){stop();setCursor(cursor);}
    else {
      if(cursor===steps.length-1) cursor=0;
      timer=setInterval(()=>setCursor(cursor+1),1400);
      setCursor(cursor);
    }
  }else if(d.step){stop();setCursor(cursor+(d.step==='prev'?-1:1));}
  if(d.gap!=null){gap=+d.gap;nodeId='2';render('[data-gap="'+gap+'"]');}
  if(d.group){grouping=d.group;render('[data-group="'+grouping+'"]');}
  if(d.gap!=null||d.group) changed(root,'local');
});
root.addEventListener('change',event=>{
  const {value,dataset}=event.target;
  const attr=dataset.select;
  if(attr==='pane'){
    navigate(value,page,'.panePicker select');
    absoluteTop();
    return;
  }
  if(attr==='model'){
    if(value)navigate(value,['Groups','Gaps'].includes(page)?'Architecture':page,event.target.id?'#'+prefix+'study':(event.target.closest('main')?'main ':'.compact ')+'[data-select="model"]');
    else event.target.selectedIndex=[...event.target.options].findIndex(o=>o.defaultSelected);
    return;
  }
  if(attr==='case'){caseId=value;turn=0;}
  if(attr==='compare') decision=value;
  if(attr==='turn') turn=+value;
  if(attr==='eval'){evalMode=value;nodeId='0';}
  cursor=0;render('[data-select="'+attr+'"]');
  changed(root,attr==='case'?'turn':attr);
});
const observer=new ResizeObserver(connect);
observer.observe($('figure'));
document.fonts.ready.then(connect);
return {snapshot,restore,pages,follow,stop,connect,dispose(){stop();observer.disconnect();}};
};
