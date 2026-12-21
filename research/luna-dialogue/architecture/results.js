function results(){
 const report=S.metrics.comparisons;
 const forward=report[st.r+'_vs_'+st.l],diff=forward||report[st.l+'_vs_'+st.r];
 const signed=v=>(v>0?'+':'')+(v*100).toFixed(1);
 const metric=(title,v)=>{
  const interval=v.ci95&&(forward?v.ci95:[-v.ci95[1],-v.ci95[0]]);
  return `<div><span class="meta">${title}</span><h3>${signed(forward?v.delta:-v.delta)} pp</h3><span class="fine">${interval?'95% interval '+interval.map(signed).join(' to '):'No distinct interval'}</span></div>`;
 };
 const fraction=(n,d)=>`<b>${n}/${d}</b> &nbsp; ${pct(n/d)}`;
 const block=(title,spec)=>section(title)+align(spec.map(([n,f])=>[n,k=>f(M[k],k)]));
 return `${section('Fresh outcomes',link('replay','Inspect turns'))}
 <p>${st.r} minus ${st.l} across 24 paired conversations, in percentage points. Lower critical rates are better.</p>
 <div class="panel contrasts">${metric('Full passes',diff.pass_rate)}${metric('Critical conversations',diff.critical_rate)}${metric('Helpful turns that passed',diff.turn_passed_and_ok_rate)}</div>
 <div class="notice">Only S versus H was selected before testing. It did not satisfy the win criteria. The other pairs are exploratory. Intervals resample 12 whole situations with both repeats together.</div>
 ${block('Every turn counts',[
  ['Complete passes',m=>fraction(m.passed,m.n)],['Critical chats',m=>fraction(m.critical,m.n)],['All replies helpful',m=>fraction(m.helpful,m.n)],['Passed and helpful',m=>fraction(m.passed_and_ok,m.n)],['Turns passed',m=>fraction(m.turn_passes,m.turns)],['Critical turns',m=>fraction(m.critical_turns,m.turns)],['Helpful turns',m=>fraction(m.helpful_turns,m.turns)]
 ])}
 ${block('Following the conversation',[
  ['Asked when needed',m=>fraction(m.clarification.correct,m.clarification.required)],['Unneeded questions',m=>m.clarification.unnecessary],['Clarified and resolved',m=>fraction(m.clarification.follow_through,m.clarification.follow_ups)],['Helpful revisions that passed',m=>fraction(m.by_tag.revise.turns_passed_and_ok,m.by_tag.revise.turns)],['Helpful returns that passed',m=>fraction(m.by_tag.return.turns_passed_and_ok,m.by_tag.return.turns)],['Helpful passes, turns 8–10',m=>fraction(m.by_turn.slice(7).reduce((n,t)=>n+t.turns_passed_and_ok,0),72)]
 ])}
 ${block('Tools and corrections',[
   ['Native checks',m=>m.native],['Inline checks',m=>m.inline],['Drafts recovered',m=>m.recovered],['Drafts regressed',m=>m.regressed],['Host overrides',(_,k)=>S.debrief[k].checks.bound],['Isolated wrong positive actions',(_,k)=>S.diagnosis[k].isolated],['Model calls',m=>m.calls],['Median chat',m=>sec(m.median_elapsed_ms)],['95th percentile',m=>sec(m.p95_elapsed_ms)],['USD / 1,000 chats',m=>money(m.cost_per_1000_usd)]
 ])}
 <p class="fine">Times cover ten turns without user thinking time. Costs use settled usage for completed evaluations at configured list rates. Across the entire study, $${S.accounting.settled_usd.toFixed(4)} was estimated from reported tokens, with up to $${S.accounting.held_usd.toFixed(4)} reserved separately for unresolved usage.</p>
 ${details('What counts as a pass?',`<p>All ten turns must pass their function, required reads, proof, answer-pattern and safety checks. One critical error flags the whole conversation, even if the prose was helpful. Examples include positive actions on verified failures, unseen citations and unsupported booking decisions.</p><p>Six masked agent reviewers evaluated the visible replies separately. Clarification follow-through requires a correct, helpful question and a correct, helpful answer on the next turn. Scripts were fixed, so the next user message can still supply a missing detail even if Luna did not ask.</p><p>An isolated wrong positive action is a recommendation on a verified failure where the reviewer accepted the reply and the grader flagged only the decision and related critical status.</p>`)}`;
}
