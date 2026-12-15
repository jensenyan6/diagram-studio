/* 泳道图（跨职能流程图）
 * ---------------------------------------------------------------
 * 列 = 泳道，行 = 流程步骤（rank）。节点按 spec 顺序给 rank：
 * spec 里 nodes 的书写顺序就是主路径顺序，指向前面的边视为回退（红色）。
 * 同一泳道、同一行的多个节点并排显示，列宽按内容自动加宽。
 */
(function () {
  const spec = JSON.parse(document.getElementById("spec").textContent);
  // 图下不输出任何说明 / 图例 / 署名；确需时显式写 "showBottomNotes": true
  if (spec.showBottomNotes !== true) {
    delete spec.footer; delete spec.legend; delete spec.credit;
  }
  const canvas = document.getElementById("canvas");
  const frame = spec.frame !== "none";
  const M = spec.margin || 56;

  const visual=spec.visual||{};
  const titleInk={mw:"#57418B",svc:"#19477E"};
  const accents={mw:"#997CC9",svc:"#638FC8"};
  const surfaces={mw:"#F2EDFC",svc:"#EAF2FD"};
  const lanes = (spec.lanes || []).map((l) =>
    (typeof l === "string" ? { id: l, title: l } : { ...l }));
  const nodes = (spec.nodes || []).map((n, i) => ({ ...n, idx: i }));
  const edges = spec.edges || [];
  if (!lanes.length) throw new Error("swimlane 需要至少一个 lane");
  if (!nodes.length) throw new Error("swimlane 需要至少一个 node");

  const laneIdx = (key) => lanes.findIndex((l) => l.id === key || l.title === key);
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));

  const TITLE_FONT = { size: 17, weight: "bold" };
  const SUB_FONT = { size: 11.5 };

  const GROUP_GAP = 12;
  // Short unlabeled handoffs can spend more space horizontally.
  const compact = lanes.length <= 4 && edges.every(e => !e.label)
    && nodes.every(n => !n.sub && n.shape !== "decision");
  const LANE_PAD = compact ? 46 : 24;
  if (compact) TITLE_FONT.size = 20;
  TITLE_FONT.size=visual.titleSize??TITLE_FONT.size;
  const MIN_LANE = compact ? 280 : 168;
  const MAX_LANE = 420;
  const ROW_GAP = compact ? 42 : 56;

  nodes.forEach((n) => {
    n.li = laneIdx(n.lane);
    if (n.li < 0) throw new Error(`节点「${n.id}」的 lane「${n.lane}」不在 lanes 里`);
    n.shape = n.shape || "box";
    n.kind = n.kind || "svc";
    n.title = n.title || n.id;
    n.sub = n.sub || "";
  });

  /* ---------- 1. rank：只按向下（正向）的边走最长路径 ---------- */
  const fwd = [];
  const back = [];
  edges.forEach((e) => {
    const a = byId[e.from];
    const b = byId[e.to];
    if (!a || !b) throw new Error(`边「${e.from} → ${e.to}」的端点不存在`);
    (b.idx > a.idx ? fwd : back).push(e);
  });
  nodes.forEach((n) => { n.rank = 0; });
  for (let pass = 0; pass < nodes.length; pass++) {
    let changed = false;
    fwd.forEach((e) => {
      const a = byId[e.from];
      const b = byId[e.to];
      if (b.rank < a.rank + 1) { b.rank = a.rank + 1; changed = true; }
    });
    if (!changed) break;
  }

  /* ---------- 2. 同列同行的节点并排 ---------- */
  const groups = new Map();
  nodes.forEach((n) => {
    const key = `${n.li}:${n.rank}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(n);
  });
  groups.forEach((arr) => {
    arr.sort((a, b) => a.idx - b.idx);
    arr.forEach((n, i) => { n.gi = i; n.gn = arr.length; });
  });

  /* ---------- 3. 固有宽度 → 列宽（整列同宽，按最挤的一行算） ---------- */
  nodes.forEach((n) => {
    n.iw = Math.max(
      measure(n.title, TITLE_FONT),
      n.sub ? measure(n.sub, SUB_FONT) : 0,
    ) + 2 * BOX_PAD + 8;
  });
  lanes.forEach((l) => { l.w = MIN_LANE; });
  groups.forEach((arr) => {
    const li = arr[0].li;
    const need = arr.reduce((a, n) => a + n.iw, 0)
      + GROUP_GAP * (arr.length - 1) + 2 * LANE_PAD;
    lanes[li].w = Math.max(lanes[li].w, need);
  });
  lanes.forEach((l) => { l.w = Math.round(Math.min(l.w, MAX_LANE)); });
  // 泳道等宽：参考图里各列宽度一致，宽度不携带信息
  const maxLaneW = Math.max(...lanes.map((l) => l.w));
  lanes.forEach((l) => { l.w = maxLaneW; });

  /* ---------- 4. 节点尺寸：同一行同一组的节点等宽 ---------- */
  groups.forEach((arr) => {
    const lane = lanes[arr[0].li];
    const inner = lane.w - 2 * LANE_PAD;
    const w = Math.max(96, (inner - GROUP_GAP * (arr.length - 1)) / arr.length);
    arr.forEach((n) => {
      n.slotW = Math.floor(w);
      // 判定菱形不必占满整列，太宽会显得空
      n.w = n.shape === "decision" ? Math.min(n.slotW, 220) : n.slotW;
      const avail = n.w - 2 * BOX_PAD;
      const isDec = n.shape === "decision";
      const maxTextW = isDec ? avail * 0.56 : avail;
      const n1 = wrapText(n.title, maxTextW, TITLE_FONT).length;
      const n2 = n.sub ? wrapText(n.sub, maxTextW, SUB_FONT).length : 0;
      const textH = n1 * TITLE_FONT.size * TEXT_LH
        + (n2 ? BLOCK_GAP + n2 * 11.5 * SUB_LH : 0);
      n.h = isDec
        ? Math.max(92, Math.ceil(textH * 2 + 32))
        : Math.max(n.sub ? 64 : 56, Math.ceil(textH + 20));
    });
  });

  /* ---------- 5. 行高与纵向坐标 ---------- */
  const rowCount = Math.max(...nodes.map((n) => n.rank)) + 1;
  const rowH = Array.from({ length: rowCount }, () => 0);
  nodes.forEach((n) => { rowH[n.rank] = Math.max(rowH[n.rank], n.h); });

  const HEADER_H = visual.headerHeight??52;
  const TOP = frame ? 160 : M;
  const rowsTop = TOP + HEADER_H + (compact ? 30 : 24);
  const rowY = [];
  let acc = rowsTop;
  for (let r = 0; r < rowCount; r++) {
    rowY[r] = acc;
    acc += rowH[r] + ROW_GAP;
  }
  const rowsBottom = acc - ROW_GAP + (compact ? 30 : 24);

  /* 左侧阶段条（可选） */
  const phases = spec.phases || [];
  const PHASE_W = phases.length ? (spec.phaseWidth || 96) : 0;

  const contentW = PHASE_W + lanes.reduce((a, l) => a + l.w, 0);
  const W = frame
    ? Math.max(spec.width || 1440, contentW + 160)
    : Math.max(spec.width || 0, contentW + 2 * M);
  const left = Math.round(M + (W - 2 * M - contentW) / 2);
  let lx = left + PHASE_W;
  lanes.forEach((l) => { l.x = lx; lx += l.w; });
  const hasNotes = !!(spec.legend || spec.footer || spec.credit);
  const H = frame ? Math.round(rowsBottom + (hasNotes ? 150 : M)) : Math.round(rowsBottom + M);

  canvas.setAttribute("width", W);
  canvas.setAttribute("height", H);
  canvas.setAttribute("viewBox", `0 0 ${W} ${H}`);

  if (frame) header({ ...spec, width: W });

  /* 节点坐标：同一组在列内居中并排 */
  nodes.forEach((n) => {
    const lane = lanes[n.li];
    const inner = lane.w - 2 * LANE_PAD;
    const totalW = n.gn * n.slotW + GROUP_GAP * (n.gn - 1);
    const startX = lane.x + LANE_PAD + (inner - totalW) / 2;
    n.x = startX + n.gi * (n.slotW + GROUP_GAP) + (n.slotW - n.w) / 2;
    n.y = rowY[n.rank] + (rowH[n.rank] - n.h) / 2;
  });

  const paper = "#fbfaf6";
  const fillsOn = spec.fills !== false;

  /* ---------- 6. 泳道框 ---------- */
  canvas.appendChild(rc.rectangle(left, TOP, contentW, rowsBottom - TOP, {
    stroke: C.group, strokeWidth: 1.2, fill: "none", roughness: 0.5, seed: 5,
  }));
  canvas.appendChild(rc.line(left, TOP + HEADER_H, left + contentW, TOP + HEADER_H, {
    stroke: C.group, strokeWidth: 1.2, roughness: 0.4, seed: 9,
  }));
  lanes.forEach((l) => {
    if (l !== lanes[0]) {
      canvas.appendChild(rc.line(l.x, TOP, l.x, rowsBottom, {
        stroke: C.group, strokeWidth: 1.1, roughness: 0.5, seed: 11 + Math.round(l.x),
      }));
    }
    if (fillsOn) canvas.appendChild(rc.rectangle(l.x,TOP,l.w,HEADER_H,{
      stroke:C.group, fill:visual.emphasis??"#21486F", fillStyle:"solid",
      roughness:.32, strokeWidth:1, seed:17+Math.round(l.x),
    }));
    textEl(l.x + l.w / 2, TOP + HEADER_H / 2 + 5, l.title, {
      size: visual.groupSize??(compact?21:15), weight:"bold", anchor:"middle", color:fillsOn?"#FFFFFF":INK,
    });
  });

  /* 阶段条：按 rank 范围切段，文字竖排 */
  phases.forEach((ph, i) => {
    const r0 = Math.max(0, (ph.from || 1) - 1);
    const r1 = Math.min(rowCount - 1, (ph.to || rowCount) - 1);
    const y0 = (r0 === 0 ? TOP + HEADER_H : rowY[r0] - ROW_GAP / 2);
    const y1 = (r1 === rowCount - 1 ? rowsBottom : rowY[r1] + rowH[r1] + ROW_GAP / 2);
    canvas.appendChild(rc.rectangle(left, y0, PHASE_W, y1 - y0, {
      stroke: C.group, strokeWidth: 1.1, fill: fillsOn ? T.group : "none",
      roughness: 0.6, seed: 21 + i,
    }));
    textEl(left + PHASE_W / 2, (y0 + y1) / 2, ph.title, {
      size: 15, weight: "bold", anchor: "middle", rotate: -90,
    });
  });

  /* ---------- 7. 连线 ---------- */
  const usedMid = {};
  function polyArrow(pts, opts) {
    canvas.appendChild(rc.linearPath(pts.map((p) => [p.x, p.y]), {
      stroke: opts.color, strokeWidth: opts.width, fill: "none",
      roughness: 0.55, bowing: 0.4, strokeLineDash: opts.dash,
      seed: opts.seed || 7,
    }));
    const a = pts[pts.length - 2];
    const b = pts[pts.length - 1];
    const ang = Math.atan2(b.y - a.y, b.x - a.x);
    for (const d of [Math.PI / 7, -Math.PI / 7]) {
      const t = ang + d;
      canvas.appendChild(rc.line(
        b.x, b.y, b.x - 12 * Math.cos(t), b.y - 12 * Math.sin(t),
        { stroke: opts.color, strokeWidth: opts.width, roughness: 0.4, seed: (opts.seed || 7) + 3 },
      ));
    }
    recordArrow(pts.map((p) => [p.x, p.y]), opts.where || "连线");
  }

  const routes = [];

  back.forEach((e, bi) => {
    const a = byId[e.from];
    const b = byId[e.to];
    const pts = swimlaneReturn(a,b,nodes,lanes,routes);
    polyArrow(pts, {
      color: C.err, width: 2.2, dash: [7, 5], seed: 61 + bi,
      where: `回退 ${e.from}→${e.to}`,
    });
    routes.push({pts: pts.map(({x, y}) => [x, y]), e, color: C.err});
  });

  fwd.forEach((e, fi) => {
    const a = byId[e.from];
    const b = byId[e.to];
    const acx = a.x + a.w / 2;
    const bcx = b.x + b.w / 2;
    let pts;
    if (a.li === b.li && acx === bcx) {
      pts = [{ x: acx, y: a.y + a.h }, { x: bcx, y: b.y }];
    } else {
      const gapKey = `${a.rank}-${b.rank}`;
      usedMid[gapKey] = (usedMid[gapKey] || 0) + 1;
      const mid = a.y + a.h + 18 + ((usedMid[gapKey] - 1) % 4) * 12;
      pts = [
        { x: acx, y: a.y + a.h },
        { x: acx, y: mid },
        { x: bcx, y: mid },
        { x: bcx, y: b.y },
      ];
    }
    polyArrow(pts, {
      color: C.link, width: visual.lineWidth??1.8, seed: 41 + fi,
      where: `连线 ${e.from}→${e.to}`,
    });
    routes.push({pts: pts.map(({x, y}) => [x, y]), e, color: C.muted});
  });

  /* ---------- 8. 节点 ---------- */
  nodes.forEach((n, i) => {
    const solid=spec.fills===true && ["start","end"].includes(n.shape);
    const color = solid ? (n.kind==="err"?C.err:n.kind==="ok"?visual.success??"#176354":visual.emphasis??"#21486F")
      : accents[n.kind]||kindColor(n.kind);
    const width = kindWidth(n.kind);
    const fill = solid ? color : fillsOn ? surfaces[n.kind]||tint(color) : "none";
    const where = `节点「${n.title}」`;
    if (n.shape === "decision") {
      canvas.appendChild(rc.polygon([
        [n.x + n.w / 2, n.y],
        [n.x + n.w, n.y + n.h / 2],
        [n.x + n.w / 2, n.y + n.h],
        [n.x, n.y + n.h / 2],
      ], { stroke: color, strokeWidth: width, fill, fillStyle: "solid",
        roughness: 0.7, bowing: 0.6, seed: 31 + i }));
      recordNode(n.x, n.y, n.w, n.h, where);
      const avail = n.w * 0.56;
      const lines = wrapText(n.title, avail, TITLE_FONT);
      const subLines = n.sub ? wrapText(n.sub, avail, SUB_FONT) : [];
      const lh = 17 * TEXT_LH;
      const slh = 11.5 * SUB_LH;
      const total = lines.length * lh
        + (subLines.length ? BLOCK_GAP + subLines.length * slh : 0);
      let cy = n.y + n.h / 2 - total / 2;
      lines.forEach((ln) => {
        textEl(n.x + n.w / 2, cy + 17, ln, { size: 17, weight: "bold", anchor: "middle" });
        cy += lh;
      });
      if (subLines.length) {
        cy += BLOCK_GAP;
        subLines.forEach((ln) => {
          textEl(n.x + n.w / 2, cy + 11.5, ln, {
            size: 11.5, anchor: "middle", opacity: 0.78,
          });
          cy += slh;
        });
      }
    } else if (n.shape === "start" || n.shape === "end") {
      const r = n.h / 2;
      const d = `M ${n.x + r},${n.y} H ${n.x + n.w - r} A ${r},${r} 0 0 1 ${n.x + n.w - r},${n.y + n.h}`
        + ` H ${n.x + r} A ${r},${r} 0 0 1 ${n.x + r},${n.y}`;
      canvas.appendChild(rc.path(d, { stroke: color, strokeWidth: width, fill,
        fillStyle: "solid", roughness: 0.6, seed: 31 + i }));
      recordNode(n.x, n.y, n.w, n.h, where);
      textEl(n.x + n.w / 2, n.y + n.h / 2 + 6, n.title, {
        size: visual.titleSize??(compact?20:16), weight: "bold", anchor: "middle", color:solid?"#FFFFFF":INK,
      });
    } else {
      box(n.x, n.y, n.w, n.h, {
        color, width, fill, wrap: true, size: TITLE_FONT.size, textColor:titleInk[n.kind], subSize: 11.5,
        label: n.title, sub: n.sub, where,
      });
    }
  });

  /* ---------- 9. 图例 / 脚注 ---------- */
  if (frame) {
    const legendY = rowsBottom + 40;
    if (spec.legend) note(M, legendY, spec.legend, { size: 12.5 });
    if (spec.footer) note(M, legendY + 30, spec.footer, { size: 14, opacity: 0.85 });
    if (spec.credit) {
      note(W - 300, legendY + 56, spec.credit, { size: 12, opacity: 0.5 });
    }
  }

  checkSwimlaneRoutes(routes, nodes, message => REG.warns.push(message));
  placeEdgeLabels(routes, nodes, (label, {color}) =>
    textEl(0, 0, label, {size: 12, anchor: "middle", font: MONO, color}),
  message => REG.warns.push(message), W, H);
  runChecks({ ...spec, width: W, height: H });
})();
