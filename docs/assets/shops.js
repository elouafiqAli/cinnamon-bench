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
    fit:"M9 4H4v5M4 15v5h5m6 0h5v-5M20 9V4h-5",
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
  const basemap = key => "assets/maps/"+key+".json";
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
    if (/^(https:\/\/|data\/local\/|assets\/maps\/|#)/.test(url)) a.href=url;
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
  function load(url) {
    if (!cached.has(url)) {
      cached.set(url,fetch(url).then(r=>{
        if (!r.ok) throw Error("Unavailable local file");
        return r.json();
      }).catch(e=>{cached.delete(url);throw e;}));
    }
    return cached.get(url);
  }

  function meters(p,origin) {
    const rad=Math.PI/180;
    const h=Math.sin((p.lat-origin.lat)*rad/2)**2+
      Math.cos(origin.lat*rad)*Math.cos(p.lat*rad)*Math.sin((p.lon-origin.lon)*rad/2)**2;
    return Math.round(12742000*Math.asin(Math.sqrt(h)));
  }
  // The offline OSM layers and the pins share a local, north-up projection.
  // Keep the geographic extent constant through searches and category changes.
  function project(places,base) {
    const middle=key=>{
      const values=places.map(p=>p[key]);
      return (Math.min(...values)+Math.max(...values))/2;
    };
    const [lon,lat]=base?.center || [middle("lon"),middle("lat")];
    const dy=Math.PI*6371000/180, dx=dy*Math.cos(lat*Math.PI/180);
    const xy=p=>[(p.lon-lon)*dx,(lat-p.lat)*dy];
    const positions=places.map(xy);
    const span=i=>2*Math.max(...positions.map(point=>Math.abs(point[i])));
    return {xy,width:span(0),height:span(1)};
  }

  function geography(base) {
    const layers=svg("g",{class:"shop-geometry"});
    if(!base) return layers;
    for(const key of ["park","water","street","avenue","express"]) {
      const d=base.layers[key].map(line=>"M"+line.join(" ")).join("");
      layers.append(svg("path",{class:"shop-"+key,d}));
    }
    return layers;
  }

  // Fit place names in the gaps between pins, then name long road segments.
  function mapLabels(base,screen,w,h,points,box,scale) {
    const labels=svg("g",{class:"shop-labels"});
    if(!base) return labels;
    const taken=[box,{x:34,y:66,w:68,h:132},{x:59,y:h-23,w:118,h:46},{x:w-24,y:28,w:48,h:56}].filter(Boolean);
    const room=(x,y,width,height)=>{
      if(x<width/2+6 || x>w-width/2-6 || y<height/2+6 || y>h-height/2-6) return false;
      if(points.some(p=>Math.abs(p.x-x)<width/2+16 && Math.abs(p.y-y)<height/2+16)) return false;
      return !taken.some(p=>Math.abs(p.x-x)<(width+p.w)/2 && Math.abs(p.y-y)<(height+p.h)/2);
    };
    for(const [rank,name,a,b] of base.districts) {
      const [x,y]=screen(a,b);
      const width=name.length*7.7;
      if(rank===2 && name.length>16) continue;
      if(room(x,y,width,18)) {
        labels.append(svg("text",{x,y:y+4,class:"shop-district"},name));
        taken.push({x,y,w:width+64,h:76});
      }
    }
    const named=new Set();
    function labelStreet(name,line) {
      if(named.has(name)) return;
      const short=name.replace(/^(North|South|East|West) (?=\S+ )/,m=>m[0]+" ")
        .replace(/ Avenue$/," Ave").replace(/ Street$/," St").replace(/ Boulevard$/," Blvd");
      const width=short.length*6+6;
      for(let i=1;i<line.length;i++) {
        const [x0,y0]=screen(...line[i-1]), [x1,y1]=screen(...line[i]);
        if(Math.max(x0,x1)<0 || Math.min(x0,x1)>w || Math.max(y0,y1)<0 || Math.min(y0,y1)>h) continue;
        const dx=x1-x0, dy=y1-y0, length=Math.hypot(dx,dy);
        if(length<width) continue;
        const ww=Math.abs(dx)*width/length+10, hh=Math.abs(dy)*width/length+10;
        // At high zoom the midpoint of a long avenue may be well off screen.
        for(let offset=width/2;offset<=length-width/2;offset+=40) {
          const x=x0+dx*offset/length, y=y0+dy*offset/length;
          if(!room(x,y,ww,hh)) continue;
          const angle=Math.atan(dy/dx)*180/Math.PI;
          labels.append(svg("text",{transform:"translate("+x+" "+y+") rotate("+angle+")",y:3},short));
          taken.push({x,y,w:ww+38,h:hh+34});
          named.add(name);
          return;
        }
      }
    }
    for(const key of scale>0.15?["avenue","street"]:["avenue"]) {
      for(const [name,id] of base.streetNames[key]) labelStreet(name,base.layers[key][id]);
    }
    return labels;
  }

  // Use two lines for long shop names on small screens. Never cover a pin.
  function shopLabel(name,active,points,w,h) {
    const lines=[name];
    if(w<540 && name.length>17) {
      const mid=name.length/2;
      const spaces=Array.from(name.matchAll(/ /g),m=>m.index);
      const split=spaces.sort((a,b)=>Math.abs(a-mid)-Math.abs(b-mid))[0];
      if(split) lines.splice(0,1,name.slice(0,split),name.slice(split+1));
    }
    const width=24+Math.max(...lines.map(line=>line.length))*7.6;
    const height=16+16*lines.length;
    let box,best=Infinity;
    for(let y=height/2+10;y<h-height/2-8;y+=9) {
      for(let x=width/2+10;x<=w-width/2-10;x+=9) {
        if((x-width/2<60 && y<140+height/2) ||
           (x-width/2<118 && y>h-48-height/2) || (x+width/2>w-44 && y<61+height/2)) continue;
        const distance=Math.hypot(active.x-x,active.y-y);
        if(distance>=best || points.some(p=>Math.abs(p.x-x)<width/2+15 && Math.abs(p.y-y)<height/2+15)) continue;
        best=distance;
        box={x,y,w:width,h:height,lines};
      }
    }
    return box;
  }

  function markers(rows,chosen,locate,origin,select,w,h) {
    const layer=svg("g",{class:"shop-pins","aria-hidden":"true"});
    const [ox,oy]=locate(origin);
    const points=[{x:ox,y:oy}];
    layer.append(svg("g",{transform:"translate("+ox+" "+oy+")",class:"shop-origin"},
      svg("title",{},origin.name),svg("circle",{r:11}),svg("circle",{r:5})));

    // Keep geographic anchors fixed. Offset only colliding number badges and
    // connect them back to their actual locations.
    let active;
    rows.forEach((p,index)=>{
      const [ax,ay]=locate(p);
      if(ax<0 || ax>w || ay<0 || ay>h) return;
      let x=ax,y=ay;
      for(let i=0;i<3200;i++) {
        const r=3*Math.sqrt(i), angle=i*2.4;
        x=ax+r*Math.cos(angle); y=ay+r*Math.sin(angle);
        if(x<16 || x>w-16 || y<16 || y>h-16) continue;
        if((x<70 && y<145) || (x<123 && y>h-56) || (x>w-42 && y<65)) continue;
        if(points.every(q=>Math.hypot(q.x-x,q.y-y)>=27)) break;
      }
      points.push({x,y});
      if(Math.hypot(x-ax,y-ay)>1) {
        layer.prepend(colored(p.category,svg("g",{class:"shop-leader"},
          svg("line",{x1:x,y1:y,x2:ax,y2:ay}),svg("circle",{cx:ax,cy:ay,r:2}))));
      }
      const pin=colored(p.category,svg("g",{
        class:"shop-pin"+(p===chosen?" shop-active":""),
        transform:"translate("+x+" "+y+")"},
        svg("title",{},p.name+" · "+p.address),
        svg("circle",{r:12}),
        svg("text",{"text-anchor":"middle",y:4},String(index+1))));
      pin.addEventListener("click",()=>select(p,true));
      layer.append(pin);
      if(p===chosen) active={x,y};
    });
    const box=active && shopLabel(chosen.name,active,points,w,h);
    if(box) {
      const {x,y,lines}=box;
      layer.prepend(svg("line",{x1:x,y1:y,x2:active.x,y2:active.y,stroke:"#30201c","stroke-width":1.6}));
      layer.append(svg("g",{class:"shop-tag",transform:"translate("+x+" "+y+")"},
        svg("rect",{x:-box.w/2,y:-box.h/2,width:box.w,height:box.h,rx:8}),
        ...lines.map((line,i)=>svg("text",{"text-anchor":"middle",y:20.5-box.h/2+i*16},line))));
    }
    return {layer,points,box};
  }

  function cityMap(city,places,base,select) {
    const projection=project(places,base);
    const streets=geography(base);
    const view=svg("g",{});
    const compass=svg("g",{class:"shop-compass"},
      svg("text",{y:-6,"text-anchor":"middle"},"N"),svg("path",{d:"M0 0 6 18 0 14 -6 18Z"}));
    const scaleBar=svg("g",{class:"shop-scale"});
    const diagram=svg("svg",{class:"shop-map",role:"img",
      "aria-label":city+" storefronts, north up. The numbered shops are also in the directory."},
      view,compass,scaleBar);
    let rows=[], chosen, origin, zoom=1, center=[0,0], scale;
    const zoomIn=button(()=>setZoom(zoom*2),"+");
    const zoomOut=button(()=>setZoom(zoom/2),"−");
    const reset=button(()=>setZoom(1),icon("fit"));
    const controls=group("zoom","Map controls");
    controls.append(zoomIn,zoomOut,reset);
    [zoomIn,zoomOut,reset].forEach((b,i)=>{
      b.title=["Zoom in on the selected shop","Zoom out","Show all shops"][i];
      b.setAttribute("aria-label",b.title);
    });
    const wrapper=group("canvas",city+" map. Zoom in, then drag or use the arrow keys to move around.");
    wrapper.append(diagram,controls);
    const clamp=(n,max)=>max>0?Math.max(-max,Math.min(max,n)):0;
    function render() {
      const w=diagram.clientWidth,h=diagram.clientHeight;
      if(!origin || !w || !h) return;
      scale=zoom*Math.min((w-76)/projection.width,(h-78)/projection.height);
      if(base) scale=Math.max(scale,w/(2*base.radius),h/(2*base.radius));
      const radius=base?.radius || projection.width;
      center=[clamp(center[0],radius-w/(2*scale)),clamp(center[1],radius-h/(2*scale))];
      const screen=(x,y)=>[w/2+(x-center[0])*scale,h/2+(y-center[1])*scale];
      const locate=p=>screen(...projection.xy(p));
      const [x,y]=screen(0,0);
      streets.setAttribute("transform","translate("+x+" "+y+") scale("+scale+")");
      const {layer,points,box}=markers(rows,chosen,locate,origin,select,w,h);
      view.replaceChildren(streets,mapLabels(base,screen,w,h,points,box,scale),layer);
      compass.setAttribute("transform","translate("+(w-24)+" 31)");
      const distance=[2000,1000,500,200,100,50,20].find(m=>scale*m<90) || 10;
      scaleBar.setAttribute("transform","translate(18 "+(h-16)+")");
      scaleBar.replaceChildren(
        svg("path",{d:"M0 -5v5h"+scale*distance+"v-5"}),
        svg("text",{y:-9},distance>=1000?distance/1000+" km":distance+" m"));
      wrapper.dataset.zoom=zoom;
      zoomIn.disabled=zoom===8;
      zoomOut.disabled=reset.disabled=zoom===1;
      wrapper.tabIndex=zoom>1?0:-1;
    }
    function setZoom(value) {
      zoom=value;
      center=zoom>1?projection.xy(chosen || origin):[0,0];
      render();
    }
    wrapper.onkeydown=event=>{
      const delta={ArrowLeft:[-60,0],ArrowRight:[60,0],ArrowDown:[0,60],ArrowUp:[0,-60]}[event.key];
      if(delta && zoom>1) {
        event.preventDefault();
        center=center.map((n,i)=>n+delta[i]/scale);
        render();
      }
    };
    diagram.onpointerdown=event=>{
      if(zoom===1 || event.button!==0 || !event.isPrimary) return;
      const {clientX,clientY,pointerId}=event;
      diagram.onpointermove=next=>{
        if(next.pointerId!==pointerId) return;
        const dx=next.clientX-clientX,dy=next.clientY-clientY;
        if(Math.hypot(dx,dy)<4 && !diagram.hasPointerCapture(pointerId)) return;
        diagram.setPointerCapture(pointerId);
        view.setAttribute("transform","translate("+dx+" "+dy+")");
      };
      diagram.onpointerup=diagram.onpointercancel=next=>{
        if(next.pointerId!==pointerId) return;
        diagram.onpointermove=diagram.onpointerup=diagram.onpointercancel=null;
        if(!view.hasAttribute("transform")) return;
        view.removeAttribute("transform");
        center=[center[0]-(next.clientX-clientX)/scale,center[1]-(next.clientY-clientY)/scale];
        render();
      };
    };
    const observer=new ResizeObserver(()=>{
      if(diagram.isConnected) render();
      else observer.disconnect();
    });
    observer.observe(diagram);
    function show(visible,place,point,fit) {
      rows=visible; chosen=place; origin=point;
      setZoom(fit?1:zoom);
    }
    return {wrapper,show};
  }

  function credit(key,source) {
    if (key==="philadelphia") return el("p","credit",
      link(osm,"© OpenStreetMap contributors")," · ",link(odbl,"ODbL 1.0")," · ",file(key,"Philadelphia database"));
    return el("p","credit",link(source.url,"City of Chicago · Business Licenses")," · ",
      link(source.terms,"City terms")," · ",file(key,"Chicago data"));
  }
  function placeInfo(p, source, jump, origin) {
    const href = p.url || source.endpoint+"?license_id="+encodeURIComponent(p.source_id)+
      "&%24select=license_id,doing_business_as_name,address,latitude,longitude,license_description,business_activity";
    const fields=p.tags ? "OpenStreetMap tags · "+Object.entries(p.tags).map(([k,v])=>k+"="+v).join(", ") : p.category_basis;
    return colored(p.category,el("div","detail",
      el("div","field",icon(p.category),categories[p.category][1]," · "+meters(p,origin).toLocaleString("en-US")+" m from start"),
      el("h3","",p.name),text(p.address),
      el("div","detail-links",button(jump,categories[p.category][1]+" errands ",icon("arrow")),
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
  function paint(frame, key, category, data, bank, pins, base, segments) {
    const {places, city, sources}=data;
    const diagram=cityMap(city,places,base,select);
    const points=pins[city].map(([name,lat,lon])=>({name,lat,lon}));
    let origin=points[Number(segments[3])] || points[0];
    const originSelect=el("select","");
    originSelect.setAttribute("aria-label","Measure straight-line distances from");
    points.forEach((point,i)=>originSelect.add(new Option(point.name,i)));
    originSelect.value=String(points.indexOf(origin));
    originSelect.onchange=()=>{origin=points[Number(originSelect.value)];refresh();};
    const current=el("div","selected");
    current.setAttribute("aria-live","polite");
    const download=link(basemap(key),"Map data");
    download.download=key+"-map.json";
    const credits=el("p","credit",link(osm,"© OpenStreetMap contributors")," · ",
      link(odbl,"ODbL 1.0")," · ",download);
    const warning=base?null:el("p","warning","Street map unavailable. Shop positions and distances still work.");
    const map=el("div","plot",
      el("label","pin-picker",el("span","",el("i",""),"Start from"),originSelect),warning,diagram.wrapper,credits);
    const count=el("span","");
    count.setAttribute("role","status");
    const heading=el("div","list-heading",el("h2","","Nearest first"),count);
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
    scenarios.append(headingText,text("Compare Ember and Inkling on two errands for this kind of shop. Each starts at the place shown on its card."),questions);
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
        refresh();
      },icon(type),type==="all"?"All shops":categories[type][0]));
      choices.append(b);
    }
    const head=el("div","head",el("div","",el("h1","","Shops in ",el("em","",city)),
      text("Which bakery is closest? Choose a starting point and a type of shop to compare straight-line distances. These "+places.length+
        " real listings supplied the directory for "+bank.filter(c=>c.city===city).length+" simulated errands.")),cityButtons);
    const filters=el("div","filters",choices,el("div","search",icon("search"),search));
    const aside=el("div","directory",heading,list);
    const main=el("div","layout",el("div","map-box",map,current),aside);
    const more=el("div","more",link("#errands","See errand results ",icon("arrow")),
      link("#conversations","Browse all conversations ",icon("arrow")),
      link("#results","Compare city tasks ",icon("arrow")),link("#data/sources","Explore the sources ",icon("arrow")));
    const notes=el("section","notes",el("h3","","About these listings"),
      el("p","","You can browse the whole sample. The assistant’s search returns up to three shops of the requested type within 1 km of the starting point. ",
        link("#methods/design","How the search works")),
      text("The nearest shop by straight-line distance can take longer to reach on foot. We simulated prices, stock and bookings."),
      text("We move overlapping markers apart so you can select each shop. A thin line points back to its recorded position."),
      ...sources.map(s=>el("p","",s.attribution ? s.attribution+" · " : null,"Retrieved ",s.retrieved,". ",s.notice)),
      credit(key,sources[0]),el("p","credit",link("#data/observations/"+sources[0].key,"Browse the listings"),
        " · ",link("assets/maps/README.md","Map sources and license")));
    frame.replaceChildren(head,filters,main,scenarios,more,notes);
    let visible=[];
    const jump=()=>{
      headingText.focus({preventScroll:true});
      scenarios.scrollIntoView({block:"start"});
    };
    function save(place) {
      const path="#shops/"+key;
      const suffix=place?"/"+category+"/"+place.id+"/"+originSelect.value:(category==="all"?"":"/"+category);
      history.replaceState(history.state,"",path+suffix);
    }
    function select(p, fromMap=false, fit=false) {
      if(!fit) save(p);

      for(const [i,b] of [...list.children].entries()) {
        const active=visible[i]===p;
        b.setAttribute("aria-pressed",String(active));
        if (active && fromMap) list.scrollTop=b.offsetTop-(list.clientHeight-b.offsetHeight)/2;
      }
      const source=sources.find(s=>s.key===p.source);
      current.replaceChildren(placeInfo(p,source,jump,origin));
      diagram.show(visible,p,origin,fit);
      const cards=caseCards(bank,city,p.category);
      headingText.textContent=categories[p.category][1]+" conversations in "+city;
      questions.replaceChildren(...cards);
      scenarios.hidden=!cards.length;
      if(!fromMap && matchMedia("(max-width: 800px)").matches) {
        map.scrollIntoView({block:"start"});
      }
    }
    function refresh(first=false) {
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
      const chosen=(first && visible.find(p=>p.id===segments[2])) || visible[0];
      if(!first) save(origin===points[0]?null:chosen);
      if(chosen) select(chosen,true,true);
      else {
        diagram.show([],null,origin,true);
        current.replaceChildren(text("No storefronts match this search."),
          button(()=>{search.value=""; category="all";refresh();search.focus();},"Show all shops"));
        scenarios.hidden=true;
      }
    }
    search.oninput=()=>refresh();
    refresh(true);
  }

  window.renderShops=async(root,study,segments=[])=>{
    const key=String(segments[0]||"").toLowerCase()==="philadelphia" ? "philadelphia" : "chicago";
    const category=Object.hasOwn(categories,segments[1]) ? segments[1] : "all";
    const frame=el("div","browser",text("Loading storefronts…"));
    root.replaceChildren(frame);
    try {
      const [data,cases,pins,base]=await Promise.all([
        load(local(key)),load(local("cases")),load(local("pins")),load(basemap(key)).catch(()=>null)
      ]);
      if(root.contains(frame)) paint(frame,key,category,data,cases,pins,base,segments);
    } catch {
      frame.replaceChildren(text("The storefront files couldn’t load."),
        button(()=>window.renderShops(root,study,segments),"Try again"),credit(key,{
          url:"https://data.cityofchicago.org/d/r5kz-chrr",terms:"https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html"
        }));
    }
  };
})();
