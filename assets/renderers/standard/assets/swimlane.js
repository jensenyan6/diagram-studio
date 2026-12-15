/* 泳道图（标准线稿版）
 * ---------------------------------------------------------------
 * 与 手绘渲染器的 swimlane 使用同一份 spec 与同一套布局规则：
 * 列 = 泳道，行 = rank（nodes 的书写顺序即主路径顺序，指向前面的边 = 回退）。
 * 区别只在皮肤：只描边不填色、细线、宿主字体。
 */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const spec = JSON.parse(document.getElementById("spec").textContent);
  // 图下不输出任何说明 / 图例 / 署名；确需时显式写 "showBottomNotes": true
  if (spec.showBottomNotes !== true) {
    delete spec.footer; delete spec.legend; delete spec.credit;
  }
  const svg = document.getElementById("canvas");
  const FONT = '-apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif';

  const C = {
    core: "#21486F", svc: "#7295C4", entry: "#8799AD", store: "#6F9F91",
    mw: "#A28ABB", dec: "#B49150", err: "#963F36", ok: "#1F5B4E",
    link: "#526982", group: "#9CAEBE", ink: "#22344C", muted: "#475971",
    paper: "#FAFBFE",
  };
  const fills = {
    core: "#D6E6FA", svc: "#E9F1FD", entry: "#EDF2F7", store: "#E4F4EE",
    mw: "#F2EBFB", dec: "#FFF2D7", err: "#FBEDE6", ok: "#E4F4EE",
  };
  const STROKE = {
    core: 2.4, svc: 1.7, entry: 1.4, store: 1.7,
    mw: 1.7, dec: 1.6, err: 1.9, ok: 2.1,
  };

  const REG = { nodes: [], arrows: [], warns: [] };
  const _ctx = document.createElement("canvas").getContext("2d");
  function measure(s, opts = {}) {
    _ctx.font = `${opts.weight || "normal"} ${opts.size || 14}px ${FONT}`;
    return _ctx.measureText(String(s == null ? "" : s)).width;
  }
  const BOX_PAD = 14;
  const TEXT_LH = 1.35;
  const SUB_LH = 1.45;
  const BLOCK_GAP = 6;

  function wrapText(s, maxW, opts = {}) {
    const text = String(s == null ? "" : s);
    if (!text) return [];
    const out = [];
    let cur = "";
    const flush = () => { if (cur.trim()) out.push(cur.trim()); cur = ""; };
    for (const token of text.split(/(\s+)/)) {
      if (!token) continue;
      if (measure(cur + token, opts) <= maxW) { cur += token; continue; }
      if (measure(token.trim(), opts) <= maxW) { flush(); cur = token.trimStart(); continue; }
      flush();
      let buf = "";
      for (const ch of token) {
        if (buf && measure(buf + ch, opts) > maxW) {
          let cut = -1;
          for (let k = buf.length - 1; k >= Math.max(0, buf.length - 8); k--) {
            if ("，。；：、！？,.;:!?）)】」".includes(buf[k])) { cut = k + 1; break; }
          }
          if (cut > 0) { out.push(buf.slice(0, cut)); buf = buf.slice(cut) + ch; }
          else { out.push(buf); buf = ch; }
        } else buf += ch;
      }
      cur = buf;
    }
    flush();
    return out.length ? out : [text];
  }

  function el(tag, attrs = {}, parent = svg) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v != null) e.setAttribute(k, v);
    }
    parent.appendChild(e);
    return e;
  }
  function rect(x, y, w, h, o = {}) {
    return el("rect", {
      x, y, width: w, height: h, rx: o.rx || 0,
      fill: o.fill || "none", stroke: o.stroke || C.ink,
      "stroke-width": o.width || 1,
      "stroke-dasharray": o.dash ? o.dash.join(",") : null,
    });
  }
  function line(x1, y1, x2, y2, o = {}) {
    return el("line", {
      x1, y1, x2, y2, stroke: o.stroke || C.link,
      "stroke-width": o.width || 1.8,
      "stroke-dasharray": o.dash ? o.dash.join(",") : null,
    });
  }
  function textEl(x, y, s, o = {}) {
    const t = el("text", {
      x, y, fill: o.color || C.ink, "font-size": o.size || 14,
      "font-weight": o.weight || "normal",
      "text-anchor": o.anchor || "start",
    });
    t.textContent = s;
    return t;
  }
  function polyline(pts, o = {}) {
    const d = pts.map((p, i) => `${i ? "L" : "M"} ${p.x} ${p.y}`).join(" ");
    return el("path", {
      d, fill: "none", stroke: o.stroke || C.link,
      "stroke-width": o.width || 1.8,
      "stroke-dasharray": o.dash ? o.dash.join(",") : null,
      "stroke-linejoin": "round",
    });
  }
  function arrowHead(a, b, o = {}) {
    const ang = Math.atan2(b.y - a.y, b.x - a.x);
    for (const d of [Math.PI / 7, -Math.PI / 7]) {
      const t = ang + d;
      line(b.x, b.y, b.x - 12 * Math.cos(t), b.y - 12 * Math.sin(t), {
        stroke: o.stroke, width: o.width,
      });
    }
  }
  function recordNode(x, y, w, h, where) {
    REG.nodes.push({ x, y, w, h, where });
  }
  function recordArrow(pts, where) {
    REG.arrows.push({ pts, where });
  }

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

  const TITLE_FONT = { size: 14, weight: "bold" };
  const SUB_FONT = { size: 12 };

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

  /* 1. rank */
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

  /* 2. 同列同行分组 */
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

  /* 3. 列宽 */
  nodes.forEach((n) => {
    n.iw = Math.max(measure(n.title, TITLE_FONT), n.sub ? measure(n.sub, SUB_FONT) : 0)
      + 2 * BOX_PAD + 8;
  });
  lanes.forEach((l) => { l.w = MIN_LANE; });
  groups.forEach((arr) => {
    const li = arr[0].li;
    const need = arr.reduce((a, n) => a + n.iw, 0)
      + GROUP_GAP * (arr.length - 1) + 2 * LANE_PAD;
    lanes[li].w = Math.max(lanes[li].w, need);
  });
  lanes.forEach((l) => { l.w = Math.round(Math.min(l.w, MAX_LANE)); });
  const maxLaneW = Math.max(...lanes.map((l) => l.w));
  lanes.forEach((l) => { l.w = maxLaneW; });

  /* 4. 节点尺寸 */
  groups.forEach((arr) => {
    const lane = lanes[arr[0].li];
    const inner = lane.w - 2 * LANE_PAD;
    const w = Math.max(96, (inner - GROUP_GAP * (arr.length - 1)) / arr.length);
    arr.forEach((n) => {
      n.slotW = Math.floor(w);
      n.w = n.shape === "decision" ? Math.min(n.slotW, 220) : n.slotW;
      const avail = n.w - 2 * BOX_PAD;
      const isDec = n.shape === "decision";
      const maxTextW = isDec ? avail * 0.56 : avail;
      const n1 = wrapText(n.title, maxTextW, TITLE_FONT).length;
      const n2 = n.sub ? wrapText(n.sub, maxTextW, SUB_FONT).length : 0;
      const textH = n1 * TITLE_FONT.size * TEXT_LH + (n2 ? BLOCK_GAP + n2 * 12 * SUB_LH : 0);
      n.h = isDec
        ? Math.max(88, Math.ceil(textH * 2 + 30))
        : Math.max(compact ? 56 : n.sub ? 62 : 54, Math.ceil(textH + 20));
    });
  });

  /* 5. 行高与坐标 */
  const rowCount = Math.max(...nodes.map((n) => n.rank)) + 1;
  const rowH = Array.from({ length: rowCount }, () => 0);
  nodes.forEach((n) => { rowH[n.rank] = Math.max(rowH[n.rank], n.h); });

  const HEADER_H = visual.headerHeight??52;
  const TOP = frame ? 140 : M;
  const rowsTop = TOP + HEADER_H + (compact ? 30 : 24);
  const rowY = [];
  let acc = rowsTop;
  for (let r = 0; r < rowCount; r++) {
    rowY[r] = acc;
    acc += rowH[r] + ROW_GAP;
  }
  const rowsBottom = acc - ROW_GAP + (compact ? 30 : 24);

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
  const H = frame ? Math.round(rowsBottom + (hasNotes ? 140 : M)) : Math.round(rowsBottom + M);

  svg.setAttribute("width", W);
  svg.setAttribute("height", H);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);

  if (frame) {
    textEl(M, 62, spec.title || "swimlane", { size: 30, weight: "bold" });
    if (spec.subtitle) textEl(M, 90, spec.subtitle, { size: 14, color: C.muted });
    line(M, 108, W - M, 108, { stroke: C.group, width: 1 });
  }

  nodes.forEach((n) => {
    const lane = lanes[n.li];
    const inner = lane.w - 2 * LANE_PAD;
    const totalW = n.gn * n.slotW + GROUP_GAP * (n.gn - 1);
    const startX = lane.x + LANE_PAD + (inner - totalW) / 2;
    n.x = startX + n.gi * (n.slotW + GROUP_GAP) + (n.slotW - n.w) / 2;
    n.y = rowY[n.rank] + (rowH[n.rank] - n.h) / 2;
  });

  /* 6. 泳道框 */
  rect(left, TOP, contentW, rowsBottom - TOP, { stroke: C.group, width: 1 });
  line(left, TOP + HEADER_H, left + contentW, TOP + HEADER_H, { stroke: C.group, width: 1 });
  lanes.forEach((l) => {
    if (l !== lanes[0]) {
      line(l.x, TOP, l.x, rowsBottom, { stroke: C.group, width: 1 });
    }
    rect(l.x, TOP, l.w, HEADER_H, {fill:visual.emphasis??"#21486F",stroke:C.group,width:1});
    textEl(l.x + l.w / 2, TOP + HEADER_H / 2 + 5, l.title, {
      size: visual.groupSize??(compact?21:15), weight: 600, anchor: "middle", color:"#FFFFFF",
    });
  });

  phases.forEach((ph, i) => {
    const r0 = Math.max(0, (ph.from || 1) - 1);
    const r1 = Math.min(rowCount - 1, (ph.to || rowCount) - 1);
    const y0 = (r0 === 0 ? TOP + HEADER_H : rowY[r0] - ROW_GAP / 2);
    const y1 = (r1 === rowCount - 1 ? rowsBottom : rowY[r1] + rowH[r1] + ROW_GAP / 2);
    rect(left, y0, PHASE_W, y1 - y0, { stroke: C.group, width: 1, fill: "#F0F5FC" });
    const t = textEl(left + PHASE_W / 2 + 5, (y0 + y1) / 2, ph.title, {
      size: 13, weight: "bold", anchor: "middle",
    });
    t.setAttribute("transform", `rotate(-90 ${left + PHASE_W / 2 + 5} ${(y0 + y1) / 2})`);
  });

  /* 7. 连线 */
  const routes = [];

  back.forEach((e, bi) => {
    const a = byId[e.from];
    const b = byId[e.to];
    const pts = swimlaneReturn(a,b,nodes,lanes,routes);
    polyline(pts, { stroke: C.err, width: 2.4, dash: [6, 4] });
    arrowHead(pts[pts.length - 2], pts[pts.length - 1], { stroke: C.err, width: 2.4 });
    recordArrow(pts, `回退 ${e.from}→${e.to}`);
    routes.push({pts: pts.map(({x, y}) => [x, y]), e, color: C.err});
  });

  const usedMid = {};
  fwd.forEach((e) => {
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
        { x: acx, y: a.y + a.h }, { x: acx, y: mid },
        { x: bcx, y: mid }, { x: bcx, y: b.y },
      ];
    }
    polyline(pts, { stroke: C.link, width: visual.lineWidth??1.8 });
    arrowHead(pts[pts.length - 2], pts[pts.length - 1], { stroke: C.link, width: visual.lineWidth??1.8 });
    recordArrow(pts, `连线 ${e.from}→${e.to}`);
    routes.push({pts: pts.map(({x, y}) => [x, y]), e, color: C.muted});
  });

  /* 8. 节点 */
  nodes.forEach((n, i) => {
    const color = spec.fills === true && ["start","end"].includes(n.shape)
      ? (n.kind === "err" ? C.err : n.kind === "ok" ? visual.success??C.ok : visual.emphasis??C.core)
      : accents[n.kind] || C[n.kind] || C.svc;
    const width = STROKE[n.kind] || STROKE.svc;
    const fill = spec.fills === false ? "none" : surfaces[n.kind] || fills[n.kind] || fills.svc;
    const where = `节点「${n.title}」`;
    if (n.shape === "decision") {
      el("polygon", {
        points: [
          [n.x + n.w / 2, n.y], [n.x + n.w, n.y + n.h / 2],
          [n.x + n.w / 2, n.y + n.h], [n.x, n.y + n.h / 2],
        ].map((p) => p.join(",")).join(" "),
        fill, stroke: color, "stroke-width": width,
      });
      recordNode(n.x, n.y, n.w, n.h, where);
      drawTextBlock(n, n.w * 0.56);
    } else if (n.shape === "start" || n.shape === "end") {
      rect(n.x, n.y, n.w, n.h, {
        rx: Math.min(n.h / 2, 28), stroke: color, fill: spec.fills === true ? color : fill, width,
      });
      recordNode(n.x, n.y, n.w, n.h, where);
      textEl(n.x + n.w / 2, n.y + n.h / 2 + 5, n.title, {
        size: visual.titleSize??(compact?20:15), weight: 600, anchor: "middle", color: spec.fills === true ? "#FFFFFF" : C.ink,
      });
    } else {
      rect(n.x, n.y, n.w, n.h, { rx: 5, stroke: color, fill, width });
      recordNode(n.x, n.y, n.w, n.h, where);
      drawTextBlock(n, n.w - 2 * BOX_PAD);
    }
  });

  function drawTextBlock(n, maxTextW) {
    const lines = wrapText(n.title, maxTextW, TITLE_FONT);
    const subLines = n.sub ? wrapText(n.sub, maxTextW, SUB_FONT) : [];
    const lh = TITLE_FONT.size * TEXT_LH;
    const slh = 12 * SUB_LH;
    const total = lines.length * lh + (subLines.length ? BLOCK_GAP + subLines.length * slh : 0);
    let cy = n.y + n.h / 2 - total / 2;
    const cx = n.x + n.w / 2;
    lines.forEach((ln) => {
      textEl(cx, cy + TITLE_FONT.size, ln, { size: TITLE_FONT.size, weight: 600, anchor: "middle", color:titleInk[n.kind]||C.ink });
      cy += lh;
    });
    if (subLines.length) {
      cy += BLOCK_GAP;
      subLines.forEach((ln) => {
        textEl(cx, cy + 12, ln, { size: 12, anchor: "middle", color: C.muted });
        cy += slh;
      });
    }
  }

  /* 9. 图例 / 脚注 */
  if (frame) {
    const legendY = rowsBottom + 40;
    if (spec.legend) textEl(M, legendY, spec.legend, { size: 12, color: C.muted });
    if (spec.footer) textEl(M, legendY + 28, spec.footer, { size: 13, color: C.muted });
  }

  /* 10. 几何自查 */
  const outOf = [];
  checkSwimlaneRoutes(routes, nodes, message => outOf.push(message));
  placeEdgeLabels(routes, nodes, (label, {color}) =>
    textEl(0, 0, label, {size: 12, anchor: "middle", color}),
  message => outOf.push(message), W, H);
  REG.nodes.forEach((n) => {
    if (n.x < 0 || n.y < 0 || n.x + n.w > W || n.y + n.h > H) {
      outOf.push(`${n.where} 超出画布`);
    }
  });
  for (let i = 0; i < REG.nodes.length; i++) {
    for (let j = i + 1; j < REG.nodes.length; j++) {
      const a = REG.nodes[i];
      const b = REG.nodes[j];
      if (a.x + 2 < b.x + b.w && b.x + 2 < a.x + a.w
          && a.y + 2 < b.y + b.h && b.y + 2 < a.y + a.h) {
        outOf.push(`${a.where} / ${b.where} 重叠`);
      }
    }
  }
  const frameEl = document.querySelector(".frame");
  const report = {
    warnings: outOf,
    stats: { nodes: REG.nodes.length, arrows: REG.arrows.length, canvas: [W, H] },
    outer: frameEl ? fitLegacyFrame(frameEl) : null,
  };
  const s = document.createElement("script");
  s.type = "application/json";
  s.id = "lint";
  s.textContent = JSON.stringify(report).replace(/</g, "\\u003c");
  document.body.appendChild(s);
})();
