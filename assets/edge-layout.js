/* Shared label geometry for structured and compatibility diagrams. */
function edgeSegments(points) {
  return points.slice(1).map(([bx, by], i) => {
    const [ax, ay] = points[i];
    return {h: ay === by, x1: Math.min(ax,bx), x2: Math.max(ax,bx),
      y1: Math.min(ay,by), y2: Math.max(ay,by)};
  });
}

function segmentGap(line, box) {
  const x = Math.max(line.x1 - box.x - box.w, box.x - line.x2, 0);
  const y = Math.max(line.y1 - box.y - box.h, box.y - line.y2, 0);
  return Math.hypot(x, y);
}

function edgeArrowBox(tip, previous) {
  const [x,y]=tip;
  if (y===previous[1]) return {x:x+Math.min(0,12*Math.sign(previous[0]-x)),y:y-6,w:12,h:12};
  return {x:x-6,y:y+Math.min(0,12*Math.sign(previous[1]-y)),w:12,h:12};
}

function edgeLabelBox(node) {
  const {x,y,width,height} = node.getBBox();
  return {x,y,w:width,h:height};
}

function edgeLabelSlots(lines, box) {
  return lines.flatMap(line => [0.5,0.33,0.67].flatMap(fraction => {
    const x = line.x1 + (line.x2-line.x1)*fraction;
    const y = line.y1 + (line.y2-line.y1)*fraction;
    return line.h
      ? [[x-box.w/2,y-box.h-5],[x-box.w/2,y+5]]
      : [[x+7,y-box.h/2],[x-box.w-7,y-box.h/2]];
  }));
}

function edgeLabelMove(node, before, after) {
  node.setAttribute("x", Number(node.getAttribute("x")) + after.x - before.x);
  node.setAttribute("y", Number(node.getAttribute("y")) + after.y - before.y);
}

function checkSwimlaneRoutes(entries, nodes, warn) {
  for (const {pts, e} of entries) {
    const segments = edgeSegments(pts);
    for (const n of nodes) {
      // Allow endpoints to touch node borders, but never run through the interior.
      const interior = {x: n.x + 2, y: n.y + 2, w: n.w - 4, h: n.h - 4};
      if (segments.some(segment => segmentGap(segment, interior) === 0)) {
        warn(`泳道连线 ${e.from}→${e.to} 穿过节点「${n.title}」，请拉开节点或拆分流程`);
      }
    }
  }
}

function placeEdgeLabels(entries, nodes, makeLabel, warn, width, height) {
  const lines = entries.flatMap(({pts}) => edgeSegments(pts));
  const arrowheads = entries.flatMap(({pts,e})=>[
    edgeArrowBox(pts[pts.length-1],pts[pts.length-2]),
    ...(e.both?[edgeArrowBox(pts[0],pts[1])]:[]),
  ]);
  const labels = [];
  const hits = (a,b) => a.x < b.x+b.w+2 && a.x+a.w+2 > b.x
    && a.y < b.y+b.h+2 && a.y+a.h+2 > b.y;
  for (const entry of entries) {
    const {pts, e} = entry;
    if (!e.label) continue;
    const node = makeLabel(e.label, entry);
    const box = edgeLabelBox(node);
    const chosen = edgeLabelSlots(edgeSegments(pts).sort((a,b) =>
      (b.x2-b.x1+b.y2-b.y1)-(a.x2-a.x1+a.y2-a.y1)), box)
      .map(([x,y])=>({...box,x,y}))
      .find(b=>b.x>=0 && b.y>=0 && b.x+b.w<=width && b.y+b.h<=height
        && !lines.some(line=>segmentGap(line,b)<3)
        && ![...nodes,...labels,...arrowheads].some(other=>hits(other,b)));
    if (chosen) {
      edgeLabelMove(node,box,chosen);
      labels.push(chosen);
    } else {
      node.remove();
      warn(`边标签没有避让空间：${e.label}，请拉开节点或缩短说明`);
    }
  }
}

// Split only the drawing paths. The contract and label owners keep the original edges.
function compatibleRoutes(edges) {
  return ["style","condition","protocol","topic","event","transaction","securityBoundary",
    "causality","messageType","outcome","direction","relation"].every(key=>
    edges.every(e=>e[key]===edges[0][key]));
}

function sharedRoutes(edges, drawings, byId) {
  const groups=new Map(), result=[];
  edges.forEach((edge,i)=>{
    if (!edge.bundle) return;
    if (!groups.has(edge.bundle)) groups.set(edge.bundle,[]);
    groups.get(edge.bundle).push(i);
  });
  for (const [bundle,ids] of groups) {
    const members=ids.map(i=>edges[i]);
    const same=key=>new Set(members.map(e=>e[key])).size===1;
    const join=same("to"), style=members[0].style;
    if (ids.length<2 || (!join && !same("from")) || style==="association"
        || !compatibleRoutes(members)
        || (style==="async" && !same("label"))
        || (!join && byId.get(members[0].from).shape==="decision")
        || new Set(members.map(e=>join?e.from:e.to)).size!==ids.length) continue;
    const paths=members.map(e=>join?[...e.points].reverse():e.points);
    let k=0;
    while(paths.every(path=>path.length>k+2 && path[k+1].every((v,j)=>v===paths[0][k+1][j]))) k++;
    if (!k) continue;
    const trunk=paths[0].slice(0,k+1);
    ids.forEach((id,i)=>{
      const branch=paths[i].slice(k);
      drawings[id]={points:join?branch.reverse():branch,style,arrow:!join};
    });
    result.push({bundle,join:trunk.at(-1),edges:ids.map(id=>id+1),style});
    drawings.push({points:join?trunk.reverse():trunk,style,arrow:join});
  }
  return result;
}

// Route a return through an unoccupied lane gutter, entering the target
// from the same side as that gutter. Check both end segments as well.
function swimlaneReturn(a,b,nodes,lanes,prior) {
  const sy=a.y+a.h/2, ty=b.y+b.h/2;
  const gutters=lanes.flatMap(l=>[l.x+9,l.x+l.w-9]);
  const candidates=[Math.min(a.x,b.x)-18,Math.max(a.x+a.w,b.x+b.w)+18,...gutters];
  const valid=[];
  for (const x of candidates) {
    const ax=x<a.x?a.x:a.x+a.w, bx=x<b.x?b.x:b.x+b.w;
    if (Math.abs(x-ax)<12 || Math.abs(x-bx)<14 || sy===ty) continue;
    const pts=[[ax,sy],[x,sy],[x,ty],[bx,ty]];
    const segs=edgeSegments(pts);
    if (segs.some((s,i)=>nodes.some(n=>{
      if (i===0 && n===a || i===2 && n===b)
        return s.x1<n.x+n.w && s.x2>n.x;
      return segmentGap(s,n)<5;
    }))) continue;
    if (prior.some(route=>edgeSegments(route.pts).some(s=>!s.h && Math.abs(s.x1-x)<6 &&
        s.y2>Math.min(sy,ty) && s.y1<Math.max(sy,ty)))) continue;
    valid.push({pts,length:Math.abs(ax-x)+Math.abs(bx-x)});
  }
  if (!valid.length) throw new Error("[NO_RETURN_ROUTE] "+a.id+" → "+b.id+" 请拉开泳道或预留回退通道");
  return valid.sort((a,b)=>a.length-b.length)[0].pts.map(([x,y])=>({x,y}));
}
