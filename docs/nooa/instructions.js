// Public request text is exported separately from the measured traffic.
window.Instructions = (() => {
  const {entries,texts,schemas} = window.NOOA_PROMPTS;
  const names = {
    system:'System prompt', alternate:'Single-function option', user:'User example',
    tools:'Tool definitions', repair:'Repair', index:'Evidence hint',
    verifier:'Verifier', revision:'Correction'
  };
  const escape = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
  const profile = (m,guided) => entries[m.key][guided && m.guidedHost ? 'guided':'city'];
  function menu(m,local){
    const reads=local?['nearby','directory','availability','trip']:['read'];
    const finals=['decline_prohibited','ask_for_detail','cannot_verify','no_feasible_option',
      'offer_confirmation','manage_existing','give_result'];
    const uncertain=m.panel==='native' && ['G','M','GM'].includes(m.version);
    const tools=[...reads,...(uncertain?['decide',...finals]:m.single?['decide']:finals)];
    let note='NOOA function definitions before provider formatting. The host narrows the menu at each step.';
    if(!local) note+=' The read example includes all four views.';
    if(m.checked){
      tools.push('check');
      note+=' A check has its own stage.';
    }
    if(m.panel==='transfer' && m.edit){
      tools.push('compare_limit');
      note+=' Only the reviewer receives compare_limit.';
    }
    if(uncertain) note+=' The two possible final menus are shown together. Only one is selected in a run.';
    if(m.panel==='native' && !['U','H'].includes(m.version))
      note+=' The native adapter restricts evidence to the current read IDs at runtime.';
    return {value:tools.map(k=>JSON.stringify(schemas[k],null,2)).join('\n\n'),note,source:
      (local?'cinnamon_bench/local_agent.py':'cinnamon_bench/agent.py')+
      (m.single?'':' · cinnamon_bench/experiment.py')+(m.checked?' · scripts/luna_recovery_agent.py':'')+
      (m.panel==='transfer' && m.edit?' · scripts/ink_boundary.py':'')};
  }
  function has(m,guided,topic){
    const p=profile(m,guided);
    return topic==='system'||(topic==='tools'?!p.missing:!!p.sections[topic]);
  }
  function render(m,guided,topic){
    const p=profile(m,guided);
    const section=p.sections[topic];
    const item=section?{...section,value:texts[section.text]}:
      topic==='tools'&&!p.missing?menu(m,guided&&m.guidedHost):null;
    const options=Object.entries(names).filter(([k])=>k===topic||has(m,guided,k));
    const tabs=options.map(([k,v])=>`<button data-topic="${k}" aria-pressed="${k===topic}">${v}</button>`).join('');
    const note=p.partial||p.missing;
    const label=topic==='system' && p.partial && m.panel!=='transfer'?'Public base':names[topic];
    const text=item?.value;
    const copy=text?`<button class="jump copy" data-copy>Copy text</button>`:'';
    return `<section class="reader" data-section="${topic}" aria-label="Instructions">
      <div class="readerTabs">${tabs}</div>
      ${note?`<p class="notice">${escape(note)}</p>`:''}
      ${item?`<div class="reading">
        <div class="readHeader"><div><div class="eyebrow">${label} · ${text.length.toLocaleString('en-US')} characters</div>
        <span class="sourcePath">${escape(item.source)}</span></div>${copy}</div>
        ${item.note?`<p class="note">${escape(item.note)}</p>`:''}
        <div class="diffStatus" aria-live="polite"></div>
        <pre class="promptText${topic==='tools'?' json':''}" data-partial="${!!p.partial}">${'<!--literal-->' + escape(text)}</pre>
      </div>`:`<p class="note">${p.missing?escape(p.source):'This configuration has no '+names[topic].toLowerCase()+' section.'}</p>`}
    </section>`;
  }

  // Longest common subsequence on words. Keep the original spaces, punctuation
  // and line endings, so reading or copying the highlighted text is lossless.
  function changes(a,b){
    const tokenize=text=>text.match(/\s+|\S+\s*/gu)||[];
    const x=tokenize(a), y=tokenize(b);
    const rows=Array.from({length:x.length+1},()=>new Uint16Array(y.length+1));
    // An extra paragraph changes the separator after the preceding word.
    // Keep that word matched and retain each side's own whitespace when painting.
    const keys=x.map(w=>w.trim()), other=y.map(w=>w.trim());
    const same=(i,j)=>keys[i]===other[j];
    for(let i=x.length-1;i>=0;i--){
      const row=rows[i], next=rows[i+1];
      for(let j=y.length-1;j>=0;j--)
        row[j]=same(i,j)?1+next[j+1]:Math.max(next[j],row[j+1]);
    }
    let i=0,j=0;
    const left=new Set(), right=new Set();
    while(i<x.length||j<y.length){
      if(i<x.length&&j<y.length&&same(i,j)){i++;j++;}
      else if(j===y.length || (i<x.length && rows[i+1][j]>=rows[i][j+1])) left.add(i++);
      else right.add(j++);
    }
    return [[x,left],[y,right]];
  }
  function paint(el,[words,changed]){
    const parts=[];
    let start=0;
    for(let i=1;i<=words.length;i++){
      if(i<words.length && changed.has(i)===changed.has(start)) continue;
      const value=words.slice(start,i).join('');
      if(changed.has(start)){
        const mark=document.createElement('mark');
        mark.textContent=value;
        parts.push(mark);
      }else parts.push(value);
      start=i;
    }
    el.replaceChildren(...parts);
  }
  function compare(roots,highlight){
    const readers=roots.map(r=>r.querySelector('.reader'));
    const bodies=readers.map(r=>r?.querySelector('.promptText'));
    readers.forEach((r,i)=>{
      if(!bodies[i]) return;
      if(bodies[i].childElementCount) bodies[i].textContent=bodies[i].textContent;
      r.querySelector('.diffStatus').replaceChildren();
    });
    if(!highlight || roots.length!==2 || !bodies.every(Boolean) ||
       readers[0].dataset.section!==readers[1].dataset.section) return;
    const [a,b]=bodies.map(el=>el.textContent);
    const diff=a===b?null:changes(a,b);
    const partial=bodies.some(el=>el.dataset.partial==='true');
    bodies.forEach((el,i)=>{
      const status=readers[i].querySelector('.diffStatus');
      if(!diff){
        status.textContent=partial?'Same visible text':'Identical text';
        return;
      }
      paint(el,diff[i]);
      const count=diff[i][1].size;
      status.textContent=count?`${count} unmatched ${count===1?'word':'words'}`:
        diff[1-i][1].size?'All words match on this side':'Only spacing differs';
      if(count){
        const jump=document.createElement('button');
        jump.dataset.change='';
        jump.textContent='First difference ↓';
        status.append(jump);
      }
    });
  }
  return {render,has,compare,names};
})();
