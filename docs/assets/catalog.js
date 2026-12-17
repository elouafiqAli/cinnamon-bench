// Standalone data reader. Records and model output are always inserted as text.
(() => {
  "use strict";
  const tabs = {
    cases:"Tasks", responses:"Answers", scores:"Task scores", receipts:"Requests",
    scripts:"When to ask", observations:"City records", sources:"Sources", downloads:"Downloads"
  };
  const studies = {original:"Original", trial:"Follow-up", control:"Errand control"};
  const when = {stated:"Given now", remembered:"Given earlier", missing:"Missing"};
  const errands = {
    M71:"Repair clinic", M73:"Print workshop", M13:"Library", M61:"Map kiosk",
    L1B:"Bakery", L5B:"Laundry", L4B:"Nail salon", L6B:"Bike shop"
  };
  const hasScript = id => Object.hasOwn(errands, id.split("-")[1]);
  const studyTab = tab => ["cases","responses","scores","receipts"].includes(tab);
  const tableRoute = (tab, id, arm) => "#data/"+tab+(id ? "/"+encodeURIComponent(id) : "")+
    (studyTab(tab) && arm && arm!=="original" ? "/"+arm : "");
  const repo = "https://github.com/elouafiqAli/cinnamon-bench/blob/main/";
  const license = repo+"LICENSE.md";
  const pageSize = 15;
  const files = new Map();
  // Keep table position across visits without writing searches to the URL or storage.
  const state = new Map();
  const order = new Intl.Collator("en", {numeric:true, sensitivity:"base"});
  const cmp = (a,b) => typeof a === "number" && typeof b === "number" ? a-b : order.compare(a,b);
  const label = value => String(value ?? "").replaceAll("_"," ").replace(/^\w/, c => c.toUpperCase());
  const num = n => Number(n).toLocaleString("en-US");
  const present = v => v !== "" && v != null;
  const elapsed = n => present(n) ? (n / 1000).toFixed(2) + " s" : "—";
  const cents = (n,digits=5) => present(n) ? window.cents(n,digits) : "—";
  const clean = s => s.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();
  const paths = {
    archive:"M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
    search:"M17 10.5A6.5 6.5 0 1 1 4 10.5a6.5 6.5 0 0 1 13 0ZM16 16l5 5",
    next:"m9 5 7 7-7 7", prev:"m15 5-7 7 7 7", link:"M6 18 18 6M7 6h11v11",
    cases:"M4 5h12v15H4zM8 9h4M8 13h4M8 2h12v14",
    responses:"M3 4h14v10H8l-5 4ZM9 17h8l4 4V8h-1",
    observations:"M3 4h18v16H3zM3 9h18m-12 0v11m-6-6h18",
    sources:"M3 8 12 3l9 5ZM5 11v6m5-6v6m4-6v6m5-6v6M3 20h18",
    receipts:"M5 3h14v18l-3-2-4 2-4-2-3 2ZM9 8h6m-6 4h6m-6 4h2",
    scripts:"M13 2a9 9 0 0 1 0 18h-3l-6 2 1-5A9 9 0 0 1 13 2ZM10 9a2.5 2.5 0 1 1 3 2.45v1M13 15h.01",
    scores:"M3 20h18M5 16v-5h3v5m3 0V4h3v12m3 0V8h3v8",
    shop:"M4 10v10h16V10M2 9l3-5h14l3 5a3 3 0 0 1-5 2 3 3 0 0 1-5 0 3 3 0 0 1-5 0 3 3 0 0 1-5-2ZM9 20v-5h6v5",
    books:"M3 4h4v16H3ZM7 6h4v14H7Zm6 0 4-1 4 14-4 1Z",
    park:"M8 21v-6M3 16l3-6H4l4-8 4 8h-2l3 6ZM17 21v-8m-3-1a4 4 0 1 1 2 2M2 21h20",
    play:"M2 20 7 4h10l5 16M5 8h14M10 8v7m4-7v7m-5 1h6",
    court:"M2 5h20v14H2ZM2 8h20M2 16h20M12 4v16M6 8v8m12-8v8M6 12h12",
    water:"M12 2c4 6 7 9 7 12a7 7 0 0 1-14 0c0-3 3-6 7-12ZM8 14a4 4 0 0 0 4 4",
    map:"M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3ZM9 3v15m6-12v15",
    sort:"M8 18V6l-3 3m3-3 3 3m5-3v12l-3-3m3 3 3-3",
    down:"M12 4v16l-5-5m5 5 5-5", up:"M12 20V4l-5 5m5-5 5 5",
    file:"M5 3h9l5 5v13H5ZM14 3v5h5M9 12h6m-6 4h6"
  };
  function icon(key) {
    const ns="http://www.w3.org/2000/svg", svg=document.createElementNS(ns,"svg");
    const path=document.createElementNS(ns,"path");
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("aria-hidden","true");
    path.setAttribute("d",paths[key]);
    svg.append(path);
    return svg;
  }
  function node(tag, cls, ...children) {
    const n = document.createElement(tag);
    if (cls) n.className = "cat-" + cls;
    n.append(...children.filter(v => v != null));
    return n;
  }
  function link(href, ...content) {
    const a = node("a", "", ...content);
    if (/^(#|https:\/\/|data\/)/.test(href) || href==="effort/index.html") a.href = href;
    return a;
  }
  function file(name, ...content) {
    const a = link("data/"+name, ...content);
    a.download = name.replaceAll("/","-");
    return a;
  }
  function button(title, fn, ...content) {
    const b = node("button","",...content);
    b.type="button";
    b.setAttribute("aria-label",title);
    b.onclick = fn;
    return b;
  }
  const muted = text => node("small","muted",text);
  const route = (id,model,arm) => {
    const page = arm==="control" ? "control" : arm==="trial" ? "trial" : "conversations";
    return "#"+page+"/"+[id,model].filter(Boolean).map(encodeURIComponent).join("/");
  };
  const openCase = r => link(route(r.id,r.modelKey,r.arm),"Read conversation ",icon("link"));
  function scriptLink(id) {
    if (!hasScript(id)) return null;
    return link(tableRoute("scripts",id),"What if a detail changed?",icon("link"));
  }
  const role = (n,r,title) => {
    n.setAttribute("role",r);
    n.setAttribute("aria-label",title);
    return n;
  };
  function properties(entries) {
    return node("dl","props",...Object.entries(entries).map(([key,val]) =>
      node("div","",node("dt","",label(key)),node("dd","",present(val) ? val : "—"))));
  }
  function raw(data) {
    return node("details","raw",node("summary","","View record as JSON"),node("pre","",JSON.stringify(data,null,2)));
  }
  function attribution(s) {
    return node("div","credits",
      node("p","",s.attribution || s.city + " · " + s.name),
      s.notice ? node("p","",s.notice) : null,
      s.terms_notice ? node("details","raw",node("summary","","Full publisher notice"),node("p","",s.terms_notice)) : null,
      node("p","",link(s.url,"Publisher’s catalog")," · ",link(s.terms,s.license || "Source terms"),s.item_url ? " · " : null, s.item_url ? link(s.item_url,"Dataset metadata") : null));
  }
  function load(name) {
    if (!files.has(name)) {
      files.set(name, fetch("data/"+name).then(r => {
        if (!r.ok) throw Error("Unavailable file");
        return name.endsWith("json") ? r.json() : r.text();
      }).catch(e => {files.delete(name); throw e;}));
    }
    return files.get(name);
  }
  // Receipts are fixed-schema CSV. Preserve missing numeric values as null.
  function parseReceipts(csv, local=false) {
    const [header,...lines] = csv.trim().split(/\r?\n/);
    const fields = header.split(",");
    if (!["case_id",local ? "seq" : "id","model","phase","status","cost_usd"].every(k=>fields.includes(k)))
      throw Error("Invalid receipt columns");
    const numeric = /^(id|seq|http_status|latency_ms|.*_(?:tokens|rate|usd))$/;
    return lines.map(line => {
      const values = Array.from((line+",").matchAll(/(?:"((?:[^"]|"")*)"|([^",]*)),/g),
        m => m[1] == null ? m[2] : m[1].replaceAll('""','"'));
      if (values.length !== fields.length) throw Error("Invalid receipt");
      return Object.fromEntries(fields.map((f,i) => {
        if (!numeric.test(f)) return [f,values[i]];
        if (values[i] === "") return [f,null];
        const value=Number(values[i]);
        if (!Number.isFinite(value)) throw Error("Invalid numeric receipt value");
        return [f,value];
      }));
    });
  }
  const outcome = v => v == null ? "Unscored" : v ? "Pass" : "Fail";
  const badge = text => node("span",["Pass","Settled"].includes(text) ? "good" : "neutral",text);
  const preview = text => node("div","preview",text);

  const caseCol = {
    title:"Conversation", key:r=>r.id, style:"code",
    show:r => r.link === false ? r.id : link(route(r.id,r.modelKey,r.arm),r.id,icon("link"))
  };
  const cityCol = {title:"City", key:r=>r.city,style:"city"};
  const modelCol = {title:"Model", key:r=>r.model,style:"model",show:r=>{
    const [name,...parts]=r.model.split(" · ");
    return node("span","model-name",window.modelMark(r.modelKey),
      node("span","",name,parts.length ? muted(parts.join(" · ")) : null));
  }};
  const timeCol = {title:"Latency", key:r=>r.latency,show:r=>elapsed(r.latency),style:"number"};
  const cityFilter = ["All cities","city"];
  const modelFilter = ["All models","model"];
  const suiteFilter = ["All sets","group"];
  const suiteName = s => ({matched:"City pairs",local:"Errands",showcase:"City highlights",
    classic:"Quick questions",context:"Memory tests"}[s] || label(s));
  const location = c => c.city==="Classic" ? "Fictional" : c.city;
  const summary = task => node("div","",preview(task.turns[0].prompt),muted(task.title || label(task.family)));
  const resultFilter = ["All results","status"];
  const displayAnswer = t => t.answer || (t.decision==="invalid" ? "No valid reply" : "Reply withheld");
  function casesTab(study,arm) {
    const rows=study.cases.map(c => ({
      id:c.id,arm,city:location(c),group:suiteName(c.suite),family:label(c.family),data:c
    }));
    const priority=["local","matched","showcase","context","classic"];
    rows.sort((a,b) => priority.indexOf(a.data.suite)-priority.indexOf(b.data.suite)
      || cmp(a.data.pair,b.data.pair) || a.data.depth-b.data.depth || cmp(a.city,b.city));
    return {
      rows, hint:"Search tasks", item:"task",
      description:"Select an ID to read the conversation. Expand its row for the answer key, scores and request costs.",
      filters:[cityFilter,suiteFilter,["All topics","family"]],
      columns:[caseCol,
        {title:"First question",key:r=>r.data.turns[0].prompt,style:"wide",show:r=>summary(r.data)},
        cityCol,{title:"Set",key:r=>r.group,show:r=>node("div","",r.group,
          r.data.suite==="context" ? muted(r.data.depth+" interruptions") : null)},
        {title:"Turns",key:r=>r.data.turns.length,style:"number"}],
      detail:r=>node("div","",
        node("div","links",openCase(r),...["responses","scores","receipts"].map(tab=>
          link(tableRoute(tab,r.id,arm),tabs[tab])),scriptLink(r.id)),
        ...r.data.turns.map((t,i) => node("div","turn",
          node("b","","Turn "+(i+1)), node("p","",t.prompt),
          node("p","",node("strong","","Reference · "),t.reference),raw(t))))
    };
  }

  function resultsTab(study,models,cases,arm,byTurn) {
    const rows=[];
    for (const result of study.results) {
      const c=cases.get(result.case_id);
      const row={id:c.id, city:location(c), group:suiteName(c.suite), arm,
        model:models.get(result.model), modelKey:result.model, task:c};
      if (byTurn) {
        result.turns.forEach((t,i) => rows.push({...row,
          status:outcome(t.passed), latency:t.latency_ms, data:{
            case_id:c.id,suite:c.suite,model:result.model,turn:i+1,
            prompt:c.turns[i].prompt,reference:c.turns[i].reference,...t}
        }));
      } else {
        rows.push({...row, status:outcome(result.passed), latency:result.latency_ms, data:result});
      }
    }
    const byTask=new Map(study.cases.map((c,i)=>[c.id,i]));
    rows.sort((a,b)=>byTask.get(a.id)-byTask.get(b.id) || (byTurn && a.data.turn-b.data.turn) || cmp(a.model,b.model));
    const jump = r => node("div","links",openCase(r),
      link(tableRoute(byTurn ? "scores" : "responses",r.id,arm),byTurn ? "Task scores" : "All answers"),
      link(tableRoute("receipts",r.id,arm),"Requests"),scriptLink(r.id));
    const check = {title:"Result",key:r=>r.status,show:r=>badge(r.status)};
    const filters=[modelFilter,cityFilter,suiteFilter,resultFilter];
    if (!byTurn) return {
      rows, filters, hint:"Search scores", item:"score",
      description:"Each row covers one conversation. Every turn must pass. Costs use list prices in US cents. The files use US dollars.",
      columns:[caseCol,modelCol,
        {title:"Task",key:r=>r.task.turns[0].prompt,show:r=>summary(r.task)},check,
        {title:"Calls",key:r=>r.data.calls,style:"number"},timeCol,
        {title:"Cost",key:r=>r.data.cost_usd,style:"number",show:r=>cents(r.data.cost_usd)}],
      detail:r=>node("div","",jump(r),properties({
        "Turns passed":r.data.turns.filter(t=>t.passed).length+" of "+r.data.turns.length,
        "Estimated with cache reads":cents(r.data.cache_adjusted_usd),
        ...(r.data.review ? {"Blind review":r.data.review.score+"/20"} : {})}),
        ...r.data.turns.map((t,i)=>node("div","turn",node("b","","Turn "+(i+1)+" · "+outcome(t.passed)),
          node("p","",r.task.turns[i].prompt),node("p","",displayAnswer(t)))),raw(r.data))
    };
    return {
      rows, filters, hint:"Search answers", item:"turn",
      description:"Expand a turn to check the app action, lookups and citations against the reference answer. AI replies can contain errors.",
      columns:[caseCol,modelCol,
        {title:"AI answer",key:r=>r.data.answer,style:"wide",show:r=>node("div","",
          preview(displayAnswer(r.data)),muted("Turn "+r.data.turn+" · "+r.group))},check,timeCol],
      detail:r=>node("div","",jump(r),
        node("div","turn",node("b","","Turn "+r.data.turn),node("p","",r.data.prompt),
          node("p","",node("strong","","AI answer · "),displayAnswer(r.data)),
          node("p","",node("strong","","Reference · "),r.data.reference)),
        properties({Action:r.data.decision,"Tools used":r.data.reads?.join(", "),
          "Records cited":r.data.evidence?.join(", "),"Critical error":r.data.critical ? "Yes" : "No"}),raw(r.data))
    };
  }

  async function receiptsTab(study,models,cases,arm,local) {
    const rates=new Map(study.models.map(m=>[m.key,m]));
    const ledgers=arm==="trial" ? [["experiment/receipts.csv","F","Follow-up"],["luna/receipts.csv","R","Luna reasoning"]] :
      arm==="control" ? [["local/control/receipts.csv","C","Errand control"]] :
      [["receipts.csv","","City"],...local ? [["local/receipts.csv","L","Guided errand"],
        ["local/control/receipts.csv","C","Errand control"]] : []];
    const completed=results=>new Set(results.filter(r=>r.turns?.length).map(r=>r.case_id+"/"+r.model));
    const primary=completed(study.results), controls=completed(local?.control || []);
    const rows=(await Promise.all(ledgers.map(async ([path,prefix,experiment])=>{
      const receipts=parseReceipts(await load(path),!!prefix);
      // Keep each published receipt's original CSV position when the setup scope changes.
      return receipts.flatMap((v,i)=>{
        if (arm==="trial" && !models.has(v.model)) return [];
        const m=rates.get(v.model);
        const earlier=m?.prior_rejections;
        v.provider ??= earlier?.receipt_ids.includes(v.id) ? earlier.provider : m?.provider;
        // A CSV sequence restarts at each case. Prefix the row number for display.
        if (prefix) Object.assign(v,{id:prefix+"-"+(i+1),experiment,
          input_rate:m.input_rate,output_rate:m.output_rate,cached_rate:m.cached_rate});
        const control=prefix==="C";
        const supported=["primary","canary","full","probe","city","guided"].includes(v.phase);
        const phase=label(v.phase.replace(/^interrupted(\d+)/,"interrupted $1"));
        return {
          id:v.case_id, city:cases.get(v.case_id)?.city, model:models.get(v.model) || v.model,
          modelKey:v.model, provider:v.provider, arm:control ? "control" : arm, status:label(v.status),
          link:supported && v.status==="settled" && cases.has(v.case_id) &&
            (control ? controls : primary).has(v.case_id+"/"+v.model),
          phase:(prefix==="F" ? "" : experiment+" · ")+phase, latency:v.latency_ms, data:v
        };
      });
    }))).flat();
    const price = v => v.cache_adjusted_usd ?? v.cost_usd;
    const qty = n => present(n) ? num(n) : "—";
    return {
      rows, hint:"Search requests", item:"request",
      description:"One turn can take several API requests. Costs in US cents include reported cache discounts. Held requests lack usage data.",
      filters:[modelFilter,["All providers","provider"],["All phases","phase"],["All statuses","status"]],
      columns:[
        {title:"Request",key:r=>r.data.id,show:r=>node("div","","#"+r.data.id,muted(r.phase))},modelCol,caseCol,
        {title:"Status",key:r=>r.status,show:r=>badge(r.status)},
        {title:"Tokens in / out",key:r=>r.data.input_tokens,style:"number",
          show:r=>qty(r.data.input_tokens)+" / "+qty(r.data.output_tokens)},timeCol,
        {title:"Cost",key:r=>price(r.data),style:"number",show:r=>cents(price(r.data))}],
      detail:r=>node("div","",properties({
        Provider:r.data.provider,Phase:r.phase,"HTTP status":r.data.http_status,"Cached tokens":qty(r.data.cached_tokens),
        ...(r.data.experiment ? {"Call in case":r.data.seq,"Cache writes":qty(r.data.cache_write_tokens),
          "Budget reservation":cents(r.data.reserved_usd)} : {}),
        "Input per 1M tokens":cents(r.data.input_rate,2),"Output per 1M tokens":cents(r.data.output_rate,2),
        "Cost before caching":cents(r.data.cost_usd),"Estimated cost":cents(price(r.data))}),
        r.link ? openCase(r) : null,raw(r.data))
    };
  }
  function scriptDetail(r) {
    const {card, trace, row, requests, reason} = r.data;
    const key = card.evaluator_only;
    const receipt = u => node("li","", u.status==="reserved" ? "Reserved fee" :
      num(u.input)+" tokens in · "+num(u.output)+" out", " · "+cents(u.usd)+" · "+elapsed(u.ms));
    return node("div","",
      node("div","links",link(r.href,"Compare two replies ",icon("link")),
        link(route(card.source_case,r.modelKey,"trial"),"Original task ",icon("link")),
        link("#methods/asking","How we scored it")),
      properties({
        "Script ID":card.id,"Earlier message":card.dialogue[0],"Key detail":key.needed_detail,
        "Expected first action":key.first_action,"Expected outcome":key.resolution
      }),
      ...trace.map((t,i) => node("div","turn",
        node("b","","Turn "+(i+1)+" · "+elapsed(t.latency_ms)),
        node("p","",t.prompt),node("p","",node("strong","","AI answer · "),displayAnswer(t)),
        properties({"App action":t.decision,"App check":outcome(t.passed),
          "Text rating":t.judge?.label || "Unavailable", "Question":t.judge?.question,
          "Tools used":t.reads?.join(", "),"Records cited":t.evidence?.join(", ")}))),
      reason ? node("p","","A service interruption ended the attempt. Its cost includes a reserve.") : null,
      row.eventual && !row.primary ? node("p","","A later reply resolved the request after an earlier miss.") : null,
      requests.length ? node("details","raw",node("summary","",requests.length+(requests.length===1 ? " model request · " : " model requests · ")+cents(row.usd)),
        node("ol","calls",...requests.map(receipt))) :
        node("p","","Historical attempt. Individual charges appear in the ",
          link(repo+"research/assistant-effort/evidence/usage.jsonl","Haiku pilot ledger"),"."),
      raw(r.data));
  }

  async function scriptsTab() {
    const [cards,summary,transcripts,ledger]=await Promise.all([
      load("effort/cards.json"), load("effort/summary.json"),
      load("effort/conversations.jsonl"), load("effort/usage.jsonl")
    ]);
    const models=new Map(summary.setups
      .filter(m=>window.benchLarge() || !window.isLargeSetup(m.key))
      .map(m=>[m.key, m.name]));
    const byId=new Map(cards.map(card=>[card.id,card]));
    const charges=new Map();
    // An interrupted call can have a reservation even when no turn was saved.
    for (const line of ledger.trim().split("\n")) {
      const call=JSON.parse(line);
      if (!models.has(call.setup)) continue;
      const id=call.name.split(".")[2];
      const key=call.setup+"/"+id;
      if (!charges.has(key)) charges.set(key,[]);
      charges.get(key).push(call);
    }
    const rows=[];
    for (const line of transcripts.trim().split("\n")) {
      const entry=JSON.parse(line);
      const {setup,row}=entry;
      if (!models.has(setup)) continue;
      const card=byId.get(row.id);
      const peer=setup==="meta-ember" ? "haiku" : "meta-ember";
      const requests=charges.get(setup+"/"+row.id) || [];
      rows.push({
        id:row.id, sourceId:card.source_case, city:card.city, group:when[card.condition],
        title:errands[card.source_case.split("-")[1]], latency:row.ms || null,
        modelKey:setup, model:models.get(setup), href:window.effortLink(row.id,setup,peer,"reader"),
        status:row.invalid ? "Invalid" : outcome(row.primary),
        data:{...entry, card, requests}
      });
    }
    rows.sort((a,b)=>cmp(a.id,b.id) || cmp(a.model,b.model));
    return {
      rows, item:"attempt", hint:"Search replies or script IDs",
      filters:[modelFilter,cityFilter,["When given","group"],resultFilter],
      description:"Each setup faced 48 scripts. Expand a row for the conversation, grades and request fees. Timing covers recorded turns. Costs include reserves and exclude grading.",
      columns:[
        {title:"Errand",key:r=>r.title,show:r=>node("div","",link(r.href,r.title," ",icon("link")),muted(r.city+" · "+r.group))},
        modelCol,
        {title:"User request",key:r=>r.data.card.dialogue[2],style:"wide",show:r=>preview(r.data.card.dialogue[2])},
        {title:"Result",key:r=>r.status,show:r=>badge(r.status)},
        {title:"Replies",key:r=>r.data.row.turns,style:"number"},timeCol,
        {title:"Cost",key:r=>r.data.row.usd,style:"number",show:r=>cents(r.data.row.usd)}
      ],
      detail:scriptDetail
    };
  }

  function cityRecords(snapshot) {
    const rows = snapshot.sources.flatMap(source => (snapshot.observations[source.key] || []).map(row => {
      const name=row.branch_?.replace("Washtington","Washington") || row.asset_name || row.name || row.park_name || row.label || row.park;
      const id=row.id ?? row.objectid ?? row.objectid_1 ?? row.park_no ?? row.branch_;
      const detail=row.address || row.address_911 || row.asset_addr ||
        (typeof row.location === "string" && row.location) || row.facility_n || row.age_range ||
        row.station_type || (row.court_number && "Court "+row.court_number);
      return {
        city:source.city, dataset:source.name, source, name, id, detail,
        data:{source:source.key,record:row}
      };
    }));
    return {
      rows, item:"record", hint:"Search places",
      description:"Expand a place to see the records we saved and who published them. Check with the publisher for current conditions.",
      filters:[cityFilter,["All datasets","dataset"]],
      columns:[
        {title:"Place",key:r=>r.name,style:"wide",show:r=>node("div","",r.name, r.detail ? muted(r.detail) : null)},
        cityCol,{title:"Dataset",key:r=>r.dataset},{title:"Record ID",key:r=>r.id}],
      detail:r=>node("div","",
        properties(Object.fromEntries(Object.entries(r.data.record).map(([k,v])=>
          [k, v && typeof v==="object" ? JSON.stringify(v) : v]))),
        attribution(r.source),r.data.record.category ? link("#shops/"+r.city.toLowerCase()+"/"+r.data.record.category+"/"+r.id,"See this storefront on the map ",icon("link")) : null,raw(r.data))
    };
  }
  function sourceSymbol(key) {
    if (key.includes("library")) return "books";
    return ({chi_business_licenses:"shop",osm_phl:"map",phl_market:"shop",
      phl_water:"water",phl_tennis:"court",phl_play:"play"})[key] || "park";
  }
  function sourcesTab(snapshot) {
    return {
      rows:snapshot.sources.map(s=>({
        city:s.city,title:s.name,terms:s.license,count:snapshot.observations[s.key]?.length ?? 0,data:s
      })),
      item:"source",hint:"Search sources",
      description:"Select a dataset to browse its records. Expand a row for the publisher, fields and reuse terms.",
      filters:[cityFilter,["All licenses","terms"]],
      columns:[
        {title:"Dataset",key:r=>r.title,style:"wide",show:r=>node("div","source",
          node("span","symbol",icon(sourceSymbol(r.data.key))),
          link("#data/observations/"+encodeURIComponent(r.data.key),r.title," ",icon("link")))},
        cityCol,{title:"Updated",key:r=>r.data.updated},
        {title:"Records",key:r=>r.count,show:r=>num(r.count),style:"number"},
        {title:"Terms",key:r=>r.terms,show:r=>link(r.data.terms,r.terms)}],
      detail:r=>node("div","",attribution(r.data),properties({
        "Retrieved":r.data.retrieved,"Source ID":r.data.key,
        "Published fields":(r.data.observed_fields || r.data.fields)?.split(",").join(", ") ||
          [...new Set(snapshot.observations[r.data.key].flatMap(Object.keys))].join(", "),
        "Published SHA-256":r.data.observed_sha256 || r.data.sha256}),raw(r.data))
    };
  }

  async function snapshots() {
    const [city,...shops]=await Promise.all([
      load("observations.json"),load("local/chicago.json"),load("local/philadelphia.json")
    ]);
    const sources=[], observations={};
    for (const {city,sources:[source],places} of shops) {
      sources.push({...source,city,license:source.license || "ODbL 1.0"});
      observations[source.key]=places;
    }
    return {sources:[...sources,...city.sources],observations:{...observations,...city.observations}};
  }

  async function readTab(tab,study,arm,local) {
    if (tab==="scripts") return scriptsTab();
    if (tab==="observations" || tab==="sources") {
      const sourceData=await snapshots();
      return tab==="sources" ? sourcesTab(sourceData) : cityRecords(sourceData);
    }
    if (!local && arm!=="original") throw Error("Neighborhood data unavailable");
    if (arm==="control") study={...study,results:local.control};
    else if (arm==="trial") {
      const lab=await window.loadLab();
      const models=lab.models.filter(m=>m.profile!=="original");
      const allowed=new Set(models.map(m=>m.key));
      study={...study,models,results:lab.results.filter(r=>allowed.has(r.model))};
    }
    // Use the scripts as published, without the reader's extra lookup rows.
    if (local) study={...study,cases:arm==="control" ? local.controlCases :
      [...local.cases,...study.cases.filter(c=>c.suite!=="local")]};
    if (tab==="cases") return casesTab(study,arm);
    const models=new Map(study.models.map(m=>[m.key,window.setupName?.(m) || m.name]));
    const cases=new Map(study.cases.map(c=>[c.id,c]));
    if (tab==="receipts") return receiptsTab(study,models,cases,arm,local);
    return resultsTab(study,models,cases,arm,tab==="responses");
  }

  function saveRows(tab, rows, study, arm) {
    const payload = {
      table:tab, study:studyTab(tab) ? studies[arm] : undefined, reuse:license, rows:rows.map(r=>r.data),
      ...(["responses","scores","scripts"].includes(tab) ? {notice:"AI-generated replies can contain errors.",
        models:Object.fromEntries(rows.map(r=>[r.modelKey,r.model]))} : {}),
      ...(rows.some(r=>r.data.suite==="local" || r.task?.suite==="local" || r.sourceId?.includes("-L")) ? {neighborhoods:{
        attribution:"City of Chicago, Department of Business Affairs and Consumer Protection · © OpenStreetMap contributors",
        philadelphia:"https://www.openstreetmap.org/copyright",chicago:"https://data.cityofchicago.org/d/r5kz-chrr",
        notice:"Prices, stock, appointments and trips are simulated."
      }} : {}),
      sources:tab==="observations" ? [...new Set(rows.map(r=>r.source))] :
        (["cases","responses","scores","scripts"].includes(tab) ? study.sources : undefined)
    };
    const url = URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}));
    const a=document.createElement("a");
    a.href=url;
    a.download="cinnamon-bench-"+tab+(arm==="original" ? "" : "-"+arm)+".json";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function pathsIntoData() {
    const picks=[
      ["shop","Philadelphia","Which market takes SNAP?", "Read the answers", "#data/responses/PHL-S3B"],
      ["receipts","Chicago","How much did a stock check cost?", "Inspect requests", "#data/receipts/CHI-L1B"],
      ["scripts","Both cities","When should it ask for a detail?", "Explore 48 scripts", "#data/scripts"]
    ];
    return role(node("div","picks",...picks.map(([symbol,city,title,action,href])=>
      link(href, node("span","symbol",icon(symbol)), node("div","",
        muted(city),node("b","",title),node("span","pick-link",action," →"))))),"navigation","Explore an example");
  }
  function hero() {
    return node("div","hero",node("div","",
      node("h1","","Benchmark ",node("em","","data"))),
      node("div","bundle",link("#conversations",icon("responses"),"Conversations"),
        link("#shops",icon("map"),"Storefronts"),
        link("#compare",icon("scores"),"Compare")));
  }
  function localNotice() {
    return node("aside","local",node("span","","Stock, bookings, prices and travel times are simulated."),
      link("https://data.cityofchicago.org/d/r5kz-chrr","City of Chicago · Business Licenses"),
      link("https://www.openstreetmap.org/copyright","© OpenStreetMap contributors"),
      link("data/local/philadelphia.json","Philadelphia data · ODbL 1.0"));
  }
  function archive(name,title,description,report,items) {
    const zip=file(name+".zip",icon("archive"),"Download ZIP");
    zip.setAttribute("aria-label","Download ZIP for "+title);
    zip.className="cat-archive";
    return node("section","package",node("div","",
      node("h2","",title),node("p","",description)),
      node("div","links",zip,file(name+".zip.sha256","SHA-256 checksum"),
        link(repo+report+".md","Read the study ",icon("link"))),
      node("details","files",node("summary","","Individual files ("+items.length+")"),
        node("div","filelist",...items.map(([path,info])=>file(path,
          node("span","",path,muted(info)),icon("archive"))))));
  }
  function effortFiles() {
    const items=[
      ["cards.json","48 requests and answer keys"],
      ["conversations.jsonl","Recorded replies and actions"],
      ["usage.jsonl","Request and cost records"],
      ["audit.json","Judge controls and independent checks"],
      ["summary.json","Results by setup"],
      ["manifest.json","File checksums"]
    ];
    return node("section","effort",
      node("div","",
        node("h2","","When to ask"),
        node("p","","In 32 scripts the user gave the deciding detail. In 16 the assistant needed to ask. These source files include every setup in the study."),
        node("div","links",link("#effort/CHI-L1B-missing/meta-ember/haiku","Read the replies"),
          link("#data/scripts","Browse attempts"),link("#methods/asking","Verify offline")),
        node("p","","In the ",link("effort/index.html","earlier Haiku study"),", we tested one extra sentence on the same 48 scripts. This comparison reuses Haiku’s answers from the unchanged prompt.")),
      node("div","filelist",...items.map(([path,info])=>file("effort/"+path,
        node("span","",path,muted(info)),icon("archive")))));
  }
  function library() {
    return node("section","library",
      node("p","hint",node("strong","","Full archives. "),"Downloads retain all published setups and original checksums. For a filtered extract, use Export JSON in the tables. Files use US dollars. Keep source credits and AI disclosures with extracts. ",
        link(license,"Reuse terms")," · ",link("#methods/reproduce","Reproduce the study")),
      effortFiles(),
      node("div","packages",
        archive("commuter-bench","City tasks","160 tasks, eight models and nine public datasets.","DATA",[
          ["study.json","Tasks, model answers and scores"],
          ["observations.json","City records and source details"],
          ["receipts.csv","Individual request costs"],
          ["cases.jsonl","Tasks and expected evidence"],
          ["turns.jsonl","AI answers by turn"],
          ["scores.csv","Scores by task and model"],
          ["manifest.json","File list and checksums"]
        ]),
        archive("neighborhoods","Neighborhood errands","24 errands with two versions of the directory and instructions.","NEIGHBORHOODS",[
          ["local/cases.json","Guided tasks and expected evidence"],
          ["local/results.json","Guided answers and tool calls"],
          ["local/records.json","Lookup records and simulated offers"],
          ["local/receipts.csv","Guided request costs"],
          ["local/spend.json","Guided cost summary"],
          ["local/control/cases.json","Control tasks and expected evidence"],
          ["local/control/records.json","Control lookup records"],
          ["local/control/spend.json","Control cost summary"],
          ["local/control/results.json","Control answers and tool calls"],
          ["local/control/receipts.csv","Control request costs"],
          ["local/chicago.json","Chicago storefronts and attribution"],
          ["local/philadelphia.json","Philadelphia storefronts under ODbL 1.0"],
          ["local/review.json","Blind review totals"],
          ["local/pins.json","Seven map positions"],
          ["local/manifest.json","File list and checksums"]
        ]),
        archive("experiment","Follow-up","Recorded follow-up runs on the same 184 tasks, including Luna with reasoning off.","EXPERIMENT",[
          ["experiment/models.json","Model settings and rates"],
          ["experiment/results.json","Follow-up responses and tool calls"],
          ["experiment/analysis.json","Task scores and paired comparisons"],
          ["experiment/review.json","Masked qualitative review"],
          ["experiment/receipts.csv","Follow-up request costs, including interruptions"],
          ["experiment/spend.json","Follow-up cost summary"],
          ["experiment/manifest.json","File list and checksums"]
        ]),
        archive("luna","Luna reasoning","GPT-6 Luna on all 184 tasks with reasoning set to low.","LUNA",[
          ["luna/models.json","Model settings and rates"],
          ["luna/results.json","Answers, scores and tool calls"],
          ["luna/receipts.csv","Individual request costs"],
          ["luna/spend.json","Cost summary"],
          ["luna/manifest.json","File list and checksums"]
        ])));
  }

  function navigation(tab,arm,id) {
    const bar=role(node("div","tabs"),"navigation","Data tables");
    for (const [key,name] of Object.entries(tabs)) {
      const byCase=studyTab(key) && key!=="cases" ? id : null;
      const a=link(tableRoute(key,byCase,arm),icon(key==="downloads" ? "archive" : key),name);
      if (tab===key) a.setAttribute("aria-current","page");
      bar.append(a);
    }
    return bar;
  }

  function switchStudy(tab,arm,byCase,partial) {
    const nav=role(node("div","studies"),"navigation","Study");
    for (const [key,name] of Object.entries(studies)) {
      if (partial && key!=="original") continue;
      if (key==="control" && byCase && byCase.suite!=="local") continue;
      const a=link(tableRoute(tab,byCase?.id,key),name);
      if (key===arm) a.setAttribute("aria-current","page");
      nav.append(a);
    }
    const note=partial ? "Neighborhood files couldn’t load. Showing city data only." : arm==="trial" ?
      node("span","",window.benchLarge() ? "Eleven follow-up setups. " : "Six compact follow-up setups. ",
        link("#trial/CHI-L1B/luna-low/luna-off","Compare Luna’s answers →")) :
      arm==="control" ? "We used an earlier directory and instructions. Gemini 3.5 Flash-Lite finished 11 of 24 errands." :
      tab==="receipts" ? "Includes the city tasks, guided errands, errand control and repeat runs." :
      "Eight models tried 160 city tasks and 24 guided errands.";
    return node("div","study",nav,node("p","",note));
  }

  function renderRows(body, spec, rows, offset) {
    const fragment=document.createDocumentFragment();
    rows.forEach((r,index) => {
      const id="cat-detail-"+(offset+index);
      const summary=node("tr","summary");
      const expanded=node("tr","detail");
      const content=node("td","");
      content.colSpan=spec.columns.length+1;
      expanded.id=id;
      expanded.hidden=true;
      expanded.append(content);
      const toggle=button("Details for "+spec.item+" "+(offset+index+1),()=>{
        expanded.hidden=!expanded.hidden;
        toggle.setAttribute("aria-expanded",String(!expanded.hidden));
        if(!expanded.hidden && !content.hasChildNodes()) content.append(spec.detail(r));
      },icon("next"));
      toggle.setAttribute("aria-expanded","false");
      toggle.setAttribute("aria-controls",id);
      summary.append(node("td","toggle",toggle));
      for(const col of spec.columns) {
        const value=col.show ? col.show(r) : col.key(r);
        const cell=node("td",col.style,present(value) ? value : "—");
        cell.dataset.label=col.title;
        summary.append(cell);
      }
      summary.onclick=e=>{
        if (!e.target.closest("a,button") && !getSelection()?.toString()) toggle.click();
      };
      fragment.append(summary,expanded);
    });
    body.replaceChildren(fragment);
  }

  function explorer(panel, study, tab, spec, filters, arm, byCase, source) {
    const partial=!study.cases.some(c=>c.suite==="local");
    const controls=node("div","filters");
    const query=node("input","");
    query.type="search";
    query.placeholder=spec.hint;
    query.autocomplete="off";
    query.setAttribute("aria-label",spec.hint);
    query.value=filters.query;
    controls.append(node("div","search",icon("search"),query));
    const selects=spec.filters.map(([title,key])=>{
      const select=node("select","");
      select.setAttribute("aria-label",title);
      select.add(new Option(title,""));
      const unique = new Set(spec.rows.map(r=>r[key]).filter(present));
      for(const value of [...unique].sort(cmp)) select.add(new Option(value,value));
      select.value=filters[key] || "";
      if (!select.value) delete filters[key];
      select.onchange=()=>{ filters[key]=select.value; refresh(); };
      controls.append(select);
      return select;
    });
    const filterButton=button("Show or hide filters",()=>{
      const expanded=controls.classList.toggle("cat-open");
      filterButton.setAttribute("aria-expanded",String(expanded));
    },"Filter");
    filterButton.className="cat-filter-button";
    controls.insertBefore(filterButton,selects[0]);
    const clear=button("Reset filters",()=>{
      query.value="";
      selects.forEach((s,i)=>{s.value=""; delete filters[spec.filters[i][1]];});
      refresh();
      query.focus();
    },"Reset");
    clear.className="cat-reset";
    const count=node("span","");
    count.setAttribute("role","status");
    const save=button("Download matching rows as JSON",()=>saveRows(tab,matching,study,arm),
      icon("archive"),"Export JSON");
    const total=muted("");
    const toolbar=node("div","bar",node("div","",count,clear,total));
    const sortPicker=node("select","sort");
    sortPicker.setAttribute("aria-label","Sort rows");
    sortPicker.add(new Option("Sort by…",""));
    spec.columns.forEach((col,i)=>{
      sortPicker.add(new Option(col.title+" ↑",i+"-asc"));
      sortPicker.add(new Option(col.title+" ↓",i+"-desc"));
    });
    sortPicker.onchange=()=>{
      const [index,direction]=sortPicker.value.split("-");
      filters.sort=index ? Number(index) : null;
      filters.reverse=direction==="desc";
      refresh();
    };
    const tools=node("div","tools",sortPicker,save);
    toolbar.append(tools);
    const columns=node("tr","",node("th","toggle",node("span","sr","Details")));
    const body=node("tbody","");
    const table=node("table","table",node("thead","",columns),body);
    table.classList.add("cat-rows-"+tab);
    table.setAttribute("aria-label",tabs[tab]);
    table.tabIndex=-1;
    const empty=node("p","empty","No matches. Try a different search or reset the filters.");
    const previous=button("Previous page",()=>change(filters.page-1),icon("prev"));
    const next=button("Next page",()=>change(filters.page+1),icon("next"));
    const page=node("select","");
    page.setAttribute("aria-label","Page");
    page.onchange=()=>change(Number(page.value));
    const pages=node("span","");
    const range=node("span","");
    const pager=node("div","pager",range,node("div","",previous,page,pages,next));
    const headers=spec.columns.map((col,i)=>{
      const sort=button("Sort by "+col.title,()=>{
        const same=filters.sort===i;
        filters.reverse=same && !filters.reverse;
        filters.sort=i;
        refresh();
      },col.title,icon("sort"));
      const th=node("th",col.style,sort);
      th.scope="col";
      th.setAttribute("aria-label",col.title);
      columns.append(th);
      return th;
    });
    const guide=tab==="cases" && !partial ? link(tableRoute("responses","CHI-L1B",arm),"Compare the bakery answers →") :
      tab==="scripts" ? link("#methods/asking","How the scripts work") :
      tab==="receipts" ? link("#methods/cost","Cost calculator") :
      tab==="scores" || tab==="responses" ? link("#methods/grading","Scoring rules") : null;
    panel.replaceChildren(node("p","hint",spec.description," ",guide),
      node("div","frame",studyTab(tab) ? switchStudy(tab,arm,byCase,partial) : null,
        controls,toolbar,table,empty,pager));
    let matching;
    function change(index) {
      filters.page=index;
      redraw();
      table.focus({preventScroll:true});
      toolbar.scrollIntoView({block:"start"});
    }
    function redraw() {
      const start=filters.page*pageSize, end=Math.min(matching.length,start+pageSize);
      renderRows(body,spec,matching.slice(start,end),start);
      previous.disabled=filters.page===0;
      next.disabled=end>=matching.length;
      page.value=String(filters.page);
      range.textContent=num(start+1)+"–"+num(end)+" of "+num(matching.length);
    }
    function refresh(reset=true) {
      // Clearing a named task or source must also clear its deep link. Keep
      // free-text searches local and carry the chosen study between tables.
      if ((byCase && query.value!==byCase.id) || (source && filters.dataset!==source.dataset)) {
        const key=tableRoute(tab,null,arm);
        history.replaceState(history.state,"",key);
        state.set(key,filters);
        panel.parentNode.querySelector(".cat-tabs").replaceWith(navigation(tab,arm));
        panel.querySelector(".cat-study")?.replaceWith(switchStudy(tab,arm,null,partial));
        byCase=source=null;
      }
      filters.query=query.value;
      const terms=clean(query.value.trim()).split(/\s+/).filter(Boolean);
      const active=spec.filters.map(f=>f[1]).filter(k=>filters[k]);
      matching=spec.rows.filter(row=>{
        if (!active.every(key=>row[key]===filters[key])) return false;
        if (!terms.length) return true;
        if (byCase && query.value===byCase.id) return row.id===byCase.id || row.sourceId===byCase.id;
        row.search ??= clean([row.task?.title,row.task?.turns.map(t=>t.prompt).join(" "),row.title,row.model,row.city,row.group,row.family,row.dataset,
          row.status,JSON.stringify(row.data)].join(" ").replaceAll("_"," "));
        return terms.every(term=>row.search.includes(term) || row.search.includes(term.replaceAll("_"," ")));
      });
      if (filters.sort!=null) {
        const by=spec.columns[filters.sort].key;
        matching.sort((a,b)=>{
          const x=by(a),y=by(b);
          if(!present(x)||!present(y)) return Number(present(y))-Number(present(x));
          return (filters.reverse?-1:1)*cmp(x,y);
        });
      }
      headers.forEach((h,i)=>{
        if(i===filters.sort) h.setAttribute("aria-sort",filters.reverse?"descending":"ascending");
        else h.removeAttribute("aria-sort");
        h.querySelector("svg").replaceWith(icon(i!==filters.sort?"sort":filters.reverse?"down":"up"));
      });
      clear.hidden=!terms.length&&!active.length;
      filterButton.textContent=active.length ? "Filter ("+active.length+")" : "Filter";
      if (active.length && !reset) controls.classList.add("cat-open");
      filterButton.setAttribute("aria-expanded",String(controls.classList.contains("cat-open")));
      sortPicker.value=filters.sort==null ? "" : filters.sort+(filters.reverse ? "-desc" : "-asc");
      const n=matching.length;
      if (tab==="receipts") {
        const sum=matching.reduce((n,r)=>n+(r.data.cache_adjusted_usd ?? r.data.cost_usd ?? 0),0);
        const unknown=matching.filter(r=>!present(r.data.cache_adjusted_usd ?? r.data.cost_usd)).length;
        total.textContent=unknown && unknown===matching.length ? "Cost unavailable" :
          "Estimated total "+cents(sum)+(unknown ? " · "+num(unknown)+" unpriced" : "");
      } else if (tab==="scripts" && n) {
        total.hidden=false;
        const passed=matching.filter(r=>r.data.row.primary).length;
        const timed=matching.map(r=>r.latency).filter(present).sort((a,b)=>a-b);
        const middle=Math.floor(timed.length/2);
        const median=timed.length%2 ? timed[middle] : timed.length ? (timed[middle-1]+timed[middle])/2 : null;
        const mean=matching.reduce((sum,r)=>sum+r.data.row.usd,0)/n;
        total.textContent=num(passed)+" passed · "+elapsed(median)+" median ("+num(timed.length)+" timed) · "+cents(mean,4)+" mean fee";
      } else total.hidden=true;
      count.textContent = num(n)+(n===spec.rows.length?"":" of "+num(spec.rows.length))+" "+spec.item+(spec.rows.length===1?"":"s");
      save.disabled=n===0;
      empty.hidden=!!n;
      table.hidden=!n;
      const last=Math.ceil(n/pageSize);
      pager.hidden=last<=1;
      if (reset || filters.page>=last) filters.page=0;
      page.replaceChildren(...Array.from({length:last},(_,i)=>new Option("Page "+(i+1),i)));
      pages.textContent="of "+num(last);
      redraw();
    }
    query.oninput=()=>refresh();
    refresh(false);
  }

  window.renderData = async (root,study,segments=[],local)=>{
    const tab=Object.hasOwn(tabs,segments[0]) ? segments[0] : "cases";
    const arm=studyTab(tab) && Object.hasOwn(studies,segments.at(-1)) ? segments.at(-1) : "original";
    let byCase=studyTab(tab) && study.cases.find(c=>c.id===segments[1]);
    const section=node("section","explorer",node("p","empty","Loading "+tabs[tab].toLowerCase()+"…"));
    section.dataset.tab=tab;
    const wrapper=node("div","catalog",hero(), !segments.length && study?.cases ? pathsIntoData() : null,
      navigation(tab,arm,byCase?.id),section,localNotice());
    root.replaceChildren(wrapper);
    if (tab==="downloads") {
      section.replaceChildren(library());
      return;
    }
    try {
      const spec=await readTab(tab,study,arm,local);
      if (!root.contains(wrapper)) return;
      if (tab==="scripts" && segments[1] && spec.rows.some(r=>r.id===segments[1] || r.sourceId===segments[1])) {
        byCase={id:segments[1]};
      }
      const source=tab==="observations" && spec.rows.find(r=>r.source.key===segments[1]);
      const key=tableRoute(tab,null,arm);
      // Explicit task and dataset links must always open the named selection.
      const filters=source || byCase ? {query:byCase?.id || "",page:0,dataset:source?.dataset} :
        state.get(key) || {query:"",page:0};
      if (!source && !byCase) state.set(key,filters);
      explorer(section,study,tab,spec,filters,arm,byCase,source);
    } catch {
      section.replaceChildren(node("p","empty","This table couldn’t load. ",
        button("Retry loading the table",()=>window.renderData(root,study,segments,local),"Try again"),
        " or ",link("#data/downloads","download the files"),"."));
    }
  };
})();
