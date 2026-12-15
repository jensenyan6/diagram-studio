// Keep short paths on one line and fold longer paths into two columns. Leave branching graphs,
// custom directives and unsupported field syntax to the native ER layout.
function layoutEntityTables(svg, source, mono) {
  if (!/^erDiagram\s*$/m.test(source)) return;
  const tables=new Map(), relations=[];
  let owner=null;
  for (const row of source.split("\n").map(s=>s.trim())) {
    if (!row || row==="erDiagram" || row.startsWith("%%")) continue;
    const table=row.match(/^(\w+)\["([^"]+)"\]\s*\{$/u);
    if (table) {
      owner={id:table[1],title:table[2].replace(" · "+table[1],""),fields:[],adjacent:[]};
      tables.set(owner.id,owner);
    } else if (row==="}") owner=null;
    else if (owner) {
      const field=row.match(/^(\S+)\s+([\w-]+)(?:\s+((?:PK|FK|UK)(?:,\s*(?:PK|FK|UK))*))?(?:\s*"([^"]*)")?$/);
      if (!field) return;
      owner.fields.push(field.slice(1).map(x=>x||""));
    } else {
      const edge=row.match(/^(\w+)\s+(\|\||\|o|\}o|\}\|)(--|\.\.)(\|\||o\||o\{|\|\{)\s+(\w+)\s*:\s*"([^"]+)"$/);
      if (!edge) return;
      relations.push(edge.slice(1));
    }
  }
  if (relations.length!==tables.size-1) return;
  for (const [a,,,,b] of relations) {
    if (!tables.has(a)||!tables.has(b)) return;
    tables.get(a).adjacent.push(b);
    tables.get(b).adjacent.push(a);
  }
  const all=[...tables.values()];
  if (all.some(t=>t.adjacent.length>2||!t.fields.length)) return;
  let next=all.find(t=>t.adjacent.length===1);
  const path=new Set();
  while(next) {
    path.add(next.id);
    next=tables.get(next.adjacent.find(id=>!path.has(id)));
  }
  if (path.size!==tables.size) return;
  const ctx=document.createElement("canvas").getContext("2d");
  ctx.font='bold 21px system-ui,"PingFang SC",sans-serif';
  const width=s=>Math.ceil(ctx.measureText(s).width);
  const head=88, rowH=82;
  const w=Math.max(284,...all.flatMap(t=>[width(t.title)+36,width(t.id)+36,
    ...t.fields.flatMap(([type,name,keys,comment])=>[
      width(name)+width(keys)+54,width(comment)+width(type)+54])]));
  const gap=Math.max(84,...relations.map(r=>width(r[5])+36));
  const horizontal=all.length*w+(all.length-1)*gap<=1560;
  const navy=mono?"#202020":"#21486F", line=mono?"#202020":"#40566F", rule=mono?"#666":"#BCCDDD";
  const layer=document.createElementNS(svg.namespaceURI,"g");
  function make(tag,attrs) {
    const el=document.createElementNS(svg.namespaceURI,tag);
    for (const [k,v] of Object.entries(attrs)) el.setAttribute(k,v);
    layer.append(el);
    return el;
  }
  function label(x,y,s,size=16,color=line,weight=500,anchor="middle") {
    const el=make("text",{x,y:y+size*.34,"text-anchor":anchor});
    el.style.cssText="font:"+weight+" "+size+"px system-ui,sans-serif;fill:"+color;
    el.textContent=s;
  }
  function stroke(d,dotted=false,transform="") {
    make("path",{d,stroke:line,"stroke-width":1.8,fill:"none","stroke-dasharray":dotted?"6 4":"none",transform});
  }
  const pitch=head+Math.max(...all.map(t=>t.fields.length))*rowH+110;
  [...path].forEach((key,i)=>{
    const t=tables.get(key), h=head+t.fields.length*rowH;
    const x=24+(horizontal ? i : Number([1,2].includes(i%4)))*(w+gap);
    const y=24+(horizontal ? (pitch-110-h) : Math.floor(i/2)*pitch);
    Object.assign(t,{x,y,h});
    make("rect",{x,y,width:w,height:head,fill:mono?"white":t.adjacent.length>1?"#DFEDFF":"#EDF4FA",stroke:rule});
    label(x+18,y+29,t.title,25,navy,700,"start");
    label(x+18,y+61,t.id,17,line,550,"start");
    t.fields.forEach(([type,name,keys,comment],j)=>{
      const top=y+head+j*rowH;
      make("rect",{x,y:top,width:w,height:rowH,fill:"white",stroke:rule});
      label(x+18,top+27,name,21,navy,700,"start");
      if(keys) label(x+w-18,top+27,keys,16,!mono&&keys.includes("FK")?"#176354":navy,650,"end");
      if(comment) label(x+18,top+56,comment,17,line,500,"start");
      label(x+w-18,top+56,type,17,line,500,"end");
    });
  });
  function cardinality(x,y,angle,code) {
    const tr="translate("+x+","+y+") rotate("+angle+")";
    stroke(/[{}]/.test(code)?"M0 -10L17 0L0 10":"M9 -10V10",false,tr);
    if(code.includes("o")) make("circle",{cx:25,cy:0,r:6,fill:"white",stroke:line,"stroke-width":2,transform:tr});
    else stroke("M21 -10V10",false,tr);
  }
  for (const [a,left,style,right,b,name] of relations) {
    let u=tables.get(a),v=tables.get(b),l=left,r=right;
    if(horizontal ? u.x>v.x : u.y>v.y||u.y===v.y&&u.x>v.x) [u,v,l,r]=[v,u,r,l];
    if (horizontal || u.y===v.y) {
      const y=horizontal ? Math.max(u.y,v.y)+Math.min(u.h,v.h)/2 : u.y+head+21;
      stroke("M"+(u.x+w)+" "+y+"H"+v.x,style==="..");
      cardinality(u.x+w,y,0,l);cardinality(v.x,y,180,r);
      label((u.x+w+v.x)/2,y-19,name,17,navy,600);
    } else {
      const x=u.x+w/2;
      stroke("M"+x+" "+(u.y+u.h)+"V"+v.y,style==="..");
      cardinality(x,u.y+u.h,90,l);cardinality(x,v.y,-90,r);
      label(x+width(name)/2+17,(u.y+u.h+v.y)/2,name,17,navy,600);
    }
  }
  svg.replaceChildren(layer);
  const bounds=layer.getBBox();
  svg.setAttribute("viewBox","0 0 "+(bounds.width+48)+" "+(bounds.height+48));
}
