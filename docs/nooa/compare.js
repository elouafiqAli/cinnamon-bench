// Each pane owns a complete atlas instance. Only explicit selections can cross panes.
(() => {
  const $ = id => document.getElementById(id);
  const {setups,families,studies} = window.ATLAS;
  const left=$('primary');
  const template=left.cloneNode(true);
  template.id='secondary';
  template.querySelectorAll('[id]').forEach(el=>el.id='right-'+el.id);
  const panes=new Map();
  const primary=createAtlasPane(left,'',changed);
  panes.set(left,primary);
  const title=m=>m.family.name+' · '+m.version;
  const controls=$('controls');

  function options(select, key){
    select.replaceChildren();
    for(const family of [...families,...studies]){
      const group=document.createElement('optgroup');
      group.label=family.name;
      for(const k of family.keys){
        group.append(new Option(title(setups[k]),k,false,key===k));
      }
      select.append(group);
    }
    select.value=key;
  }
  function picker(root,side,key){
    const label=document.createElement('label');
    label.textContent=side;
    const menu=document.createElement('select');
    menu.dataset.select='pane';
    menu.setAttribute('aria-label','Configuration '+side);
    options(menu,key);
    label.append(menu);
    root.querySelector('.panePicker').replaceChildren(label);
    root.setAttribute('aria-label','View '+side);
  }
  function save(){
    const params=new URLSearchParams();
    for(const [root,instance] of panes){
      const state=instance.snapshot();
      for(const [key,value] of Object.entries(state)){
        if(key==='node'&&value==='end'||key==='decision'&&value==='recommend'||
          key==='topic'&&value==='system'||key==='gap'&&!value||key==='grouping'&&value==='Protocol'||
          key==='protocol'&&state.view!=='Evaluations') continue;
        params.set((root===left?'':'b_')+key,value);
      }
    }
    history.replaceState(null,'','#'+params);
  }
  function refresh(){
    Instructions.compare(Array.from(panes.keys()),$('highlight').checked);
  }
  function changed(root,action){
    if(action==='difference'){
      for(const pane of panes.keys()){
        const mark=pane.querySelector('.promptText mark');
        const target=mark || pane.querySelector('.promptText');
        target?.scrollIntoView({block:mark?'center':'end'});
      }
      return;
    }
    if($('linked').checked && panes.size===2){
      const state=panes.get(root).snapshot();
      for(const [other,instance] of panes) if(other!==root) instance.follow(state,action);
    }
    refresh();save();
    if(action==='node'){
      for(const pane of panes.keys()){
        if(root!==pane && !$('linked').checked) continue;
        const reader=pane.querySelector('.reader');
        if(!reader||panes.get(pane).snapshot().view!=='Architecture') continue;
        const top=reader.getBoundingClientRect().top;
        if(top>innerHeight-175) (panes.size===2?pane:window).scrollBy(0,top-innerHeight+220);
      }
    }
  }
  function open(state){
    primary.stop();
    const current=primary.snapshot();
    const other=template.cloneNode(true);
    picker(left,'A',current.agent);
    picker(other,'B',state.agent);
    $('workspace').append(other);
    document.body.classList.add('split');
    controls.hidden=false;$('start').hidden=true;
    const secondary=createAtlasPane(other,'right-',changed);
    panes.set(other,secondary);
    secondary.restore(state);
    left.scrollTop=0;
    primary.connect();refresh();
  }
  function close(){
    const right=$('secondary');
    if(!right) return;
    panes.get(right).dispose();
    panes.delete(right);
    right.remove();
    left.querySelector('.panePicker').replaceChildren();
    left.removeAttribute('aria-label');
    document.body.classList.remove('split');
    controls.hidden=true;$('start').hidden=false;
    primary.connect();refresh();
  }
  function route(){
    close();
    const params=new URLSearchParams(location.hash.slice(1));
    primary.restore(Object.fromEntries(params));
    if(Object.hasOwn(setups,params.get('b_agent'))){
      const secondary={};
      for(const [k,v] of params) if(k.startsWith('b_')) secondary[k.slice(2)]=v;
      open(secondary);
    }
  }
  $('compare').onclick=()=>{
    const state=primary.snapshot();
    const m=setups[state.agent];
    const siblings=m.family.keys;
    const next=siblings[Math.max(siblings.indexOf(m.key)-1,0)];
    const key=next!==m.key?next:siblings[1]||(m.single?'tinker-mini':'haiku-v2');
    $('comparing').textContent=title(m)+' stays open on the left.';
    options($('candidate'),key);
    $('candidateView').replaceChildren(...primary.pages.map(p=>new Option(p,p,false,p===state.view)));
    $('chooser').showModal();
  };
  $('cancel').onclick=()=>$('chooser').close();
  $('chooser').querySelector('form').onsubmit=e=>{
    e.preventDefault();
    const state=primary.snapshot();
    const agent=$('candidate').value, view=$('candidateView').value;
    const right={...state,agent,view};
    if(agent!==state.agent) delete right.protocol;
    if(view!==state.view) delete right.node;
    if(view==='Prompts'&&state.view!=='Prompts') right.topic='system';
    $('chooser').close();
    open(right);save();
    $('close').focus({preventScroll:true});
  };
  $('close').onclick=()=>{close();save();$('compare').focus({preventScroll:true});};
  $('highlight').onchange=refresh;
  window.addEventListener('hashchange',route);
  route();
})();
