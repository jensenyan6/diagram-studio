/* 服务交互图（interaction）
 * ---------------------------------------------------------------
 * 节点自由摆放（作者给坐标），边表达调用 / 数据流，可带编号与线型。
 * 形状：service / store（圆柱）/ queue（队列）/ actor（角色）/ platform（平台条）。
 * 主题：light（默认）/ dark。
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
  const ctx = document.createElement("canvas").getContext("2d");
  function measure(s, size, weight) {
    ctx.font = `${weight || "normal"} ${size || 13}px ${FONT}`;
    return ctx.measureText(String(s == null ? "" : s)).width;
  }
  function el(tag, attrs) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    svg.appendChild(e);
    return e;
  }
  function text(x, y, s, o) {
    o = o || {};
    const t = el("text", {
      x, y, fill: o.color || T.ink, "font-size": o.size || 13,
      "font-weight": o.weight || "normal", "text-anchor": o.anchor || "start",
    });
    t.textContent = s;
    return t;
  }

  const dark = spec.theme === "dark";
  const T = dark ? {
    bg: "#0f1622", node: "#141d2e", nodeAlt: "#101827",
    stroke: "#3c4c66", ink: "#e7eef8", muted: "#93a2b8",
    accent: "#3ecf7a", line: "#4a5a73",
  } : {
    bg: "#fcfdfe", node: "#ffffff", nodeAlt: "#f4f7fb",
    stroke: "#2f2f2f", ink: "#2f2f2f", muted: "#5b6470",
    accent: "#237866", line: "#546d8c",
  };
  const REG = { boxes: [], warns: [] };
  const warn = (m) => { if (!REG.warns.includes(m)) REG.warns.push(m); };

  const M = spec.margin || 48;
  const nodes = (spec.nodes || []).map((n) => ({ ...n }));
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  if (!nodes.length) throw new Error("interaction 需要至少一个 node");
  const edges = spec.edges || [];

  function nodeSize(n) {
    const label = n.label || "";
    const sub = n.sub || "";
    const tw = Math.max(measure(label, 14, "bold"), sub ? measure(sub, 12) : 0);
    if (n.w && n.h) return { w: n.w, h: n.h };
    switch (n.shape) {
      case "store": return { w: Math.max(150, tw + 36), h: 84 };
      case "queue": return { w: Math.max(180, tw + 40), h: 76 };
      case "actor": return { w: Math.max(90, tw + 24), h: 104 };
      case "platform": return { w: Math.max(320, tw + 60), h: 68 };
      default: return { w: Math.max(180, tw + 40), h: sub ? 84 : 64 };
    }
  }

  /* ---------- 画布尺寸 ---------- */
  let maxX = 0;
  let maxY = 0;
  nodes.forEach((n) => {
    const s = nodeSize(n);
    n.w = s.w; n.h = s.h;
    maxX = Math.max(maxX, n.x + n.w);
    maxY = Math.max(maxY, n.y + n.h);
  });
  const W = Math.ceil(spec.width || (maxX + M));
  const H = Math.ceil(spec.height || (maxY + M + ((spec.showTitle === true && spec.title) ? 76 : 0)));
  svg.setAttribute("width", W);
  svg.setAttribute("height", H);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.closest(".frame").style.backgroundColor = T.bg;

  const defs = el("defs", {});
  function marker(id, color) {
    const m = document.createElementNS(NS, "marker");
    m.setAttribute("id", id);
    m.setAttribute("markerWidth", "9");
    m.setAttribute("markerHeight", "7");
    m.setAttribute("refX", "9");
    m.setAttribute("refY", "3.5");
    m.setAttribute("orient", "auto-start-reverse");
    const p = document.createElementNS(NS, "polygon");
    p.setAttribute("points", "0 0, 9 3.5, 0 7");
    p.setAttribute("fill", color);
    m.appendChild(p);
    defs.appendChild(m);
  }
  marker("arw", T.line);
  marker("arw-accent", T.accent);

  if (spec.showTitle === true && spec.title) {
    text(M, 34, spec.title, { size: 22, weight: "bold", color: T.ink });
    if (spec.subtitle) text(M, 58, spec.subtitle, { size: 13, color: T.muted });
  }

  /* ---------- 节点 ---------- */
  function nodeFill(n) {
    if (n.accent) return dark ? "#16301f" : "#E7F5EC";
    if (dark) {
      if (n.shape === "queue") return "#2a2418";
      if (n.shape === "store") return "#1a2320";
      if (n.shape === "platform") return "#101827";
      return T.node;
    }
    if (n.shape === "queue") return "#FFF3D9";
    if (n.shape === "store") return "#e3f4ef";
    if (n.shape === "platform") return "#e7edff";
    return "#EDF4FC";
  }

  function drawNode(n) {
    const { x, y, w, h } = n;
    const shape = n.shape || "service";
    const stroke = n.accent ? T.accent : dark ? T.stroke
      : ({platform:"#617cc2",store:"#438d87",queue:"#aa7736"})[shape] || T.stroke;
    const fill = nodeFill(n);
    if (shape === "store") {
      const ry = 9;
      el("path", {
        d: `M ${x},${y + ry} V ${y + h - ry} A ${w / 2},${ry} 0 0 0 ${x + w},${y + h - ry} V ${y + ry}`,
        fill, stroke, "stroke-width": 1.3,
      });
      el("ellipse", { cx: x + w / 2, cy: y + ry, rx: w / 2, ry, fill, stroke, "stroke-width": 1.3 });
    } else if (shape === "queue") {
      el("rect", { x, y, width: w, height: h, rx: 4, fill, stroke, "stroke-width": 1.3 });
      el("line", { x1: x + 18, y1: y + 4, x2: x + 18, y2: y + h - 4, stroke, "stroke-width": 1 });
      el("line", { x1: x + 30, y1: y + 4, x2: x + 30, y2: y + h - 4, stroke, "stroke-width": 1 });
    } else if (shape === "platform") {
      el("rect", { x, y, width: w, height: h, rx: 16, fill, stroke, "stroke-width": 1.3 });
    } else if (shape === "actor") {
      const cx = x + w / 2;
      el("circle", { cx, cy: y + 16, r: 10, fill: "none", stroke, "stroke-width": 1.4 });
      el("line", { x1: cx, y1: y + 26, x2: cx, y2: y + 56, stroke, "stroke-width": 1.4 });
      el("line", { x1: cx - 16, y1: y + 36, x2: cx + 16, y2: y + 36, stroke, "stroke-width": 1.4 });
      el("line", { x1: cx, y1: y + 56, x2: cx - 14, y2: y + 76, stroke, "stroke-width": 1.4 });
      el("line", { x1: cx, y1: y + 56, x2: cx + 14, y2: y + 76, stroke, "stroke-width": 1.4 });
    } else {
      el("rect", { x, y, width: w, height: h, rx: 8, fill, stroke, "stroke-width": 1.3 });
    }

    const cx = x + w / 2;
    if (n.sub) {
      text(cx, y + h / 2 - 4, n.label || "", { size: 14, weight: "bold", anchor: "middle", color: T.ink });
      text(cx, y + h / 2 + 16, n.sub, { size: 12, anchor: "middle", color: T.muted });
    } else {
      const ly = shape === "actor" ? y + h - 10 : y + h / 2 + 5;
      text(cx, ly, n.label || "", { size: 14, weight: "bold", anchor: "middle", color: T.ink });
    }
    REG.boxes.push({ x, y, w, h, label: n.label });
  }
  nodes.forEach(drawNode);

  /* ---------- 边 ---------- */
  function route(a, b, e) {
    if (e.points) return e.points.map(p=>[...p]);
    const ah = hitBox(a);
    const bh = hitBox(b);
    const ac = { x: ah.x + ah.w / 2, y: ah.y + ah.h / 2 };
    const bc = { x: bh.x + bh.w / 2, y: bh.y + bh.h / 2 };
    const dx = bc.x - ac.x;
    const dy = bc.y - ac.y;
    const xOverlap = Math.min(ah.x + ah.w, bh.x + bh.w) - Math.max(ah.x, bh.x) > 0;
    const yOverlap = Math.min(ah.y + ah.h, bh.y + bh.h) - Math.max(ah.y, bh.y) > 0;
    const useVertical = xOverlap && !yOverlap ? true
      : (yOverlap && !xOverlap ? false : Math.abs(dy) >= Math.abs(dx));
    if (!useVertical) {
      const sx = dx > 0 ? ah.x + ah.w : ah.x;
      const ex = dx > 0 ? bh.x : bh.x + bh.w;
      // y 有重叠：一条直线，避免中间出现台阶
      if (yOverlap) {
        const y = (Math.max(ah.y, bh.y) + Math.min(ah.y + ah.h, bh.y + bh.h)) / 2;
        return [[sx, y], [ex, y]];
      }
      const mid = (sx + ex) / 2;
      return [[sx, ac.y], [mid, ac.y], [mid, bc.y], [ex, bc.y]];
    }
    const sy = dy > 0 ? ah.y + ah.h : ah.y;
    const ey = dy > 0 ? bh.y : bh.y + bh.h;
    // x 有重叠：一条竖线，避免中间出现台阶
    if (xOverlap) {
      const x = (Math.max(ah.x, bh.x) + Math.min(ah.x + ah.w, bh.x + bh.w)) / 2;
      return [[x, sy], [x, ey]];
    }
    const mid = (sy + ey) / 2;
    return [[ac.x, sy], [ac.x, mid], [bc.x, mid], [bc.x, ey]];
  }



  /* 端点吸附到节点边界：作者给的折点差几像素也能贴住框 */
  /* actor 的框按标签宽度放大，但连线应贴小人本体：命中区收窄到 cx±24 */
  function hitBox(n) {
    return n.shape === "actor"
      ? { x: n.x + n.w / 2 - 24, y: n.y, w: 48, h: n.h }
      : n;
  }

  function clampToBox(node0, p) {
    const node = hitBox(node0);
    const x1 = node.x, y1 = node.y, x2 = node.x + node.w, y2 = node.y + node.h;
    const inside = p[0] > x1 && p[0] < x2 && p[1] > y1 && p[1] < y2;
    if (inside) {
      const dl = p[0] - x1, dr = x2 - p[0], dt = p[1] - y1, db = y2 - p[1];
      const m = Math.min(dl, dr, dt, db);
      if (m === dl) return [x1, p[1]];
      if (m === dr) return [x2, p[1]];
      if (m === dt) return [p[0], y1];
      return [p[0], y2];
    }
    return [Math.max(x1, Math.min(x2, p[0])), Math.max(y1, Math.min(y2, p[1]))];
  }
  function nearBox(node0, p, tol) {
    const node = hitBox(node0);
    const x1 = node.x, y1 = node.y, x2 = node.x + node.w, y2 = node.y + node.h;
    const dx = Math.max(x1 - p[0], 0, p[0] - x2);
    const dy = Math.max(y1 - p[1], 0, p[1] - y2);
    return Math.hypot(dx, dy) <= (tol || 2);
  }

  const drawn = [];
  edges.forEach((e) => {
    const a = byId[e.from];
    const b = byId[e.to];
    if (!a || !b) { warn(`边 ${e.from}→${e.to} 的端点不存在`); return; }
    const pts = route(a, b, e);
    // 吸附后保持正交：端点被挪动时，同步挪前一个折点，避免出现斜线
    const fistWasVertical = pts.length > 1 && Math.abs(pts[0][0] - pts[1][0]) < 0.5;
    const lastWasVertical = pts.length > 1
      && Math.abs(pts[pts.length - 2][0] - pts[pts.length - 1][0]) < 0.5;
    pts[0] = clampToBox(a, pts[0]);
    pts[pts.length - 1] = clampToBox(b, pts[pts.length - 1]);
    if (pts.length > 1) {
      if (fistWasVertical) pts[1][0] = pts[0][0];
      else pts[1][1] = pts[0][1];
      if (lastWasVertical) pts[pts.length - 2][0] = pts[pts.length - 1][0];
      else pts[pts.length - 2][1] = pts[pts.length - 1][1];
    }
    if (!nearBox(a, pts[0]) || !nearBox(b, pts[pts.length - 1])) {
      warn(`边 ${e.from}→${e.to} 的端点没有贴住节点`);
    }
    const accent = e.accent || e.color === "accent";
    const stroke = accent ? T.accent : (e.color || T.line);
    const d = pts.map((p, i) => `${i ? "L" : "M"} ${p[0]} ${p[1]}`).join(" ");
    el("path", {
      d, fill: "none", stroke,
      "stroke-width": accent ? 1.8 : 1.3,
      "stroke-dasharray": e.dashed ? "5,4" : null,
      "marker-end": `url(#${accent ? "arw-accent" : "arw"})`,
      "marker-start": e.both ? `url(#${accent ? "arw-accent" : "arw"})` : null,
    });
    drawn.push({e, pts});
  });

  /* ---------- 几何自查：越界 / 重叠 / 线线交叉 / 线穿节点 ---------- */
  const out = [];
  const segsOf = (pts) => pts.slice(0, -1).map((p, i) => [p, pts[i + 1]]);
  function segCross(a, b) {
    const [p1, p2] = a;
    const [q1, q2] = b;
    const ah = Math.abs(p1[1] - p2[1]) < 0.5;
    const bh = Math.abs(q1[1] - q2[1]) < 0.5;
    if (ah && bh) {
      if (Math.abs(p1[1] - q1[1]) < 1) {
        const a1 = Math.min(p1[0], p2[0]);
        const a2 = Math.max(p1[0], p2[0]);
        const b1 = Math.min(q1[0], q2[0]);
        const b2 = Math.max(q1[0], q2[0]);
        if (a2 > b1 + 1 && b2 > a1 + 1) return "overlap";
      }
      return null;
    }
    if (!ah && !bh) {
      if (Math.abs(p1[0] - q1[0]) < 1) {
        const a1 = Math.min(p1[1], p2[1]);
        const a2 = Math.max(p1[1], p2[1]);
        const b1 = Math.min(q1[1], q2[1]);
        const b2 = Math.max(q1[1], q2[1]);
        if (a2 > b1 + 1 && b2 > a1 + 1) return "overlap";
      }
      return null;
    }
    const h = ah ? a : b;
    const v = ah ? b : a;
    const hy = h[0][1];
    const vx = v[0][0];
    const hx1 = Math.min(h[0][0], h[1][0]);
    const hx2 = Math.max(h[0][0], h[1][0]);
    const vy1 = Math.min(v[0][1], v[1][1]);
    const vy2 = Math.max(v[0][1], v[1][1]);
    if (vx > hx1 + 1 && vx < hx2 - 1 && hy > vy1 + 1 && hy < vy2 - 1) return "cross";
    return null;
  }
  function segHitsBox(seg, box, inset) {
    const [a, b] = seg;
    const x1 = Math.min(a[0], b[0]);
    const x2 = Math.max(a[0], b[0]);
    const y1 = Math.min(a[1], b[1]);
    const y2 = Math.max(a[1], b[1]);
    return x2 > box.x + inset && x1 < box.x + box.w - inset
        && y2 > box.y + inset && y1 < box.y + box.h - inset;
  }
  placeInteractionLabels(drawn, nodes,
    label => text(0, 0, label, {size: 12, color: T.muted, anchor: "middle"}), warn, W, H);
  for (let i = 0; i < drawn.length; i++) {
    for (let j = i + 1; j < drawn.length; j++) {
      for (const sa of segsOf(drawn[i].pts)) {
        for (const sb of segsOf(drawn[j].pts)) {
          const hit = segCross(sa, sb);
          if (hit) {
            out.push(`「${drawn[i].e.from}→${drawn[i].e.to}」与「${drawn[j].e.from}→${drawn[j].e.to}」${hit === "overlap" ? "部分重合" : "交叉"}`);
          }
        }
      }
    }
  }
  drawn.forEach(({ e, pts }) => {
    [[byId[e.from], "源"], [byId[e.to], "目标"]].forEach(([node, tag]) => {
      pts.slice(1, -1).forEach((p) => {
        if (p[0] > node.x + 2 && p[0] < node.x + node.w - 2
            && p[1] > node.y + 2 && p[1] < node.y + node.h - 2) {
          out.push(`「${e.from}→${e.to}」的路径绕回了${tag}节点内部`);
        }
      });
    });
    segsOf(pts).forEach((seg) => {
      REG.boxes.forEach((b) => {
        if (b.label === (byId[e.from] || {}).label || b.label === (byId[e.to] || {}).label) return;
        if (segHitsBox(seg, b, 3)) out.push(`「${e.from}→${e.to}」的连线穿过了「${b.label}」`);
      });
    });
  });
  REG.boxes.forEach((b) => {
    if (b.x < 0 || b.y < 0 || b.x + b.w > W || b.y + b.h > H) out.push(`节点「${b.label}」超出画布`);
  });
  for (let i = 0; i < REG.boxes.length; i++) {
    for (let j = i + 1; j < REG.boxes.length; j++) {
      const a = REG.boxes[i];
      const b = REG.boxes[j];
      if (a.x + 2 < b.x + b.w && b.x + 2 < a.x + a.w
          && a.y + 2 < b.y + b.h && b.y + 2 < a.y + a.h) {
        out.push(`节点「${a.label}」与「${b.label}」重叠`);
      }
    }
  }
  const frameEl = document.querySelector('.frame');
  const outer = frameEl ? fitLegacyFrame(frameEl) : null;
  const report = {
    warnings: REG.warns.concat([...new Set(out)]),
    outer,
    stats: { nodes: REG.boxes.length, arrows: edges.length, canvas: [W, H] },
  };
  const s = document.createElement("script");
  s.type = "application/json";
  s.id = "lint";
  s.textContent = JSON.stringify(report).replace(/</g, "\\u003c");
  document.body.appendChild(s);
})();
