/* 层带架构图（bands）— 手绘皮肤
 * ---------------------------------------------------------------
 * 与 标准渲染器的 bands 共用同一份 spec 与布局规则：
 * 横向层带 + 层名块 + 层内模块/分组 + 跨层竖条 + 左右侧栏。
 * 只换皮肤：rough.js 手绘线条、浅色语义底。
 */
(function () {
  const spec = JSON.parse(document.getElementById("spec").textContent);
  // 图下不输出任何说明 / 图例 / 署名；确需时显式写 "showBottomNotes": true
  if (spec.showBottomNotes !== true) {
    delete spec.footer; delete spec.legend; delete spec.credit;
  }
  const fillsOn = spec.fills !== false;
  const M = spec.margin || 56;
  const GAP = spec.gap == null ? 26 : spec.gap;
  const CPAD = 16;
  const ITEM_H = 52;
  const IGAP = 12;
  const RAIL_W = spec.railWidth || 44;
  const RAIL_GAP = 12;
  const SIDE_GAP = 20;
  const vertical = spec.labelOrientation === "vertical";
  const INK = "#2f2f2f";

  const lanes = (spec.lanes || []).map((l) => ({ ...l }));
  if (!lanes.length) throw new Error("bands 需要至少一个 lane");
  const rails = spec.rails || [];
  const sides = spec.sides || [];

  const itemLabel = (it) => (typeof it === "string" ? it : (it.label || ""));
  const itemShape = (it) => (typeof it === "string" ? "box" : (it.shape || "box"));
  const gridW = (cols) => cols * itemW + (cols - 1) * IGAP;

  /* ---------- 尺寸 ---------- */
  let itemW = 120;
  lanes.forEach((l) => {
    const list = [];
    if (l.groups) l.groups.forEach((g) => { g.items = g.items || []; list.push(...g.items); });
    else { l.items = l.items || []; list.push(...l.items); }
    list.forEach((it) => {
      itemW = Math.max(itemW, measure(itemLabel(it), { size: 14, weight: "bold" }) + 36);
    });
  });
  itemW = Math.round(itemW);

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

  sides.forEach((s) => {
    s.items = s.items || [];
    let w = measure(s.title || "", { size: 15, weight: "bold" });
    s.items.forEach((it) => { w = Math.max(w, measure(itemLabel(it), { size: 14, weight: "bold" }) + 32); });
    s.w = Math.max(132, Math.round(w) + 24);
  });
  const leftSides = sides.filter((s) => (s.side || "left") === "left");
  const rightSides = sides.filter((s) => s.side === "right");
  const leftW = leftSides.reduce((a, s) => a + s.w + SIDE_GAP, 0);
  const rightW = rightSides.reduce((a, s) => a + s.w + SIDE_GAP, 0);
  const railsW = rails.length ? rails.length * RAIL_W + rails.length * RAIL_GAP : 0;
  const W = Math.ceil(M * 2 + leftW + labelW + 12 + laneBlockW + railsW + rightW + 12);

  const TOP = (spec.showTitle === true && spec.title) ? 100 : M;
  let y = TOP;
  lanes.forEach((l) => { l.y = y; y += l.h + GAP; });
  const lanesBottom = y - GAP;
  const legendH = spec.legend ? 34 : 0;
  const footerH = spec.footer ? 30 : 0;
  const H = Math.ceil(lanesBottom + M + legendH + footerH);

  canvas.setAttribute("width", W);
  canvas.setAttribute("height", H);
  canvas.setAttribute("viewBox", `0 0 ${W} ${H}`);

  let seed = 3;
  function box(x, yy, w, h, o) {
    canvas.appendChild(rc.rectangle(x, yy, w, h, {
      stroke: o.stroke, strokeWidth: o.width == null ? 1.3 : o.width,
      fill: o.fill || "none", fillStyle: "solid",
      roughness: o.roughness == null ? 0.7 : o.roughness,
      seed: seed++,
    }));
  }
  function labelAt(x, yy, s, o) {
    textEl(x, yy, s, {
      size: o.size || 14, weight: o.weight || "bold",
      anchor: o.anchor || "middle", color: o.color || INK,
      rotate: o.rotate || 0,
    });
  }

  /* ---------- 侧栏 ---------- */
  let cursorX = M;
  function drawSide(s, x) {
    const itemH = 48;
    const stackH = s.items.length * itemH + Math.max(0, s.items.length - 1) * IGAP;
    const totalH = Math.max(stackH + 56, 132);
    const y0 = lanes[0].y + (lanesBottom - lanes[0].y - totalH) / 2;
    box(x, y0, s.w, totalH, {
      stroke: "#8fa3b8", width: 1.1,
      fill: fillsOn ? (s.color || "#f2f5f9") : "none",
    });
    labelAt(x + s.w / 2, y0 + 28, s.title || "", { size: 14 });
    recordGroup(x, y0, s.w, totalH, `侧栏「${s.title || ""}」`);
    let iy = y0 + 46;
    s.items.forEach((it) => {
      const label = itemLabel(it);
      box(x + 12, iy, s.w - 24, itemH, {
        stroke: INK, width: 1.3, fill: fillsOn ? "#ffffff" : "none",
      });
      labelAt(x + s.w / 2, iy + itemH / 2 + 5, label, { size: 13 });
      recordNode(x + 12, iy, s.w - 24, itemH, `侧栏模块「${label}」`);
      iy += itemH + IGAP;
    });
  }
  leftSides.forEach((s) => { drawSide(s, cursorX); cursorX += s.w + SIDE_GAP; });

  const labelX = cursorX;
  const contentX = labelX + labelW + 12;

  /* ---------- 层内模块 ---------- */
  function drawItem(it, bx, by) {
    const label = itemLabel(it);
    const shape = itemShape(it);
    const cx = bx + itemW / 2;
    if (shape === "store") {
      const ry = 8;
      canvas.appendChild(rc.path(
        `M ${bx},${by + ry} V ${by + ITEM_H - ry} A ${itemW / 2},${ry} 0 0 0 ${bx + itemW},${by + ITEM_H - ry} V ${by + ry}`,
        { stroke: INK, strokeWidth: 1.3, fill: fillsOn ? "#ffffff" : "none", fillStyle: "solid", roughness: 0.6, seed: seed++ },
      ));
      canvas.appendChild(rc.ellipse(cx, by + ry, itemW, ry * 2, {
        stroke: INK, strokeWidth: 1.3, fill: fillsOn ? "#ffffff" : "none", fillStyle: "solid", roughness: 0.6, seed: seed++,
      }));
    } else if (shape === "oval") {
      canvas.appendChild(rc.ellipse(cx, by + ITEM_H / 2, itemW, ITEM_H, {
        stroke: INK, strokeWidth: 1.3, fill: fillsOn ? "#ffffff" : "none", fillStyle: "solid", roughness: 0.6, seed: seed++,
      }));
    } else if (shape === "round") {
      canvas.appendChild(rc.path(
        `M ${bx + 16},${by} H ${bx + itemW - 16} A 16,16 0 0 1 ${bx + itemW - 16},${by + ITEM_H} H ${bx + 16} A 16,16 0 0 1 ${bx + 16},${by}`,
        { stroke: INK, strokeWidth: 1.3, fill: fillsOn ? "#ffffff" : "none", fillStyle: "solid", roughness: 0.6, seed: seed++ },
      ));
    } else {
      box(bx, by, itemW, ITEM_H, { stroke: INK, width: 1.3, fill: fillsOn ? "#ffffff" : "none" });
    }
    labelAt(cx, by + ITEM_H / 2 + 5, label, { size: 14 });
    recordNode(bx, by, itemW, ITEM_H, `模块「${label}」`);
  }

  lanes.forEach((l) => {
    const color = l.color || "#eef2f7";
    box(labelX, l.y, labelW, l.h, { stroke: "#9aa7b4", width: 1.1, fill: fillsOn ? color : "none" });
    box(contentX, l.y, laneBlockW, l.h, { stroke: "#c3ccd8", width: 1, fill: fillsOn ? "#f7f9fc" : "none" });
    labelAt(labelX + labelW / 2, l.y + l.h / 2 + 6, l.title, {
      size: 16, rotate: vertical ? -90 : 0,
    });
    recordGroup(contentX, l.y, laneBlockW, l.h, `层「${l.title}」`);

    const laneGridW = l.groups
      ? Math.max(...l.groups.map((g) => gridW(g.cols)))
      : gridW(l.cols);
    const startX = contentX + (laneBlockW - laneGridW) / 2;
    let cy = l.y + CPAD;
    if (l.groups) {
      l.groups.forEach((g) => {
        // 每组按自己的网格宽度在层内居中
        const gx = contentX + (laneBlockW - gridW(g.cols)) / 2;
        if (g.title) {
          labelAt(gx + gridW(g.cols) / 2, cy + 18, g.title, {
            size: 13, color: "#5b6470",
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

  /* ---------- 跨层竖条 ---------- */
  rails.forEach((r, ri) => {
    const a = lanes[r.from];
    const b = lanes[r.to == null ? r.from : r.to];
    if (!a || !b) return;
    const rx = contentX + laneBlockW + RAIL_GAP + ri * (RAIL_W + RAIL_GAP);
    const ry = a.y;
    const rh = b.y + b.h - a.y;
    box(rx, ry, RAIL_W, rh, {
      stroke: "#9aa7b4", width: 1.1,
      fill: fillsOn ? (r.color || "#f3d4c0") : "none",
    });
    labelAt(rx + RAIL_W / 2 + 5, ry + rh / 2, r.title, { size: 14, rotate: -90 });
    recordNode(rx, ry, RAIL_W, rh, `竖条「${r.title}」`);
  });

  /* ---------- 右侧栏 ---------- */
  let rx = contentX + laneBlockW + railsW + SIDE_GAP;
  rightSides.forEach((s) => { drawSide(s, rx); rx += s.w + SIDE_GAP; });

  /* ---------- 层间箭头（默认不画） ----------
   * 分层表达组成，不默认表达流向。只有确实要表达跨层调用 / 依赖方向时，
   * 才用 spec.layerArrows = "down" | "up"。 */
  const arrowDir = spec.layerArrows === true ? "down"
    : (spec.layerArrows === "down" || spec.layerArrows === "up" ? spec.layerArrows : null);
  if (arrowDir) {
    for (let i = 0; i < lanes.length - 1; i++) {
      const a = lanes[i];
      const b = lanes[i + 1];
      const cx = contentX + laneBlockW / 2;
      const top = a.y + a.h + 4;
      const bottom = b.y - 4;
      if (bottom - top < 12) continue;
      const down = arrowDir === "down";
      const y1 = down ? top : bottom;
      const y2 = down ? bottom : top;
      const base = down ? y2 - 7 : y2 + 7;
      canvas.appendChild(rc.line(cx, y1, cx, base, {
        stroke: "#7d8ba1", strokeWidth: 1.3, roughness: 0.4, seed: seed++,
      }));
      recordArrow([[cx, y1], [cx, y2]], "层间箭头");
      for (const d of [Math.PI / 7, -Math.PI / 7]) {
        const t = (down ? Math.PI / 2 : -Math.PI / 2) + d;
        canvas.appendChild(rc.line(
          cx, y2, cx - 11 * Math.cos(t), y2 - 11 * Math.sin(t),
          { stroke: "#7d8ba1", strokeWidth: 1.2, roughness: 0.4, seed: seed++ },
        ));
      }
    }
  }

  /* ---------- 标题 / 图例 / 脚注 ---------- */
  if (spec.showTitle === true && spec.title) {
    textEl(M, spec.titleY || 30, spec.title, { size: 24, weight: "bold" });
    if (spec.subtitle) textEl(M, (spec.titleY || 30) + 26, spec.subtitle, { size: 13, color: "#5b6470" });
  }
  if (spec.legend) textEl(M, H - footerH - 16, spec.legend, { size: 12, color: "#5b6470" });
  if (spec.footer) textEl(M, H - 18, spec.footer, { size: 13, color: "#5b6470" });

  runChecks({ ...spec, width: W, height: H });
})();
