const parts={system:'Full system',company:'Company',contract:'Fixed rules',protocol:'Check protocol',example:'Example',hint:'Read hint',user:'User message'};
const partHelp={
 system:'The exact starting system message. Linked records can append the read hint during a lookup.',
 company:'For Astra setups this includes the original rules and city guidance. For the other setups it is the editable instruction alone, excluding the fixed contract and any example.',
 contract:'The fixed read-only conditions in replacement policies. The Astra designs contain their own constraints within the original company text.',
 protocol:'The common verification instructions appended to checked Astra policies and included in every replacement contract.',
 example:'The optional training prefix embedded in the served system message. These records come from training and do not describe the current user.',
 hint:'This conditional suffix is appended only if the evidence index finds suitable pairs during a read. Open the corresponding replay to see if it appeared.',
 user:'The user message at the start of the selected turn. A short history can fold previous questions into it. Earlier role messages appear in the replay.'
};
function promptText(k,part){
 if(part==='system')return A[k].system;
 if(part==='user')return step(k).context?.user??ref().prompt;
 if(part==='hint')return A[k].checks?K.hint:'';
 return A[k].parts[part]||'';
}
// Align a longest common sequence of words. Retain every original whitespace character.
function diffText(a,b){
 const splitText=x=>x.match(/[\p{L}\p{N}_]+|[^\p{L}\p{N}_\s]|\s+/gu)||[];
 const all=[splitText(a),splitText(b)],items=all.map(ts=>ts.map((v,i)=>({v,i})).filter(t=>t.v.trim()));
 const [x,y]=items,matched=all.map(()=>new Set());
 const dp=Array.from({length:x.length+1},()=>new Uint16Array(y.length+1));
 for(let i=x.length-1;i>=0;i--) for(let j=y.length-1;j>=0;j--)
  dp[i][j]=x[i].v===y[j].v?1+dp[i+1][j+1]:Math.max(dp[i+1][j],dp[i][j+1]);
 for(let i=0,j=0;i<x.length&&j<y.length;){
  if(x[i].v===y[j].v){matched[0].add(x[i++].i);matched[1].add(y[j++].i)}
  else if(dp[i+1][j]>=dp[i][j+1])i++;else j++;
 }
 return all.map((words,k)=>{
  let out='',on=false;
  words.forEach((word,i)=>{
   const change=word.trim()?!matched[k].has(i):on&&!matched[k].has(i+1)&&!word.includes('\n');
   if(change!==on)out+=change?'<mark>':'</mark>';
   on=change;out+=esc(word);
  });
  return out+(on?'</mark>':'');
 });
}
function lesson(k){
 const demo=A[k].parts.example;
 if(!demo)return '';
 const data=JSON.parse(demo.slice(T.demo_marker.length));
 return details('Read the example as a dialogue',group(data,(x,j)=>`<div class="past"><div class="overline">Example · Turn ${j+1}</div><p>${esc(x.user)}</p><p class="prior">${esc(x.reply)}</p>${details('Example records',raw(x.observations))}</div>`),true);
}
function prompts(){
 const txt=pair().map(k=>promptText(k,st.part)),same=txt[0]===txt[1];
 const shown=st.diff&&!same?diffText(...txt):txt.map(esc);
 const row=k=>{
  const a=A[k],id='text'+k,i=pair().indexOf(k);
  return `<article class="panel promptPane">
    <div class="row">${label(k)}${txt[i]?copyButton(id):''}</div>
    ${st.part==='hint'&&S.private?chip(step(k).context.menus.some(m=>m.hint)?'Applied on this turn':'Absent on this turn'):''}
    <div class="bits sourcekey">${group(Object.entries(a.parts).filter(([name])=>name!=='label'),([name,v])=>btn('part',parts[name]+' · '+v.length,name,'sm'+(name===st.part?' sel':'')))}</div>
    ${st.part==='example'?lesson(k):''}
    ${txt[i]?`<div class="meta row"><span>${txt[i].length.toLocaleString('en-US')} characters</span>${st.part==='system'?`<span title="SHA-256 · ${a.hash}">SHA-256 · ${a.hash.slice(0,10)}</span>`:''}</div>
    <pre class="promptText" id="${id}"><span>${shown[i]}</span></pre>`:`<p class="empty">${esc({contract:'Operating constraints are in the Astra company rules.',protocol:'This setup skips the extra check protocol.',example:'No demonstration is included.',hint:'No candidate-pair hint in this setup.'}[st.part])}</p>`}
   </article>`;
 };
 return `${section('Prompt comparison',btn('diff',st.diff?'✓ Highlight changes':'Highlight changes','',st.diff?'sel':''))}
 ${seg(parts,st.part,'part')}
 <p class="intro">${esc(partHelp[st.part])} ${same?`<b>${txt[0]?'Identical in these setups.':'Absent from both setups.'}</b>`:st.diff?'Tinted words differ along the two texts. Copy preserves original spacing.':''}</p>
 ${['user','hint'].includes(st.part)?`<div class="inlineNav">${caseBar()}${link('replay','View turn')}</div>${turnPicker()}${!S.private&&st.part==='user'?'<p>Only the scripted question is included in the public file.</p>':''}`:''}
 ${split(row,'promptRows')}
 ${section('How the instructions were written',link('training','See writer prompts'))}
 ${split(k=>`<article class="panel">${label(k)}<p>${esc(A[k].changes.join(' '))}</p>${A[k].parent?btn('parent','Compare with '+A[k].parent+' →',k,'link'):''}</article>`)}
 `;
}
