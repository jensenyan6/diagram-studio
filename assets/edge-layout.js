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
