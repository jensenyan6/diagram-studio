/* Shared architecture and flow renderer. */
(async function () {
  const input = JSON.parse(document.getElementById("spec").textContent);
  const svg = document.getElementById("canvas");
  const ns = "http://www.w3.org/2000/svg";
  const hand = document.body.dataset.style === "hand";
  const semantic = window.SemanticShapes || null;
  const semanticTheme = semantic && semantic.isSemanticTheme(input);
  const themeDef = semanticTheme ? (input._semanticTheme || {}) : {};
  const visual = semanticTheme
    ? { ...(themeDef.visual || {}), ...(input.visual || {}), nodeColors: { ...(themeDef.nodeColors || {}), ...(input.visual?.nodeColors || {}) } }
    : (input.visual || {});
  const architecture = input.type === "architecture-view";
  const state = input.type === "state-view";
  const flow = input.type === "flow-view" || state;
  const lineArt = document.body.dataset.lineArt === "true";
  const paper = "#FFFFFF";
  const white = hand && !lineArt ? "#FFFEFA" : "#FFFFFF";
  const ink = lineArt ? "#181818" : "#22344C";
  const muted = lineArt ? "#303030" : "#475971";
  // Node, outline, group header, emphasis, group surface.
  const palette = {
    gray:   ["#EDF2F7", "#8799AD", "#DDE7F0", "#364E67", "#F3F6FA"],
    blue:   ["#E9F1FD", "#7295C4", "#D6E6FA", "#244D81", "#F0F5FC"],
    sand:   ["#FFF2D7", "#B49150", "#F5E4B9", "#70501A", "#FBF6E9"],
    sage:   ["#E4F4EE", "#6F9F91", "#CFEADF", "#1F5B4E", "#EDF7F3"],
    plum:   ["#F2EBFB", "#A28ABB", "#E7DBF5", "#654782", "#F7F2FB"],
    indigo: ["#EDF0FC", "#8998C4", "#DFE5F9", "#414F86", "#F4F6FD"],
    rust:   ["#FBEDE6", "#BB8272", "#F5DDD4", "#813E34", "#FCF4EF"],
  };
  const technical=input.view==="tech";
  if (technical) Object.assign(palette,{
    blue:["#E9F1FD","#83AFFF","#D9EAFF","#174F92","#F4F8FF"],
    sand:["#FFF3DE","#EDAF5F","#FFEBC8","#814913","#FFFAF1"],
    plum:["#F4EBFA","#BA98EE","#EDDFFB","#664199","#FAF6FF"],
    indigo:["#EDF0FC","#99A7ED","#DFE6FF","#374E94","#F6F8FF"],
    sage:["#E4F4EE","#70C3A7","#D4F1E7","#126652","#F3FBF7"]
  });
  const interaction=input.view==="service-interaction";
  const largeService=n=>interaction && n.w>=250 && n.h>=110;
  const largeInteraction=interaction && input.nodes.every(largeService);
  const infrastructure=["application","deploy","runtime"].includes(input.view);
  const useCase=input.view==="use-case";
  const detailed=infrastructure || interaction || ["business-interaction","change-impact","release-swimlane","use-case"].includes(input.view) || flow;
  if (detailed) Object.assign(palette,{
    blue:["#ECF4FF","#7DA4D2","#DFEDFF","#285580","#F8FAFD"],
    plum:["#F3EFFB","#AB94CF","#EDE0FF","#74519B","#FAF6FF"],
    sage:["#E6F6F0","#6AAF9E","#D9F4EA","#136B5C","#F3FBF8"],
    sand:["#FFF5DF","#D7A661","#FFEBC8","#915819","#FFFAF1"],
    rust:["#FFF0EA","#D68068","#FFE7DD","#AC4832","#FFFAF8"]
  });
  if (input.accent==="cobalt") palette.blue=["#ECF4FF","#8EAFF4","#DFEDFF","#2053BE","#F8FAFD"];
  const lineTones = {
    ...Object.fromEntries(Object.entries(palette).map(([key,v])=>[key,v[3]])),
    include:"#526982",extend:"#526982",generalization:"#526982",association:"#526982", normal:"#526982", async:"#675484", negative:"#963F36", return:"#963F36",
  };
  const deploy=input.view==="deploy";
  const colors=deploy && !lineArt ? input.deployColors : null;
  if (colors) Object.assign(lineTones,colors.lines);
  if (lineArt) {
    for (const tone of Object.keys(palette)) palette[tone] = [white, "#424242", white, ink, white];
    for (const kind of Object.keys(lineTones)) lineTones[kind] = ink;
  }
  const warnings = [];
  const textBoxes = [];
  if (hand) {
    svg.style.fontFamily = '"LXGW WenKai","Kaiti SC",STKaiti,serif';
    const fontSample=[...input.nodes,...(input.groups||[]),...(input.edges||[])]
      .flatMap(item=>[item.label,item.note]).concat((input.legend||[]).map(item=>item[1]))
      .filter(Boolean).join(" ");
    await Promise.all([400,700].map(weight =>
      document.fonts.load(weight + ' 16px "LXGW WenKai"', fontSample).catch(() => [])));
  }
  await document.fonts.ready;
  function el(tag, attrs, parent = drawing) {
    const node = document.createElementNS(ns, tag);
    for (const [key,value] of Object.entries(attrs)) if (value != null) node.setAttribute(key,value);
    parent.appendChild(node);
    return node;
  }
  const drawing = el("g",{},svg);
  const roughSkin = hand ? rough.svg(svg) : null;
  let seed = 30;
  function rect(x,y,w,h,fill,stroke,radius=8,dash=false) {
    return el("rect",{x,y,width:w,height:h,rx:radius,fill,stroke,"stroke-width":1.2,
      "stroke-dasharray":dash?"5 5":null});
  }
  function text(label,x,y,options={}) {
    const node=el("text",{x,y,"font-size":options.size??15,fill:options.color??ink,
      "text-anchor":options.anchor??"start","font-weight":options.weight??400});
    if (hand && !lineArt) {
      node.setAttribute("stroke",options.color??ink);
      node.setAttribute("stroke-width",options.weight>=600?.32:.18);
    }
    node.textContent=label;
    textBoxes.push({node,label,fit:options.fit,background:options.background,heading:options.heading});
    return node;
  }
  const wordSegmenter = typeof Intl.Segmenter === "function"
    ? new Intl.Segmenter("zh", {granularity:"word"}) : null;
  function wrapText(node, value, width) {
    const lines=[];
    for (const paragraph of value.split("\n")) {
      const words=wordSegmenter ? Array.from(wordSegmenter.segment(paragraph), item=>item.segment)
        : (paragraph.match(/[a-zA-Z0-9._/-]+|[^a-zA-Z0-9._/-]/gu)||[]);
      let line="";
      for (const word of words) {
        node.textContent=line+word;
        if (line.trim() && node.getComputedTextLength()>width && word.trim()) {
          lines.push(line.trim());
          line=word.trimStart();
        } else {
          line+=word;
        }
      }
      if (lines.length && line.trim().length===1 && /[\u3400-\u9fff]/u.test(line) && !value.includes("\n")) {
        const prev=lines.at(-1);
        if (prev.length>3 && /[\u3400-\u9fff]{2}$/u.test(prev)) {
          node.textContent=prev.slice(-2)+line;
          if (node.getComputedTextLength()<=width) {
            lines[lines.length-1]=prev.slice(0,-2);
            line=node.textContent;
          }
        }
      }
      lines.push(line.trim());
    }
    return lines;
  }
  function placeLines(node, lines, x, y, lineHeight) {
    node.replaceChildren();
    lines.forEach((line,i)=>{
      const span=el("tspan",{x,y:y+i*lineHeight},node);
      span.textContent=line;
    });
  }
  function route(points,stroke,attrs={}) {
    let path = "M " + points[0].join(" ");
    for (let i=1;i<points.length;i++) {
      const point=points[i];
      if (!hand || i===points.length-1) {
        path += " L " + point.join(" ");
        continue;
      }
      const before=points[i-1], after=points[i+1];
      const back=Math.hypot(before[0]-point[0],before[1]-point[1]);
      const ahead=Math.hypot(after[0]-point[0],after[1]-point[1]);
      const radius=Math.min(10,back/2,ahead/2);
      const start=point.map((v,j)=>v+(before[j]-v)*radius/back);
      const end=point.map((v,j)=>v+(after[j]-v)*radius/ahead);
      path += ` L ${start.join(" ")} Q ${point.join(" ")} ${end.join(" ")}`;
    }
    return el("path",{d:path,stroke,fill:"none","stroke-width":1.5,
      "stroke-linejoin":"round","stroke-linecap":"round",...attrs});
  }
  function roundedPath(x,y,w,h,r) {
    return `M ${x+r} ${y} H ${x+w-r} Q ${x+w} ${y} ${x+w} ${y+r}
      V ${y+h-r} Q ${x+w} ${y+h} ${x+w-r} ${y+h}
      H ${x+r} Q ${x} ${y+h} ${x} ${y+h-r}
      V ${y+r} Q ${x} ${y} ${x+r} ${y} Z`;
  }
  const defs=el("defs",{},svg);
  for (const [kind,color] of Object.entries(lineTones)) {
    const marker=el("marker",{id:`arrow-${kind}`,viewBox:"0 0 9 8",markerWidth:visual.lineWidth?5.6:7,markerHeight:visual.lineWidth?5.6:7,
      refX:8,refY:4,orient:"auto"},defs);
    if (["include","extend","generalization"].includes(kind))
      el("path",{d:"M 0 0 L 8 4 L 0 8"+(kind==="generalization"?" Z":""),fill:white,stroke:color},marker);
    else el("path",{d:"M 0 0 L 8 4 L 0 8 Z",fill:color},marker);
  }
  for (const guide of input.guides||[]) {
    route(guide.points,lineArt?"#424242":"#dde4e7",{"stroke-width":1,"stroke-dasharray":guide.dashed?"4 5":null});
  }
  const headerSurfaces=[];
  for (const [index,group] of (input.groups||[]).entries()) {
    const {x,y,w,h,label,tone,style,strong}=group;
    const sectionPalette = semanticTheme && !lineArt
      ? (input.sectionColors?.[index] || themeDef.sectionColors?.[index % (themeDef.sectionColors?.length || 1)])
      : null;
    const scheme = sectionPalette ? ["#FFFFFF", ...sectionPalette] : colors?.groups[index];
    const [,stroke,head,dark,panel]=palette[tone];
    const headerFill=strong && !lineArt
      ?visual.headerColors?.[tone]??(input.view==="release-swimlane"?"#193854":dark):head;
    const headerHeight=visual.headerHeight??(useCase || input.view==="application" ? 48 : 37);
    const hasHeader=Boolean(label && (style==="header" || strong));
    const surface=style==="rail"?headerFill:group.filled===false?white:scheme?.[0]??(!lineArt&&visual.panelColor||panel);
    const frame=rect(x,y,w,h,surface,scheme?.[1]??stroke,8,style==="boundary" && !["use-case","business-interaction"].includes(input.view));
    if (deploy) frame.setAttribute("stroke-width",style==="boundary"?1.55:1.3);
    if (semanticTheme) {
      const legacyHeavy = Boolean(input.sectionColors && input.view === "application");
      const groupStrokeWidth = lineArt ? 1.4 : (legacyHeavy ? 3.6 : (themeDef.groupStyle?.strokeWidth ?? 1.8));
      const groupDash = legacyHeavy ? "14 7" : (themeDef.groupStyle?.strokeDasharray ?? "8 5");
      frame.setAttribute("stroke-width", groupStrokeWidth);
      frame.setAttribute("stroke-dasharray", groupDash);
      if (lineArt) frame.setAttribute("stroke", "#767676");
    }
    if (!label) continue;
    const options={weight:700,color:strong && !lineArt?"#FFFFFF":scheme?.[2]??dark,heading:true};
    if (style==="rail") {
      headerSurfaces.push({x,y,w,h,color:surface});
      const lines=label.split("\n");
      lines.forEach((value,i)=>text(value,x+w/2,y+h/2+5+(i-(lines.length-1)/2)*23,
        {...options,anchor:"middle",size:visual.railSize??17,fit:group,background:surface}));
      continue;
    }
    if (hasHeader) {
      headerSurfaces.push({x,y,w,h:headerHeight,color:headerFill});
      el("path",{d:`M${x+1} ${y+headerHeight} V${y+8} Q${x+1} ${y+1} ${x+8} ${y+1}
        H${x+w-8} Q${x+w-1} ${y+1} ${x+w-1} ${y+8} V${y+headerHeight} Z`,fill:headerFill});
    }
    if (group.labelSide==="right" && !hasHeader) {
      text(label,x+w-32,y+h/2+6,{...options,anchor:"end",size:deploy?22:17,fit:group,background:surface});
      continue;
    }
    const centered=hasHeader && group.centered || visual.centerGroups;
    const leftPad = semanticTheme
      ? (input.sectionColors && (input.groups || []).length === 8 ? 76 : (themeDef.groupStyle?.labelOffsetX ?? 22))
      : 14;
    const labelY = hasHeader ? headerHeight/2+7
      : deploy && style==="boundary" || visual.centerGroups ? 34
      : semanticTheme ? (themeDef.groupStyle?.labelOffsetY ?? 44) : 25;
    const labelSize = deploy && style==="boundary" ? (tone==="gray"?23:21)
      : hasHeader && headerHeight>37 ? 21
      : semanticTheme ? (input.sectionColors && input.view==="application" ? 17 : (visual.groupSize ?? 22))
      : infrastructure ? 17 : 16;
    text(label,centered?x+w/2:x+leftPad,y+labelY,{...options,anchor:centered?"middle":"start",size:labelSize,fit:{...group,w:w-12},
      background:hasHeader?headerFill:surface});
  }
  const headings=textBoxes.filter(entry=>entry.heading)
    .map(entry=>({label:entry.label,box:edgeLabelBox(entry.node)}));
  if (semantic) semantic.renderFrames(el, text, input, lineArt);
  const edges = input.edges || [];
  const routeRepairs = [];
  const byId = new Map(input.nodes.map(node=>[node.id,node]));
  const alignmentRepairs = [];
  const spacingRepairs = [];
  const repairsEnabled = document.body.dataset.repair==="true";
  const origin = ["x","y"];
  const span = ["w","h"];
  const center = (node,axis)=>node[origin[axis]]+node[span[axis]]/2;
  const crossAxis = (a,b)=>a[0]===b[0]?0:1;
  const queueCap = n=>Math.min(n.w*.082,n.h*.21);
  const portRange = (node,axis)=>{
    const customRange = semantic ? semantic.contourPortRange(node, axis, input) : null;
    if (customRange) return customRange;
    const size=node[span[axis]];
    let inset=7;
    if (node.shape==="pill") inset=Math.min(node.w,node.h)/2;
    if (node.shape==="store") inset=Math.min(8,node.h/6);
    if (node.shape==="queue") inset=queueCap(node);
    if (["decision","initial","final","ellipse"].includes(node.shape) || (node.shape==="store" && axis===0)
      || (node.shape==="queue" && axis===1)) inset=size/2;
    inset=Math.min(size/2,inset);
    return [node[origin[axis]]+inset,node[origin[axis]]+size-inset];
  };
  const lineBox = line=>({x:line.x1,y:line.y1,w:line.x2-line.x1,h:line.y2-line.y1});

  function safeRoute(edge,points,alternatives=[],moved=null) {
    if (points.slice(1).some((point,i)=>(point[0]===points[i][0])===(point[1]===points[i][1]))) return false;
    const obstacles=edges.filter(other=>other!==edge).flatMap(other=>
      edgeSegments(alternatives.find(([entry])=>entry===other)?.[1]??other.points));
    const segments=edgeSegments(points);
    return segments.every((line,i)=>
      !obstacles.some(other=>segmentGap(line,lineBox(other))<3)
      && !headings.some(({box})=>segmentGap(line,box)<3)
      && !input.nodes.some(node=>!(i===0 && node.id===edge.from)
        && !(i===segments.length-1 && node.id===edge.to)
        && segmentGap(line,node.id===moved?.id?moved:node)<5));
  }
  const minimumGap = 18;
  const preferredGap = 28;
  const distance = (a,b)=>Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1]);
  const incomingByNode = new Map(input.nodes.map(node=>[node.id,[]]));
  for (const edge of edges) incomingByNode.get(edge.to).push(edge);
  function arrivalSide(edge) {
    const end=edge.points.at(-1), before=edge.points.at(-2);
    const axis=1-crossAxis(end,before);
    return [axis,Math.sign(end[axis]-before[axis])].join(":");
  }
  const sharedArrival = edge=>incomingByNode.get(edge.to)
    .some(other=>other!==edge && arrivalSide(other)===arrivalSide(edge));

  function canMoveNode(node,moved) {
    const intersects=(a,b)=>a.x<b.x+b.w+3 && a.x+a.w+3>b.x && a.y<b.y+b.h+3 && a.y+a.h+3>b.y;
    const inside=(a,b)=>a.x>=b.x && a.y>=b.y && a.x+a.w<=b.x+b.w && a.y+a.h<=b.y+b.h;
    return !input.nodes.some(other=>other!==node && intersects(moved,other))
      && !(input.groups||[]).some(group=>inside(node,group)!==inside(moved,group)
        || (!inside(moved,group) && intersects(moved,group)));
  }
  function spaceTerminal(edge) {
    const node=byId.get(edge.to);
    if (node.keepPosition || edge.points.length!==2 || edge.style!=="normal"
      || incomingByNode.get(node.id).length!==1 || !(input.terminals||[]).includes(node.id)) return;
    const [start,end]=edge.points;
    const gap=distance(start,end);
    if (gap>=minimumGap) return;
    const axis=1-crossAxis(start,end), field=origin[axis];
    const shift=Math.sign(end[axis]-start[axis])*(preferredGap-gap);
    const moved={...node,[field]:node[field]+shift};
    if (!canMoveNode(node,moved) || edges.some(other=>other!==edge
      && edgeSegments(other.points).some(line=>segmentGap(line,moved)<3))) return;
    const tip=[...end];
    tip[axis]+=shift;
    if (!safeRoute(edge,[start,tip],[],moved)) return;
    spacingRepairs.push({node:node.id,axis:field,before:node[field],after:moved[field],gapBefore:gap,gapAfter:preferredGap});
    node[field]=moved[field];
    edge.points=[start,tip];
  }
  function moveBranch(edge,axis) {
    const from=byId.get(edge.from), node=byId.get(edge.to);
    const preferred=center(from,axis), shift=preferred-center(node,axis);
    if (!shift || Math.abs(shift)>32 || node.keepPosition) return;
    const outgoing=edges.filter(other=>other.from===node.id);
    if (outgoing.some(other=>other.bundle || other.keepBends || other.style==="return" || other.points.length!==2)) return;

    const moved={...node,[origin[axis]]:node[origin[axis]]+shift};
    if (!canMoveNode(node,moved)) return;

    const incoming=edge.points.map(point=>point.map((value,i)=>i===axis?preferred:value));
    const changed=[[edge,incoming]];
    for (const other of outgoing) {
      const [start,end]=other.points.map(point=>[...point]);
      const parallel=crossAxis(start,end)===axis;
      const direction=Math.sign(end[axis]-start[axis]);
      start[axis]+=shift;
      if (parallel) {
        end[axis]+=shift;
        const [min,max]=portRange(byId.get(other.to),axis);
        if (end[axis]<min || end[axis]>max) return;
      } else if (direction*(end[axis]-start[axis])<=0) return;
      changed.push([other,[start,end]]);
    }
    if (edges.some(other=>!changed.some(([entry])=>entry===other)
      && edgeSegments(other.points).some(line=>segmentGap(line,moved)<3))) return;
    if (changed.some(([other,points])=>!safeRoute(other,points,changed,moved))) return;

    const field=origin[axis];
    alignmentRepairs.push({node:node.id,axis:field,before:node[field],after:moved[field]});
    node[field]=moved[field];
    for (const [other,points] of changed) other.points=points;
  }
  function direct(edge) {
    const from=byId.get(edge.from), to=byId.get(edge.to);
    const firstAxis=crossAxis(edge.points[0],edge.points[1]);
    for (const axis of flow?[firstAxis,1-firstAxis]:[firstAxis]) {
      const along=origin[1-axis], length=span[1-axis];
      const forward=from[along]+from[length]<to[along];
      if (!forward && to[along]+to[length]>=from[along]) continue;
      const start=forward?from[along]+from[length]:from[along];
      const end=forward?to[along]:to[along]+to[length];
      if (!flow && (start!==edge.points[0][1-axis] || end!==edge.points.at(-1)[1-axis])) continue;
      const a=portRange(from,axis), b=portRange(to,axis);
      const lo=Math.max(a[0],b[0]), hi=Math.min(a[1],b[1]);
      if (lo>hi) continue;
      const pin=edge.points[0][axis], target=center(to,axis);
      for (const pos of [target,Math.max(lo,Math.min(hi,pin)),(lo+hi)/2]) {
        if (pos<lo || pos>hi) continue;
        const points=axis===0?[[pos,start],[pos,end]]:[[start,pos],[end,pos]];
        if (safeRoute(edge,points)) return points;
      }
    }
  }
  function centerEndpoint(edge) {
    const points=edge.points.map(point=>[...point]);
    const end=points.at(-1), neighbor=points.at(-2);
    const axis=crossAxis(end,neighbor);
    const preferred=center(byId.get(edge.to),axis);
    if (preferred===end[axis] || Math.abs(end[axis]-preferred)>32 || sharedArrival(edge)) return;
    if (points.length===2) {
      const [min,max]=portRange(byId.get(edge.from),axis);
      if (preferred<min || preferred>max) return;
    } else {
      const before=points.at(-3)[axis];
      if ((before-neighbor[axis])*(before-preferred)<=0) return;
    }
    end[axis]=neighbor[axis]=preferred;
    if (safeRoute(edge,points)) return points;
  }
  function replaceRoute(edge,index,points,reason) {
    if (!points) return;
    routeRepairs.push({edge:index+1,before:edge.points,after:points,reason});
    edge.points=points;
  }
  const adjustable=edge=>!edge.bundle && !edge.keepBends && edge.style!=="return";
  if (repairsEnabled) {
    edges.forEach((edge,i)=>{
      if (adjustable(edge) && edge.style==="normal" && edge.points.length>2) {
        const simple=edge.points.filter((p,j,path)=>{
          if (!j || j===path.length-1) return true;
          return ![0,1].some(a=>(p[a]-path[j-1][a])*(path[j+1][a]-p[a])>0);
        });
        if (simple.length!==edge.points.length) replaceRoute(edge,i,simple,"collinear");
      }
      if (adjustable(edge) && edge.style!=="async" && edge.points.length>2
        && !(flow && sharedArrival(edge)))
        replaceRoute(edge,i,direct(edge),"straight");
    });
    for (const axis of [1,0]) {
      const candidates=edges.filter(edge=>adjustable(edge) && edge.points.length===2
        && (edge.style==="normal" || architecture && edge.style==="async")
        && crossAxis(edge.points[0],edge.points[1])===axis
        && (flow || edge.points[0][1-axis]<edge.points[1][1-axis])
        && edges.filter(other=>other.to===edge.to).length===1);
      candidates.sort((a,b)=>a.points[0][1-axis]-b.points[0][1-axis]);
      for (const edge of candidates) moveBranch(edge,axis);
    }
    edges.forEach((edge,i)=>{
      if (adjustable(edge) && !(flow && sharedArrival(edge)))
        replaceRoute(edge,i,centerEndpoint(edge),"center");
    });
    if (flow) edges.filter(adjustable).forEach(spaceTerminal);
  }
  if (flow) for (const edge of edges) {
    const from=byId.get(edge.from), to=byId.get(edge.to);
    const [start,next]=edge.points;
    const end=edge.points.at(-1), before=edge.points.at(-2);
    const name=`${from.label} → ${to.label}`;
    if (edge.points.length===2 && distance(start,end)<minimumGap)
      warnings.push(`节点间距太小：${name}。直连须至少留 ${minimumGap} px`);
    if (!sharedArrival(edge) || edge.style!=="normal") continue;
    const nearCorner=(node,point,axis)=>{
      if (["decision","initial","final","ellipse"].includes(node.shape)) return false;
      const offset=point[axis]-node[origin[axis]];
      return Math.min(offset,node[span[axis]]-offset)<14;
    };
    if (nearCorner(from,start,crossAxis(start,next)) || nearCorner(to,end,crossAxis(before,end)))
      warnings.push(`汇合箭头贴近边角：${name}。请从分支中心引线，并在终点边缘内侧分开入线`);
    if (distance(before,end)<minimumGap)
      warnings.push(`汇合箭头过短：${name}。末段须至少留 ${minimumGap} px`);
  }
  const renderedEdges = edges.map(edge=>({points:edge.points,style:edge.style,arrow:edge.style!=="association"}));
  const merges = state ? [] : sharedRoutes(edges,renderedEdges,byId);
  function alignLeaf(node,axis,shift) {
    const field=origin[axis];
    const moved={...node,[field]:node[field]+shift};
    if (node.keepPosition || edges.filter(e=>e.from===node.id || e.to===node.id).length!==1
        || !canMoveNode(node,moved) || headings.some(h=>segmentGap(
          {x1:moved.x,y1:moved.y,x2:moved.x+moved.w,y2:moved.y+moved.h},h.box)<4)
        || [...renderedEdges,...(input.guides||[])].some((e,i)=>edges[i]?.from!==node.id &&
          edges[i]?.to!==node.id && edgeSegments(e.points).some(line=>segmentGap(line,moved)<5))) return false;
    alignmentRepairs.push({node:node.id,axis:field,before:node[field],after:moved[field]});
    node[field]=moved[field];
    return true;
  }
  const review=[];
  if (!state && !useCase) merges.push(...inferBuses(edges,renderedEdges,byId,headings,
      input.guides||[],repairsEnabled,review,alignLeaf));
  // Keep the orthogonal fallback unless the entire association corridor is clear.
  if (useCase) renderedEdges.forEach((edge,i)=>{
    if (edge.style!=="association" || edges[i].label || edges[i].keepBends || edge.points.length!==4) return;
    const [a,b,c,d]=edge.points;
    if (a[1]!==b[1] || c[1]!==d[1] || (b[0]-a[0])*(d[0]-c[0])<=0) return;
    const corridor=edgeSegments([a,d])[0];
    if (input.nodes.some(n=>n.id!==edges[i].from && n.id!==edges[i].to && segmentGap(corridor,n)<5)
        || headings.some(({box})=>segmentGap(corridor,box)<5)
        || renderedEdges.some((other,j)=>i!==j && edgeSegments(other.points).some(line=>segmentGap(corridor,lineBox(line))<5))) return;
    edge.points=[a,d];
  });
  for (const [idx,{points,style,arrow}] of renderedEdges.entries()) {
    const trunk=merges[idx-edges.length];
    const tones=trunk?.bundle ? trunk.edges.map(i=>edges[i-1].tone) : null;
    const hue=renderedEdges[idx].tone ?? edges[idx]?.tone ?? (tones && new Set(tones).size===1 ? tones[0] : null) ?? style;
    route(points,lineTones[hue],{
      "stroke-width":visual.lineWidth??(deploy?2.15:1.5),
      "marker-end":arrow?`url(#arrow-${hue})`:null,
      "stroke-dasharray":["async","return","include","extend"].includes(style)?"5 4":null,
    });
  }
  for (const {join:[cx,cy],style="normal"} of merges) el("circle",{cx,cy,r:3,fill:lineTones[style]});
  const nodeFills=[];
  // Record the branch that drew the symbol, independently of the requested shape.
  const symbols=Object.create(null);
  // Actor captions extend past the ports and must participate in collision checks.
  const actorCaptions=[];
  function drawActor(n,paint,light) {
    const scale=n.actorScale??Math.min(1,n.w/40,n.h/74);
    const cx=n.x+n.w/2, cy=n.y+n.h/2;
    const mark=el("g",{transform:`translate(${cx} ${cy}) scale(${scale})`,
      stroke:paint,"stroke-width":2.15,"stroke-linecap":"round",fill:"none"});
    el("circle",{cx:0,cy:-23,r:11.5,fill:light},mark);
    el("path",{d:"M0 -11V12 M-20 0H20 M-17 32L0 12L17 32"},mark);
    const caption=(value,dy,size,color,weight)=>{
      const node=text(value,cx,cy+dy*scale,{size:size*scale,color,anchor:"middle",weight,background:white});
      actorCaptions.push({owner:n,node});
    };
    caption(n.label,54,19,paint,650);
    if (n.note) caption(n.note,75,15,muted,450);
  }

  // Native diagram symbols use the same geometry in all three output modes.
  function symbol(n,shape,fill,outline,light) {
    const {x,y,w,h,tone,note}=n;
    const sw=visual.borderWidth??1.35;
    const line=(d,paint="none")=>el("path",{d,fill:paint,stroke:outline,
      "stroke-width":sw,"stroke-linejoin":"round","stroke-linecap":"round"});
    if (shape==="store") {
      const bucket=n.storageKind==="object";
      // Preserve the plain technical-layer cylinders alongside the tapered bucket.
      const simple=technical && !bucket;
      const r=simple ? Math.min(17,h/7) : h*(note ? .108 : .136);
      const q=bucket?w*.106:0;
      const body=`M${x} ${y+r} A${w/2} ${r} 0 0 1 ${x+w} ${y+r} L${x+w-q} ${y+h-r}
        A${w/2-q} ${r} 0 0 1 ${x+q} ${y+h-r}Z`;
      if (simple) {
        el("path",{d:body,fill,stroke:outline,"stroke-width":1.25});
        el("path",{d:`M${x} ${y+r} A${w/2} ${r} 0 0 0 ${x+w} ${y+r}`,fill:"none",stroke:outline});
      } else {
        line(body,fill);
        el("ellipse",{cx:x+w/2,cy:y+r,rx:w/2,ry:r,fill:technical?white:light,stroke:outline,"stroke-width":sw*.87});
      }
      symbols[n.id]=bucket?"object-storage":"store";
      return {dx:0,dy:note && h<80?3:4,pad:bucket?q+4:7,top:2*r,bottom:0};
    }
    if (shape==="queue") {
      const r=queueCap(n), right=x+w-r;
      line(`M${x+r} ${y}H${right}a${r} ${h/2} 0 0 1 0 ${h}H${x+r}a${r} ${h/2} 0 0 1 0 -${h}Z`,fill);
      el("ellipse",{cx:right,cy:y+h/2,rx:r,ry:h/2,fill:technical?light:palette[tone][2],stroke:outline,"stroke-width":sw*.88});
      symbols[n.id]="queue";
      return {dx:-Math.min(6,h*.063),dy:0,pad:2*r+4,top:2,bottom:2};
    }
    if (shape==="subprocess") {
      rect(x,y,w,h,fill,outline,5).setAttribute("stroke-width",sw);
      for (const pos of [x+13,x+w-13]) line(`M${pos} ${y}v${h}`);
      symbols[n.id]="subprocess";
      return {dx:0,dy:0,pad:18,top:2,bottom:2};
    }
    if (shape==="document") {
      line(`M${x} ${y}h${w}v${h*.89}c${-w*.33} ${-h*.34} ${-w*.62} ${h*.34} ${-w} 0Z`,fill);
      symbols[n.id]="document";
      return {dx:0,dy:-7,pad:7,top:2,bottom:h*.21};
    }
    if (shape==="folder") {
      line(`M${x} ${y+5}q0 -5 5 -5h${w*.27}l10 10H${x+w-5}q5 0 5 5V${y+h-5}q0 5 -5 5H${x+5}q-5 0 -5 -5Z`,fill);
      line(`M${x} ${y+10}h${w}`);
      symbols[n.id]="folder";
      return {dx:0,dy:5,pad:7,top:11,bottom:2};
    }
    return null;
  }
  for (const [index,n] of input.nodes.entries()) {
    const resolved = semantic ? semantic.resolveSemanticNode(n, input) : { contour: null, shape: n.shape || "box", accent: false, header: false, compat: {} };
    const {x,y,w,h,label,tone,note,strong,filled}=n;
    const shape = resolved.shape;
    const [light,stroke,,dark]=palette[tone];
    const scheme=colors?.nodes[index]??(lineArt?null:strong
      ?(visual.emphasis?[visual.emphasis,visual.emphasis,"#FFFFFF"]:null)
      :visual.nodeColors?.[tone]);
    const accentDark = resolved.accent && !lineArt && !scheme && !filled;
    const fill=scheme?.[0]??(strong && !lineArt?dark:accentDark?dark:filled||flow?light:white);
    nodeFills.push(fill);
    const outline=scheme?.[1]??(strong||accentDark?dark:stroke);
    const cx=x+w/2, cy=y+h/2;
    if (shape==="initial" || shape==="final") {
      symbols[n.id]=shape;
      const r=Math.min(w,h)/2;
      const mark=ink;
      if (shape==="initial") {
        if (roughSkin) {
          drawing.appendChild(roughSkin.circle(cx,cy,r*2,{fill:mark,fillStyle:"solid",stroke:mark,
            strokeWidth:1.2,seed:seed++,roughness:.35,bowing:.35,disableMultiStroke:true}));
        } else {
          el("circle",{cx,cy,r,fill:mark});
        }
      } else {
        if (roughSkin) {
          drawing.appendChild(roughSkin.circle(cx,cy,r*2,{fill:white,fillStyle:"solid",stroke:mark,
            strokeWidth:1.8,seed:seed++,roughness:.35,bowing:.35,disableMultiStroke:true}));
          drawing.appendChild(roughSkin.circle(cx,cy,r*1.15,{fill:mark,fillStyle:"solid",stroke:mark,
            strokeWidth:1,seed:seed++,roughness:.3,bowing:.3,disableMultiStroke:true}));
        } else {
          el("circle",{cx,cy,r,fill:white,stroke:mark,"stroke-width":2});
          el("circle",{cx,cy,r:r*0.58,fill:mark});
        }
      }
      if (label && label.trim()) {
        const side=n.labelSide||(shape==="initial"?"left":"right");
        const lx=side==="left"?x-10:x+w+10;
        text(label,lx,cy+4.5,{anchor:side==="left"?"end":"start",size:13,weight:500,color:muted});
      }
      continue;
    }
    const layout=symbol(n,shape,fill,outline,light);
    if (shape==="actor" && (note || n.actorScale!=null)) {
      drawActor(n,scheme?.[2]??dark,light);
      symbols[n.id]="actor";
      continue;
    }
    if (shape==="actor") {
      symbols[n.id]="actor";
      const radius=Math.min(w/5,h/9), top=y+h*.12;
      el("circle",{cx,cy:top,r:radius,fill,stroke:outline,"stroke-width":2});
      const arm=y+.38*h, hip=y+.57*h;
      el("path",{d:`M${cx} ${top+radius} V${hip} M${x} ${arm} h${w} M${x+w*.1} ${y+h*.78} L${cx} ${hip} L${x+w*.9} ${y+h*.78}`,
        fill:"none",stroke:outline,"stroke-width":2.5});
      text(label,cx,y+h-4,{anchor:"middle",size:15,weight:600,color:dark,fit:n});
      continue;
    } else if (shape==="ellipse") {
      symbols[n.id]="ellipse";
      el("ellipse",{cx,cy,rx:w/2,ry:h/2,fill,stroke:outline,"stroke-width":1.4});
    } else if (!layout) {
      const corners=[[cx,y],[x+w,cy],[cx,y+h],[x,cy]];
      const r=shape==="pill"?Math.min(w,h)/2:state?8:7;
      const sw=visual.borderWidth??(state?1.6:deploy?1.5:1.2);
      symbols[n.id]=shape==="decision"?"decision":shape==="pill"?"pill":"box";
      if (resolved.contour && semantic) {
        symbols[n.id]=semantic.renderContourShape({ el, node: n, resolved, fill, outline, lineArt, hand, roughSkin, drawing });
      } else if (roughSkin) {
        const options={fill,fillStyle:"solid",stroke:outline,strokeWidth:sw,seed:seed++,
          roughness:.4,bowing:.45,disableMultiStroke:true};
        drawing.appendChild(shape==="decision"?roughSkin.polygon(corners,options)
          :roughSkin.path(roundedPath(x,y,w,h,r),options));
      } else if (shape==="decision") {
        el("polygon",{points:corners.map(p=>p.join(",")).join(" "),fill,stroke:outline,"stroke-width":sw});
      } else {
        el("rect",{x,y,width:w,height:h,rx:r,fill,stroke:outline,"stroke-width":sw});
      }
    }
    const textLayout = semantic ? semantic.contourTextLayout(n, resolved, input) : null;
    const inset=layout?.pad??(state?12:7);
    const top=layout?.top??2, bottom=layout?.bottom??2;
    const tx=textLayout?.tx ?? cx+(layout?.dx??0);
    const fit=textLayout?.fit ?? {x:tx-w/2+inset,y:y+top,w:w-inset*2,h:h-top-bottom};
    const baseline=cy+(textLayout?.dy??layout?.dy??0);
    const fallbackSize=deploy&&w>=150?(strong?21:shape==="store"?19:20):largeService(n)?(["store","queue"].includes(shape)?25:29)
      :interaction&&w>=180?21:useCase?20:state?16
      :detailed&&w>=180&&shape!=="decision"?20:flow?17:15;
    const contourBaseSize = resolved.header ? (semanticTheme ? (h >= 100 ? 42 : 28) : 36)
      : (resolved.compat.primaryModelBoost || (resolved.contour === "cloud" && resolved.emphasis === "primary" && h >= 125)) ? (semanticTheme ? 31 : 26)
      : (n.contourSize && resolved.contour === "stream") ? (semanticTheme ? 22 : 19)
      : (n.contourSize && (resolved.contour === "tool" || resolved.contour === "bar")) ? (semanticTheme ? 23 : 20)
      : null;
    const size=contourBaseSize ?? ((shape==="decision"?visual.decisionSize:
      ["queue","store"].includes(shape)?visual.componentSize??visual.titleSize:
      deploy&&strong?undefined:visual.titleSize)??fallbackSize);
    if (resolved.header && semantic) {
      semantic.renderHeaderBrands(el, n, label, cx, cy, size, lineArt);
    }
    const isDarkSurface = !lineArt && luminance(fill) < 0.2;
    const titleColor = scheme?.[2] ?? ((strong || isDarkSurface) && !lineArt ? "#FFFFFF" : technical ? ink : dark);
    const noteColor = (resolved.accent && isDarkSurface) ? "#FFFFFF"
      : (strong || isDarkSurface) && !lineArt ? "#EDF3FE"
      : (!lineArt && visual.noteColor) || muted;
    const noteSize = n.contourSize && resolved.contour === "tool" && w > (semanticTheme ? 390 : 316)
      ? (semanticTheme ? 20 : 17)
      : (visual.noteSize ?? (largeService(n)?20:state?14:useCase||detailed&&w>=180&&h>=75?16:12));
    const title=text(label,tx,baseline,{anchor:"middle",size,weight:hand?700:600,
      color:titleColor,fit,background:fill});
    const subtitle=note ? text(note,tx,baseline,{anchor:"middle",size:noteSize,fit,background:fill,
      color:noteColor}) : null;
    const maxWidth=shape==="decision"?Math.min(fit.w,w*.74):fit.w;
    const main=wrapText(title,label,maxWidth);
    const detail=subtitle ? wrapText(subtitle,note,maxWidth) : [];
    if (main.length>2 || detail.length>2) warnings.push(`标签换行超过两行：${label}`);
    const step=size+4;
    const extra=(main.length-1)*step+Math.max(0,detail.length-1)*15;
    const gap=shape==="subprocess" && note ? 24
      : shape==="store" && note && h<80 ? 18
      : resolved.header ? 34
      : largeService(n)&&shape!=="store"?40
      : (state || useCase) && subtitle ? 24
      : detailed&&h>=75&&subtitle ? (semanticTheme ? (h >= 100 ? 35 : h >= 86 ? 26 : 22) : 30) : 20;
    const titleY=baseline+(subtitle?-(gap/2-6):5.5)-extra/2;
    placeLines(title,main,tx,titleY,step);
    if (subtitle) placeLines(subtitle,detail,tx,titleY+(main.length-1)*step+gap,15);
  }
  const edgeLabels = [];
  for (const [index,e] of (input.edges||[]).entries()) if (e.label) {
    const node = text(e.label,...e.labelAt,{anchor:e.anchor||"middle",size:visual.edgeSize??(largeInteraction?21:interaction||deploy?17:state?15.5:detailed?16:13),weight:detailed?550:400,
      color:e.tone?lineTones[e.tone]:["negative","return"].includes(e.style)?palette.rust[3]:muted});
    edgeLabels.push({index,node,edge:e});
  }
  if (input.legend?.length) {
    const bounds=drawing.getBBox();
    const y=bounds.y+bounds.height+27;
    let x=bounds.x;
    for (const [kind,label] of input.legend) {
      route([[x,y-4],[x+22,y-4]],lineTones[kind]??(lineArt?ink:"#78899a"),
        {"stroke-dasharray":["async","return","boundary"].includes(kind)?"5 4":null});
      const entry=text(label,x+30,y,{size:12,color:muted});
      x+=entry.getBBox().width+60;
    }
  }
  const tolerance=1;
  const overlap=(a,b)=>a.x+tolerance<b.x+b.w&&b.x+tolerance<a.x+a.w
    &&a.y+tolerance<b.y+b.h&&b.y+tolerance<a.y+a.h;
  const contains=(a,b)=>b.x>=a.x-tolerance&&b.y>=a.y-tolerance
    &&b.x+b.w<=a.x+a.w+tolerance&&b.y+b.h<=a.y+a.h+tolerance;
  function luminance(hex) {
    const [r,g,b]=hex.slice(1).match(/../g).map(channel=>{
      const value=parseInt(channel,16)/255;
      return value<=.04045?value/12.92:((value+.055)/1.055)**2.4;
    });
    return .2126*r+.7152*g+.0722*b;
  }
  function contrast(foreground,background) {
    const a=luminance(foreground), b=luminance(background);
    return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
  }
  for (const {node,label,fit,background} of textBoxes) {
    const raw=node.getBBox();
    const b={x:raw.x,y:raw.y,w:raw.width,h:raw.height};
    if (fit&&!contains(fit,b)) warnings.push(`框内文字溢出：${label}`);
    if (background && contrast(node.getAttribute("fill"),background)<4.5)
      warnings.push(`文字与底色对比度不足：${label}`);
  }
  const checkBoxes=(boxes,allowNesting)=>{
    boxes.forEach((a,i)=>boxes.slice(i+1).forEach(b=>{
      if(overlap(a,b)&&!(allowNesting&&(contains(a,b)||contains(b,a))))
        warnings.push(`边框重叠：${a.label} / ${b.label}`);
    }));
  };
  checkBoxes(input.nodes,false);
  checkBoxes(input.groups||[],true);
  for (const n of input.nodes) for (const group of input.groups||[]) {
    if (overlap(n,group)&&!contains(group,n)) warnings.push(`节点跨越分组边界：${n.label}`);
  }
  const segments=renderedEdges.flatMap((edge,i)=>edgeSegments(edge.points).map(line=>({...line,i})));
  const guides=(input.guides||[]).flatMap(guide=>edgeSegments(guide.points));
  const borders=[...(input.groups||[]).flatMap(({x,y,w,h})=>
    edgeSegments([[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]])),
    ...(input.frames||[]).flatMap(([x,y,w,h])=>
      edgeSegments([[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]]))];
  const arrowheads=renderedEdges.filter(edge=>edge.arrow).map(({points})=>edgeArrowBox(points[points.length-1],points[points.length-2]));
  for (const {owner,node} of actorCaptions) {
    const box=edgeLabelBox(node);
    if (input.nodes.some(n=>n!==owner && overlap(n,box))
        || actorCaptions.some(c=>c.owner!==owner && overlap(edgeLabelBox(c.node),box))
        || headings.some(h=>overlap(h.box,box))
        || [...segments,...guides,...borders].some(line=>segmentGap(line,box)<2)
        || arrowheads.some(head=>overlap(head,box)))
      warnings.push(`[ACTOR_CAPTION] 角色「${owner.label}」文字与其他图元冲突，请为角色下方预留空间`);
  }
  for (const {label,box} of headings) {
    if ([...segments,...guides].some(line=>segmentGap(line,box)<2.5)
        || arrowheads.some(head=>overlap(head,box)))
      warnings.push(`连线或箭头遮挡分组标题：${label}`);
    if (input.nodes.some(node=>overlap(node,box)))
      warnings.push(`节点遮挡分组标题：${label}`);
  }
  for (const [i,a] of segments.entries()) {
    for (const border of borders) {
      const sameLine=a.h===border.h && (a.h ? Math.abs(a.y1-border.y1)<=2 : Math.abs(a.x1-border.x1)<=2);
      const shared=a.h ? Math.min(a.x2,border.x2)-Math.max(a.x1,border.x1)
        : Math.min(a.y2,border.y2)-Math.max(a.y1,border.y1);
      if (sameLine && shared>4) warnings.push(`连线与分组边框重叠：${a.i+1}，请为连线留出独立走线通道`);
    }
    for (const n of input.nodes) {
      if(a.h ? a.y1>n.y+1&&a.y1<n.y+n.h-1&&a.x2>n.x+1&&a.x1<n.x+n.w-1
        : a.x1>n.x+1&&a.x1<n.x+n.w-1&&a.y2>n.y+1&&a.y1<n.y+n.h-1)
        warnings.push(`连线穿过节点：${n.label}`);
    }
    for (const b of segments.slice(i+1)) {

      const [h,v]=a.h?[a,b]:[b,a];
      const crossing=a.h!==b.h&&v.x1>h.x1+1&&v.x1<h.x2-1&&h.y1>v.y1+1&&h.y1<v.y2-1;
      if(crossing && a.i===b.i) warnings.push(`连线自身交叉：${a.i+1}，请检查折点`);
      else if(crossing) warnings.push(`连线交叉：${a.i+1} / ${b.i+1}`);
      const sameLine=a.h===b.h && (a.h ? a.y1===b.y1 : a.x1===b.x1);
      const shared=a.h ? Math.min(a.x2,b.x2)-Math.max(a.x1,b.x1)
        : Math.min(a.y2,b.y2)-Math.max(a.y1,b.y1);
      if (sameLine && shared>1) warnings.push(`连线重叠：${a.i+1} / ${b.i+1}`);
    }
  }
  const labelRepairs=[];
  const conflicts=(label,edge,box)=>{
    if (input.nodes.some(n=>overlap(n,box))) return "压住节点";
    if (textBoxes.some(t=>t.node!==label && overlap(edgeLabelBox(t.node),box))) return "与其他标签重叠";
    if ([...segments,...guides].some(line=>segmentGap(line,box)<2.5)
      || arrowheads.some(head=>overlap(head,box))) return "压住连线或箭头";
    if (borders.some(line=>segmentGap(line,box)<2)) return "压住分组边框";
    if (headerSurfaces.some(surface=>overlap(surface,box)
      && contrast(label.getAttribute("fill"),surface.color)<4.5)) return "与标题底色对比度不足";
    if (!edgeSegments(edge.points).some(line=>segmentGap(line,box)<=26)) return "离所属连线过远";
    return null;
  };
  for (const {index,node,edge} of edgeLabels) {
    const [x,y]=edge.labelAt;
    const box=edgeLabelBox(node);
    if (!conflicts(node,edge,box) || document.body.dataset.repair!=="true") continue;
    const nearby=[4,8,12,16,20,24].flatMap(d=>[[0,-d],[0,d],[-d,0],[d,0]])
      .map(([dx,dy])=>[box.x+dx,box.y+dy]);
    const around=edgeLabelSlots(edgeSegments(edge.points),box).sort((a,b)=>
      Math.hypot(a[0]-box.x,a[1]-box.y)-Math.hypot(b[0]-box.x,b[1]-box.y));
    const chosen=[...nearby,...around].map(([x,y])=>({...box,x,y}))
      .find(candidate=>!conflicts(node,edge,candidate));
    if (chosen) {
      edgeLabelMove(node,box,chosen);
      labelRepairs.push({edge:index+1,before:[x,y],after:[x+chosen.x-box.x,y+chosen.y-box.y]});
    }
  }
  for (const {node,edge} of edgeLabels) {
    const reason=conflicts(node,edge,edgeLabelBox(node));
    if (reason) warnings.push(`[EDGE_LABEL_OVERLAP] ${edge.from} → ${edge.to} 边标签${reason}：${edge.label}；请调整 labelAt 或增大节点间距`);
  }
  const canvas=fitDiagramFrame(svg,drawing,paper,lineArt,visual);
  if (!lineArt && nodeFills.length>=4 && nodeFills.filter(c=>luminance(c)<.2).length>=nodeFills.length*.8)
    review.push("[EMPHASIS] 深色节点占比过高，请只突出关键步骤或结论");
  const roles=new Map();
  for (const n of input.nodes) {
    if (lineArt || !n.semanticRole) continue;
    const first=roles.get(n.semanticRole);
    if (first && first.tone!==n.tone)
      review.push(`[PALETTE] 同角色「${n.semanticRole}」配色不一致：${first.label} / ${n.label}`);
    else roles.set(n.semanticRole,n);
  }
  const area=input.nodes.reduce((sum,n)=>sum+n.w*n.h,0);
  if (input.nodes.length>=3 && area<.08*canvas[0]*canvas[1])
    review.push("[WHITESPACE] 节点面积不足画布的 8%，请复核过长走线、空列与 minWidth");
  // Role-specific symbols (decisions, actors, use cases, terminals) carry
  // required notation. Only compare optional outlines with regular steps.
  const densityLimit=input.type==="flow-view" ? .50 :
    ({runtime:.75, "service-interaction":.70, application:.60, tech:.60, deploy:.75, data:.80})[input.view];
  if (densityLimit && input.edges?.length) {
    const optional=input.nodes.filter(n=>!semantic?.isHeaderNode(n)
      && !["decision","pill","actor","ellipse","initial","final"].includes(n.shape));
    const special=optional.filter(n=>symbols[n.id]!=="box");
    if (optional.length>=4 && special.length>=optional.length*densityLimit)
      review.push(`[CONTOURS] 特殊轮廓占比高（${special.length}/${optional.length}），请核对普通动作和服务能否保留矩形`);
  }
  if (input.view==="runtime") {
    const bodyNodes=input.nodes.filter(n=>!(semantic && semantic.isHeaderNode(n)));
    const linked=new Set((input.edges||[]).flatMap(e=>[e.from,e.to]));
    const isolated=bodyNodes.filter(n=>!linked.has(n.id));
    if (isolated.length)
      review.push("[RUNTIME_ISOLATED] 核对未连接组件的运行职责："+isolated.map(n=>n.label).join("、"));
    for (let i=0;i<bodyNodes.length;i++) {
      for (let j=i+1;j<bodyNodes.length;j++) {
        const a=bodyNodes[i], b=bodyNodes[j];
        const dx=Math.max(a.x-(b.x+b.w), b.x-(a.x+a.w), 0);
        const dy=Math.max(a.y-(b.y+b.h), b.y-(a.y+a.h), 0);
        if ((dx===0 && dy>0 && dy<28) || (dy===0 && dx>0 && dx<28))
          review.push(`[SPACING] 节点间距偏紧（<28px）：${a.label} / ${b.label}，建议扩大画布与组件净距`);
      }
    }
  }
  const report=el("script",{id:"lint",type:"application/json"},document.body);
  report.textContent=JSON.stringify({symbols,minFont:Math.min(...Array.from(svg.querySelectorAll("text"),t=>parseFloat(getComputedStyle(t).fontSize))),review:[...new Set(review)],warnings:[...new Set(warnings)],canvas,labelRepairs,routeRepairs,alignmentRepairs,spacingRepairs,merges,nodes:input.nodes.length,edges:(input.edges||[]).length});
})().catch(error=>{
  const diagnostic=document.createElement("pre");
  diagnostic.id="render-error";
  diagnostic.textContent=error.message;
  document.body.appendChild(diagnostic);
});
