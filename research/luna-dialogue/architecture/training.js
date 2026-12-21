function trainSide(k){
 const a=A[k],t=T.arms[k];
 if(!t){
  const next=keys.filter(x=>T.arms[x]?.parent===k);
  return `<article class="panel"><div class="row">${label(k)}${chip('Designed')}</div>
    <p class="lead">${esc(a.goal)}</p>
    <p>${a.astra?'The team used Astra Ultra 6.3 in a coding harness to design the earlier company instructions. This experiment reused that text. The original design sessions are outside this record.':'The engineer wrote this starting policy. It has no DSPy writer request of its own.'}</p>
    <ul>${group(a.changes,s=>`<li>${esc(s)}</li>`)}</ul>
    ${next.length?`<p class="overline">Searches from ${k}</p>${group(next,x=>btn('pair',k+' → '+x+' · '+method(x),k+x,'sm'))}`:''}
    <p>${link('prompts','See served instructions')}</p>
    ${details('Original company text',source('unoptimized'+k,a.parts.company))}</article>`;
 }
 const i=tx[k]??t.best,b=t.validation[i],p=prop[k]??b.proposal??0,writer=t.proposals[p];
 const blockTitle=n=>n?'Block '+n:'Seed';
 const which=n=>n==null?'Seed':'Proposal '+(n+1);
 const writerInput=writer.user&&JSON.parse(writer.user);
 const block=(v,n)=>`<button class="col" data-do="trial" data-arg="${k+n}" aria-pressed="${i===n}" title="${blockTitle(n)} · ${pct(v.score)} · ${v.passed} passed · ${v.critical} critical" aria-label="${blockTitle(n)}, ${pct(v.score)}${n===t.best?', selected winner':''}">
   <span class="column"><span style="height:${v.score*100}%" class="${n===t.best?'best':''}"></span></span><span>${n||'S'}${n===t.best?'*':''}</span></button>`;
 return `<article class="panel trainPanel">
  <div class="row">${label(k)}${btn('parent',t.parent+' → '+k+' diff',k,'sm')}</div>
  <p>${t.method==='GEPA'?'GEPA used feedback on two training dialogues per reflection to rewrite the instructions. An equal or better minibatch score earned full validation.':'MIPROv2 searched instruction and example combinations using Optuna. A trial can pair a new instruction with a different training excerpt.'}</p>
  <div class="bits">${chip(t.visits+' visits')}${chip(t.proposals.length+' proposals')}${chip('Seed '+t.seed)}</div>
  <div class="row subhead"><b>Validation reward</b><span>${pct(t.validation[0].score)} → <b>${pct(t.validation[t.best].score)}</b></span></div>
  <div class="plot">${group(t.validation,block)}</div>
  <div class="row caption"><span>S = starting policy · * = selected</span>${btn('trial','Show winner',k+t.best,'link')}</div>
  <div class="inspect">
   <div class="row"><b>${blockTitle(i)} ${i===t.best?'· Selected':''}</b>${chip(pct(b.score))}</div>
   <p>${b.passed}/6 conversations passed · ${b.critical}/6 critical</p>
   <p>Instruction from <b>${which(b.proposal)}</b>${b.examples?` · example from <b>excerpt ${b.example_source+1}</b>`:' · no example'}</p>
   ${details('Scored company text',source('candidate'+k,b.text)+`<p class="hash">SHA-256 · ${esc(b.sha256)}</p>`)}
  </div>
  <h3>Browse writer requests</h3>
  ${b.proposal==null?'<p class="fine">This block uses the engineer’s seed. The requests below proposed alternatives.</p>':p!==b.proposal?'<p class="fine">Browsing another proposal. Select the bar again to return to the source instruction.</p>':''}
  ${pick('prop-'+k,t.proposals.map((v,n)=>[n,which(n)+(n===t.validation[t.best].proposal?' · winning instruction':'')]),p,'Writer proposal '+k)}
  <p>${esc(writer.strategy==='reflection'?'Reflect on training failures and preserve successful behaviors.':writer.strategy)}</p>
  <p class="fine">${writer.blocks.length?'Instruction scored in '+writer.blocks.map(blockTitle).join(', ')+'.':'This proposal was not scored on the full validation panel.'} ${writer.verified?'Request hash matched.':''}</p>
  ${details('Writer system prompt',source('writerSystem'+k,T.system))}
  ${details('Writer user prompt',writer.user?source('writerUser'+k,writer.user)+`<p class="hash">${writer.sha256?'Request SHA-256 · '+esc(writer.sha256):''}</p>`:'GEPA training replies are omitted from this public edition.')}
  ${writerInput?details(writerInput.training_excerpt?'Training excerpt':'Reflection feedback',raw(writerInput.training_excerpt||writerInput.training_feedback)):''}
  ${details('Prior instruction',source('previous'+k,writer.previous))}
  ${details('Proposed instruction',source('proposal'+k,writer.instruction))}
  ${details('Optimizer settings',raw({...t.config,seed:t.seed,training_visits:t.train_visits,validation_visits:t.tune_visits}))}
 </article>`;
}
function training(){
 return `${section('From design to compiled instructions',link('prompts','Compare final prompts'))}
 <div class="choices">${group(['DM','SE','RN','RG','NG','ME'],s=>btn('pair',s[0]+' → '+s[1]+' · '+(s==='NG'||s==='ME'?'Two searches':method(s[1])),s,st.l+st.r===s?'sel':''))}</div>
 <p class="intro">Six training conversations supplied examples or feedback. Six others scored each candidate. Select a bar to inspect the exact text. A higher reward can coexist with fewer complete passes.</p>
 ${split(trainSide)}
 ${details('Score, selection and fresh evaluation',`<p>Clean turns receive 100 points and verified recoveries 98. Critical failures score zero. Incomplete turns can earn at most 30 points. Clarification, resolution, revision and return count twice. An incomplete conversation is capped at 94. A critical conversation receives a 60% penalty and is capped at 39.</p>
 <p>Each search retains the earliest highest mean reward over six eight-turn validation situations. Repeated texts can score differently. The second round started twice from exactly R, with starting scores of 64.17 and 37.50.</p><p>On three separate situations, the study selected S by fewest critical conversations, most complete passes, summed reward, then shorter system text and arm key. Fresh results use two repeats of 12 independent ten-turn situations.</p>`)}
 <p class="fine">${esc(T.notice)} Writer prompts describe the full catalog. At runtime the tool menu depends on the stage of the conversation.</p>`;
}
