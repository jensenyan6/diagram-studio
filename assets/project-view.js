/* Trees and calendar views share the structured PNG frame and browser checks. */
(async function () {
  const spec = JSON.parse(document.getElementById("spec").textContent);
  const svg = document.getElementById("canvas");
  const ns = "http://www.w3.org/2000/svg";
  const hand = document.body.dataset.style === "hand";
  const mono = document.body.dataset.lineArt === "true";
  const ink = mono ? "#181818" : "#20364D";
  const paper = mono ? "#FFFFFF" : hand ? "#FBF9F4" : "#F8FBFD";
  const outline = mono ? "#424242" : "#A4B8CA";
  const rule = mono ? "#787878" : "#D4E0EA";
  const palette = [
    ["#215780", "#E8F2FA", "#AAC5D9"],
    ["#226650", "#E7F4ED", "#ACCBC0"],
    ["#78501E", "#FAF0DF", "#D0BA97"],
    ["#5B4B7A", "#F0EBF7", "#C9BDDA"],
  ];
  if (mono) palette.fill([ink, "#FFFFFF", outline]);
  if (hand) {
    svg.style.fontFamily = '"LXGW WenKai","Kaiti SC",STKaiti,serif';
    const sample = JSON.stringify(spec);
    await Promise.all([400, 700].map(weight =>
      document.fonts.load(weight + ' 17px "LXGW WenKai"', sample).catch(() => [])));
  }
  await document.fonts.ready;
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
    node.textContent = value;
    labels.push({node, fit});
  }
  function diamond(x, y, n, color) {
    make("polygon", {points:`${x-11},${y} ${x},${y-11} ${x+11},${y} ${x},${y+11}`,
      fill:mono?"#FFFFFF":color, stroke:color});
    text(n, x, y+4, {size:12, weight:700, color:mono?ink:"#FFFFFF", anchor:"middle"});
  }

  function rail(parentX, start, centers, end, color = outline) {
    const mid = (start+end)/2;
    line([[parentX,start],[parentX,mid]], color);
    if (centers.length > 1) line([[centers[0],mid],[centers.at(-1),mid]], color);
    for (const x of centers) line([[x,mid],[x,end]], color);
  }

  function functionTree() {
    const positions = [];
    const height = 52, pitch = 94;
    function layout(node, left, depth, tone) {
      const children = node.children || [];
      const label = node.label.split("\n");
      const boxWidth = Math.max(86, ...label.map(word => width(word,18,700)+30));
      const childGap = depth===0 ? 23 : 12;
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
      const position = {x:base+span/2, y:depth*pitch, boxWidth, tone, depth, label, children};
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
      const strong = p.depth===0 && !mono;
      const x = p.x-p.boxWidth/2;
      block(x,p.y,p.boxWidth,height,strong?dark:p.children.length?light:"#FFFFFF",border);
      p.label.forEach((entry,i) => text(entry,p.x,p.y+32+(i-(p.label.length-1)/2)*21,
        {size:18, weight:700, anchor:"middle", color:strong?"#FFFFFF":dark,
          fit:[x+6,p.y+2,x+p.boxWidth-6,p.y+height-2]}));
    }
    return positions.length;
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
    const daily = spec.scale==="date";
    const body = spec.groups.flatMap(group => group.tasks);
    const groupW = Math.max(110,...spec.groups.map(group => width(group.label,16,700)+24));
    const labelsW = Math.max(252,...body.map(task => width(task.id+"  "+task.label,17,700)+127));
    const start = groupW+labelsW;
    const bestWidth = daily ? 28 : Math.max(18,Math.min(31,828/spec.dayCount));
    const dayW = Math.max(bestWidth,165/spec.dayCount);
    const end = start+spec.dayCount*dayW;
    const at = offset => start+offset*dayW;
    const rowH = 43, top = 75;
    const head = mono?"#FFFFFF":palette[0][0], headInk = mono?ink:"#FFFFFF";
    const axis = mono?"#FFFFFF":"#EDF3F8";
    rect(0,0,start,top,head,outline,8);
    text("工作包",16,31,{size:21,weight:700,color:headInk});
    text(spec.start+" – "+spec.end,16,57,{size:16,color:headInk});
    rect(start,0,end-start,38,head,outline);
    if (daily) {
      const months = [];
      for (const tick of spec.ticks) {
        if (months.at(-1)?.label === tick.month) months.at(-1).days++;
        else months.push({label:tick.month,offset:tick.offset,days:1});
      }
      for (const month of months) {
        const span=month.days*dayW, atX=at(month.offset);
        const full = width(month.label,16,700)+8 <= span;
        const label = full ? month.label : month.label.split("年 ").at(-1).replace(" ","");
        text(label,atX+span/2,25,{size:full?16:11,weight:700,color:headInk,anchor:"middle",
          fit:[atX,0,atX+span,38]});
        if (month.offset) line([[atX,0],[atX,38]],outline);
      }
    } else {
      text("项目周",start+(end-start)/2,25,{size:18,weight:700,color:headInk,anchor:"middle",fit:[start,0,end,38]});
    }
    for (const tick of spec.ticks) {
      const x=at(tick.offset), w=tick.days*dayW;
      const weekend = daily && tick.weekend && !mono;
      rect(x,38,w,37,weekend?"#E3EDF5":axis,rule);
      if (daily) text(tick.label,x+w/2,63,{size:15,weight:700,anchor:"middle"});
      else {
        const single = w < 156;
        const label = w < 54 ? "W" + (Math.floor(tick.offset/7)+1) : tick.label;
        text(label,single?x+w/2:x+10,w>=96&&single?54:63,{size:w<54?10:single?13:17,
          weight:700,anchor:single?"middle":"start",fit:[x,38,x+w,75]});
        if (w>=96) text(tick.range,single?x+w/2:x+w-9,single?69:63,
          {size:single?12:15,anchor:single?"middle":"end"});
      }
    }

    let row = 0;
    for (const [index,group] of spec.groups.entries()) {
      const [dark,light,border] = palette[index%palette.length];
      const y0=top+row*rowH, h=group.tasks.length*rowH;
      rect(0,y0,groupW,h,light,border);
      text(group.label,groupW/2,y0+h/2+6,{weight:700,size:16,color:dark,anchor:"middle"});
      for (const task of group.tasks) {
        const y=top+row*rowH;
        rect(groupW,y,end-groupW,rowH,row%2&&!mono?"#F6F9FC":"#FFFFFF",rule);
        for (const tick of spec.ticks) {
          const x=at(tick.offset);
          if (daily && tick.weekend && !mono) rect(x,y,tick.days*dayW,rowH,"#EDF3F8");
          line([[x,y],[x,y+rowH]],rule);
        }
        line([[start,y+rowH],[end,y+rowH]],rule);
        text(task.id+"  "+task.label,groupW+12,y+28,{weight:700,
          fit:[groupW+4,y,start-110,y+rowH]});
        const range = task.start===task.end ? task.start.slice(5) : task.start.slice(5)+"–"+task.end.slice(5);
        text(range,start-12,y+28,{size:15,anchor:"end"});
        const x=at(task.offset)+3, w=task.duration*dayW-6;
        block(x,y+11,w,22,mono?"#FFFFFF":dark,dark);
        row++;
      }
    }
    const milestones = spec.milestones || [];
    if (milestones.length) {
      const topY = top+row*rowH;
      const occupied = [];
      const corners = milestones.map(mark => {
        const x = at(mark.offset)+dayW/2;
        let row = occupied.findIndex(last => x-last>25);
        if (row<0) row=occupied.length;
        occupied[row]=x;
        return {x,row};
      });
      const calloutY = topY+occupied.length*25+20;
      rect(0,topY,end,calloutY-topY,axis,rule);
      text("里程碑",16,topY+26,{weight:700});
      let x=0, y=calloutY+9;
      milestones.forEach((mark,i) => {
        const where=corners[i];
        diamond(where.x,topY+21+where.row*25,i+1,palette[0][0]);
        const caption=mark.label+"  "+mark.date.slice(5);
        const w=width(caption,16,700)+51;
        if (x+w>end && x>0) {x=0;y+=40;}
        rect(x,y,w,33,"#FFFFFF",rule,6);
        diamond(x+16,y+16.5,i+1,palette[0][0]);
        text(caption,x+34,y+22,{size:16,weight:700,fit:[x+30,y,x+w-5,y+33]});
        x+=w+10;
      });
    }
    return body.length;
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
  const canvas = fitDiagramFrame(svg,drawing,paper,mono);
  make("script",{id:"lint",type:"application/json"},document.body).textContent =
    JSON.stringify({warnings:[...new Set(warnings)],canvas,nodes,
      edges:extended?.edges ?? (spec.type==="gantt-view"?0:nodes-1)});
})().catch(error => {
  const message = document.createElement("pre");
  message.id = "render-error";
  message.textContent = error.message;
  document.body.appendChild(message);
});
