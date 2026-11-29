/* 甘特图（gantt）
 * ---------------------------------------------------------------
 * 左侧阶段列 + 顶部时间轴 + 行内箭头条；支持一行多条、里程碑。
 * spec:
 * {
 *   "type": "gantt", "title": "某项目时间计划", "showTitle": true,
 *   "scale": { "label": "2022 年", "count": 12, "ticks": ["1月", ...] },
 *   "rows": [
 *     { "label": "阶段一", "bars": [{ "label": "需求调研", "start": 1, "end": 3 }] },
 *     { "label": "里程碑", "bars": [{ "label": "上线", "at": 10, "milestone": true }] }
 *   ]
 * }
 * start / end 是 1 起的月份（含端点，可带小数）；at 是里程碑所在月份。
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
  const PALETTE = ["#E8A020", "#4A90E2", "#E2574C", "#2AA198",
                   "#8E6BAE", "#5B6FD8", "#5B9B5B", "#6B7280"];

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
      x, y, fill: o.color || INK, "font-size": o.size || 13,
      "font-weight": o.weight || "normal", "text-anchor": o.anchor || "start",
    });
    t.textContent = s;
    return t;
  }

  const REG = { boxes: [], warns: [] };
  const warn = (m) => { if (!REG.warns.includes(m)) REG.warns.push(m); };

  const rows = (spec.rows || []).map((r) => ({
    ...r,
    bars: (r.bars || []).map((b) => ({ ...b })),
  }));
  if (!rows.length) throw new Error("gantt 需要至少一行 rows");
  const scale = spec.scale || {};
  const count = Math.max(1, Math.min(24, Math.round(scale.count || 12)));
  const ticks = Array.isArray(scale.ticks) && scale.ticks.length === count
    ? scale.ticks
    : Array.from({ length: count }, (_, i) => `${i + 1}${scale.unit === "周" ? "周" : "月"}`);

  const M = spec.margin || 56;
  const TOP = (spec.showTitle === true && spec.title) ? 96 : M;
  const HEADER_H = 58;
  const ROW_H = spec.rowHeight || 56;
  const BAR_H = spec.barHeight || 30;
  const COL_W = spec.columnWidth || 88;
  const ARROW_W = Math.min(16, Math.round(BAR_H * 0.5));
  const R = 6;

  /* ---------- 宽度 ---------- */
  let labelW = spec.labelWidth || 0;
  rows.forEach((r) => {
    labelW = Math.max(labelW, measure(r.label || "", 13, "bold") + 32);
  });
  labelW = Math.max(112, Math.ceil(labelW));
  const gridX = M + labelW;
  const gridW = count * COL_W;
  const W = Math.ceil(M * 2 + labelW + gridW);
  const gridY = TOP + HEADER_H;
  const gridH = rows.length * ROW_H;
  const H = Math.ceil(gridY + gridH + M);

  svg.setAttribute("width", W);
  svg.setAttribute("height", H);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  el("rect", { width: W, height: H, fill: "#fcfdfe" });

  /* ---------- 表头 ---------- */
  el("rect", {
    x: M, y: TOP, width: labelW, height: HEADER_H,
    fill: "#F7F9FC", stroke: "#D8DEE6", "stroke-width": 1,
  });
  text(M + 14, TOP + HEADER_H / 2 + 5, scale.label || "", {
    size: 14, weight: "bold", color: INK,
  });

  ticks.forEach((tk, i) => {
    const x = gridX + i * COL_W;
    el("rect", {
      x, y: TOP, width: COL_W, height: HEADER_H,
      fill: "#FFFFFF", stroke: "#E5E9EF", "stroke-width": 1,
    });
    text(x + COL_W / 2, TOP + HEADER_H / 2 + 5, tk, {
      size: 13, weight: "bold", anchor: "middle", color: INK,
    });
  });

  /* ---------- 网格与行 ---------- */
  rows.forEach((r, ri) => {
    const y = gridY + ri * ROW_H;
    if (ri % 2 === 1) {
      el("rect", { x: M, y, width: labelW + gridW, height: ROW_H, fill: "#FAFBFD" });
    }
    el("rect", {
      x: M, y, width: labelW, height: ROW_H,
      fill: ri % 2 === 1 ? "#FAFBFD" : "#FFFFFF",
      stroke: "#E5E9EF", "stroke-width": 1,
    });
    text(M + 14, y + ROW_H / 2 + 5, r.label || "", {
      size: 13, weight: "bold", color: INK,
    });
    REG.boxes.push({ x: M, y, w: labelW, h: ROW_H });
  });
  for (let i = 0; i <= count; i++) {
    const x = gridX + i * COL_W;
    el("line", {
      x1: x, y1: gridY, x2: x, y2: gridY + gridH,
      stroke: i === 0 || i === count ? "#D8DEE6" : "#E5E9EF",
      "stroke-width": 1,
    });
  }
  for (let j = 0; j <= rows.length; j++) {
    const y = gridY + j * ROW_H;
    el("line", {
      x1: M, y1: y, x2: gridX + gridW, y2: y,
      stroke: "#D8DEE6", "stroke-width": 1,
    });
  }

  /* ---------- 条形 ---------- */
  function barPath(x0, x1, yc, h) {
    const top = yc - h / 2;
    const bot = yc + h / 2;
    const bodyEnd = Math.max(x0 + 2, x1 - ARROW_W);
    const rr = Math.min(R, (bot - top) / 2, Math.max(0, (bodyEnd - x0) / 2));
    return `M ${x0 + rr},${top} H ${bodyEnd} L ${x1},${yc} L ${bodyEnd},${bot} `
      + `H ${x0 + rr} Q ${x0},${bot} ${x0},${bot - rr} V ${top + rr} Q ${x0},${top} ${x0 + rr},${top} Z`;
  }

  rows.forEach((r, ri) => {
    const y = gridY + ri * ROW_H;
    const yc = y + ROW_H / 2;
    const rowColor = PALETTE[ri % PALETTE.length];
    r.bars.forEach((b) => {
      if (b.milestone) {
        const at = Number(b.at);
        if (!Number.isFinite(at) || at < 1 || at > count) {
          warn(`第 ${ri + 1} 行「${r.label}」的里程碑位置 at=${b.at} 越界`);
          return;
        }
        const cx = gridX + (at - 0.5) * COL_W;
        const s = 9;
        el("path", {
          d: `M ${cx},${yc - s} L ${cx + s},${yc} L ${cx},${yc + s} L ${cx - s},${yc} Z`,
          fill: b.color || rowColor, stroke: "#FFFFFF", "stroke-width": 1.5,
        });
        const lw = b.label ? measure(b.label, 12.5, "bold") : 0;
        const lx = (b.label && cx + s + 8 + lw > W - M) ? cx - s - 8 - lw : cx + s + 8;
        text(lx, yc + 5, b.label || "", { size: 12.5, weight: "bold", color: INK });
        REG.boxes.push({ x: cx - s, y: yc - s, w: s * 2, h: s * 2 });
        return;
      }
      const start = Number(b.start);
      const end = Number(b.end);
      if (!Number.isFinite(start) || !Number.isFinite(end)) {
        warn(`第 ${ri + 1} 行「${r.label}」的条形缺少 start / end`);
        return;
      }
      if (end <= start) {
        warn(`第 ${ri + 1} 行「${r.label}」的 end 必须大于 start`);
        return;
      }
      if (start < 1 || start > count || end < 1 || end > count) {
        warn(`第 ${ri + 1} 行「${r.label}」的条形超出时间轴（${start}–${end}）`);
      }
      const s0 = Math.max(1, Math.min(count, start));
      const e0 = Math.max(1, Math.min(count, end));
      if (e0 <= s0) return;
      const x0 = gridX + (s0 - 1) * COL_W;
      const x1 = gridX + e0 * COL_W;
      const color = b.color || rowColor;
      el("path", { d: barPath(x0, x1, yc, BAR_H), fill: color });
      const inside = x1 - ARROW_W - x0;
      const tw = b.label ? measure(b.label, 12.5, "bold") : 0;
      if (b.label) {
        if (tw + 16 <= inside) {
          text((x0 + x1 - ARROW_W) / 2, yc + 4.5, b.label, {
            size: 12.5, weight: "bold", anchor: "middle", color: "#FFFFFF",
          });
        } else {
          text(x1 + 8, yc + 4.5, b.label, { size: 12.5, weight: "bold", color: INK });
        }
      }
      REG.boxes.push({ x: x0, y: yc - BAR_H / 2, w: x1 - x0, h: BAR_H });
    });
  });

  /* ---------- 标题 ---------- */
  if (spec.showTitle === true && spec.title) {
    text(W / 2, 44, spec.title, { size: 22, weight: "bold", anchor: "middle" });
    if (spec.subtitle) {
      text(W / 2, 68, spec.subtitle, { size: 13, color: MUTED, anchor: "middle" });
    }
  }

  /* ---------- 自检 ---------- */
  const out = [];
  rows.forEach((r, ri) => {
    const spans = r.bars
      .filter((b) => !b.milestone && Number.isFinite(+b.start) && Number.isFinite(+b.end))
      .map((b) => [Math.min(+b.start, +b.end), Math.max(+b.start, +b.end)])
      .sort((a, b) => a[0] - b[0]);
    for (let i = 1; i < spans.length; i++) {
      if (spans[i][0] < spans[i - 1][1] - 0.01) {
        warn(`第 ${ri + 1} 行「${r.label}」的条形有重叠`);
      }
    }
  });
  REG.boxes.forEach((b) => {
    if (b.x < 0 || b.y < 0 || b.x + b.w > W || b.y + b.h > H) out.push("有元素超出画布");
  });

  const frameEl = document.querySelector(".frame");
  const outer = frameEl ? fitLegacyFrame(frameEl) : null;
  const barCount = rows.reduce((a, r) => a + r.bars.length, 0);
  const report = {
    warnings: REG.warns.concat([...new Set(out)]),
    outer,
    stats: { nodes: rows.length + barCount, arrows: 0, canvas: [W, H] },
  };
  const s = document.createElement("script");
  s.type = "application/json";
  s.id = "lint";
  s.textContent = JSON.stringify(report).replace(/</g, "\\u003c");
  document.body.appendChild(s);
})();
