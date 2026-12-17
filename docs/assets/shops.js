// Local storefronts. All locations are projected from the published snapshot.
(() => {
  "use strict";
  const categories = {
    bakery: ["Bakeries", "Bakery", "M4 16C1 13 2 8 6 7c2-4 10-4 12 0 4 1 5 6 2 9-1 1-3 1-4 0-2 4-6 4-8 0-1 1-3 1-4 0ZM6 7l2 9M18 7l-2 9M10 5l1 5M14 5l-1 5"],
    coffee: ["Coffee", "Coffee", "M3 9h14v5c0 7-14 7-14 0ZM17 10h2a3 3 0 0 1 0 6h-2M4 21h14M8 6C6 4 10 4 8 2m5 4c-2-2 2-2 0-4"],
    barber: ["Barbers", "Barber", "M9 17a3.4 3.4 0 1 1-6.8 0 3.4 3.4 0 1 1 6.8 0Zm12.8 0a3.4 3.4 0 1 1-6.8 0 3.4 3.4 0 1 1 6.8 0ZM8 15 20 3m-4 12L4 3"],
    nails: ["Nail salons", "Nail salon", "M6 10h10a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2Zm2 0V3h6v7M7 14v4M20 4v4m-2-2h4"],
    laundry: ["Laundry", "Laundry", "M4 2h16v20H4zM4 7h16M7 4.5h1m2 0h1m6 10a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM7 15c3-3 7 2 10-1"],
    bikes: ["Bike shops", "Bike shop", "M9 16a4 4 0 1 1-8 0 4 4 0 1 1 8 0Zm14 0a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM5 16l4-8h7l-5 8H5m3-10 3 10M6 6h4m9 10L15 4h3"]
  };
  const icons = {
    all:"M3 10h18L19 4H5ZM5 10v10h14V10M9 20v-6h6v6M10 4l-1 6m5-6 1 6",
    search:"M17 10.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0ZM16 16l5 5",
    arrow:"M3 12h17m-6-6 6 6-6 6", external:"M6 18 18 6M7 6h11v11"
  };
  const links = {
    chicago: "Chicago", philadelphia:"Philadelphia"
  };
  const osm="https://www.openstreetmap.org/copyright";
  const odbl="https://opendatacommons.org/licenses/odbl/1-0/";
  const local = key => "data/local/"+key+".json";
  const cached = new Map();

  const normalize = value => String(value).normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/[’']/g,"");
  const el = (tag, cls, ...children) => {
    const n=document.createElement(tag);
    if (cls) n.className="shop-"+cls;
    n.append(...children.filter(c=>c!=null));
    return n;
  };
  const svg = (tag,attrs,...children) => {
    const n=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for (const [k,v] of Object.entries(attrs)) n.setAttribute(k,v);
    n.append(...children);
    return n;
  };
  const icon = key => svg("svg",{class:"shop-icon",viewBox:"0 0 24 24","aria-hidden":"true"},
    svg("path",{d:categories[key]?.[2] || icons[key]}));
  const link = (url,...children) => {
    const a=el("a","",...children);
    if (/^(https:\/\/|data\/local\/|#conversations\/)/.test(url)) a.href=url;
    return a;
  };
  const button = (fn,...children) => {
    const b=el("button","",...children);
    b.type="button";
    b.onclick=fn;
    return b;
  };
  const group = (cls, label) => {
    const g=el("div",cls);
    g.setAttribute("role","group");
    g.setAttribute("aria-label",label);
    return g;
  };
  const text = s => el("p","",s);
  const colored = (category,n) => {
    n.dataset.store=category;
    return n;
  };
  const file = (key,txt) => {
    const a=link(local(key),txt);
    a.download=key+".json";
    return a;
  };
  function load(key) {
    if (!cached.has(key)) {
      cached.set(key,fetch(local(key)).then(r=>{
        if (!r.ok) throw Error("Unavailable local file");
        return r.json();
      }).catch(e=>{cached.delete(key);throw e;}));
    }
    return cached.get(key);
  }

  // Equirectangular projection over a few kilometres, using a single scale
  // for both axes. Keep the city extent fixed through searches and selections.
  const W=490, H=366;
  function project(places) {
    const limits=key=>{
      const values=places.map(p=>p[key]);
      return [Math.min(...values),Math.max(...values)];
    };
    const [west,east]=limits("lon"), [south,north]=limits("lat");
    const x0=(west+east)/2, y0=(north+south)/2;
    const dy=Math.PI*6371000/180, dx=dy*Math.cos(y0*Math.PI/180);
    const scale=Math.min((W-112)/Math.max((east-west)*dx,1),(H-99)/Math.max((north-south)*dy,1));
    const xy=p=>[W/2+(p.lon-x0)*dx*scale,H/2-(p.lat-y0)*dy*scale+8];
    return {xy,scale};
  }
  function grid(scale,city) {
    const distance=scale*1000<84 ? 1000 : 500;
    const offset=scale*distance;
    const ink="#775c40";
    const diagram=svg("svg",{class:"shop-map",viewBox:"0 0 "+W+" "+H,role:"img",
      "aria-label":city+" storefront positions. North is up. Select a numbered shop in the directory to highlight it."});
    const background=svg("g",{stroke:"#e7d9bf","stroke-width":"0.9"});
    for(let i=W/2%offset;i<W;i+=offset) background.append(svg("path",{d:"M"+i+" 0v"+H}));
    for(let j=H/2%offset;j<H;j+=offset) background.append(svg("path",{d:"M0 "+j+"h"+W}));
    const north=svg("g",{transform:"translate("+(W-34)+" 34)",fill:ink},
      svg("text",{y:-5,"text-anchor":"middle","font-size":14,"font-weight":650},"N"),
      svg("path",{d:"M0 1 8 23 0 19 -8 23Z",stroke:ink,fill:"none"}),
      svg("path",{d:"M0 1V19L-8 23Z"}));
    const bar=svg("g",{transform:"translate(24 "+(H-20)+")",fill:ink},
      svg("path",{d:"M0 -6v6h"+offset+"v-6",stroke:ink,"stroke-width":2,fill:"none"}),
      svg("text",{y:-13,"font-size":14,"font-weight":600},distance===1000?"1 km":"500 m"));
    diagram.append(background,north,bar);
    return diagram;
  }
  function meters(p,origin) {
    const rad=Math.PI/180;
    const h=Math.sin((p.lat-origin.lat)*rad/2)**2+
      Math.cos(origin.lat*rad)*Math.cos(p.lat*rad)*Math.sin((p.lon-origin.lon)*rad/2)**2;
    return Math.round(12742000*Math.asin(Math.sqrt(h)));
  }
  function placePins(rows,xy,origin) {
    // Keep every geographic anchor exact. Offset only the numbered badge
    // when two badges would collide and draw a leader back to its point.
    const placed=[];
    const [ox,oy]=xy(origin);
    for(const p of rows) {
      const [ax,ay]=xy(p);
      let x=ax, y=ay;
      for(let i=0; i<900; i++) {
        const r=3*Math.sqrt(i), a=i*2.4;
        x=ax+r*Math.cos(a); y=ay+r*Math.sin(a);
        if (x<18 || x>W-18 || y<20 || y>H-20) continue;
        if ((x<118 && y>H-67) || (x>W-60 && y<72)) continue;
        if(Math.hypot(x-ox,y-oy)<24) continue;
        if(placed.every(q=>Math.hypot(q.x-x,q.y-y)>=28)) break;
      }
      placed.push({p,x,y,ax,ay});
    }
    return placed;
  }
  function labelPosition(pin,w,points) {
    // Prefer an unoccupied grid cell above or below the selected point.
    // Dense districts need more room for long labels and their connectors.
    let best={score:Infinity};
    const half=w/2;
    for(let row=0;row<=32;row++) {
      const y=24+row*(H-48)/32;
      for(let col=0;col<=24;col++) {
        const x=half+12+col*(W-w-24)/24;
        if((x+half>W-65&&y<84)||(x-half<121&&y>H-75)) continue;
        const crosses=p=>Math.abs(p.x-x)<half+16&&Math.abs(p.y-y)<34;
        const score=Math.hypot(pin.x-x,pin.y-y)+points.filter(crosses).length*1000;
        if(score<best.score) best={x,y,score};
      }
    }
    return best;
  }
  function draw(diagram, rows, chosen, geo, select,origin) {
    const layer=svg("g",{"aria-hidden":"true"});
    const old=diagram.querySelector(".shop-pins");
    layer.setAttribute("class","shop-pins");
    const points=placePins(rows,geo.xy,origin);
    const [ox,oy]=geo.xy(origin);
    layer.append(svg("g",{transform:"translate("+ox+" "+oy+")",class:"shop-origin"},
      svg("title",{},origin.name),svg("circle",{r:9}),svg("circle",{r:3.7})));
    const pin=points.find(q=>q.p===chosen);
    for(const {p,x,y,ax,ay} of points) {
      if(Math.hypot(x-ax,y-ay)>1) {
        layer.append(colored(p.category,svg("g",{class:"shop-leader"},
          svg("line",{x1:x,y1:y,x2:ax,y2:ay}),svg("circle",{cx:ax,cy:ay,r:2.3}))));
      }
    }
    points.forEach(({p,x,y},i)=>{
      const g=colored(p.category,svg("g",{
        class:"shop-pin"+(p===chosen?" shop-active":""),
        transform:"translate("+x+" "+y+")"},
        svg("title",{},p.name+" · "+p.address),
        svg("circle",{r:13}),
        svg("text",{"text-anchor":"middle",y:4.5},String(i+1))));
      g.addEventListener("click",()=>select(p,true));
      layer.append(g);
    });
    if(pin) {
      const {x,y}=pin;
      const txt=svg("text",{"text-anchor":"middle",y:5},chosen.name);
      const tag=svg("g",{class:"shop-tag"},txt);
      layer.append(tag);
      if (old) old.replaceWith(layer); else diagram.append(layer);
      const w=Math.min(W-30,Math.max(txt.getComputedTextLength(),chosen.name.length*8.6)+34);
      const {x:tx,y:ty}=labelPosition(pin,w,[...points,{x:ox,y:oy}]);
      const connector=svg("line",{x1:tx,y1:ty,x2:x,y2:y,stroke:"#493b29","stroke-width":"1.6"});
      layer.prepend(connector);
      tag.setAttribute("transform","translate("+tx+" "+ty+")");
      tag.prepend(svg("rect",{x:-w/2,y:-17,width:w,height:34,rx:8}));
    } else if(old) old.replaceWith(layer); else diagram.append(layer);
  }

  function credit(key,source) {
    if (key==="philadelphia") return el("p","credit",
      link(osm,"© OpenStreetMap contributors")," · ",link(odbl,"ODbL 1.0")," · ",file(key,"Philadelphia database"));
    return el("p","credit",link(source.url,"City of Chicago · Business Licenses")," · ",
      link(source.terms,"City terms")," · ",file(key,"Chicago data"));
  }
  function placeInfo(p, source, jump) {
    const href = p.url || source.endpoint+"?license_id="+encodeURIComponent(p.source_id)+
      "&%24select=license_id,doing_business_as_name,address,latitude,longitude,license_description,business_activity";
    const fields=p.tags ? "OpenStreetMap tags · "+Object.entries(p.tags).map(([k,v])=>k+"="+v).join(", ") : p.category_basis;
    return colored(p.category,el("div","detail",
      el("div","field",icon(p.category),categories[p.category][1]),
      el("h3","",p.name),text(p.address),
      el("div","detail-links",button(jump,"Related scenarios ",icon("arrow")),
        link(href,"Source record ",icon("external"))),
      el("details","evidence",el("summary","","Location and category evidence"),
        text([p.lat,p.lon].join(", ")+" · "+p.source_id),text(fields))));
  }
  function caseCards(bank,city,category) {
    const related=bank.filter(c=>c.city===city && c.family===category);
    return related.map(c=>{
      const path="#conversations/"+encodeURIComponent(c.id)+"/meta-ember/tinker-small";
      const first=c.turns[0];
      const anchor=typeof first.anchor==="string" ? first.anchor : first.anchor?.name;
      const card=link(path,
        el("span","eyebrow",anchor || city," · ",c.turns.length+" turns"),
        el("h3","",c.title),el("p","","“"+first.prompt+"”"),
        el("span","read","Read conversation ",icon("arrow")));
      return card;
    });
  }
  function paint(frame, key, category, data, bank, pins) {
    const {places, city, sources}=data;
    const projection=project(places);
    const diagram=grid(projection.scale,city);
    const points=pins[city].map(([name,lat,lon])=>({name,lat,lon}));
    let origin=points[0];
    const originSelect=el("select","");
    originSelect.setAttribute("aria-label","Measure straight-line distances from");
    points.forEach((point,i)=>originSelect.add(new Option(point.name,i)));
    originSelect.onchange=()=>{origin=points[Number(originSelect.value)];refresh();};
    const current=el("div","selected");
    current.setAttribute("aria-live","polite");
    const credits=credit(key,sources[0]);
    const map=el("div","plot",
      el("label","pin-picker",el("span","",el("i",""),"Map pin"), originSelect),diagram,credits);
    const count=el("span","");
    count.setAttribute("role","status");
    const heading=el("div","list-heading",el("h2","","Nearby shops"),count);
    const list=group("list","Storefronts in "+city);
    const search=el("input","");
    search.type="search";
    search.placeholder="Find a name or street";
    search.setAttribute("aria-label","Find a name or street");
    const choices=group("choices","Business category");
    const scenarios=el("section","scenarios");
    const headingText=el("h2","");
    headingText.tabIndex=-1;
    const questions=el("div","questions");
    scenarios.append(headingText,questions);
    const cityButtons=group("switch","Choose a city");
    for (const [route,name] of Object.entries(links)) {
      const b=button(()=>{
        if (route!==key) location.hash="#shops/"+route+(category==="all"?"":"/"+category);
      },name);
      b.setAttribute("aria-pressed",String(route===key));
      cityButtons.append(b);
    }
    for(const type of ["all",...Object.keys(categories)]) {
      const b=colored(type,button(()=>{
        category=type;
        history.replaceState(history.state,"","#shops/"+key+(type==="all"?"":"/"+type));
        refresh();
      },icon(type),type==="all"?"All shops":categories[type][0]));
      choices.append(b);
    }
    const head=el("div","head",el("div","",el("h1","","Local ",el("em","","storefronts")),
      text("Move the map pin to compare straight-line distances. Select a shop to explore related conversations.")),cityButtons);
    const filters=el("div","filters",choices,el("div","search",icon("search"),search));
    const aside=el("div","directory",heading,list);
    const main=el("div","layout",el("div","map-box",map,current),aside);
    const notes=el("section","notes",el("h3","","About these listings"),
      text("The directory contains a sample of businesses. Distances use the published coordinates and a spherical Earth. Markers can shift slightly to reveal nearby points. Prices, inventory and bookings in the conversations are simulated."),
      ...sources.map(s=>el("p","",s.attribution ? s.attribution+" · " : null,"Retrieved ",s.retrieved,". ",s.notice)),
      credit(key,sources[0]));
    frame.replaceChildren(head,filters,main,scenarios,notes);
    let visible=[];
    const jump=()=>{
      headingText.focus({preventScroll:true});
      scenarios.scrollIntoView({block:"start"});
    };
    function select(p, fromMap=false) {

      for(const [i,b] of [...list.children].entries()) {
        const active=visible[i]===p;
        b.setAttribute("aria-pressed",String(active));
        if (active && fromMap) list.scrollTop=b.offsetTop-(list.clientHeight-b.offsetHeight)/2;
      }
      const source=sources.find(s=>s.key===p.source);
      current.replaceChildren(placeInfo(p,source,jump));
      draw(diagram,visible,p,projection,select,origin);
      const cards=caseCards(bank,city,p.category);
      headingText.textContent=categories[p.category][1]+" scenarios in "+city;
      questions.replaceChildren(...cards);
      scenarios.hidden=!cards.length;
      if(!fromMap && matchMedia("(max-width: 800px)").matches) {
        map.scrollIntoView({block:"start"});
      }
    }
    function refresh() {
      const query=normalize(search.value).trim().split(/\s+/);
      for(const b of choices.children) b.setAttribute("aria-pressed",String(category===b.dataset.store));
      visible=places.filter(p=>{
        if(category!=="all" && p.category!==category) return false;
        const value=normalize([p.name,p.address,categories[p.category][0],p.category].join(" "));
        return query.every(term=>value.includes(term));
      }).sort((a,b)=>meters(a,origin)-meters(b,origin)||a.name.localeCompare(b.name,"en"));
      count.textContent=visible.length+" of "+places.length+" shops";
      list.replaceChildren(...visible.map((p,i)=>colored(p.category,button(
        ()=>select(p),el("span","index",i+1),el("span","name",el("strong","",p.name),
          el("small","",p.address)),el("span","kind",meters(p,origin).toLocaleString("en-US")+" m",el("small","",categories[p.category][1]))))));
      list.scrollTop=0;
      if(visible.length) select(visible[0],true);
      else {
        draw(diagram,[],null,projection,select,origin);
        current.replaceChildren(text("No storefronts match this search."),
          button(()=>{search.value=""; category="all"; history.replaceState(history.state,"","#shops/"+key);refresh();search.focus();},"Show all shops"));
        scenarios.hidden=true;
      }
    }
    search.oninput=refresh;
    refresh();
  }

  window.renderShops=async(root,study,segments=[])=>{
    const key=String(segments[0]||"").toLowerCase()==="philadelphia" ? "philadelphia" : "chicago";
    const category=Object.hasOwn(categories,segments[1]) ? segments[1] : "all";
    const frame=el("div","browser",text("Loading storefronts…"));
    root.replaceChildren(frame);
    try {
      const [data,cases,pins]=await Promise.all([load(key),load("cases"),load("pins")]);
      if(root.contains(frame)) paint(frame,key,category,data,cases,pins);
    } catch {
      frame.replaceChildren(text("The storefront files couldn’t load."),
        button(()=>window.renderShops(root,study,segments),"Try again"),credit(key,{
          url:"https://data.cityofchicago.org/d/r5kz-chrr",terms:"https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html"
        }));
    }
  };
})();
