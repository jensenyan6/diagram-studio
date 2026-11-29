/* 层带架构图（bands）v2
 * ---------------------------------------------------------------
 * 横向层带上下排列，每层 = 层名块 + 内容区（横排 / 网格 / 分组）。
 * 可选：左右侧栏（角色、市场、渠道）、右侧跨层竖条（日志、权限）。
 * 设计约束来自「分层 / 分模块 / 分功能」：层带负责分层，层内模块负责分模块，
 * 模块内的功能写进 items。颜色默认不超过 3 种语义色。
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
  const INK = "#2f2f2f";
  const MUTED = "#5b6470";

  const ctx = document.createElement("canvas").getContext("2d");
  function measure(s, size, weight) {
    ctx.font = `${weight || "normal"} ${size || 14}px ${FONT}`;
    return ctx.measureText(String(s == null ? "" : s)).width;
  }
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    (parent || svg).appendChild(e);
    return e;
  }
  function text(x, y, s, o) {
    o = o || {};
    const t = el("text", {
      x, y, fill: o.color || INK, "font-size": o.size || 14,
      "font-weight": o.weight || "normal", "text-anchor": o.anchor || "start",
      transform: o.rotate ? `rotate(${o.rotate} ${x} ${y})` : null,
    });
    t.textContent = s;
    return t;
  }

  const REG = { boxes: [], warns: [] };
  function warn(msg) { if (!REG.warns.includes(msg)) REG.warns.push(msg); }

  const lanes = (spec.lanes || []).map((l) => ({ ...l }));
  if (!lanes.length) throw new Error("bands 需要至少一个 lane");
  const rails = spec.rails || [];
  const sides = spec.sides || [];
  const M = spec.margin || 56;
  const GAP = spec.gap == null ? 26 : spec.gap;
  const CPAD = 16;
  const ITEM_H = 52;
  const IGAP = 12;
  const RAIL_W = spec.railWidth || 44;
  const RAIL_GAP = 12;
  const SIDE_GAP = 20;
  const vertical = spec.labelOrientation === "vertical";

  /* ---------- 模块尺寸 ---------- */
  let itemW = 120;
  const allItems = [];
  lanes.forEach((l) => {
    const list = [];
    if (l.groups) l.groups.forEach((g) => { g.items = g.items || []; list.push(...g.items); });
    else { l.items = l.items || []; list.push(...l.items); }
    l._all = list;
    allItems.push(...list);
  });
  allItems.forEach((it) => {
    const label = typeof it === "string" ? it : (it.label || "");
    itemW = Math.max(itemW, measure(label, 14, "bold") + 36);
  });
  itemW = Math.round(itemW);

  function itemLabel(it) { return typeof it === "string" ? it : (it.label || ""); }
  function itemShape(it) { return typeof it === "string" ? "box" : (it.shape || "box"); }
  function gridW(cols) { return cols * itemW + (cols - 1) * IGAP; }

  /* ---------- 层高与内容宽 ---------- */
  const GROUP_TITLE_H = 30;
  const GROUP_GAP = 14;
  let laneContentW = 0;
  lanes.forEach((l) => {
    if (l.groups) {
      l.blocksH = l.groups.reduce((acc, g, i) => {
        g.cols = g.cols || Math.max(1, g.items.length);
        g.rows = Math.max(1, Math.ceil(g.items.length / g.cols));
        const gh = (g.title ? GROUP_TITLE_H : 0) + g.rows * ITEM_H + (g.rows - 1) * IGAP;
        laneContentW = Math.max(laneContentW, gridW(g.cols));
        return acc + gh + (i ? GROUP_GAP : 0);
      }, 0);
    } else {
      l.cols = l.cols || Math.max(1, l.items.length);
      l.rows = Math.max(1, Math.ceil(l.items.length / l.cols));
      l.blocksH = l.rows * ITEM_H + (l.rows - 1) * IGAP;
      laneContentW = Math.max(laneContentW, gridW(l.cols));
    }
    l.h = Math.max(l.blocksH + CPAD * 2, 76);
  });
  laneContentW = Math.round(laneContentW);

  const labelW = vertical ? 60 : (spec.labelWidth || 148);
  const laneBlockW = laneContentW + CPAD * 2;

  /* ---------- 侧栏宽度 ---------- */
  sides.forEach((s) => {
    s.items = s.items || [];
    let w = measure(s.title || "", 15, "bold");
    s.items.forEach((it) => { w = Math.max(w, measure(itemLabel(it), 14, "bold") + 32); });
    s.w = Math.max(132, Math.round(w) + 24);
  });
  const leftSides = sides.filter((s) => (s.side || "left") === "left");
  const rightSides = sides.filter((s) => s.side === "right");
  const leftW = leftSides.reduce((a, s) => a + s.w + SIDE_GAP, 0);
  const rightW = rightSides.reduce((a, s) => a + s.w + SIDE_GAP, 0);

  const railsW = rails.length ? rails.length * RAIL_W + rails.length * RAIL_GAP : 0;
  const W = Math.ceil(M * 2 + leftW + labelW + 12 + laneBlockW + railsW + rightW + 12);

  /* ---------- 纵向坐标 ---------- */
  const TOP = (spec.showTitle === true && spec.title) ? 100 : M;
  let y = TOP;
  lanes.forEach((l) => { l.y = y; y += l.h + GAP; });
  const lanesBottom = y - GAP;
  const legendH = spec.legend ? 34 : 0;
  const footerH = spec.footer ? 30 : 0;
  const H = Math.ceil(lanesBottom + M + legendH + footerH);

  svg.setAttribute("width", W);
  svg.setAttribute("height", H);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  el("rect", { width: W, height: H, fill: "#fcfdfe" });

  /* ---------- 侧栏 ---------- */
  let cursorX = M;
  function drawSide(s, x) {
    const itemH = 48;
    const stackH = s.items.length * itemH + Math.max(0, s.items.length - 1) * IGAP;
    const totalH = Math.max(stackH + 56, 132);
    const y0 = lanes[0].y + (lanesBottom - lanes[0].y - totalH) / 2;
    el("rect", {
      x, y: y0, width: s.w, height: totalH, rx: 10,
      fill: s.color || "#f2f5f9",
    });
    text(x + s.w / 2, y0 + 28, s.title || "", {
      size: 14, weight: "bold", anchor: "middle",
    });
    let iy = y0 + 46;
    s.items.forEach((it) => {
      const label = itemLabel(it);
      el("rect", {
        x: x + 12, y: iy, width: s.w - 24, height: itemH, rx: 6,
        fill: "#ffffff", stroke: "#333333", "stroke-width": 1.1,
      });
      const tw = measure(label, 13, "bold");
      if (tw > s.w - 36) warn(`侧栏模块「${label}」过宽`);
      text(x + s.w / 2, iy + itemH / 2 + 5, label, {
        size: 13, weight: "bold", anchor: "middle",
      });
      REG.boxes.push({ x: x + 12, y: iy, w: s.w - 24, h: itemH });
      iy += itemH + IGAP;
    });
    REG.boxes.push({ x, y: y0, w: s.w, h: totalH });
  }
  leftSides.forEach((s) => { drawSide(s, cursorX); cursorX += s.w + SIDE_GAP; });

  const labelX = cursorX;
  const contentX = labelX + labelW + 12;
  const contentBoxW = laneBlockW;

  /* ---------- 层带 ---------- */
  function drawItem(it, bx, by) {
    const label = itemLabel(it);
    const shape = itemShape(it);
    const cx = bx + itemW / 2;
    if (shape === "store") {
      const ry = 8;
      el("path", {
        d: `M ${bx},${by + ry} V ${by + ITEM_H - ry} A ${itemW / 2},${ry} 0 0 0 ${bx + itemW},${by + ITEM_H - ry} V ${by + ry}`,
        fill: "#ffffff", stroke: "#333333", "stroke-width": 1.2,
      });
      el("ellipse", {
        cx, cy: by + ry, rx: itemW / 2, ry,
        fill: "#ffffff", stroke: "#333333", "stroke-width": 1.2,
      });
    } else if (shape === "oval") {
      el("ellipse", {
        cx, cy: by + ITEM_H / 2, rx: itemW / 2, ry: ITEM_H / 2,
        fill: "#ffffff", stroke: "#333333", "stroke-width": 1.2,
      });
    } else if (shape === "round") {
      el("rect", {
        x: bx, y: by, width: itemW, height: ITEM_H, rx: 22,
        fill: "#ffffff", stroke: "#333333", "stroke-width": 1.2,
      });
    } else {
      el("rect", {
        x: bx, y: by, width: itemW, height: ITEM_H, rx: 6,
        fill: "#ffffff", stroke: "#333333", "stroke-width": 1.2,
      });
    }
    const tw = measure(label, 14, "bold");
    if (tw > itemW - 12) warn(`模块「${label}」实测 ${Math.round(tw)}px 超过模块宽度`);
    text(cx, by + ITEM_H / 2 + 5, label, { size: 14, weight: "bold", anchor: "middle" });
    REG.boxes.push({ x: bx, y: by, w: itemW, h: ITEM_H });
  }

  const renderedBands = [];
  lanes.forEach((l) => {
    const color = l.color || "#eef2f7";
    el("rect", { x: labelX, y: l.y, width: labelW, height: l.h, rx: 10, fill: color });
    const band = el("rect", {
      x: contentX, y: l.y, width: contentBoxW, height: l.h, rx: 10,
      fill: color, "fill-opacity": 0.55,
    });
    renderedBands.push(band);
    const titleW = measure(l.title, 16, "bold");
    if (!vertical && titleW > labelW - 20) warn(`层名「${l.title}」实测 ${Math.round(titleW)}px 超过层名块宽度`);
    text(labelX + labelW / 2, l.y + l.h / 2 + 6, l.title, {
      size: 16, weight: "bold", anchor: "middle", rotate: vertical ? -90 : 0,
    });
    REG.boxes.push({ x: labelX, y: l.y, w: labelW, h: l.h });
    REG.boxes.push({ x: contentX, y: l.y, w: contentBoxW, h: l.h });

    const laneGridW = l.groups
      ? Math.max(...l.groups.map((g) => gridW(g.cols)))
      : gridW(l.cols);
    const startX = contentX + (contentBoxW - laneGridW) / 2;
    let cy = l.y + CPAD;
    if (l.groups) {
      l.groups.forEach((g) => {
        // 每组按自己的网格宽度在层内居中，避免窄组缩在左边
        const gx = contentX + (contentBoxW - gridW(g.cols)) / 2;
        if (g.title) {
          text(gx + gridW(g.cols) / 2, cy + 18, g.title, {
            size: 13, weight: "bold", anchor: "middle", color: MUTED,
          });
          cy += GROUP_TITLE_H;
        }
        g.items.forEach((it, idx) => {
          const r = Math.floor(idx / g.cols);
          const c = idx % g.cols;
          drawItem(it, gx + c * (itemW + IGAP), cy + r * (ITEM_H + IGAP));
        });
        cy += g.rows * ITEM_H + (g.rows - 1) * IGAP + GROUP_GAP;
      });
    } else {
      l.items.forEach((it, idx) => {
        const r = Math.floor(idx / l.cols);
        const c = idx % l.cols;
        drawItem(it, startX + c * (itemW + IGAP), cy + r * (ITEM_H + IGAP));
      });
    }
  });

  /* ---------- 跨层纵向条 ---------- */
  rails.forEach((r, ri) => {
    const a = lanes[r.from];
    const b = lanes[r.to == null ? r.from : r.to];
    if (!a || !b) { warn(`rail「${r.title}」的 from/to 越界`); return; }
    const rx = contentX + contentBoxW + RAIL_GAP + ri * (RAIL_W + RAIL_GAP);
    const ry = a.y;
    const rh = b.y + b.h - a.y;
    el("rect", {
      x: rx, y: ry, width: RAIL_W, height: rh, rx: 6,
      fill: r.color || "#f3d4c0",
    });
    text(rx + RAIL_W / 2 + 5, ry + rh / 2, r.title, {
      size: 14, weight: "bold", anchor: "middle", rotate: -90,
    });
    REG.boxes.push({ x: rx, y: ry, w: RAIL_W, h: rh });
  });

  /* ---------- 右侧栏 ---------- */
  let rx = contentX + contentBoxW + railsW + SIDE_GAP;
  rightSides.forEach((s) => { drawSide(s, rx); rx += s.w + SIDE_GAP; });

  /* ---------- 层间箭头（默认不画） ----------
   * 分层表达的是「组成」，不是「流向」。只有确实要表达跨层调用 / 依赖方向时，
   * 才用 spec.layerArrows = "down" | "up"；默认 false，靠层带之间的留白分层。 */
  const arrowDir = spec.layerArrows === true ? "down"
    : (spec.layerArrows === "down" || spec.layerArrows === "up" ? spec.layerArrows : null);
  if (arrowDir) {
    for (let i = 0; i < lanes.length - 1; i++) {
      const a = lanes[i];
      const b = lanes[i + 1];
      const cx = contentX + contentBoxW / 2;
      const top = a.y + a.h + 4;
      const bottom = b.y - 4;
      if (bottom - top < 12) { warn("层间距过小，画不下层间箭头"); continue; }
      const y1 = arrowDir === "down" ? top : bottom;
      const y2 = arrowDir === "down" ? bottom : top;
      const base = arrowDir === "down" ? y2 - 7 : y2 + 7;
      el("line", { x1: cx, y1: y1, x2: cx, y2: base, stroke: "#7d8ba1", "stroke-width": 1.3 });
      el("polygon", {
        points: `${cx - 5},${base} ${cx + 5},${base} ${cx},${y2}`,
        fill: "#7d8ba1",
      });
    }
  }

  /* ---------- 标题 / 图例 / 脚注 ---------- */
  if (spec.showTitle === true && spec.title) {
    text(M, spec.titleY || 30, spec.title, { size: 24, weight: "bold" });
    if (spec.subtitle) text(M, (spec.titleY || 30) + 26, spec.subtitle, { size: 13, color: MUTED });
  }
  if (spec.legend) text(M, H - footerH - 16, spec.legend, { size: 12, color: MUTED });
  if (spec.footer) text(M, H - 18, spec.footer, { size: 13, color: MUTED });

  /* ---------- 几何自查 ---------- */
  const out = [];
  const firstBand = renderedBands[0]?.getBoundingClientRect();
  renderedBands.forEach((band, index) => {
    const box = band.getBoundingClientRect();
    if (Math.abs(box.left - firstBand.left) > 1 || Math.abs(box.right - firstBand.right) > 1) {
      out.push(`第 ${index + 1} 层与首层左右边界未对齐`);
    }
    const style = getComputedStyle(band);
    if (["none", "rgb(255, 255, 255)"].includes(style.fill) || Number(style.fillOpacity) === 0) {
      out.push(`第 ${index + 1} 层缺少区分层级的底色`);
    }
  });
  REG.boxes.forEach((b) => {
    if (b.x < 0 || b.y < 0 || b.x + b.w > W || b.y + b.h > H) out.push("有元素超出画布");
  });
  const frameEl = document.querySelector('.frame');
  const outer = frameEl ? fitLegacyFrame(frameEl) : null;
  const report = {
    warnings: REG.warns.concat([...new Set(out)]),
    outer,
    stats: { nodes: REG.boxes.length, arrows: arrowDir ? Math.max(0, lanes.length - 1) : 0, canvas: [W, H] },
  };
  const s = document.createElement("script");
  s.type = "application/json";
  s.id = "lint";
  s.textContent = JSON.stringify(report).replace(/</g, "\\u003c");
  document.body.appendChild(s);
})();
