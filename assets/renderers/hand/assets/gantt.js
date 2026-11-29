/* 甘特图（gantt）— 手绘皮肤
 * ---------------------------------------------------------------
 * 与 标准渲染器的 gantt 共用同一份 spec：
 * 左侧阶段列 + 顶部时间轴 + 行内箭头条 + 里程碑。
 */
(function () {
  const spec = JSON.parse(document.getElementById("spec").textContent);
  const FONT = "'LXGW WenKai', Kai, 'Kaiti SC', STKaiti, 'Bradley Hand', cursive";
  const INK = "#2f2f2f";
  const MUTED = "#5b6470";
  const PAPER = "#fbfaf6";
  const PALETTE = ["#E8A020", "#4A90E2", "#E2574C", "#2AA198",
                   "#8E6BAE", "#5B6FD8", "#5B9B5B", "#6B7280"];
  const REG = { warns: [] };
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
    : Array.from({ length: count }, (_, i) => `${i + 1}月`);

  const M = spec.margin || 56;
  const TOP = (spec.showTitle === true && spec.title) ? 100 : M;
  const HEADER_H = 58;
  const ROW_H = spec.rowHeight || 56;
  const BAR_H = spec.barHeight || 30;
  const COL_W = spec.columnWidth || 88;
  const ARROW_W = Math.min(16, Math.round(BAR_H * 0.5));
  const R = 6;

  let labelW = spec.labelWidth || 0;
  rows.forEach((r) => {
    labelW = Math.max(labelW, measure(r.label || "", { size: 13, weight: "bold" }) + 32);
  });
  labelW = Math.max(112, Math.ceil(labelW));
  const gridX = M + labelW;
  const gridW = count * COL_W;
  const W = Math.ceil(M * 2 + labelW + gridW);
  const gridY = TOP + HEADER_H;
  const gridH = rows.length * ROW_H;
  const H = Math.ceil(gridY + gridH + M);

  canvas.setAttribute("width", W);
  canvas.setAttribute("height", H);
  canvas.setAttribute("viewBox", `0 0 ${W} ${H}`);
  canvas.appendChild(rc.rectangle(0, 0, W, H, {
    stroke: "none", fill: PAPER, fillStyle: "solid", roughness: 0,
  }));

  let seed = 3;
  const lineOpts = (o) => ({
    stroke: o.stroke || "#d8d3c7", strokeWidth: o.width == null ? 1.1 : o.width,
    roughness: o.roughness == null ? 0.5 : o.roughness, seed: seed++,
  });

  /* ---------- 表头 ---------- */
  canvas.appendChild(rc.rectangle(M, TOP, labelW, HEADER_H, {
    stroke: "#d8d3c7", strokeWidth: 1.1, fill: "#F7F9FC", fillStyle: "solid",
    roughness: 0.4, seed: seed++,
  }));
  textEl(M + 14, TOP + HEADER_H / 2 + 5, scale.label || "", {
    size: 14, weight: "bold", color: INK,
  });
  ticks.forEach((tk, i) => {
    const x = gridX + i * COL_W;
    canvas.appendChild(rc.line(x, TOP, x, TOP + HEADER_H, lineOpts({})));
    textEl(x + COL_W / 2, TOP + HEADER_H / 2 + 5, tk, {
      size: 13, weight: "bold", anchor: "middle", color: INK,
    });
  });
  canvas.appendChild(rc.line(gridX + gridW, TOP, gridX + gridW, TOP + HEADER_H, lineOpts({})));

  /* ---------- 网格 ---------- */
  rows.forEach((r, ri) => {
    const y = gridY + ri * ROW_H;
    if (ri % 2 === 1) {
      canvas.appendChild(rc.rectangle(M, y, labelW + gridW, ROW_H, {
        stroke: "none", fill: "#F7F5F0", fillStyle: "solid", roughness: 0, seed: seed++,
      }));
    }
    canvas.appendChild(rc.line(M, y, gridX + gridW, y, lineOpts({})));
    canvas.appendChild(rc.line(M, y + ROW_H, gridX + gridW, y + ROW_H, lineOpts({})));
    canvas.appendChild(rc.line(M, y, M, y + ROW_H, lineOpts({})));
    canvas.appendChild(rc.line(gridX, y, gridX, y + ROW_H, lineOpts({})));
    textEl(M + 14, y + ROW_H / 2 + 5, r.label || "", {
      size: 13, weight: "bold", color: INK,
    });
    recordNode(M, y, labelW, ROW_H, `行「${r.label || ""}」`);
  });
  for (let i = 0; i <= count; i++) {
    const x = gridX + i * COL_W;
    canvas.appendChild(rc.line(x, gridY, x, gridY + gridH, lineOpts({
      stroke: i === 0 || i === count ? "#cfc9bb" : "#e4dfd3",
    })));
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
        canvas.appendChild(rc.polygon([
          [cx, yc - s], [cx + s, yc], [cx, yc + s], [cx - s, yc],
        ], {
          stroke: b.color || rowColor, strokeWidth: 1.3,
          fill: b.color || rowColor, fillStyle: "solid", roughness: 0.5, seed: seed++,
        }));
        const lw = b.label ? measure(b.label, { size: 12.5, weight: "bold" }) : 0;
        const lx = (b.label && cx + s + 8 + lw > W - M) ? cx - s - 8 - lw : cx + s + 8;
        textEl(lx, yc + 5, b.label || "", { size: 12.5, weight: "bold", color: INK });
        recordNode(cx - s, yc - s, s * 2, s * 2, `里程碑「${b.label || ""}」`);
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
      canvas.appendChild(rc.path(barPath(x0, x1, yc, BAR_H), {
        stroke: "none", fill: color, fillStyle: "solid", roughness: 0.45, seed: seed++,
      }));
      const inside = x1 - ARROW_W - x0;
      const tw = b.label ? measure(b.label, { size: 12.5, weight: "bold" }) : 0;
      if (b.label) {
        if (tw + 16 <= inside) {
          textEl((x0 + x1 - ARROW_W) / 2, yc + 4.5, b.label, {
            size: 12.5, weight: "bold", anchor: "middle", color: "#FFFFFF",
          });
        } else {
          textEl(x1 + 8, yc + 4.5, b.label, {
            size: 12.5, weight: "bold", color: INK,
          });
        }
      }
      recordNode(x0, yc - BAR_H / 2, x1 - x0, BAR_H, `条形「${b.label || ""}」`);
    });
  });

  if (spec.showTitle === true && spec.title) {
    textEl(W / 2, 48, spec.title, { size: 22, weight: "bold", anchor: "middle", color: INK });
    if (spec.subtitle) {
      textEl(W / 2, 72, spec.subtitle, { size: 13, anchor: "middle", color: MUTED });
    }
  }

  runChecks({ ...spec, type: "gantt", width: W, height: H });
})();
