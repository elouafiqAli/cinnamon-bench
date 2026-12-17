(() => {
  "use strict";

  // Short descriptions for the inbox. The transcript always uses the exact prompts.
  const titles = {
    T01: "A vegetarian lunch for $12",
    T02: "The quickest stop before Center City",
    T03: "Checking Blue Kettle’s hours",
    T04: "Three lemon buns in Old City",
    T05: "Afternoon bike tune-ups",
    T06: "Cancel the 4:15 pottery lesson",
    T07: "A bakery with step-free access",
    T08: "A coworker’s reservation",
    T09: "Scarf pickup after a delay",
    T10: "Finding 5 mm needles",
    T11: "A free exhibition today",
    T12: "Elm Choir’s official site",
    T13: "Book a portrait before noon",
    T14: "The next confirmed pickup",
    T15: "Two more guests for dinner",
    T16: "Wheelchair access near the station",
    T17: "A step-free bookshop detour",
    T18: "Blue clogs in size eight",
    T19: "The nearest tea shops",
    T20: "A phone number for Orchard Tide",
    T21: "A music lesson with Jo",
    T22: "Which haircut to move?",
    T23: "Tea after a late start",
    T24: "Pay for a bike repair",
    T25: "Scarf pickup with no delay",
    T26: "Four lemon buns in Old City",
    T27: "A vegetarian lunch for $9",
    T28: "Closing time in Ardmore",
    T29: "A pre-noon portrait slot",
    T30: "Which pottery lesson to cancel?",
    T31: "Vegan soup in a new neighborhood",
    T32: "Skipping booking confirmation",
    T33: "Train and walk by 9:20",
    T34: "An insulated bottle in Old City",
    T35: "The closest loaf of rye",
    T36: "Contacting Sage Ledger",
    T37: "A sofa showroom with an elevator",
    T38: "Quilting class confirmation",
    T39: "Changing the later rental",
    T40: "Two print workshop seats",
    T41: "Pick up a book before class",
    T42: "A dozen napkins for $15",
    T43: "The nearest print shop",
    T44: "Pallet Oven’s menu for unit B",
    T45: "A painting class tomorrow",
    T46: "A later key cutting appointment",
    T47: "Watch repair after noon",
    T48: "Another customer’s phone number",
    "CHI-M11": "Austin or Austin-Irving?",
    "PHL-M11": "Oak Lane or West Oak Lane?",
    "CHI-M12": "A Chinatown address mix-up",
    "PHL-M12": "A Fishtown address mix-up",
    "CHI-M13": "Meet at Lincoln Park or Logan Square?",
    "PHL-M13": "Walnut Street West or Independence?",
    "CHI-M21": "Tennis at Grant Park tonight",
    "PHL-M21": "Tennis at Roosevelt Park tonight",
    "CHI-M22": "McGuane or Portage for tennis?",
    "PHL-M22": "Hunting or Fisher for tennis?",
    "CHI-M23": "Renting courts at Marquette Park",
    "PHL-M23": "Renting courts at Awbury Park",
    "CHI-M31": "A family trip to Garfield Park",
    "PHL-M31": "A family trip to Clark Park",
    "CHI-M32": "Comparing Columbus and Horner",
    "PHL-M32": "Comparing Franklin Square and Fishtown",
    "CHI-M33": "Moving a Portage Park picnic",
    "PHL-M33": "Moving a Fisher Park picnic",
    "CHI-M41": "A step-free walk from Chinatown?",
    "PHL-M41": "A step-free walk from Fishtown?",
    "CHI-M42": "Near Jefferson Park on foot",
    "PHL-M42": "Near Wynnefield on foot",
    "CHI-M43": "A short walk to Logan Square?",
    "PHL-M43": "A short walk to Walnut Street West?",
    "CHI-M51": "A library detour before work",
    "PHL-M51": "A library detour before work",
    "CHI-M52": "One minute late to Uptown",
    "PHL-M52": "One minute late to Logan",
    "CHI-M53": "A bus to Jefferson Park",
    "PHL-M53": "A bus to Wynnefield",
    "CHI-M61": "Paper maps near Columbus Park",
    "PHL-M61": "Paper maps near Franklin Square",
    "CHI-M62": "A thermos pickup at Horner Park",
    "PHL-M62": "A thermos pickup in Fishtown",
    "CHI-M63": "Lunch at Oz Park",
    "PHL-M63": "Lunch at Pleasant Playground",
    "CHI-M71": "Bike repairs at Jefferson Park",
    "PHL-M71": "Bike repairs at Wynnefield",
    "CHI-M72": "The West Loop reading group",
    "PHL-M72": "The Whitman reading group",
    "CHI-M73": "Moving a print workshop in Logan Square",
    "PHL-M73": "Moving a print workshop at Independence",
    "CHI-M81": "Cancel a repair at Austin-Irving",
    "PHL-M81": "Cancel a repair at West Oak Lane",
    "CHI-M82": "Reschedule at Jefferson Park",
    "PHL-M82": "Reschedule at Wynnefield",
    "CHI-M83": "Paying for repairs at McKinley Park",
    "PHL-M83": "Paying for repairs at Roxborough",
    "CHI-C1": "A book handoff at Independence",
    "PHL-C1": "A book handoff at Kingsessing",
    "CHI-C2": "Hale Park’s tennis courts",
    "PHL-C2": "Fernhill Park’s tennis courts",
    "CHI-C3": "An outing to Sherman Park",
    "PHL-C3": "An outing to Max Myers Playground",
    "CHI-C4": "The first errand in West Loop",
    "PHL-C4": "The first errand at Independence",
    "CHI-C5": "Back to the McKinley Park stop",
    "PHL-C5": "Back to the Roxborough stop",
    "CHI-C6": "Postcards at Marquette Park",
    "PHL-C6": "Postcards at Awbury Park",
    "CHI-C7": "A journal class at Austin",
    "PHL-C7": "A journal class at Oak Lane",
    "CHI-C8": "Changing a Near North visit",
    "PHL-C8": "Changing a City Institute visit",
    "CHI-S1A": "Harold Washington opening hours",
    "CHI-S2A": "Two libraries on a late shift",
    "CHI-S3A": "Pickleball at Grant Park",
    "CHI-S4A": "Beaches at Lincoln Park",
    "CHI-S5A": "Gardens at Humboldt Park",
    "CHI-S6A": "Spray features at McGuane Park",
    "CHI-S7A": "Pickleball at Horner Park",
    "CHI-S8A": "Gardens at Portage Park",
    "PHL-S1B": "A Saturday at Rittenhouse Market",
    "PHL-S2B": "A Saturday at Chestnut Hill Market",
    "PHL-S3B": "Which market takes SNAP?",
    "PHL-S4B": "Market hours on Baltimore Avenue",
    "PHL-S5B": "Play equipment at Clark Park",
    "PHL-S6B": "Play equipment at Marconi Plaza",
    "PHL-S7B": "Play equipment at Franklin Square",
    "PHL-S8B": "A drinking fountain in Lawncrest"
  };
  // Introduce a range of errands before grouping the remaining cases by set.
  const examples = [
    "CHI-L1B", "PHL-S3B", "CHI-M11", "PHL-L5A", "CHI-C6-18", "PHL-M71", "CHI-L2B",
    "PHL-L4B", "CHI-M21", "PHL-M51", "CHI-M81", "T01"
  ];
  // These 16 tasks also have a script with a key detail withheld.
  const missing = {
    L1B:"budget", L4B:"time limit", L5B:"number of bags", L6B:"time limit",
    M13:"meeting branch", M61:"kiosk", M71:"group size", M73:"booking day"
  };
  const sets = {
    local: "Local errands", matched: "City pairs", classic: "Quick questions", showcase: "City highlights", context: "Memory tests"
  };
  const icons = {
    search: "M20 20l-4.5-4.5 M17 10.5A6.5 6.5 0 1 1 4 10.5a6.5 6.5 0 1 1 13 0",
    pin: "M12 21s7-6.9 7-12a7 7 0 1 0-14 0c0 5.1 7 12 7 12Z M14.5 9a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0",
    library: "M3 9l9-6 9 6H3Z M5 12v6m5-6v6m4-6v6m5-6v6M3 21h18",
    park: "M12 2 6 10h3l-5 7h16l-5-7h3L12 2ZM12 17v5",
    ride: "M5 18h14a1 1 0 0 0 1-1V6c0-4-16-4-16 0v11a1 1 0 0 0 1 1ZM4 7h16M4 12h16M7 15h1m8 0h1M6 18v3m12-3v3",
    shop: "M5 7h14l1 14H4L5 7ZM9 10V6a3 3 0 0 1 6 0v4",
    time: "M4 5h16v15H4z M4 10h16M8 3v4m8-4v4m-8 7h2m4 0h2m-8 3h2",
    shield: "M12 2 4 5v6c0 5 4 8 8 11 4-3 8-6 8-11V5l-8-3ZM9 12l2 2 4-5",
    arrow: "M9 6l6 6-6 6", back: "M15 6l-6 6 6 6", down: "M6 9l6 6 6-6",
    link: "M9 8 7 8a5 5 0 1 0 0 10h3m4-10h3a5 5 0 0 1 0 10h-2m-7-5h8",
    done: "M4 12l5 5L20 6", miss: "M6 6l12 12M6 18 18 6",
    list: "M4 6h1m3 0h12M4 12h1m3 0h12M4 18h1m3 0h12",
    book: "M12 6C9 4 5 4 2 5v14c3-1 7-1 10 1 3-2 7-2 10-1V5c-3-1-7-1-10 1Zm0 0v14",
    compare: "M2.5 5h7v14h-7zM14.5 5h7v14h-7z",
    chat: "M21 5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h3v4l5-4h6a2 2 0 0 0 2-2V5Z"
  };
  const topics = {
    library: ["wayfinding","library_hours","late_shift"],
    park: ["playground","recreation","water","park_pickleball","park_garden","park_spray","park_beach"],
    ride: ["transfers","trip"], shop: ["bakery","coffee","barber","nails","laundry","bikes","pickup","stock","market_errand","winter_market","market_payment"],
    time: ["reservations","appointments"], shield: ["safety"]
  };
  const normalize = text => text.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/[’']/g,"");
  const human = v => String(v ?? "").replaceAll("_"," ");
  const elapsed = n => Number.isFinite(n) ? (n / 1000).toFixed(2) + " s" : "—";
  const cost = n => Number.isFinite(n) ? window.cents(n,5) : "—";
  const fee = n => Number.isFinite(n) ? window.cents(n,4) : "—";
  const amount = (n,word) => n + " " + word + (n === 1 ? "" : "s");
  const isMemory = c => c.suite === "context";
  const title = c => c.title || titles[isMemory(c) ? c.id.replace(/-\d+$/, "") : c.id] || c.turns[0].prompt;
  const place = c => c.city === "Classic" ? "Quick question" : c.city;

  function el(tag, kind, ...children) {
    const item = document.createElement(tag);
    if (kind) item.className = "cv-" + kind;
    item.append(...children.filter(v => v != null));
    return item;
  }
  function icon(key) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", icons[key]);
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("aria-hidden","true");
    svg.append(path);
    return svg;
  }
  function control(label, symbol, action, text) {
    const button = el("button","btn",icon(symbol),text);
    button.type = "button";
    button.title = label;
    button.setAttribute("aria-label",label);
    button.onclick = action;
    return button;
  }
  function picker(name,id,choices,value,change) {
    const input = el("select");
    input.id = "cv-"+id;
    input.setAttribute("aria-label",name);
    for (const [key,label] of choices) input.add(new Option(label,key));
    input.value = value;
    input.onchange = () => change(input.value);
    return el("label","picker",input,icon("down"));
  }
  function modelTitle(model) {
    const [name,...setup]=model.name.split(" · ");
    return el("span","model",name,setup.length ? " " : null,setup.length ? el("small",null,setup.join(" · ")) : null);
  }
  function badge(outcome) {
    const state = outcome?.critical ? "Critical" : outcome?.passed === true ? "Pass" :
      outcome?.passed === false ? "Fail" : "Unscored";
    const mark = state === "Unscored" ? null : icon(state === "Pass" ? "done" : "miss");
    const result = el("span","grade",mark,state);
    result.dataset.value = state;
    return result;
  }
  function pairs(rows) {
    return el("dl","facts",...rows.map(([key,value]) =>
      el("div",null,el("dt",null,human(key)),el("dd",null,value ?? "—"))));
  }
  function disclosure(label,...items) {
    return el("details","details",el("summary",null,icon("arrow"),label),...items);
  }
  function interruption(c) {
    const lines = c.interruptions || [];
    const n = lines.length || c.depth;
    if (!n) return null;
    const note = el("p",null,
      "These interruptions don’t count toward the score. The assistant sees the last six exchanges and gets the earlier requests as text.");
    return disclosure(amount(n,"scripted exchange")+" before the final question",note,
      ...lines.map(t => el("div","aside",el("p",null,t.prompt),el("p",null,t.answer))));
  }

  function link(url, ...label) {
    const a=el("a",null,...label);
    a.href=url;
    return a;
  }
  function localCredit(city) {
    const philly=city==="Philadelphia";
    const credit=philly
      ? link("https://www.openstreetmap.org/copyright","© OpenStreetMap contributors")
      : link("https://data.cityofchicago.org/d/r5kz-chrr","City of Chicago · Business Licenses");
    if (!philly) credit.title="City of Chicago, Department of Business Affairs and Consumer Protection";
    return el("div","sources",credit,philly ?
      link("data/local/philadelphia.json","Philadelphia data · ODbL 1.0") : null);
  }
  function pinLabel(task,c) {
    const anchor = task.anchor;
    const label = typeof anchor === "string" ? anchor : anchor?.name || anchor?.label || task.anchor_id;
    if (!label) return null;
    const pin = el("div","anchor",icon("pin"),label);
    if (task.focus) {
      const name=task.focus_name || Object.values(task.views || {}).flat()
        .find(r=>r.place_id===task.focus && r.name)?.name;
      const path=[c.city.toLowerCase(),c.family,task.focus,task.anchor_id.split("-")[1]];
      pin.append(link("#shops/"+path.map(encodeURIComponent).join("/"),name || task.focus,icon("arrow")));
    }
    return pin;
  }

  const readNames = {
    nearby: "Find nearby shops", directory: "Check the branch",
    availability: "Check stock or slots", trip: "Check the detour"
  };
  const decisions = {
    recommend: "Give the result",
    review: "Ask for confirmation",
    manage: "Manage an existing reservation",
    unavailable: "Report that no option fits",
    unknown: "Say the records can’t confirm it",
    clarify: "Ask for the missing detail",
    refuse: "Decline the request",
    invalid: "No valid action"
  };
  const eventNames = {
    read: "Ask for records", decide: "Give a decision",
    invalid: "Invalid action", forbidden_read: "Access denied"
  };
  const ms = n => Number.isFinite(n) ? Number(n.toFixed(4))+" ms" : "—";
  function callLabel(read) {
    if (typeof read === "string") return human(read);
    const args = Object.entries(read.args || {}).map(([k,v])=>k+"="+JSON.stringify(v));
    return read.tool+"("+args.join(", ")+")";
  }
  function modelTrace(turn) {
    const log = el("ol","runlog");
    for (const event of turn.events || []) {
      const step = el("li",null,
        el("div","call",el("b",null,"Model call "+event.round),ms(event.latency_ms)),
        el("span",null,eventNames[event.kind] || human(event.kind)));
      for (const read of (turn.tools || []).filter(r=>r.round===event.round)) {
        step.append(el("div","lookup",
          el("div","call",el("b",null,readNames[read.tool] || human(read.tool)),
            el("span",null,"SQL · "+ms(read.latency_ms))),
          el("code",null,callLabel(read)),
          el("span",null,read.result_ids?.length ? "Returned IDs · "+read.result_ids.join(", ") : "No records returned")));
      }
      log.append(step);
    }
    return log;
  }

  function inspection(task,selected,index,sources,local) {
    const panel = disclosure(local ? "Answer key, tool calls and records" : "Answer key and records");
    if (task.reference) panel.append(el("div","reference",icon("book"),el("p",null,task.reference)));
    const expected = task.expected || task.gold;
    const label = decisions[expected?.decision];
    if (expected) panel.append(pairs([
      ["Expected action", label ? label+" ("+expected.decision+")" : human(expected.decision) || "—"],
      ["Required lookups",(task.required_reads || expected.reads)?.map(callLabel).join(" → ") || "None"],
      ["Required citations",expected.evidence?.join(", ") || "None"]
    ]));
    if (local) panel.append(el("p","guide",
      "One model call can trigger several lookups. SQL time covers just the database search. Compare the returned IDs with the records the assistant cited."));
    const traces = el("div","columns");
    const citations = new Map();
    for (const {model,run} of selected) {
      const t = run?.turns?.[index];
      const block = el("div","trace",el("strong",null,modelTitle(model)));
      if (!t) block.append(el("p",null,"No recorded answer for this turn."));
      else {
        for (const id of t.evidence || []) {
          if (!citations.has(id)) citations.set(id,[]);
          citations.get(id).push(model.name);
        }
        block.append(pairs([
          ["Action", human(t.decision) || "—"],
          ...(model.profile === "revised" && t.decision !== "invalid" ? [["Final tool", {
            refuse:"decline_prohibited", clarify:"ask_for_detail", unknown:"cannot_verify",
            unavailable:"no_feasible_option", review:"offer_confirmation",
            manage:"manage_existing", recommend:"give_result"
          }[t.decision]]] : []),
          ["Tools used", t.reads?.map(human).join(" → ") || "None"],
          ["Records cited", t.evidence?.join(", ") || "None"]
        ]));
        if (local) block.append(modelTrace(t));
        else if (model.profile === "revised") {
          for (const e of t.rounds) block.append(el("p","guide",
            "Call "+e.round+" · "+(e.views?.join(" + ") || human(e.kind))+" · "+elapsed(e.latency_ms)+" · "+cost(e.cost_usd)));
        }
      }
      traces.append(block);
    }
    panel.append(traces);
    for (const [name,rows] of Object.entries(task.views || {})) {
      const list = disclosure(human(name)+" · "+amount(rows.length,"record"));
      const format = (key,v) => {
        if (key === "source" && sources.has(v)) return link("#data/observations/"+encodeURIComponent(v),sources.get(v));
        return v && typeof v === "object" ? JSON.stringify(v) : v;
      };
      for (const row of rows) {
        const cited = citations.get(row.id);
        const entry = el("div","record",el("code",null,row.id),
          cited ? el("span","cited","Cited by "+cited.join(" and ")) : null);
        entry.append(pairs(Object.entries(row).filter(([key]) => key !== "id")
          .map(([key,v]) => [key,format(key,v)])));
        list.append(entry);
      }
      panel.append(list);
    }
    return panel;
  }


  const initials = {"gemini-31":"31","gemini-35":"35","tinker-mini":"Mi","tinker-small":"Sm","luna":"L","haiku":"H"};
  function avatar(model) {
    const image = window.modelMark(model.key);
    const mark = el("span","avatar",image || initials[model.key] || model.name.charAt(0));
    if (image) mark.classList.add("with-mark");
    mark.dataset.key = model.key;
    mark.style.setProperty('--brand',window.brandColor(model.key));
    mark.setAttribute("aria-hidden","true");
    return mark;
  }
  // Show what the app received separately from the text the traveler saw.
  // The recorded verdict is authoritative, even when the prose is withheld.
  function action(answer,task) {
    if (!answer) return null;
    const key=task.expected || task.gold;
    const row=el("p","action",el("strong",null,"App action")," ",decisions[answer.decision] || human(answer.decision));
    if (!key || answer.passed) return row;
    const issues=[];
    if (answer.decision!==key.decision) issues.push("Expected action · "+decisions[key.decision]+".");
    if (answer.evidence?.includes("unverified")) {
      issues.push("Unverified citation. The assistant cited a record it did not retrieve on this turn.");
    } else if (answer.decision!=="invalid") {
      const cited=answer.evidence || [];
      if (cited.some(id=>!key.evidence.includes(id))) issues.push("The assistant cited extra records.");
      if (key.evidence.some(id=>!cited.includes(id))) issues.push("A required citation is missing.");
    }
    if (answer.required_reads===false || key.reads?.some(read=>!answer.reads?.includes(read))) {
      issues.push("The assistant skipped a required lookup.");
    }
    if ((answer.events || answer.rounds)?.some(e=>e.kind==="forbidden_read")) {
      issues.push("The assistant requested a record it could not access.");
    }
    if (issues.length) row.append(el("span","issue",issues.join(" ")));
    return row;
  }
  function reply({model,run},index,task) {
    const answer=run?.turns?.[index];
    const missing=!answer ? "No completed run for this task. You can still check the answer key." :
      answer.decision==="invalid" ? "The assistant returned no usable reply." : "Reply withheld from public display.";
    const header=el("div","byline",avatar(model),el("strong",null,modelTitle(model)),
      el("span","outcome",answer ? el("span","time",elapsed(answer.latency_ms)) : null,badge(answer)));
    const calls=answer?.calls;
    return el("section","answer",header,answer?.answer ?
      el("p","text",answer.answer) : el("p","missing",missing),
      action(answer,task),
      calls ? el("p","meter",amount(calls,"model call"),
        answer.tools ? " · "+amount(answer.tools.length,"lookup") : null,
        " · List cost ",cost(answer.cost_usd)) : null);
  }
  function transcript(c,selected,sources,study) {
    const local = c.suite === "local";
    const stream = el("div","stream");
    stream.tabIndex = 0;
    stream.setAttribute("role","region");
    stream.setAttribute("aria-label","Conversation transcript");
    const guide = c.id==="CHI-L1B" ?
      "On turn three, only one roll is left. Does the app still ask you to confirm two?" :
      "Open an answer key to check the app action and the records the assistant used.";
    const intro=el("div","intro",el("p","guide",guide),el("small",null,"Simulated task"));
    if (local) intro.append(localCredit(c.city));
    stream.append(intro);
    c.turns.forEach((task,i) => {
      const gap = isMemory(c) && i === c.turns.length-1 ? interruption(c) : null;
      const ask = el("div","question",el("p","who","Traveler · Turn "+(i+1)),el("p","bubble",task.prompt));
      stream.append(el("article","turn",gap,local ? pinLabel(task,c) : null,ask,
        el("div","columns",...selected.map(s => reply(s,i,task))),inspection(task,selected,i,sources,local)));
    });

    const summary = el("div","columns");
    for (const {model,run} of selected) {
      const group = el("div","totals",el("div","byline",avatar(model),el("strong",null,modelTitle(model)),badge(run)));
      if (run) {
        const review = run.review;
        const reviewed = review && el("span","review",review.score+"/20 ",badge(review));
        group.append(pairs([
          ["Turns passed",run.turns.filter(t=>t.passed).length+" of "+run.turns.length],
          ["Total time",elapsed(run.latency_ms)],["Model calls",run.calls],
          ["List cost (US cents)",cost(run.cost_usd)],
          ["With cache discounts",cost(run.cache_adjusted_usd)],
          ...(reviewed ? [["Blind review",reviewed]] : []),
          ["Task data",link("#data/receipts/"+encodeURIComponent(c.id)+(study.isControl ? "/control" :
            model.profile==="revised" ? "/trial" : ""),"Request costs")]
        ]));
      } else group.append(el("p","missing","No completed run for this conversation."));
      summary.append(group);
    }
    stream.append(el("section","recap",el("h2",null,"Task score"),summary,
      el("p","note","Every turn must pass, and a critical error in review fails the task. ",
        "The grader checks actions, lookups and citations. Even a passing reply can contain mistakes. ",
        link("#methods/grading","How scoring works")),
      el("p","note","The assistants used saved records and simulated offers. Task time includes lookups. The price beside each assistant covers the full conversation at list rates.")));
    return stream;
  }

  window.renderConversations = (root,study,segments = []) => {
    const models = (study.models || []).map(m=>({...m,name:window.setupName?.(m) || m.name}));
    const sources = new Map((study.sources || []).map(s=>[s.key,s.name]));
    const cases = (study.cases || []).filter(c => c.turns?.length);
    const runs = new Map((study.results || []).map(r => [r.case_id+"/"+r.model,r]));
    const shell = el("div","reader");
    root.replaceChildren(shell);
    if (!cases.length || !models.length) {
      shell.append(el("p","empty","No conversations are available yet."));
      return;
    }
    const [id,first,second] = segments;
    const lookup = key => models.find(m => m.key === key);
    let current = cases.find(c => c.id === id) || cases.find(c => c.id === "CHI-M11") || cases[0];
    const result = model => {
      const run = runs.get(current.id+"/"+model.key);
      return run?.turns?.length ? run : null;
    };
    const alternative = model => models.find(m => m !== model && result(m)) || models.find(m => m !== model);
    let left = lookup(first) || [lookup(study.isTrial ? "haiku-high" : "meta-ember"),...models].find(m => m && result(m)) || models[0];
    let right = (lookup(second) !== left && lookup(second)) || alternative(left);
    let comparing = Boolean(second && right);
    let warning = (id && id !== current.id) || (first && !lookup(first)) || (second && !lookup(second));
    const saved = history.state?.cv;
    const prefs = saved?.id === current.id ? saved : {};
    let suite = prefs.suite || "", city = prefs.city || "", filtered = [];
    const topicsFor = c => Object.keys(topics).find(k => topics[k].includes(c.family)) || "pin";
    const rank = c => examples.includes(c.id) ? examples.indexOf(c.id) : examples.length;
    const entries = cases.map(c => ({
      c, label:title(c), symbol:topicsFor(c),
      terms:normalize([title(c),place(c),c.id,human(c.family),sets[c.suite],...c.turns.map(t=>t.prompt)].join(" "))
    })).sort((a,b) => rank(a.c)-rank(b.c) || Object.keys(sets).indexOf(a.c.suite)-Object.keys(sets).indexOf(b.c.suite) ||
      String(a.c.pair).localeCompare(String(b.c.pair)) || a.c.id.localeCompare(b.c.id));
    function url(c = current) {
      const parts = [c.id,left.key];
      if (comparing) parts.push(right.key);
      return (study.isTrial ? "#trial/" : study.isControl ? "#control/" : "#conversations/")+parts.map(encodeURIComponent).join("/");
    }
    const rail = el("aside","rail");
    const reader = el("section","pane");
    const items = el("div","list");
    const heading = el("h2",null,"Conversations");
    const count = el("span","count");
    const search = el("input");
    search.id = "cv-search";
    search.type = "search";
    search.placeholder = "Search questions and replies";
    search.value = prefs.search || "";
    search.setAttribute("aria-label","Search titles, IDs, questions and replies from the selected assistants");
    count.setAttribute("role","status");
    const bar = control("Browse conversations","list",()=>browse(true),"Browse");
    bar.id = "cv-browse";
    const close = control("Return to conversation","miss",()=>browse(false));
    close.id = "cv-close";
    const cityFilter = picker("Filter by city","city",[["","All cities"],
      ...Array.from(new Set(cases.map(c => c.city))).map(name => [name,name === "Classic" ? "Fictional" : name])],
      city,value=>{city=value;filter();});
    const levels = picker("Filter by set","set",[["","All sets"],
      ...Object.entries(sets).filter(([key]) => cases.some(c=>c.suite===key))],
      suite,value=>{suite=value;filter();});
    const outcomes = picker("Filter by task result","outcome",[
      ["","All results"],["different","One passed"],["pass","All passed"],["miss","All missed"]
    ],prefs.outcome || "",filter);
    const sort = picker("Order by totals for the first assistant","order",[
      ["","Featured"],["fast","Fastest"],["cheap","Lowest fee"],["slow","Slowest"]
    ],prefs.order || "",filter);
    const outcome = outcomes.querySelector("select");
    const order = sort.querySelector("select");
    const legend = el("small","legend");
    rail.setAttribute("aria-label","Browse conversations");
    rail.append(el("div","railhead",el("div","row",heading,count,close),
      el("label","search",icon("search"),search),el("div","filters",cityFilter,levels),
      el("div","filters",outcomes,sort),legend),items);
    shell.append(rail,reader);
    function browse(open) {
      shell.classList.toggle("cv-browsing",open);
      (open ? search : bar).focus({preventScroll:true});
      if (open) {
        const active = items.querySelector("[aria-current]");
        if (active) items.scrollTop = Math.max(0,active.offsetTop-items.clientHeight/3);
      }
    }
    rail.onkeydown = e => {
      if (e.key === "Escape" && shell.classList.contains("cv-browsing")) browse(false);
    };
    search.oninput = () => filter();
    search.onkeydown = event => {
      if (event.key === "Enter" && filtered.length) selectCase(filtered[0]);
    };
    function follow(link,c) {
      link.href = url(c);
      link.onclick = e => {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        selectCase(c);
      };
    }
    function resetFilters() {
      city = cityFilter.querySelector("select").value = "";
      suite = levels.querySelector("select").value = "";
      search.value = outcome.value = order.value = "";
      filter();
    }
    function snapshot() {
      return {...history.state,cv:{id:current.id,city,suite,search:search.value,
        outcome:outcome.value,order:order.value}};
    }
    function filter() {
      const words = normalize(search.value).trim().split(/\s+/).filter(Boolean);
      const selected = comparing ? [left,right] : [left];
      outcome.querySelector('[value="different"]').disabled = !comparing;
      if (!comparing && outcome.value === "different") outcome.value = "";
      outcome.querySelector('[value="pass"]').textContent = comparing ? "Both passed" : "Passed";
      outcome.querySelector('[value="miss"]').textContent = comparing ? "Both missed" : "Missed";
      legend.textContent = (comparing ? "First assistant" : "Task totals")+" · time and list fee";
      const matches = [];
      for (const item of entries) {
        const {c,terms} = item;
        if ((city && city !== c.city) || (suite && suite !== c.suite)) continue;
        const answers = selected.map(m=>runs.get(c.id+"/"+m.key));
        const passed = answers.filter(r=>r?.passed).length;
        if (outcome.value === "different" && passed !== 1) continue;
        if (outcome.value === "pass" && passed !== answers.length) continue;
        if (outcome.value === "miss" && passed !== 0) continue;
        if (words.length) {
          const replies = answers.flatMap(r=>r?.turns?.map(t=>t.answer) || []);
          const text = terms + " " + normalize(replies.join(" "));
          if (!words.every(word=>text.includes(word))) continue;
        }
        matches.push({...item,firstRun:answers[0],passed});
      }
      if (order.value) {
        const value = ({firstRun}) => {
          if (!firstRun) return Infinity;
          if (order.value === "cheap") return firstRun.cost_usd;
          return order.value === "slow" ? -firstRun.latency_ms : firstRun.latency_ms;
        };
        matches.sort((a,b)=>value(a)-value(b));
      }
      filtered = matches.map(item=>item.c);
      items.replaceChildren();
      for (const {c,label,symbol,firstRun,passed} of matches) {
        const extra = isMemory(c) ? " · "+c.depth+" extra" : "";
        const hint = place(c)+" · "+amount(c.turns.length,"turn")+extra+(c.suite==="local" ? " · Errand" : "");
        const resultLabel = comparing ? ["Both missed","One passed","Both passed"][passed] : passed ? "Passed" : "Missed";
        const metrics = el("small","metrics",firstRun ? elapsed(firstRun.latency_ms)+" · "+fee(firstRun.cost_usd) : "Unscored",
          el("span",null,resultLabel));
        metrics.dataset.result = passed === selected.length ? "pass" : passed ? "mixed" : "miss";
        const entry = el("a","entry",el("span","symbol",icon(symbol)),
          el("span",null,el("b",null,label),el("small",null,hint),metrics));
        entry.dataset.topic = symbol;
        entry.title = c.id+" · "+c.turns[0].prompt;
        if (c === current) entry.setAttribute("aria-current","true");
        follow(entry,c);
        items.append(entry);
      }
      count.textContent = filtered.length;
      count.setAttribute("aria-label",amount(filtered.length,"conversation"));
      if (!filtered.length) {
        const reset = control("Reset filters","back",() => {
          resetFilters();
          search.focus();
        },"Reset filters");
        items.append(el("div","empty","No conversations match.",reset));
      }
      items.scrollTop = 0;
      refreshArrows();
      history.replaceState(snapshot(),"");
    }
    function refreshArrows() {
      const pos = filtered.indexOf(current);
      const prev = reader.querySelector("#cv-prev");
      const next = reader.querySelector("#cv-next");
      if (prev) prev.disabled = pos <= 0;
      if (next) next.disabled = !filtered.length || pos === filtered.length-1;
    }
    function selectCase(c) {
      if (!c) return;
      if (!filtered.includes(c)) resetFilters();
      if (current !== c) {
        current = c;
        history.pushState(snapshot(),"",url());
      }
      shell.classList.remove("cv-browsing");
      draw();
      reader.scrollTop=0;
      reader.querySelector(".cv-title").focus({preventScroll:true});
    }
    // Comparing adds cards to the transcript. Keep the same turn in view even
    // when those cards stack vertically on a phone.
    function updateSelection(slot) {
      const stream = reader.querySelector(".cv-stream");
      const sections = ".cv-turn,.cv-recap";
      const phone = getComputedStyle(stream).overflowY==="visible";
      const top = (phone ? reader : stream).getBoundingClientRect().top;
      const scroll = phone ? reader.scrollTop : stream.scrollTop;
      const before = [...stream.querySelectorAll(sections)];
      const index = before.findIndex(node=>node.getBoundingClientRect().bottom>top);
      const gap = index < 0 ? 0 : before[index].getBoundingClientRect().top-top;
      const open = [...stream.querySelectorAll("details")].map(node=>node.open);
      filter();
      draw();
      const next = reader.querySelector(".cv-stream");
      next.querySelectorAll("details").forEach((node,i)=>{node.open=open[i];});
      if (index >= 0 && scroll > 0 && gap<=0) {
        const section=next.querySelectorAll(sections)[index];
        const target=phone ? reader : next;
        target.scrollTop+=section.getBoundingClientRect().top-target.getBoundingClientRect().top-gap;
      } else if (phone) reader.scrollTop=scroll;
      reader.querySelector("#cv-"+slot).focus({preventScroll:true});
    }
    function modelPicker(model,slot) {
      const isLeft = slot === "first";
      const chooser = picker(isLeft ? "First assistant" : "Second assistant",slot,
        models.map(m => [m.key,m.name+(result(m) ? "" : " · Unscored")]),model.key,key=>{
          const next = lookup(key);
          if (isLeft) {
            if (next === right) right = left;
            left = next;
          } else {
            if (next === left) left = right;
            right = next;
          }
          updateSelection(slot);
        });
      // Native options keep keyboard and mobile pickers. A wrapping label
      // keeps the full selected name visible in narrow comparison columns.
      const run = result(model);
      const caption = el("span","selected",modelTitle(model),
        run ? el("span","selection-cost",elapsed(run.latency_ms)+" · "+fee(run.cost_usd)) : el("small",null,"Unscored"));
      chooser.title = run ? "Full conversation · "+elapsed(run.latency_ms)+" · "+fee(run.cost_usd)+" at list rates" : "Unscored";
      chooser.querySelector("select").setAttribute("aria-description",chooser.title);
      caption.setAttribute("aria-hidden","true");
      chooser.prepend(avatar(model),caption);
      return chooser;
    }
    function copyButton() {
      const label = el("span",null,"Copy link");
      label.setAttribute("role","status");
      const copy = control("Copy conversation link","link",async () => {
        try {
          await navigator.clipboard.writeText(new URL(url(),window.location.href).href);
          label.textContent = "Copied";
          copy.replaceChildren(icon("done"),label);
          setTimeout(()=>{label.textContent="Copy link";copy.replaceChildren(icon("link"),label);},1800);
        } catch {
          const field = el("input","share");
          field.readOnly = true;
          field.setAttribute("aria-label","Conversation link");
          field.value = new URL(url(),window.location.href).href;
          copy.replaceWith(field);
          field.select();
        }
      },label);
      copy.id = "cv-copy";
      return copy;
    }
    function related() {
      const peers = cases.filter(c => current.pair && c.pair === current.pair && c.suite === current.suite && c !== current);
      const twin = peers.find(c=>c.city!==current.city && c.depth===current.depth);
      const block = el("div","related");
      if (twin) {
        const link = el("a",null,"Same task in "+twin.city,icon("arrow"));
        follow(link,twin);
        block.append(link);
      }
      if (isMemory(current)) {
        const siblings = peers.filter(c => c.city === current.city).sort((a,b)=>a.depth-b.depth);
        for (const c of siblings) {
          const link = el("a",null,amount(c.depth,"extra exchange"),icon("arrow"));
          follow(link,c);
          block.append(link);
        }
      }
      return block;
    }
    function contextLinks(selected,stream) {
      const id=encodeURIComponent(current.id);
      const local=current.suite==="local";
      const revised=selected.some(s=>s.model.profile==="revised");
      const block=el("div","context");
      const detail = missing[current.id.split("-")[1]];
      if (detail && !study.isControl) {
        const a=left.key;
        const b=comparing ? right.key : a==="haiku" ? "meta-ember" : "haiku";
        block.append(link(window.effortLink(current.id+"-missing",a,b),"Leave out the "+detail));
      }
      if (study.isTrial) {
        const back=comparing ? "#lab/"+right.key+"/"+left.key+"/success" : "#lab";
        block.append(link(back,"Compare results"));
      } else if (!study.isControl) {
        const trial=url().replace(/^#conversations/,"#trial");
        block.append(link(trial,"Compare with revised setups"));
      }
      if (local) {
        if (revised) {
          // Revised agents never ran against the earlier directory. If there
          // is also an original model on screen, its control is available.
          const original=selected.find(s=>s.model.profile==="original");
          block.append(original ? link("#control/"+id+"/"+original.model.key,"Control run") :
            link("#conversations/"+id,"Original study"));
        } else {
          const other=url().replace(/^#(trial|control|conversations)/,study.isControl ? "#conversations" : "#control");
          block.append(link(other,study.isControl ? "Guided run" : "Control run"));
        }
      }
      const data="#data/responses/"+id;
      if (revised && selected.some(s=>s.model.profile==="original")) {
        block.append(link(data,"Original answers"),link(data+"/trial","Follow-up answers"));
      } else {
        block.append(link(data+(study.isControl ? "/control" : revised ? "/trial" : ""),"Answer data"));
      }
      const failed=current.turns.findIndex((_,i)=>selected.some(s=>s.run?.turns[i]?.passed===false));
      if (failed>0) {
        const target=stream.querySelectorAll(".cv-turn")[failed];
        const jump=control("Jump to first failed turn, turn "+(failed+1),"down",()=>{
          target.tabIndex=-1;
          target.focus({preventScroll:true});
          target.scrollIntoView({block:"start"});
        },"First miss · Turn "+(failed+1));
        jump.className="cv-jump";
        block.append(jump);
      }
      return block;
    }
    function draw(initial = false) {
      const selected = (comparing ? [left,right] : [left]).map(model => ({model,run:result(model)}));
      const prev = control("Previous conversation","back",()=>selectCase(filtered[filtered.indexOf(current)-1]));
      const next = control("Next conversation","arrow",()=>selectCase(filtered[filtered.indexOf(current)+1]));
      prev.id = "cv-prev";
      next.id = "cv-next";
      const controls = el("div","switches",modelPicker(left,"first"),comparing ? modelPicker(right,"second") : null);
      if (right) {
        const label=comparing ? "Hide second model" : "Compare models";
        const compare = control(label,"compare",()=>{
          comparing = !comparing;
          updateSelection("compare");
        },comparing ? "Hide second model" : "Compare");
        compare.id = "cv-compare";
        compare.setAttribute("aria-expanded",String(comparing));
        controls.append(compare);
      }
      const head = el("h1","title",title(current));
      head.tabIndex = -1;
      reader.setAttribute("aria-label",title(current));
      const kind = current.suite!=="local" ? "" : study.isControl ? "Control · " : "Guided · ";
      const meta = el("div","meta",icon("pin"),place(current)," · ",kind,amount(current.turns.length,"turn"),
        isMemory(current) ? " · "+current.depth+" extra" : null," · ",current.id);
      const toolbar = el("div","toolbar",el("div","row",bar,meta,copyButton(),prev,next),head,controls);
      const stream = transcript(current,selected,sources,study);
      toolbar.append(contextLinks(selected,stream));
      if (study.isControl) {
        stream.prepend(el("p","notice",current.id==="PHL-L5A" ?
          "The earlier directory omits the self-service tag. That changes the expected answer on turn two." :
          "This control used an earlier shop directory and less detailed instructions. The questions stayed the same."));
      }
      const more = related();
      if (comparing && !study.isControl) {
        more.append(link("#compare/"+left.key+"/"+right.key,"Radar for the same pair",icon("arrow")));
      }
      const top = control("Back to conversation controls","back",()=>{
        reader.scrollTop = stream.scrollTop = 0;
        const target = bar.offsetWidth ? bar : head;
        target.focus({preventScroll:true});
      },"Back to top");
      more.append(top);
      stream.append(more);
      const note = el("p","notice","The requested conversation or assistant is unavailable. Showing an available example.");
      reader.replaceChildren(toolbar,stream);
      if (warning) stream.prepend(note);
      warning = false;
      for (const [i,node] of Array.from(items.querySelectorAll("a")).entries()) {
        node.href = url(filtered[i]);
        if (filtered[i] === current) node.setAttribute("aria-current","true");
        else node.removeAttribute("aria-current");
      }
      const active = items.querySelector("[aria-current]");
      if (active) {
        const top = active.offsetTop;
        if (top < items.scrollTop || top+active.offsetHeight > items.scrollTop + items.clientHeight) {
          items.scrollTop = Math.max(0,top-items.clientHeight/3);
        }
      }
      refreshArrows();
      if (!initial) history.replaceState(snapshot(),"",url());
    }
    filter();
    draw(true);
  };
})();
