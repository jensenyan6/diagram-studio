/* 总结图（summary）v4
 * layout: table（中心在左 + 三列表）| mindmap（思维导图）
 *
 * mindmap.orientation:
 *   "right"（默认）——中心在左，分支向右展开；每个分支一个色相，
 *                    子主题是纯文字标签，条目在右侧成列、超出自动断行。
 *   "both"         ——中心居中，分支左右展开；子主题用浅色卡片承载。
 *
 * 表格式与两种思维导图共用同一份 spec。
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
  function el(tag, attrs) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    svg.appendChild(e);
    return e;
  }
  function text(x, y, s, o) {
    o = o || {};
    const t = el("text", {
      x, y, fill: o.color || INK, "font-size": o.size || 14,
      "font-weight": o.weight || "normal", "text-anchor": o.anchor || "start",
    });
    t.textContent = s;
    return t;
  }
  const REG = { boxes: [], warns: [] };
  const warn = (m) => { if (!REG.warns.includes(m)) REG.warns.push(m); };
  const branches = (spec.branches || []).map((b) => ({ ...b }));
  if (!branches.length) throw new Error("summary 需要至少一个 branch");
  const M = spec.margin || 56;
  const mindmap = spec.layout === "mindmap";
  let W = 0;
  let H = 0;

  function box(x, y, w, h, o) {
    el("rect", {
      x, y, width: w, height: h, rx: o.rx == null ? 8 : o.rx,
      fill: o.fill, stroke: o.stroke, "stroke-width": o.width == null ? 1.2 : o.width,
    });
    REG.boxes.push({ x, y, w, h, kind: o.kind });
  }
  function curve(x1, y1, x2, y2, width, color) {
    const dx = (x2 - x1) * 0.55;
    el("path", {
      d: `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`,
      fill: "none", stroke: color || "#9AA7B4", "stroke-width": width == null ? 1.2 : width,
    });
  }
  function drawCenter(cx, cy, w, h) {
    box(cx, cy, w, h, { rx: 14, fill: "#DDEBF7", stroke: "#6f8fb5", kind: "center" });
    text(cx + w / 2, cy + h / 2 + 7, spec.center || "", {
      size: 20, weight: "bold", anchor: "middle",
    });
  }

  /* 按宽度断行：中文逐字、英文按词，标点/空格优先 */
  function wrapText(s, maxW, size, weight) {
    const raw = String(s == null ? "" : s).trim();
    if (!raw) return [""];
    const tokens = raw.match(/[A-Za-z0-9_.\/%+&-]+|\s+|./g) || [];
    const lines = [];
    let cur = "";
    const push = () => { if (cur.trim()) lines.push(cur.trim()); cur = ""; };
    for (const tk of tokens) {
      if (measure(cur + tk, size, weight) <= maxW) { cur += tk; continue; }
      if (cur.trim()) { push(); }
      if (measure(tk, size, weight) <= maxW) { cur = tk; continue; }
      for (const ch of tk) {
        if (measure(cur + ch, size, weight) <= maxW) cur += ch;
        else { push(); cur = ch; }
      }
    }
    push();
    return lines.length ? lines : [""];
  }

  if (!mindmap) {
    /* ---------- table 布局 ---------- */
    const TOP = (spec.showTitle === true && spec.title) ? 104 : M;
    const GAP_X = 80;
    const GAP_Y = 26;
    const TITLE_H = 38;
    const COL_GAP = 24;
    const ITEM_LH = 24;
    const BRANCH_PAD = 14;
    let maxBranchW = 0;
    branches.forEach((b) => {
      b.columns = b.columns || [];
      b.columns.forEach((c) => {
        c.items = c.items || [];
        let w = measure(c.title || "", 13, "bold");
        c.items.forEach((it) => { w = Math.max(w, measure(it, 13) + 8); });
        c.w = Math.max(150, Math.ceil(w) + 24);
      });
      const colsW = b.columns.reduce((a, c) => a + c.w, 0)
        + COL_GAP * Math.max(0, b.columns.length - 1);
      b.w = Math.max(measure(b.title || "", 15, "bold") + 40, colsW);
      maxBranchW = Math.max(maxBranchW, b.w);
    });
    branches.forEach((b) => {
      const colH = b.columns.length
        ? Math.max(...b.columns.map((c) => 28 + c.items.length * ITEM_LH)) : 0;
      b.h = TITLE_H + BRANCH_PAD + colH + BRANCH_PAD;
    });
    const stackH = branches.reduce((a, b) => a + b.h, 0) + GAP_Y * (branches.length - 1);
    const centerW = Math.max(160, Math.ceil(measure(spec.center || "", 20, "bold")) + 48);
    W = Math.ceil(M * 2 + centerW + GAP_X + maxBranchW);
    const footerH = spec.footer ? 30 : 0;
    H = Math.ceil(TOP + stackH + M + footerH);
    svg.setAttribute("width", W); svg.setAttribute("height", H);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    el("rect", { width: W, height: H, fill: "#fcfdfe" });

    const centerX = M;
    const centerH = Math.min(stackH, 220);
    const centerY = TOP + (stackH - centerH) / 2;
    const branchX = M + centerW + GAP_X;
    drawCenter(centerX, centerY, centerW, centerH);

    let y = TOP;
    branches.forEach((b) => {
      const sy = centerY + centerH / 2;
      const ty = y + TITLE_H / 2;
      el("path", {
        d: `M ${centerX + centerW} ${sy} C ${centerX + centerW + GAP_X * 0.45} ${sy}, ${branchX - GAP_X * 0.35} ${ty}, ${branchX} ${ty}`,
        fill: "none", stroke: "#9AA7B4", "stroke-width": 1.2,
      });
      box(branchX, y, b.w, TITLE_H, { rx: 8, fill: "#F2F6FA", stroke: INK, kind: "branch" });
      text(branchX + 14, y + TITLE_H / 2 + 5, b.title || "", { size: 15, weight: "bold" });
      let cx = branchX;
      const cy = y + TITLE_H + BRANCH_PAD;
      b.columns.forEach((c) => {
        text(cx, cy + 12, c.title || "", { size: 13, weight: "bold", color: MUTED });
        c.items.forEach((it, i) => text(cx, cy + 40 + i * ITEM_LH, it, { size: 13 }));
        cx += c.w + COL_GAP;
      });
      y += b.h + GAP_Y;
    });
  } else if (spec.orientation === "both") {
    /* ---------- mindmap：左右展开（卡片式） ---------- */
    const CENTER_H = 76;
    const BRANCH_H = 42;
    const GAP_CB = 76;      // 中心 → 一级分支
    const GAP_BC = 30;      // 一级分支 → 二级卡片
    const CHILD_W = 240;    // 二级卡片统一宽度
    const V_SIB = 14;       // 同一分支内卡片间距
    const V_BRANCH = 34;    // 一级分支块之间的间距
    const ITEM_LH = 20;
    const TOP = (spec.showTitle === true && spec.title) ? 110 : M;
    const footerH = spec.footer ? 30 : 0;

    const centerW = Math.max(180, Math.ceil(measure(spec.center || "", 20, "bold")) + 56);
    let branchW = 150;
    branches.forEach((b) => {
      branchW = Math.max(branchW, Math.ceil(measure(b.title || "", 14, "bold")) + 36);
    });

    // 预计算二级卡片：断行 → 行数 → 高度
    const textW = CHILD_W - 34;   // 左侧圆点 + 内边距
    branches.forEach((b) => {
      b.columns = b.columns || [];
      b.columns.forEach((c) => {
        c.items = c.items || [];
        c.lines = [];
        c.items.forEach((it) => {
          const ls = wrapText(it, textW, 12);
          if (ls.some((ln) => measure(ln, 12) > textW)) warn(`条目超宽：${it}`);
          ls.forEach((ln, i) => c.lines.push({ text: ln, first: i === 0 }));
        });
        c.h = Math.max(64, 42 + c.lines.length * ITEM_LH);
      });
      b.blockH = b.columns.reduce((a, c) => a + c.h, 0)
        + V_SIB * Math.max(0, b.columns.length - 1);
      b.h = BRANCH_H;
    });

    const sideH = (arr) => (arr.length
      ? arr.reduce((a, b) => a + b.blockH, 0) + V_BRANCH * (arr.length - 1) : 0);

    // 保持 1..n 顺序，选择总高最接近的切分点：左侧 1..k，右侧 k+1..n
    let split = 0;
    if (branches.length === 1) {
      split = 0;                       // 单个分支放右侧
    } else {
      let bestDiff = Infinity;
      for (let k = 1; k < branches.length; k++) {
        const d = Math.abs(sideH(branches.slice(0, k)) - sideH(branches.slice(k)));
        if (d < bestDiff) { bestDiff = d; split = k; }
      }
    }
    const leftBranches = branches.slice(0, split);
    const rightBranches = branches.slice(split);
    const leftH = sideH(leftBranches);
    const rightH = sideH(rightBranches);
    const bodyH = Math.max(leftH, rightH, CENTER_H);

    const sideW = CHILD_W + GAP_BC + branchW + GAP_CB;
    const leftW = leftBranches.length ? sideW : 0;
    const rightW = rightBranches.length ? sideW : 0;
    W = Math.ceil(M * 2 + leftW + centerW + rightW);
    H = Math.ceil(TOP + bodyH + M + footerH);
    svg.setAttribute("width", W); svg.setAttribute("height", H);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    el("rect", { width: W, height: H, fill: "#fcfdfe" });

    const centerX = M + leftW;
    const centerY = TOP + (bodyH - CENTER_H) / 2;
    const rightBranchX = centerX + centerW + GAP_CB;
    const leftBranchX = centerX - GAP_CB - branchW;
    const rightCardX = rightBranchX + branchW + GAP_BC;
    const leftCardX = leftBranchX - GAP_BC - CHILD_W;
    const centerMid = centerY + CENTER_H / 2;

    // 先画连线，再画框，线头被框盖住
    const drawCard = (c, x, y) => {
      box(x, y, CHILD_W, c.h, { rx: 8, fill: "#FCFDFE", stroke: "#C9D2DC", width: 1, kind: "card" });
      text(x + 14, y + 22, c.title || "", {
        size: 12.5, weight: "bold", color: "#45566A",
      });
      el("line", {
        x1: x + 12, y1: y + 30, x2: x + CHILD_W - 12, y2: y + 30,
        stroke: "#E4E9EF", "stroke-width": 1,
      });
      let by = y + 50;
      c.lines.forEach((ln) => {
        if (ln.first) el("circle", { cx: x + 19, cy: by - 4, r: 2, fill: "#9AA7B4" });
        text(x + 28, by, ln.text, { size: 12, color: "#3A4654" });
        by += ITEM_LH;
      });
    };

    let ly = TOP + (bodyH - leftH) / 2;
    let ry = TOP + (bodyH - rightH) / 2;

    leftBranches.forEach((b) => {
      const blockY = ly;
      ly += b.blockH + V_BRANCH;
      const by = blockY + b.blockH / 2 - BRANCH_H / 2;
      const bMid = blockY + b.blockH / 2;
      curve(centerX, centerMid, leftBranchX + branchW, bMid, 1.4);
      let cy = blockY;
      b.columns.forEach((c) => {
        curve(leftBranchX, bMid, leftCardX + CHILD_W, cy + c.h / 2);
        drawCard(c, leftCardX, cy);
        cy += c.h + V_SIB;
      });
      box(leftBranchX, by, branchW, BRANCH_H, {
        rx: 10, fill: "#F2F6FA", stroke: "#7C8FA6", width: 1.2, kind: "branch",
      });
      text(leftBranchX + branchW / 2, by + BRANCH_H / 2 + 5, b.title || "", {
        size: 14, weight: "bold", anchor: "middle",
      });
    });

    rightBranches.forEach((b) => {
      const blockY = ry;
      ry += b.blockH + V_BRANCH;
      const by = blockY + b.blockH / 2 - BRANCH_H / 2;
      const bMid = blockY + b.blockH / 2;
      curve(centerX + centerW, centerMid, rightBranchX, bMid, 1.4);
      let cy = blockY;
      b.columns.forEach((c) => {
        curve(rightBranchX + branchW, bMid, rightCardX, cy + c.h / 2);
        drawCard(c, rightCardX, cy);
        cy += c.h + V_SIB;
      });
      box(rightBranchX, by, branchW, BRANCH_H, {
        rx: 10, fill: "#F2F6FA", stroke: "#7C8FA6", width: 1.2, kind: "branch",
      });
      text(rightBranchX + branchW / 2, by + BRANCH_H / 2 + 5, b.title || "", {
        size: 14, weight: "bold", anchor: "middle",
      });
    });

    drawCenter(centerX, centerY, centerW, CENTER_H);
  } else {
    /* ---------- mindmap：单侧彩色树（参考思维导图） ---------- */
    const PALETTE = ["#C0504D", "#D9822B", "#8E6BAE", "#5B9B5B", "#4A7FB5", "#3E8E8E", "#B05A8C"];
    const CENTER_H = 54;
    const BRANCH_H = 40;
    const GAP_CB = 140;      // 中心 → 一级分支
    const GAP_BS = 58;       // 一级分支 → 子主题标签列
    const V_ROW = 14;        // 子主题之间
    const V_BRANCH = 50;     // 一级分支之间
    const ITEM_LH = 20;
    const ITEM_W = 236;      // 条目可用宽度（超出断行）
    const TOP = (spec.showTitle === true && spec.title) ? 110 : M;
    const footerH = spec.footer ? 30 : 0;

    const centerW = Math.max(150, Math.ceil(measure(spec.center || "", 18, "bold")) + 36);
    let labelW = 0;
    let branchW = 120;
    let itemMaxW = 0;

    branches.forEach((b, i) => {
      b.color = b.color || PALETTE[i % PALETTE.length];
      branchW = Math.max(branchW, Math.ceil(measure(b.title || "", 15, "bold")) + 28);
      b.columns = b.columns || [];
      b.columns.forEach((c) => {
        c.items = c.items || [];
        c.lines = [];
        c.items.forEach((it) => {
          const ls = wrapText(it, ITEM_W, 12.5);
          if (ls.some((ln) => measure(ln, 12.5) > ITEM_W)) warn(`条目超宽：${it}`);
          ls.forEach((ln, k) => c.lines.push({ text: ln, first: k === 0 }));
        });
        c.h = Math.max(30, c.lines.length * ITEM_LH + 6);
        labelW = Math.max(labelW, measure(c.title || "", 13, "bold"));
      });
      b.blockH = b.columns.reduce((a, c) => a + c.h, 0)
        + V_ROW * Math.max(0, b.columns.length - 1);
    });
    labelW = Math.ceil(labelW) + 12;
    branches.forEach((b) => b.columns.forEach((c) => c.lines.forEach((ln) => {
      itemMaxW = Math.max(itemMaxW, measure(ln.text, 12.5));
    })));

    const bodyH = branches.reduce((a, b) => a + b.blockH, 0)
      + V_BRANCH * Math.max(0, branches.length - 1);
    const centerMidY = TOP + bodyH / 2;

    const branchX = M + centerW + GAP_CB;
    const labelX = branchX + branchW + GAP_BS;
    const itemsX = labelX + labelW + 22;
    W = Math.ceil(itemsX + Math.max(80, Math.ceil(itemMaxW)) + M + 6);
    H = Math.ceil(TOP + bodyH + M + footerH);
    svg.setAttribute("width", W); svg.setAttribute("height", H);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    el("rect", { width: W, height: H, fill: "#fcfdfe" });

    let y = TOP;
    const nBranch = branches.length;
    branches.forEach((b, bi) => {
      const blockY = y;
      y += b.blockH + V_BRANCH;
      const bMid = blockY + b.blockH / 2;
      const by = bMid - BRANCH_H / 2;

      // 中心 → 一级分支（粗、彩色）；起点沿中心右缘错开，fan 更清晰
      const startY = nBranch > 1
        ? centerMidY + (bi - (nBranch - 1) / 2) * Math.min(8, 40 / (nBranch - 1))
        : centerMidY;
      curve(M + centerW, startY, branchX, bMid, 2.4, b.color);

      // 分支 → 子主题标签（细、同色）；条目在标签右侧
      let ry = blockY;
      b.columns.forEach((c) => {
        const rowMid = ry + c.h / 2;
        curve(branchX + branchW, bMid, labelX, rowMid, 1.3, b.color);
        text(labelX, rowMid + 5, c.title || "", { size: 13, weight: "bold", color: INK });
        let iy = ry + (c.h - c.lines.length * ITEM_LH) / 2 + 14;
        c.lines.forEach((ln) => {
          if (ln.first) {
            el("circle", {
              cx: itemsX - 10, cy: iy - 4, r: 1.8,
              fill: b.color, opacity: 0.6,
            });
          }
          text(itemsX, iy, ln.text, { size: 12.5, color: "#3A4654" });
          iy += ITEM_LH;
        });
        ry += c.h + V_ROW;
      });

      box(branchX, by, branchW, BRANCH_H, {
        rx: 6, fill: "#FFFFFF", stroke: b.color, width: 1.6, kind: "branch",
      });
      text(branchX + branchW / 2, by + BRANCH_H / 2 + 5, b.title || "", {
        size: 15, weight: "bold", anchor: "middle", color: b.color,
      });
    });

    box(M, centerMidY - CENTER_H / 2, centerW, CENTER_H, {
      rx: 6, fill: "#FFFFFF", stroke: "#2f2f2f", width: 1.4, kind: "center",
    });
    text(M + centerW / 2, centerMidY + 6, spec.center || "", {
      size: 18, weight: "bold", anchor: "middle",
    });
  }

  if (spec.showTitle === true && spec.title) {
    if (mindmap) {
      text(W / 2, 46, spec.title, { size: 24, weight: "bold", anchor: "middle" });
      if (spec.subtitle) {
        text(W / 2, 72, spec.subtitle, { size: 13, color: MUTED, anchor: "middle" });
      }
    } else {
      text(M, spec.titleY || 34, spec.title, { size: 24, weight: "bold" });
      if (spec.subtitle) text(M, (spec.titleY || 34) + 28, spec.subtitle, { size: 13, color: MUTED });
    }
  }
  if (spec.footer) text(M, H - 18, spec.footer, { size: 13, color: MUTED });

  /* ---------- 自检：越界 / 元素重叠 ---------- */
  const out = [];
  REG.boxes.forEach((b) => {
    if (b.x < 0 || b.y < 0 || b.x + b.w > W || b.y + b.h > H) out.push("有元素超出画布");
  });
  for (let i = 0; i < REG.boxes.length; i++) {
    for (let j = i + 1; j < REG.boxes.length; j++) {
      const a = REG.boxes[i];
      const b = REG.boxes[j];
      if (a.x + 2 < b.x + b.w && b.x + 2 < a.x + a.w
          && a.y + 2 < b.y + b.h && b.y + 2 < a.y + a.h) {
        out.push(`元素重叠：${a.kind || "框"} 与 ${b.kind || "框"}`);
      }
    }
  }
  const frameEl = document.querySelector('.frame');
  const outer = frameEl ? fitLegacyFrame(frameEl) : null;
  const report = {
    warnings: REG.warns.concat([...new Set(out)]),
    outer,
    stats: {
      nodes: REG.boxes.length,
      arrows: mindmap
        ? branches.length + branches.reduce((a, b) => a + (b.columns || []).length, 0)
        : branches.length,
      canvas: [W, H],
    },
  };
  const s = document.createElement("script");
  s.type = "application/json";
  s.id = "lint";
  s.textContent = JSON.stringify(report).replace(/</g, "\\u003c");
  document.body.appendChild(s);
})();
