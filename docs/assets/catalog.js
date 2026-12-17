// Standalone data reader. Records and model output are always inserted as text.
(() => {
  "use strict";
  const tabs = {
    cases: "Cases", responses: "Model responses", observations: "City records",
    sources: "Sources", receipts: "Request receipts"
  };
  const license = "https://github.com/elouafiqAli/commuter-bench/blob/main/LICENSE.md";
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
  const usd = n => present(n) ? "$" + Number(n).toFixed(7) : "—";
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
    if (/^(#|https:\/\/|data\/)/.test(href)) a.href = href;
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
  const route = (c,m,control=false) => (control ? "#control/" : "#conversations/") +
    encodeURIComponent(c) + (m ? "/" + encodeURIComponent(m) : "");
  const openCase = (id,m,control=false) => link(route(id,m,control),
    control ? "Open control conversation " : "Open conversation ", icon("link"));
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
  const outcome = v => v == null ? "Unscored" : v ? "Pass" : "Miss";
  const badge = text => node("span",["Pass","Settled"].includes(text) ? "good" : "neutral",text);
  const preview = text => node("div","preview",text);

  const caseCol = {
    title:"Case", key:r=>r.id, style:"code",
    show:r => r.link === false ? r.id : link(route(r.id,r.modelKey,r.control),r.id,icon("link"))
  };
  const cityCol = {title:"City", key:r=>r.city,style:"city"};
  const modelCol = {title:"Model", key:r=>r.model,style:"model",
    show:r=>node("span","model-name",window.modelMark(r.modelKey) || "",r.model)};
  const timeCol = {title:"Latency", key:r=>r.latency,show:r=>elapsed(r.latency),style:"number"};
  const cityFilter = ["All cities","city"];
  const modelFilter = ["All models","model"];
  const suiteFilter = ["All suites","group"];
  const suiteName = s => s === "matched" ? "City pairs" : s === "local" ? "Local errands" : label(s);
  function casesTab(study) {
    const rows = study.cases.map(c => ({
      id:c.id,city:c.city,group:suiteName(c.suite),family:label(c.family),data:c
    }));
    const priority = ["local","matched","context","showcase","classic"];
    rows.sort((a,b) => priority.indexOf(a.data.suite)-priority.indexOf(b.data.suite)
      || cmp(a.data.pair,b.data.pair) || a.data.depth-b.data.depth || cmp(a.city,b.city));
    return {
      rows, hint:"Search questions or case IDs", item:"case",
      description:"Each case is a scripted conversation. Expand a row to see every question and reference answer.",
      filters:[cityFilter,suiteFilter,["All tasks","family"]],
      columns:[caseCol,
        {title:"First question",key:r=>r.data.turns[0]?.prompt,style:"wide",show:r=>preview(r.data.turns[0]?.prompt)},
        cityCol,{title:"Task",key:r=>r.family,show:r=>node("div","",r.family,muted(r.group))},
        {title:"Turns",key:r=>r.data.turns.length,style:"number"}],
      detail:r=>node("div","",properties({
        Suite:r.group,Task:r.family,"Pair ID":r.data.pair,
        ...(r.data.suite==="context" ? {"Intervening exchanges":r.data.depth} : {})}),
        ...r.data.turns.map((t,i) => node("div","turn",
          node("b","","Turn "+(i+1)), node("p","",t.prompt),
          node("p","",node("strong","","Reference · "),t.reference),raw(t))),
        node("div","links",openCase(r.id),
          link("#data/responses/"+encodeURIComponent(r.id),"Compare model responses"),
          link("#data/receipts/"+encodeURIComponent(r.id),"View request receipts")))
    };
  }
  function responsesTab(study, models, cases) {
    const rows = study.results.flatMap(result => {
      const c=cases.get(result.case_id);
      return (result.turns || []).map((t,i) => ({
        id:result.case_id, city:c?.city, group:suiteName(c?.suite), model:models.get(result.model) || result.model,
        modelKey:result.model, status:outcome(t.passed), latency:t.latency_ms, link:!!c,
        data:{case_id:result.case_id,suite:c?.suite,model:result.model,turn:i+1,
          prompt:c?.turns[i]?.prompt, reference:c?.turns[i]?.reference, ...t}
      }));
    });
    return {
      rows, hint:"Search answers or case IDs", item:"response",
      description:"One AI-generated answer per turn. Pass and miss reflect automated checks. Answers can contain errors.",
      filters:[modelFilter,cityFilter,suiteFilter,["All results","status"]],
      columns:[caseCol,modelCol,
        {title:"AI answer",key:r=>r.data.answer,style:"wide",show:r=>node("div","",
          preview(r.data.answer || "Answer unavailable"),muted("Turn "+r.data.turn+" · "+r.group))},
        {title:"Check",key:r=>r.status,show:r=>badge(r.status)},timeCol],
      detail:r=>node("div","",
        node("div","turn",node("b","","Turn "+r.data.turn),node("p","",r.data.prompt),
          node("p","",node("strong","","AI answer · "),r.data.answer || "Answer unavailable"),
          node("p","",node("strong","","Reference · "),r.data.reference)),
        properties({Decision:r.data.decision,"Tools read":r.data.reads?.join(", "),
          "Evidence IDs":r.data.evidence?.join(", "),Latency:elapsed(r.latency)}),
        r.link ? openCase(r.id,r.modelKey) : null,raw(r.data))
    };
  }

  async function receiptsTab(study, models, cases) {
    // The neighborhood files number calls within a case. Give each CSV row a
    // distinct browser ID without overwriting its original sequence or phase.
    const rates=new Map(study.models.map(m=>[m.key,m]));
    const missing=[];
    async function localRows(control) {
      try {
        const name=control ? "local/control/receipts.csv" : "local/receipts.csv";
        const data=parseReceipts(await load(name),true);
        return data.map((v,i)=>{
          const model=rates.get(v.model);
          return {...v,id:(control ? "C-" : "L-")+(i+1),experiment:control ? "Local control" : "Local guided",
            input_rate:model?.input_rate ?? null,output_rate:model?.output_rate ?? null,cached_rate:model?.cached_rate ?? null};
        });
      } catch {
        missing.push(control ? "local control receipts" : "local guided receipts");
        return [];
      }
    }
    async function controlResults() {
      try {
        const data=await load("local/control/results.json");
        return Array.isArray(data) ? data : data.results || [];
      } catch {
        missing.push("control transcript links");
        return [];
      }
    }
    const hasLocal=study.cases.some(c=>c.suite==="local");
    const [base,guided,control,controlRuns]=await Promise.all([
      load("receipts.csv"),hasLocal ? localRows(false) : [],hasLocal ? localRows(true) : [],
      hasLocal ? controlResults() : []
    ]);
    const completed=results=>new Set(results.filter(r=>r.turns?.length).map(r=>r.case_id+"/"+r.model));
    const primary=completed(study.results), comparison=completed(controlRuns);
    const rows = [...parseReceipts(base),...guided,...control].map(v => {
      const m=rates.get(v.model);
      const earlier=m?.prior_rejections;
      v.provider ??= earlier?.receipt_ids.includes(v.id) ? earlier.provider : m?.provider;
      const isControl=v.experiment==="Local control";
      const supported=v.experiment || ["primary","canary"].includes(v.phase);
      const target=isControl ? comparison : primary;
      return {
        id:v.case_id, city:cases.get(v.case_id)?.city, model:models.get(v.model) || v.model,
        modelKey:v.model, provider:v.provider, control:isControl, status:label(v.status),
        link:!!supported && v.status==="settled" && cases.has(v.case_id) && target.has(v.case_id+"/"+v.model),
        phase:(v.experiment ? v.experiment+" · " : "")+label(v.phase), latency:v.latency_ms, data:v
      };
    });
    const price = v => v.cache_adjusted_usd ?? v.cost_usd;
    const qty = n => present(n) ? num(n) : "—";
    return {
      rows, hint:"Search request or case IDs", item:"request",
      description:"Each row is one API request. USD estimates use the recorded rates and reported cache reads. L marks guided local requests and C marks local controls."+
        (missing.length ? " Missing "+missing.join(", ")+". Totals cover loaded receipts only." : ""),
      filters:[modelFilter,["All providers","provider"],["All phases","phase"],["All statuses","status"]],
      columns:[
        {title:"Request",key:r=>r.data.id,show:r=>node("div","","#"+r.data.id,muted(r.phase))},modelCol,caseCol,
        {title:"Status",key:r=>r.status,show:r=>badge(r.status)},
        {title:"Tokens in / out",key:r=>r.data.input_tokens,style:"number",
          show:r=>qty(r.data.input_tokens)+" / "+qty(r.data.output_tokens)},timeCol,
        {title:"Cost",key:r=>price(r.data),style:"number",show:r=>usd(price(r.data))}],
      detail:r=>node("div","",properties({
        Provider:r.data.provider,Phase:r.phase,"HTTP status":r.data.http_status,"Cached tokens":qty(r.data.cached_tokens),
        ...(r.data.experiment ? {"Call in case":r.data.seq,"Cache writes":qty(r.data.cache_write_tokens),
          "Budget reservation":usd(r.data.reserved_usd)} : {}),
        "Input per 1M tokens":usd(r.data.input_rate),"Output per 1M tokens":usd(r.data.output_rate),
        "Cost before caching":usd(r.data.cost_usd),"Estimated cost":usd(price(r.data))}),
        r.link ? openCase(r.id,r.modelKey,r.control) : null,raw(r.data))
    };
  }
  function cityRecords(snapshot) {
    const rows = snapshot.sources.flatMap(source => (snapshot.observations[source.key] || []).map(row => {
      const name=row.branch_?.replace("Washtington","Washington") || row.asset_name || row.name || row.park_name || row.label || row.park;
      const id=row.objectid ?? row.objectid_1 ?? row.park_no ?? row.branch_;
      const detail=row.address || row.address_911 || row.asset_addr ||
        (typeof row.location === "string" && row.location) || row.facility_n || row.age_range ||
        row.station_type || (row.court_number && "Court "+row.court_number);
      return {
        city:source.city, dataset:source.name, source, name, id, detail,
        data:{source:source.key,record:row}
      };
    }));
    return {
      rows, item:"record", hint:"Search names or addresses",
      description:"Public records from city registers. Dates and field coverage vary by source. They describe past conditions. Current availability may differ.",
      filters:[cityFilter,["All datasets","dataset"]],
      columns:[
        {title:"Place",key:r=>r.name,style:"wide",show:r=>node("div","",r.name, r.detail ? muted(r.detail) : null)},
        cityCol,{title:"Dataset",key:r=>r.dataset},{title:"Record ID",key:r=>r.id}],
      detail:r=>node("div","",
        properties(Object.fromEntries(Object.entries(r.data.record).map(([k,v])=>
          [k, v && typeof v==="object" ? JSON.stringify(v) : v]))),
        attribution(r.source),raw(r.data))
    };
  }
  function sourcesTab(snapshot) {
    return {
      rows:snapshot.sources.map(s=>({
        city:s.city,title:s.name,terms:s.license,count:snapshot.observations[s.key]?.length ?? 0,data:s
      })),
      item:"source",hint:"Search datasets or fields",
      description:"Each source has its own terms. Expand a row for attribution, field names and the publisher’s catalog.",
      filters:[cityFilter,["All licenses","terms"]],
      columns:[
        {title:"Dataset",key:r=>r.title,style:"wide",show:r=>node("div","",r.title,
          muted(link("#data/observations/"+encodeURIComponent(r.data.key),"Browse records ",icon("link"))))},
        cityCol,{title:"Updated",key:r=>r.data.updated},
        {title:"Records",key:r=>r.count,show:r=>num(r.count),style:"number"},
        {title:"Terms",key:r=>r.terms,show:r=>link(r.data.terms,r.terms)}],
      detail:r=>node("div","",attribution(r.data),properties({
        "Retrieved":r.data.retrieved,"Source ID":r.data.key,
        "Published fields":(r.data.observed_fields || r.data.fields).split(",").join(", "),
        "Published SHA-256":r.data.observed_sha256}),raw(r.data))
    };
  }

  async function readTab(tab,study) {
    if (tab === "cases") return casesTab(study);
    if (tab === "observations" || tab === "sources") {
      const sourceData = await load("observations.json");
      return tab === "sources" ? sourcesTab(sourceData) : cityRecords(sourceData);
    }
    const models=new Map(study.models.map(m=>[m.key,m.name]));
    const cases=new Map(study.cases.map(c=>[c.id,c]));
    if (tab === "responses") return responsesTab(study,models,cases);
    return receiptsTab(study,models,cases);
  }

  function saveRows(tab, rows, study) {
    const payload = {
      table:tab, reuse:license, rows:rows.map(r=>r.data),
      ...(rows.some(r=>r.data.suite==="local") ? {neighborhoods:{
        attribution:"City of Chicago, Department of Business Affairs and Consumer Protection · © OpenStreetMap contributors",
        philadelphia:"https://www.openstreetmap.org/copyright",chicago:"https://data.cityofchicago.org/d/r5kz-chrr",
        notice:"Prices, stock, appointments and trips are simulated."
      }} : {}),
      sources:tab==="observations" ? [...new Set(rows.map(r=>r.source))] :
        (["cases","responses"].includes(tab) ? study.sources : undefined)
    };
    const url = URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}));
    const a=document.createElement("a");
    a.href=url;
    a.download="commuter-bench-"+tab+".json";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function localNotice() {
    return node("aside","local",node("p","",link("#shops","Neighborhood errands ",icon("link")),
      " · Storefronts come from public records. Prices, stock, appointments and trips are simulated."),
      node("p","",link("https://data.cityofchicago.org/d/r5kz-chrr","City of Chicago · Business Licenses"),
        " · ",link("data/local/chicago.json","Chicago data")," · ",
        link("https://www.openstreetmap.org/copyright","© OpenStreetMap contributors"),
        " · ",link("data/local/philadelphia.json","Philadelphia data · ODbL 1.0")));
  }
  function downloads() {
    const packageLink = file("commuter-bench.zip",icon("archive"),"City study",node("span","","ZIP"));
    const errandsLink = file("neighborhoods.zip",icon("archive"),"Errands",node("span","","ZIP"));
    errandsLink.className=packageLink.className="cat-archive";
    return node("div","hero",node("div","",
      node("h1","","Data ",node("em","","explorer")),
      node("p","","Browse the original conversations, city records and costs. For the follow-up, ",link("#lab","open the agent lab")," or ",file("experiment.zip","download its data"),".")),
      node("div","bundle",errandsLink,packageLink, node("p","",link("#methods","Methods")," · ",link(license,"Reuse terms"))));
  }
  function library() {
    return node("section","library",node("h2","","Files and reuse"),
      node("p","","Keep city attribution with the records you reuse. ",
        link(license,"Read the license")," and ",link("#methods","how we ran the benchmark"),"."),
      node("div","filelist",...[
        ["experiment.zip","Agent lab with cases and responses"],
        ["experiment.zip.sha256","Agent lab archive checksum"],
        ["experiment/models.json","Model settings and rates"],
        ["experiment/results.json","Follow-up responses and tool calls"],
        ["experiment/analysis.json","Task scores and paired comparisons"],
        ["experiment/review.json","Masked qualitative review"],
        ["experiment/receipts.csv","Follow-up request costs, including interruptions"],
        ["experiment/spend.json","Follow-up cost summary"],
        ["neighborhoods.zip","Neighborhood errands and control files"],
        ["neighborhoods.zip.sha256","Errand archive checksum"],
        ["local/manifest.json","Errand file list and checksums"],
        ["local/cases.json","Neighborhood scripts and expected evidence"],
        ["local/review.json","Blinded writing review totals"],
        ["local/pins.json","Seven scripted map positions"],
        ["local/spend.json","Guided metering summary"],
        ["local/results.json","Guided local answers and tool calls"],
        ["local/records.json","Local lookup records and simulated offers"],
        ["local/receipts.csv","Guided local request costs"],
        ["local/control/cases.json","Control scripts and expected evidence"],
        ["local/control/records.json","Control lookup records"],
        ["local/control/spend.json","Control metering summary"],
        ["local/control/results.json","Control answers and tool calls"],
        ["local/control/receipts.csv","Control request costs"],
        ["local/chicago.json","Chicago storefronts and attribution"],
        ["local/philadelphia.json","Philadelphia storefronts under ODbL 1.0"],
        ["commuter-bench.zip","Original city study archive"],
        ["study.json","City cases, model answers and scores"],
        ["observations.json","City records and source details"],
        ["receipts.csv","Individual request costs"],
        ["cases.jsonl","Cases and expected evidence"],
        ["turns.jsonl","AI answers by turn"],
        ["scores.csv","Scores by case and model"],
        ["manifest.json","File list and checksums"],
        ["commuter-bench.zip.sha256","Archive checksum"]
      ].map(([name,info])=>file(name,icon("file"),node("span","",name,muted(info)),icon("archive")))));
  }
  function navigation(tab) {
    const bar=role(node("div","tabs"),"navigation","Data tables");
    for (const [key,name] of Object.entries(tabs)) {
      const a=link("#data/"+key,icon(key),name);
      if (tab===key) a.setAttribute("aria-current","page");
      bar.append(a);
    }
    return bar;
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

  function explorer(panel, study, tab, spec, filters) {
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
    const clear=button("Reset filters",()=>{
      query.value="";
      selects.forEach((s,i)=>{s.value=""; delete filters[spec.filters[i][1]];});
      refresh();
      query.focus();
    },"Reset");
    clear.className="cat-reset";
    const count=node("span","");
    count.setAttribute("role","status");
    const save=button("Download matching rows as JSON",()=>saveRows(tab,matching,study),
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
    panel.replaceChildren(node("p","hint",spec.description," ",link("#methods","Methods")),
      node("div","frame",controls,toolbar,table,empty,pager));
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
      filters.query=query.value;
      const terms=clean(query.value.trim()).split(/\s+/).filter(Boolean);
      const active=spec.filters.map(f=>f[1]).filter(k=>filters[k]);
      matching=spec.rows.filter(row=>{
        if (!active.every(key=>row[key]===filters[key])) return false;
        if (!terms.length) return true;
        row.search ??= clean([row.title,row.model,row.city,row.group,row.family,row.dataset,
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
      sortPicker.value=filters.sort==null ? "" : filters.sort+(filters.reverse ? "-desc" : "-asc");
      const n=matching.length;
      if (tab==="receipts") {
        const sum=matching.reduce((n,r)=>n+(r.data.cache_adjusted_usd ?? r.data.cost_usd ?? 0),0);
        const unknown=matching.filter(r=>!present(r.data.cache_adjusted_usd ?? r.data.cost_usd)).length;
        total.textContent=unknown && unknown===matching.length ? "Cost unavailable" :
          "Estimated total "+usd(sum)+(unknown ? " · "+num(unknown)+" unpriced" : "");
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

  window.renderData = async (root,study,segments=[])=>{
    const tab=Object.hasOwn(tabs,segments[0]) ? segments[0] : "cases";
    const section=node("section","explorer",node("p","empty","Loading "+tabs[tab].toLowerCase()+"…"));
    const wrapper=node("div","catalog",downloads(),localNotice(),navigation(tab),section,library());
    root.replaceChildren(wrapper);
    try {
      const spec=await readTab(tab,study);
      if (!root.contains(wrapper)) return;
      const source=tab==="observations" ? spec.rows.find(r=>r.source.key===segments[1]) : null;
      const byCase=["responses","receipts"].includes(tab) && study.cases.find(c=>c.id===segments[1]);
      const key=source?.source.key || (byCase ? tab+"/"+byCase.id : tab);
      if(!state.has(key)) state.set(key,{query:byCase?.id || "",page:0,dataset:source?.dataset});
      explorer(section,study,tab,spec,state.get(key));
    } catch {
      section.replaceChildren(node("p","empty","This table couldn’t load. ",
        button("Retry loading the table",()=>window.renderData(root,study,segments),"Try again"),
        " or download the files below."));
    }
  };
})();
