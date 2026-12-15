/* Trees and calendar views share the structured PNG frame and browser checks. */
(async function () {
  const spec = JSON.parse(document.getElementById("spec").textContent);
  const svg = document.getElementById("canvas");
  const ns = "http://www.w3.org/2000/svg";
  const hand = document.body.dataset.style === "hand";
  const mono = document.body.dataset.lineArt === "true";
  const ink = mono ? "#181818" : "#20364D";
  const paper = "#FFFFFF";
  const outline = mono ? "#424242" : "#A4B8CA";
  const rule = mono ? "#787878" : "#D4E0EA";
  const palette = [
    ["#215780", "#E8F2FA", "#AAC5D9"],
    ["#226650", "#E7F4ED", "#ACCBC0"],
    ["#78501E", "#FAF0DF", "#D0BA97"],
    ["#5B4B7A", "#F0EBF7", "#C9BDDA"],
  ];
  if (["functional-tree","dependency-network","gantt-view"].includes(spec.type)) {
    palette.splice(0,4,["#285580","#ECF4FF","#7DA4D2"],["#136B5C","#E6F6F0","#6AAF9E"],
      ["#915819","#FFF5DF","#D7A661"],["#74519B","#F3EFFB","#AB94CF"]);
  }
  if (mono) palette.fill([ink, "#FFFFFF", outline]);
  if (hand) {
    svg.style.fontFamily = '"LXGW WenKai","Kaiti SC",STKaiti,serif';
    const sample = JSON.stringify(spec);
    await Promise.all([400, 700].map(weight =>
      document.fonts.load(weight + ' 17px "LXGW WenKai"', sample).catch(() => [])));
  }
  await document.fonts.ready;
  const visual=spec.visual||{};
  const looks = getComputedStyle(svg).fontFamily;
  const measure = document.createElement("canvas").getContext("2d");
  const drawing = make("g", {}, svg);
  const sketch = hand ? rough.svg(svg) : null;
  let seed = 12;
  const labels = [];

  function make(tag, attrs, parent = drawing) {
    const node = document.createElementNS(ns, tag);
    for (const [key, val] of Object.entries(attrs)) node.setAttribute(key, val);
    parent.appendChild(node);
    return node;
  }
  function width(value, size, weight = 400) {
    measure.font = weight + " " + size + "px " + looks;
    return measure.measureText(value).width;
  }
  function rect(x, y, w, h, fill, stroke = "none", rx = 0) {
    make("rect", {x, y, width:w, height:h, fill, stroke, rx});
  }
  function block(x, y, w, h, fill, stroke) {
    if (!sketch) {
      rect(x, y, w, h, fill, stroke, 7);
      return;
    }
    drawing.appendChild(sketch.rectangle(x, y, w, h, {seed:seed++, fill, stroke,
      fillStyle:"solid", roughness:.44, bowing:.35, disableMultiStroke:true, strokeWidth:1}));
  }
  function line(coords, stroke = outline) {
    make("polyline", {points:coords.map(point => point.join(",")).join(" "), fill:"none", stroke,
      "stroke-width":1.35, "stroke-linecap":"round"});
  }
  function text(value, x, y, opts = {}) {
    const {size = 17, weight = 400, color = ink, anchor = "start", fit = null} = opts;
    const node = make("text", {x, y, "font-size":size, "font-weight":weight,
      fill:color, "text-anchor":anchor});
    if (hand && !mono) {
      node.setAttribute("stroke",color);
      node.setAttribute("stroke-width",weight>=600?.32:.18);
    }
    node.textContent = value;
    labels.push({node, fit});
  }
  function rail(parentX, start, centers, end, color = outline) {
    const mid = (start+end)/2;
    line([[parentX,start],[parentX,mid]], color);
    if (centers.length > 1) line([[centers[0],mid],[centers.at(-1),mid]], color);
    for (const x of centers) line([[x,mid],[x,end]], color);
  }

  function functionTree() {
    const positions = [];
    const height = 52, pitch = 116;
    function layout(node, left, depth, tone) {
      const children = node.children || [];
      const label = node.label.split("\n");
      const boxWidth = Math.max(depth?86:254, ...label.map(word => width(word,depth===0?24:21,600)+30));
      const orientation=node.orientation??spec.orientation??"auto";
      const stack=children.length && children.every(c=>!c.children?.length)
        && (orientation==="vertical" || (orientation==="auto" &&
          children.some(c=>width(c.label,18,700)>145)));
      if (stack) {
        const rows=children.map(c=>c.label.split("\n"));
        const span=Math.max(visual.columnWidth??246,boxWidth,...rows.flat().map(s=>width(s,19,600)+64));
        return {node,label,left,depth,tone,boxWidth:span,span,branches:[],rows};
      }
      const childGap = depth===0 ? visual.columnGap??34 : 12;
      let childLeft = 0;
      const branches = children.map((child,index) => {
        const part = layout(child,childLeft,depth+1,depth===0?index:tone);
        childLeft += part.span+childGap;
        return part;
      });
      const span = Math.max(boxWidth, childLeft-childGap);
      const part = {node, label, left, depth, tone, boxWidth, span, branches};
      return part;
    }
    function locate(part, start) {
      const {left,depth,branches,span,boxWidth,tone,label} = part;
      const base = start+left;
      const branchWidth = branches.length ? branches.at(-1).left+branches.at(-1).span : 0;
      const children = branches.map(child => locate(child,base+(span-branchWidth)/2));
      const position = {x:base+span/2, y:depth*pitch, boxWidth, tone, depth, label, children, rows:part.rows};
      positions.push(position);
      return position;
    }
    locate(layout(spec.root,0,0,0),0);
    for (const p of positions) {
      if (p.children.length) rail(p.x,p.y+height,p.children.map(child => child.x),p.y+pitch,
        p.depth ? palette[p.tone%palette.length][0] : outline);
    }
    for (const p of positions) {
      const [dark, light, border] = palette[p.tone%palette.length];
      const strong = (p.depth===0 || p.rows) && !mono;
      const x = p.x-p.boxWidth/2;
      if (p.rows) {
        let y=p.y+height+33;
        const trunk=x+12;
        const centers=[];
        for (const row of p.rows) {
          const h=Math.max(46,row.length*21+16);
          centers.push(y+h/2);
          block(x+34,y,p.boxWidth-34,h,light,mono?border:light);
          row.forEach((s,i)=>text(s,p.x+17,y+h/2+7+(i-(row.length-1)/2)*21,
            {anchor:"middle",size:19,weight:550,fit:[x+39,y,x+p.boxWidth-5,y+h]}));
          y+=h+17;
        }
        line([[p.x,p.y+height],[p.x,p.y+height+19],[trunk,p.y+height+19],[trunk,centers.at(-1)]],dark);
        centers.forEach(c=>line([[trunk,c],[x+34,c]],dark));
      }
      block(x,p.y,p.boxWidth,height,strong?dark:p.children.length?light:"#FFFFFF",border);
      p.label.forEach((entry,i) => text(entry,p.x,p.y+34+(i-(p.label.length-1)/2)*21,
        {size:p.label.length>1?18:p.depth===0?24:p.rows?21:18, weight:600, anchor:"middle", color:strong?"#FFFFFF":dark,
          fit:[x+6,p.y+2,x+p.boxWidth-6,p.y+height-2]}));
    }
    return positions.reduce((count,p)=>count+1+(p.rows?.length||0),0);
  }

  function wbs() {
    function collect(node,depth,entries) {
      entries.push({node,depth});
      for (const child of node.children || []) collect(child,depth+1,entries);
    }
    let next = 0;
    const columns = spec.root.children.map((group,tone) => {
      const entries = [];
      for (const child of group.children || []) collect(child,0,entries);
      const size = Math.max(244,width(group.label,21,700)+30,width(group.deliverable||"",15)+30,
        ...entries.map(({node,depth}) => 52+depth*19+Math.max(width(node.label,17,700),width(node.deliverable||"",15))));
      const position = {group,tone,entries,size,left:next};
      next += size+18;
      return position;
    });
    const chart = next-18;
    const center = chart/2;
    const rootW = Math.max(230,width(spec.root.label,24,700)+42);
    const maxRows = Math.max(...columns.map(column => column.entries.length));
    const bottom = 109+Math.max(66,maxRows*64+12);
    rail(center,49,columns.map(col => col.left+col.size/2),94);
    for (const {group,tone,entries,size,left} of columns) {
      const [dark,light,border] = palette[tone%palette.length];
      rect(left,144,size,Math.max(71,bottom-118),light,border,9);
      block(left,94,size,43,mono?"#FFFFFF":dark,border);
      text(group.label,left+size/2,122,{size:21,weight:700,color:mono?ink:"#FFFFFF",anchor:"middle"});
      if (!entries.length) {
        text(group.deliverable,left+size/2,178,{size:15,anchor:"middle"});
      }
      const tracks = [];
      entries.forEach(({node,depth},i) => {
        const x = left+32+depth*19, y = 153+i*64;
        const track = x-12;
        const from = depth===0 ? 137 : tracks[depth-1].bottom;
        const previous = tracks[depth];
        const railStart = previous?.parent === from ? previous.middle : from;
        line([[track,railStart],[track,y+25],[x,y+25]],dark);
        tracks[depth] = {parent:from,middle:y+25,bottom:y+53};
        tracks.length=depth+1;
        const w = left+size-10-x;
        block(x,y,w,53,"#FFFFFF",border);
        text(node.label,x+10,y+(node.deliverable?22:32),{size:17,weight:700,color:dark,fit:[x+7,y,x+w-6,y+53]});
        if (node.deliverable) text(node.deliverable,x+10,y+43,{size:15,fit:[x+7,y,x+w-6,y+53]});
      });
    }
    block(center-rootW/2,0,rootW,49,mono?"#FFFFFF":palette[0][0],outline);
    text(spec.root.label,center,33,{size:24,weight:700,color:mono?ink:"#FFFFFF",anchor:"middle"});
    return 1+columns.reduce((size,column) => size+1+column.entries.length,0);
  }

  function gantt() {
    const daily=spec.scale==="date", tasks=spec.groups.flatMap(g=>g.tasks);
    const start=Math.max(daily?297:243,...tasks.map(t=>width(t.id+" "+t.label,19,600)+30));
    const day=Math.max(visual.dayWidth??(daily?38:28),165/spec.dayCount);
    const end=start+day*spec.dayCount, rowH=47, top=89;
    const head=mono?"white":"#193854", fg=mono?ink:"white";
    const date=s=>s.slice(5).replace("-","/");
    const month=s=>s.slice(0,4)+" 年 "+Number(s.slice(5,7))+" 月";
    const sameMonth=spec.start.slice(0,7)===spec.end.slice(0,7);
    function center(s,x,y,size,color,fit) {
      text(s,x,y,{size,color,fit,weight:600,anchor:"middle"});
    }
    rect(0,0,end,top,head,mono?ink:head);
    center(daily||!sameMonth?"工作包":month(spec.start),start/2,52,22,fg);
    if (daily) {
      const months=[];
      for (const tick of spec.ticks) {
        if (months.at(-1)?.label===tick.month) months.at(-1).days++;
        else months.push({label:tick.month,days:1,offset:tick.offset});
      }
      for (const m of months) {
        const span=m.days*day, x=start+m.offset*day;
        const full=width(m.label,21,600)+8<=span;
        center(full?m.label:m.label.split("年").at(-1).trim(),x+span/2,31,full?21:12,fg,[x,0,x+span,42]);
      }
    }
    const bottom=top+tasks.length*rowH;
    const marks=spec.milestones||[];
    const levels=[];
    const positions=marks.map(m=>{
      const x=start+(m.offset+.5)*day;
      let level=levels.findIndex(last=>x-last>27);
      if(level<0) level=levels.length;
      levels[level]=x;
      return {x,y:bottom+29+level*35};
    });
    const foot=bottom+(marks.length?29+35*levels.length:0);
    for (const tick of spec.ticks) {
      const x=start+day*tick.offset,w=tick.days*day;
      if (daily) {
        center(tick.label,x+w/2,71,19,fg);
        if (tick.weekend&&!mono) rect(x,top,w,foot-top,"#EEF3FA","none");
      } else {
        const week=Math.floor(tick.offset/7)+1;
        center(w<85?"W"+week:"第 "+week+" 周",x+w/2,w>=125?35:52,w<85?11:20,fg,[x,0,x+w,top]);
        if(w>=125) center(tick.range.replaceAll("-","/").replace("–"," – "),x+w/2,69,w<165?14:18,fg,[x,40,x+w,top]);
      }
      line([[x,top],[x,foot]],mono?rule:daily&&tick.offset%7?"#EDF1F5":"#CCD8E4");
    }
    let row=0;
    spec.groups.forEach((g,i)=>{
      const color=palette[i%palette.length][0];
      for(const task of g.tasks) {
        const y=top+row++*rowH;
        center(task.id+" "+task.label,start/2,y+30,19,color,[0,y,start,y+rowH]);
        line([[0,y+rowH],[end,y+rowH]],rule);
        block(start+task.offset*day+2,y+13,task.duration*day-4,22,mono?"white":color,color);
      }
    });
    if(marks.length) {
      center("里程碑",start/2,bottom+36,20,mono?ink:head);
      const captions=marks.map((m,i)=>[i+1,m.label,date(m.date)].join("   "));
      const span=Math.max(...captions.map(c=>width(c,19,600)+26));
      const n=Math.max(1,Math.min(marks.length,Math.floor(end/span)));
      marks.forEach((m,i)=>{
        const {x,y}=positions[i];
        make("circle",{cx:x,cy:y,r:13,fill:head,stroke:mono?ink:head});
        center(String(i+1),x,y+6,16,fg);
        center(captions[i],(i%n+.5)*end/n,foot+45+Math.floor(i/n)*35,19,mono?ink:head);
      });
    }
    return tasks.length;
  }

  const extended = window.renderExtendedProject?.({
    spec, mono, ink, outline, rule, palette, make, width, rect, block, line, text, labels,
  });
  const nodes = extended?.nodes ?? (spec.type==="wbs" ? wbs() : spec.type==="functional-tree" ? functionTree() : gantt());
  const warnings = [];
  const boxes = labels.map(({node,fit}) => {
    const box = node.getBBox();
    if (fit && (box.x<fit[0]-1 || box.y<fit[1]-1 || box.x+box.width>fit[2]+1 || box.y+box.height>fit[3]+1))
      warnings.push("框内文字溢出："+node.textContent);
    return box;
  });
  for (let i=0;i<boxes.length;i++) for (let j=i+1;j<boxes.length;j++) {
    const [a,b] = [boxes[i],boxes[j]];
    if (Math.min(a.x+a.width,b.x+b.width)-Math.max(a.x,b.x)>1
      && Math.min(a.y+a.height,b.y+b.height)-Math.max(a.y,b.y)>1)
      warnings.push("文字重叠："+labels[i].node.textContent+" / "+labels[j].node.textContent);
  }
  for (const edge of extended?.paths ?? []) {
    if (getComputedStyle(edge).stroke === "none") {
      warnings.push("连线不可见，请检查线条样式");
      continue;
    }
    const route = edge.getBBox();
    const stroke = Number(edge.getAttribute("stroke-width"))/2;
    const candidates = boxes.flatMap((box,i) => box.x+box.width>route.x-stroke &&
      box.x<route.x+route.width+stroke && box.y+box.height>route.y-stroke &&
      box.y<route.y+route.height+stroke ? [{box,i}] : []);
    if (!candidates.length) continue;
    const length = edge.getTotalLength();
    for (let distance=0;distance<=length;distance+=2) {
      const p = edge.getPointAtLength(distance);
      for (const {box,i} of candidates) {
        if (p.x>box.x-stroke+1 && p.x<box.x+box.width+stroke-1 &&
            p.y>box.y-stroke+1 && p.y<box.y+box.height+stroke-1)
          warnings.push("连线遮挡文字："+labels[i].node.textContent);
      }
    }
  }
  const canvas = fitDiagramFrame(svg,drawing,paper,mono,visual);
  make("script",{id:"lint",type:"application/json"},document.body).textContent =
    JSON.stringify({minFont:Math.min(...Array.from(svg.querySelectorAll("text"),t=>parseFloat(getComputedStyle(t).fontSize))),warnings:[...new Set(warnings)],canvas,nodes,
      edges:extended?.edges ?? (spec.type==="gantt-view"?0:nodes-1)});
})().catch(error => {
  const message = document.createElement("pre");
  message.id = "render-error";
  message.textContent = error.message;
  document.body.appendChild(message);
});
