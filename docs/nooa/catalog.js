// Each study has its own arm names. An arrow means a policy change, never a weight update.
(() => {
  const {models} = window.NOOA_DATA;
  const mini = 'tinker-mini', proposal = mini + '-v2';
  const groups = [
    ['Inkling 2 Mini', 'Chat Completions', 'inkling-tinker.svg', [[mini,'Original'],[proposal,'v2']]],
    ['Inkling 2 Small', 'Chat Completions', 'inkling-tinker.svg', [['tinker-small','Original']]],
    ['Claude Haiku 5.5', 'Messages', 'claude-spark.svg', [['haiku','Original'],['haiku-v2','v2'],['haiku-v3','v3'],['haiku-high','High']]],
    ['Claude Sonnet 5.5','Messages','claude-spark.svg',[['sonnet','Shared']]],
    ['Muse Ember 1.1','Responses','', [['meta-ember','Original'],['ember-v2','v2']]],
    ['GPT-6 Luna','Responses','luna.png',[['luna','Original'],['luna-off','Off'],['luna-low','Low']]],
    ['GPT-6.1 Terra','Responses','terra.png',[['terra-off','Off'],['terra-low','Low']]],
    ['Gemini 3.1 Flash-Lite','generateContent','gemini-spark.png',[['gemini-31','Original']]],
    ['Gemini 3.5 Flash-Lite','generateContent','gemini-spark.png',[['gemini-35','Original']]],
    ['Gemini 3.8 Flash','generateContent','gemini-spark.png',[['gemini-flash','Shared']]],
    ['Gemini 3.1 Pro','generateContent','gemini-spark.png',[['gemini-pro','Preview']]],
    ['Nemotron Lightning','Chat Completions','',[['lightning','Original']]]
  ];
  const setups = {};
  const families = groups.map(([name, wire, mark, variants]) => {
    const family = {name, wire, mark, keys: variants.map(v=>v[0])};
    for(const [key, version] of variants) {
      const config = key === proposal
        ? {...models[mini],key,profile:'revised',prompt:'shared',city:null,guided:null,scripts:null}
        : models[key];
      setups[key] = {...config, name, version, family, wire, single: config.profile==='original',
        status: key===proposal ? 'Proposal' : 'Released', guidedHost:true};
    }
    return family;
  });
  const studies = [];
  function study(label, base, arms, options={}) {
    const origin=setups[base];
    const family={name:label, wire:origin.wire, mark:origin.family.mark, keys:[]};
    for(const [version, description, flags='', parent] of arms){
      const key='study-'+studies.length+'-'+version.replaceAll(' ','-');
      const rec = {...origin, city:null, guided:null, scripts:null, status:'Research', guidedHost:false,
        single:flags.includes('1'), checked:flags.includes('c'), verifier:flags.includes('v'),
        edit:flags.includes('e'), index:flags.includes('i'), full:flags.includes('f'),
        description, parent, prompt:label, ...options, key, version, family};
      if(flags.includes('0')) rec.effort='none';
      if(flags.includes('l')) rec.effort='low';
      setups[key]=rec;
      family.keys.push(key);
    }
    studies.push(family);
  }
  for(const base of [mini,'tinker-small']) study(setups[base].name+' · Classic', base, [
    ['Control','One read at a time or equivalent JSON, followed by an independent text writer. No pre-read authorization check in this historical control.','1']
  ],{classic:true});
  study('Haiku · Clarification','haiku-v3',[
    ['A','The released low-effort follow-up prompt.'],
    ['B','Adds one sentence on reusing known details and asking for missing input. Both arms passed 33 of 48.','','A']
  ],{guidedHost:true, panel:'scripts'});
  const four = [
    ['H','Checked dialogue control with the original Astra-designed rules.','c'],
    ['P','A route-specific guide after the control instructions.','c','H'],
    ['G','GEPA edits P using its weakest training conversation.','c','P'],
    ['M','MIPROv2 edits P using all three training conversations.','c','P']
  ];
  for(const [name,base,settings] of [
    ['Inkling 2 Mini', mini, {}],['Muse Ember 1.1','meta-ember',{}],
    ['Muse Glimmer 1.5','lightning',{model_id:'meta-models/Muse-Glimmer-1.5-30B:deepinfra',provider:'HF / DeepInfra',effort:'low',seed:null}],
    ['NemoChonk Nano','lightning',{model_id:'mistralai/NemoChonk-Nano-95B-A7B-Preview:mistral',provider:'HF / Mistral',effort:'low',temperature:null,seed:null}]
  ]) study(name+' · Four routes', base, four, {name, limit:1536, panel:'four',...settings});
  const native = {model_id:'thinkingmachines/Inkling-2-Mini:peft:65536:free', wire:'TML v0',limit:1024,effort:'0.2',seed:1701,choice:'native',panel:'native'};
  study('Mini · Native sampler',mini,[
    ['U','Base sampler with H’s checked policy.','c'],
    ['H','Same policy with the supplied trained adapter.','c','U'],
    ['A','Adapter, seed guide and seven named functions. Restricts IDs to current reads.','c','H'],
    ['D','Adapter and seed guide with a single decision function and current ID restrictions.','1c','H'],
    ['G','GEPA guide on the selected A or D interface.','c','A or D'],
    ['M','MIPROv2 guide on the same selected interface.','c','A or D'],
    ['GM','MIPROv2 starts from a reviewed GEPA proposal.','c','G']
  ],native);
  study('Mini · Limit review',mini,[
    ['H','Trained sampler with the checked H planner.','c'],
    ['C','Compare a visible time or price against an upper bound before serving a positive result.','ce','H'],
    ['CG','Run the locked guide only in the numeric reviewer.','ce','C']
  ],{...native,panel:'transfer'});
  for(const [label,base,provider] of [['Ember','ember-v2','Meta'],['Ember on Vertex','ember-v2','Vertex AI · Meta'],['Luna','luna-off','OpenAI']])
    study(label+' · DSPy examples',base,[
      ['Base','Shared city and guided rules.'],
      ['DSPy','Append fixed demonstrations compiled offline for this model and domain.','','Base']
    ],{guidedHost:true, provider, panel:'examples'});
  study('Luna · GEPA','luna-off',[
    ['A','Original rules and one terminal function.','1'],['B','Shared city glossary and seven terminal functions.','','A'],
    ['C','GEPA replaces decision guidance.','','B'],['D','GEPA supplements B.','','B']
  ]);
  study('Luna · Beyond GEPA','luna-off',[
    ['B','Shared rules.'],['G','Frozen GEPA replacement.','','B'],['S','SIMBA appends rules.','','G'],
    ['M','MIPROv2 searches instructions and examples.','','G'],['V','Factual verifier after the first read.','v','G'],['H','MIPROv2 with the factual verifier.','v','M']
  ]);
  study('Luna · Effort','luna-low', ['G','M','V','H'].flatMap(k=>['off','low'].map(e=>[
    k+' '+e, (['G','V'].includes(k)?'GEPA':'MIPROv2')+' actor with reasoning '+e+(['V','H'].includes(k)?' and a separate factual verifier.':'.'),
    (e==='off'?'0':'l')+(['V','H'].includes(k)?'v':''),e==='low'?k+' off':undefined
  ])));
  study('Luna · Verifier effort','luna-low',['V','H'].flatMap(arm=>
    ['off','low'].flatMap(actor=>['off','low'].map(checker=>[
      arm+' '+actor+' / '+checker, (arm==='V'?'GEPA':'MIPROv2')+' actor '+actor+' with a separate verifier set to '+checker+'.',
      'v'+(actor==='off'?'0':'l'),checker==='low'?arm+' '+actor+' / off':undefined
    ]))));
  study('Luna · Low','luna-low',[
    ['B','Shared rules.'],['G','Frozen GEPA.'],['M','Frozen MIPROv2.'],['D','Two examples.','','B'],
    ['F','Four examples.','','B'],['T','New MIPROv2 search.'],['E','GEPA refinement.','','T']
  ]);
  study('Luna · Evidence','luna-low',[
    ['B','Shared rules.'],['H','Proof planning with candidate row pairs.','i','B'],['M','MIPROv2 evidence policy.','i','H'],['E','GEPA after MIPROv2.','i','M']
  ]);
  for(const name of ['Precision','Confirmation','Pricing stress']) study('Luna · '+name,'luna-low',[
    ['B','Shared rules.'],['M','MIPROv2.','i'],['E','GEPA refinement.','i','M'],['L','Compact guidance.','i'],
    ['C','Deterministic checks on B drafts. No extra actor call.','e','B'],['P','Deterministic checks on L drafts. No extra actor call.','ei','L']
  ],{replay:true});
  study('Luna · Recovery','luna-low',[
    ['U','Schemas only, no system instructions.','1'],['A','Adds original host instructions.','1','U'],
    ['B','Shared rules and seven functions.','','A'],['H','Adds the evidence index and native or inline checks.','c','B'],
    ['L','Compact guide.','c','H'],['M','MIPROv2 policy.','c','H'],['E','GEPA after MIPROv2.','c','M'],['G','GEPA directly on the compact guide.','c','L']
  ]);
  study('Luna · Dialogue','luna-low',[
    ['B','Shared rules without check.'],['H','Astra-designed checked control.','c','B'],['K','H with full history.','cf','H'],
    ['D','Intent-first company policy.','c','H'],['S','Evidence-first company policy.','c','H'],
    ['M','MIPROv2 from D.','c','D'],['E','GEPA from S.','c','S'],['C','Revised instructions with bounded history.','c'],
    ['R','Revision with full history.','cf','C'],['N','MIPROv2 from R.','cf','R'],['G','GEPA from R.','cf','R']
  ],{panel:'dialogue'});
  window.ATLAS={setups,families,studies,proposal};
})();
