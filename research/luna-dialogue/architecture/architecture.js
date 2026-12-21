const layers={
 memory:{icon:'layers',title:'Memory',name:k=>routeNames(k),desc:k=>A[k].full_history?'Keep earlier user and assistant messages in their original roles. A previous answer can identify the topic, but cannot prove a current fact.':'Keep the last six user and assistant pairs. Prepend older user requests to the current message, dropping their assistant replies.',more:'replay'},
 policy:{icon:'prompt',title:'Instructions',name:k=>method(k)+(A[k].parts.example?' + demo':''),desc:k=>A[k].goal,more:'prompts'},
 actor:{icon:'model',title:'Inference',name:()=> 'Luna · Low',desc:()=>`GPT-6 Luna chooses native functions, with a ${K.limit}-token output limit per serving call. The assistant can gather records across rounds. The same model wrote the optimizer proposals during training.`,more:'training'},
 reads:{icon:'read',title:'Lookups',name:k=>A[k].checks?'4 views + index':'4 views',desc:k=>'The read function can request search, trip, availability and my_reservations. Each lookup consumes one view. '+(A[k].checks?'The host can attach candidate row pairs that share a place. The agent still has to verify the match.':'The agent compares the records directly without the extra pair index.'),more:'tools'},
 checks:{icon:'check',title:'Verification',name:k=>A[k].checks?'Native + inline':'No added check',desc:k=>A[k].checks?'After a qualifying lookup, a risk match directs Luna to check a draft. A native check sends feedback to Luna for a final proposal. Some direct proposals also receive a local inline check.':'This setup can select a terminal function directly. It has no check tool, draft revision through that tool, evidence index or check-based host override.',more:'tools'},
 action:{icon:'final',title:'Decision',name:k=>A[k].checks?'7 actions + host':'7 actions',desc:k=>'A terminal function selects the answer and action. '+(A[k].checks?'NOOA can replace a proposal when enforcing a supported correction. The final grade reflects delivery.':'NOOA maps the chosen function to a decision. There is no extra check-based correction before scoring.'),more:'replay'}
};
const modelSteps=k=>runs.filter(r=>r.arm===k).flatMap(r=>r.steps);
const wrapperOnly=(s,k)=>A[k].checks&&s.context?.trigger_source==='wrapper'&&!s.context.current_risk&&!s.context.folded_risk&&s.reads.length;
const wrapCount=k=>modelSteps(k).filter(s=>wrapperOnly(s,k)&&s.native).length;
function graph(){
 const mapNode=(id,o,k)=>`<button data-do="layer" data-arg="${id}" aria-pressed="${st.layer===id}" class="node">
    <span class="nodeicon">${ico(o.icon,18)}</span><span class="nodetext"><span>${o.title}</span><b>${esc(o.name(k))}</b></span></button>`;
 const rail=k=>`<div class="rail ${lane(k)}">${badge(k)}${group(Object.entries(layers),([id,o])=>mapNode(id,o,k))}</div>`;
 return `<div class="pipeline">${group(pair(),rail)}</div>`;
}
const distinction=(a,b)=>{
 const changes=[];
 if(a.full_history!==b.full_history)changes.push('history');
 if(a.parts.company!==b.parts.company)changes.push('company instructions');
 if(a.parts.contract!==b.parts.contract)changes.push('operating contract');
 if(a.parts.example!==b.parts.example)changes.push('worked example');
 if(a.checks!==b.checks)changes.push('check path');
 return changes;
};
function overview(){
 const opts=layers[st.layer],diff=distinction(...pair().map(k=>A[k]));
 const row=(k)=>{
  const a=A[k],m=M[k],c=S.debrief[k].checks;
  const extras={
   memory:()=>`<p>${esc(a.focus.continuity)}</p><p>Refusals and invalid answers are omitted. Losing authorization or a forbidden read clears the retained conversation.</p>${S.private?`<b>${wrapCount(k)} native checks</b> where the history wrapper supplied the only matching risk term.`:''}`,
   policy:()=>`<ul>${group(a.changes,s=>`<li>${esc(s)}</li>`)}</ul><div class="bits">${chip(a.system.length.toLocaleString('en-US')+' characters')}${chip(a.parts.example?'4-turn example':'No example')}${a.parent?btn('parent','Diff with '+a.parent+' '+ico('go',13),k,'link'):''}</div>`,
   actor:()=>`<p>${m.calls} model calls over ${m.turns} fresh turns · ${(m.calls/m.turns).toFixed(2)} calls per turn.</p>${T.arms[k]?`<p>${T.arms[k].proposals.length} writer requests and ${T.arms[k].visits} scored development conversations.</p>`:'<p>The company instruction for this setup came from design work outside the four DSPy searches.</p>'}`,
   reads:()=>`<p>${esc(a.focus.evidence)}</p><b>${S.debrief[k].final.missing_reads} turns</b> missed at least one required view. ${S.debrief[k].final.extra_reads} used at least one extra view.`,
   checks:()=>`<p>${m.native} native checks · ${m.inline} inline checks · ${c.bound} host overrides.</p><b>${m.recovered} drafts recovered</b> and ${m.regressed} regressed under the grader.`,
   action:()=>`<p>${esc(a.focus.decision)}</p><b>${S.diagnosis[k].isolated} isolated positive actions</b> on verified failures with helpful replies and no additional recorded issue.`
  };
  return `<article class="panel explain">${label(k)}<p class="lead">${esc(opts.desc(k))}</p>${extras[st.layer]()}</article>`;
 };
 const detailTitle={policy:'Company instructions',actor:'The model and its budget',action:'Choosing a terminal action',memory:'What survives a detour',reads:'Finding the right evidence',checks:'Checking the proposed answer'};
 return `<div class="quick">${shortcutButtons()}</div>
 <div class="flow panel">
 <div class="flowhead row"><h2>How a turn runs</h2><span class="meta">Select a stage to compare both paths</span></div>
 ${graph()}
 <div class="flowfoot">${ico('layers',16)} <span><b>Different in this pair</b> &nbsp;${diff.map(esc).join(' · ')||'No configuration differences'}</span></div>
 </div>
 ${section(detailTitle[st.layer],link(opts.more,'Explore '+tabs[opts.more][1].toLowerCase()))}
 ${split(row)}
 ${st.layer==='memory'&&S.private&&pair().some(k=>wrapCount(k))?`<div class="notice"><b>A wrapper can trigger a check.</b> “Earlier user requests in order” contains the risk keyword “order”. ${btn('find','Inspect a matching turn →','wrapper','link')}</div>`:''}
 <p class="fine">The diagram groups the parts of the agent. Luna can request several reads together or loop back for another view. Checks and lookups depend on the turn.</p>
 ${section('Instructions in practice',link('replay','Inspect a decision'))}
 ${align(Object.entries({continuity:'Keep context',clarify:'Ask or look up',evidence:'Ground the reply',decision:'Choose an action',reply:'Write the reply'}).map(([id,t])=>[t,k=>esc(A[k].focus[id])]))}
 ${section('What to watch',link('results','Compare outcomes'))}
 ${split(k=>`<article class="panel">${label(k)}<p>${esc(A[k].watch)}</p></article>`)}
 <div class="notice">Only S versus H was selected before fresh evaluation. That comparison did not clear the win criteria. Other differences are exploratory.</div>`;
}
