/* 手绘渲染器：读取页面里的 <script id="spec"> JSON，
 * 输出手绘风格的架构图 / 流程图。布局是确定性的，不依赖网络。
 */

const SPEC = JSON.parse(document.getElementById("spec").textContent);
// 图下不输出任何说明 / 图例 / 署名；确需时显式写 "showBottomNotes": true
if (SPEC.showBottomNotes !== true) {
  delete SPEC.footer; delete SPEC.legend; delete SPEC.credit;
}

function fillsOn(spec) {
  return spec.fills !== false;
}

function fillFor(spec, color) {
  return fillsOn(spec) ? tint(color) : "none";
}

function renderArchitecture(spec) {
  const W = spec.width || 1440;
  const core = spec.core || {};
  const coreX = spec.coreX || 500;
  const coreY = spec.coreY || 220;
  const coreW = spec.coreW || 300;
  const coreH = spec.coreH || 320;
  const toolX = spec.toolX || 96;
  const toolW = spec.toolW || 252;
  const toolH = 72;
  const tools = (spec.tools || []).map((t) => (typeof t === "string" ? { label: t } : t));

  // 工具层
  if (tools.length) {
    const groupX = spec.toolGroupX || 72;
    const groupY = spec.toolGroupY || 160;
    const groupW = spec.toolGroupW || 300;
    const groupH = spec.toolGroupH || (coreH + 120);
    box(groupX, groupY, groupW, groupH, {
      color: C.group, width: 1.2, dash: [7, 6],
      fill: fillFor(spec, C.group), group: true, where: "工具层分组",
    });
    textEl(groupX + 20, groupY + 30, spec.toolsLabel || "工具层（四选一）", {
      size: 15, weight: "bold",
    });
    const step = tools.length > 1 ? (coreH - 52) / (tools.length - 1) : 0;
    tools.forEach((t, i) => {
      const y = coreY - 20 + i * step;
      const kind = t.kind || "entry";
      const color = kindColor(kind);
      box(toolX, y, toolW, toolH, {
        color, width: kindWidth(kind), fill: fillFor(spec, color),
        label: t.label || t.title || "", size: 18,
        where: `工具「${t.label || t.title || ""}」`,
      });
      arrow(toolX + toolW + 2, y + toolH / 2, coreX - 8, y + toolH / 2,
        { color: C.link, width: 1.7, seed: 10 + i });
    });
    note(groupX, groupY + groupH + 34,
      spec.toolsNote || "只做两件事：读文件 / 跑命令", { size: 13 });
  }

  // 核心入口
  const coreKind = core.kind || "core";
  const coreColor = kindColor(coreKind);
  box(coreX, coreY, coreW, coreH, {
    color: coreColor, width: kindWidth(coreKind), fill: fillFor(spec, coreColor),
    where: "核心入口",
  });
  const cx = coreX + coreW / 2;
  textEl(cx, coreY + 62, core.title || "任务 CLI", {
    size: 28, weight: "bold", anchor: "middle", font: MONO,
  });
  if (core.subtitle) {
    textEl(cx, coreY + 86, core.subtitle, {
      size: 13, anchor: "middle", color: C.muted,
    });
  }
  const items = core.items || [];
  const itemStep = items.length <= 4 ? 34
    : Math.min(30, (coreH - 160) / Math.max(1, items.length - 1));
  items.forEach((s, i) => {
    textEl(cx, coreY + 138 + i * itemStep, s, { size: 16, anchor: "middle" });
  });

  // 存储层
  if (spec.store) {
    const st = spec.store;
    const storeX = spec.storeX || 900;
    const groupW = spec.storeW || (W - storeX - 72);
    const items2 = st.items || [];
    const itemH = 58;
    const itemStep2 = 72;
    const groupH = st.height || (244 + Math.max(0, items2.length - 1) * itemStep2
      + itemH + 22 - 160);
    box(storeX, 160, groupW, groupH, {
      color: C.group, width: 1.2, dash: [7, 6],
      fill: fillFor(spec, C.group), group: true, where: "存储分组",
    });
    textEl(storeX + 20, 194, st.title || "工作目录/", {
      size: 24, weight: "bold", font: MONO,
    });
    if (st.subtitle) {
      textEl(storeX + 20, 218, st.subtitle, { size: 12.5, color: C.muted });
    }
    items2.forEach((raw, i) => {
      const item = typeof raw === "string" ? { label: raw } : raw;
      const kind = item.kind || "svc";
      const color = kindColor(kind);
      box(storeX + 24, 244 + i * itemStep2, groupW - 48, itemH, {
        color, width: kindWidth(kind), fill: fillFor(spec, color),
        label: item.label || "", sub: item.sub || "",
        size: 16, subSize: 12, mono: true,
        where: `存储「${item.label || ""}」`,
      });
    });

    // 核心与存储之间的读写
    const midX = (coreX + coreW + storeX) / 2;
    arrow(coreX + coreW, coreY + 110, storeX - 8, coreY + 110,
      { color: C.link, width: 1.8 });
    arrow(storeX - 8, coreY + 150, coreX + coreW, coreY + 150,
      { color: C.link, width: 1.8, seed: 11 });
    textEl(midX, coreY + 95, spec.storeWriteLabel || "写状态 / 产物",
      { size: 12, anchor: "middle", color: C.muted });
    textEl(midX, coreY + 175, spec.storeReadLabel || "读上下文 / 证据",
      { size: 12, anchor: "middle", color: C.muted });
  }

  // 门禁
  if (spec.gates) {
    const g = spec.gates;
    const gatesX = spec.gatesX || coreX;
    const gatesY = spec.gatesY || (coreY + coreH + 70);
    const gatesW = spec.gatesW || (W - gatesX - 72);
    const gatesH = spec.gatesH || 200;
    box(gatesX, gatesY, gatesW, gatesH, {
      color: C.group, width: 1.2, dash: [7, 6],
      fill: fillFor(spec, C.group), group: true, where: "门禁分组",
    });
    textEl(gatesX + 20, gatesY + 36,
      g.title || "门禁脚本 · 脚本 + 配置，不是提示词",
      { size: 18, weight: "bold" });

    arrow(coreX + coreW / 2, coreY + coreH, coreX + coreW / 2, gatesY - 8,
      { color: C.link, width: 1.8 });
    textEl(coreX + coreW / 2 + 16, gatesY - 34, "执行",
      { size: 12.5, color: C.muted });

    const list = g.items || [];
    const gap = 18;
    const innerX = gatesX + 24;
    const innerW = gatesW - 48;
    const boxW = (innerW - gap * Math.max(0, list.length - 1)) / Math.max(1, list.length);
    list.forEach((raw, i) => {
      const item = typeof raw === "string" ? { label: raw } : raw;
      const kind = item.kind || "dec";
      const color = kindColor(kind);
      box(innerX + i * (boxW + gap), gatesY + 66, boxW, 92, {
        color, width: kindWidth(kind), fill: fillFor(spec, color),
        label: item.label || "", sub: item.sub || "",
        size: 17, subSize: 11.5, mono: true,
        where: `门禁「${item.label || ""}」`,
      });
    });
  }

  footer(spec);
}

function renderFlow(spec) {
  const W = spec.width || 1440;
  const M = spec.margin || 72;
  const stages = spec.stages || [];
  const columns = spec.columns || 6;
  const row1 = stages.slice(0, columns);
  const row2 = stages.slice(columns);
  if (row2.length + 1 > columns - 1) {
    throw new Error(
      `flow 布局放不下：stages=${stages.length}, columns=${columns}。`
      + "请增大 columns（例如 stages 数量的一半加 1）或拆成两张图。");
  }

  const gap = spec.gap || 38;
  const fitW = (W - 2 * M - (columns - 1) * gap) / columns;
  const row1Y = spec.row1Y || 180;
  const row2Y = spec.row2Y || 430;
  const boxH = spec.boxHeight || 78;
  const minH = spec.boxMinHeight || 64;
  const BADGE_INSET = 12;   // 左上角「1 · id」编号占用的高度

  // 每个阶段按自己的文字量尺：标题、副标题、编号取最宽的那个，再加内边距。
  // 短标签不再被 196 的固定宽硬撑，长标签也不会画到框外。
  function stageSize(stage, number) {
    const title = stage.title || stage.id || "";
    const sub = stage.sub || "";
    const label = stage.label || (number ? `${number} · ${stage.id || ""}` : (stage.id || ""));
    const titleFont = { size: 17, weight: "bold" };
    const subFont = { size: 11.5 };
    const textW = Math.max(
      measure(title, titleFont),
      sub ? measure(sub, subFont) : 0,
      measure(label, { size: 10.5, font: MONO }) + 20,
    );
    let w = textW + 2 * BOX_PAD + 8;
    if (spec.boxWidth) w = Math.max(w, spec.boxWidth);   // 显式给了就当下限
    w = Math.round(Math.max(96, Math.min(w, fitW)));
    // 到宽度上限就折行：行数决定框高，长文字不会再撑破框
    const avail = w - 2 * BOX_PAD;
    const n1 = wrapText(title, avail, titleFont).length;
    const n2 = sub ? wrapText(sub, avail, subFont).length : 0;
    const need = n1 * 17 * TEXT_LH
      + (n2 ? BLOCK_GAP + n2 * 11.5 * SUB_LH : 0) + 20 + BADGE_INSET;
    const base = sub ? boxH : Math.max(minH, 64);
    return { w, h: Math.max(base, Math.ceil(need)) };
  }

  const sizes1 = row1.map((st, i) => stageSize(st, i + 1));
  const sizes2 = row2.map((st, i) => stageSize(st, columns + i + 1));
  const row1H = Math.max(minH, ...sizes1.map((s) => s.h));
  const row2H = Math.max(minH, ...sizes2.map((s) => s.h));

  // 两行整体在画布里居中；第一行左→右，第二行右→左，右缘对齐第一行末尾。
  const sum1 = sizes1.reduce((a, s) => a + s.w, 0) + gap * Math.max(0, row1.length - 1);
  const sum2 = sizes2.reduce((a, s) => a + s.w, 0) + gap * Math.max(0, row2.length - 1);
  const x0 = M + Math.max(0, (W - 2 * M - Math.max(sum1, sum2)) / 2);

  const pos1 = [];
  let cursor = x0;
  row1.forEach((st, i) => {
    const s = sizes1[i];
    pos1.push({ x: cursor, y: row1Y + (row1H - s.h) / 2, w: s.w, h: s.h });
    cursor += s.w + gap;
  });
  const row1Right = pos1.length ? pos1[pos1.length - 1].x + pos1[pos1.length - 1].w : x0;
  const pos2 = [];
  cursor = row1Right;
  row2.forEach((st, i) => {
    const s = sizes2[i];
    cursor -= s.w;
    pos2.push({ x: cursor, y: row2Y + (row2H - s.h) / 2, w: s.w, h: s.h });
    cursor -= gap;
  });
  // 第二行比第一行宽时整体右移，保住左边距
  if (pos2.length) {
    const leftMost = Math.min(...pos2.map((p) => p.x));
    if (leftMost < M) pos2.forEach((p) => { p.x += M - leftMost; });
  }

  /* 画布高度按内容收：行、门禁标签、失败回路、级别说明取最靠下的那个 */
  const fail = spec.failure
    ? (typeof spec.failure === "string" ? {} : spec.failure)
    : null;
  const failBottom = fail ? (fail.y || 640) + (fail.h || 78) : 0;
  const levelsBottom = (spec.levels && spec.levels.length)
    ? (spec.levelsY || 650) + 28 + spec.levels.length * 24 : 0;
  const contentBottom = Math.max(row2Y + row2H + 46, failBottom, levelsBottom);
  if (spec.footer || spec.legend) {
    if (!spec.legendY) spec.legendY = contentBottom + 24;
    if (!spec.footerY) spec.footerY = spec.legendY + 30;
  }
  if (spec.credit) {
    if (spec.creditY == null) {
      spec.creditY = (spec.footer ? spec.footerY : spec.legendY) + 26;
    } else if (spec.footer && Math.abs(spec.creditY - spec.footerY) < 18) {
      spec.creditY = spec.footerY + 26;
    }
  }
  if (!spec.height) {
    spec.height = Math.max(
      spec.footer ? spec.footerY + 34
        : (spec.legend ? spec.legendY + 26 : contentBottom + 30),
      spec.credit ? spec.creditY + 18 : 0,
      380,
    );
    svg.setAttribute("height", spec.height);
    svg.setAttribute("viewBox", `0 0 ${W} ${spec.height}`);
  }

  const stageColor = (stage) => kindColor(stage.kind || "svc");
  const stageWidth = (stage) => kindWidth(stage.kind || "svc");
  const stageFill = (stage) => fillFor(spec, stageColor(stage));

  function drawStage(stage, p, number) {
    box(p.x, p.y, p.w, p.h, {
      color: stageColor(stage), width: stageWidth(stage), fill: stageFill(stage),
      label: stage.title || stage.id || "", sub: stage.sub || "",
      size: 17, subSize: 11.5, wrap: true, topInset: BADGE_INSET,
      where: `阶段 ${number}「${stage.title || stage.id || ""}」`,
    });
    const label = stage.label || (number ? `${number} · ${stage.id || ""}` : (stage.id || ""));
    if (label) {
      textEl(p.x + 8, p.y + 16, label, { size: 10.5, color: C.muted, font: MONO });
    }
  }

  row1.forEach((stage, i) => drawStage(stage, pos1[i], i + 1));
  row2.forEach((stage, i) => drawStage(stage, pos2[i], columns + i + 1));

  // 第一行
  for (let i = 0; i < pos1.length - 1; i++) {
    const a = pos1[i];
    const b = pos1[i + 1];
    arrow(a.x + a.w + 1, row1Y + row1H / 2,
      b.x - 1, row1Y + row1H / 2,
      { color: C.link, width: 1.8, seed: 20 + i });
  }
  // 第一行最后一个 -> 第二行第一个
  if (pos1.length && pos2.length) {
    const a = pos1[pos1.length - 1];
    const b = pos2[0];
    const ax = a.x + a.w / 2;
    const bx = b.x + b.w / 2;
    if (Math.abs(ax - bx) < 12) {
      // 两行基本对齐时直接竖下，省掉一个看不出来的小折角
      arrow(ax, row1Y + row1H + 3, ax, row2Y - 3,
        { color: C.link, width: 1.8 });
    } else {
      elbowArrow(ax, row1Y + row1H + 3, bx, row2Y - 3,
        (row1Y + row1H + row2Y) / 2,
        { color: C.link, width: 1.8 });
    }
  }
  // 第二行从右到左
  for (let i = 0; i < pos2.length - 1; i++) {
    const right = pos2[i];
    const left = pos2[i + 1];
    arrow(right.x - 1, row2Y + row2H / 2,
      left.x + left.w + 1, row2Y + row2H / 2,
      { color: C.link, width: 1.8, seed: 30 + i });
  }

  // done 终态
  let doneStage = null;
  if (spec.done !== false && spec.done) {
    const d = typeof spec.done === "string" ? { title: spec.done } : spec.done;
    doneStage = {
      id: "done", title: d.title || "完成验收", sub: d.sub || "",
      kind: d.kind || "ok",
    };
    const dTitleFont = { size: 17, weight: "bold", font: MONO };
    const dSubFont = { size: 11, font: MONO };
    const titleW = measure(doneStage.title, dTitleFont);
    const subW = doneStage.sub ? measure(doneStage.sub, dSubFont) : 0;
    let doneW = Math.round(Math.max(96, Math.max(titleW, subW) + 2 * BOX_PAD + 8));
    doneW = Math.min(doneW, fitW);
    const dAvail = doneW - 2 * BOX_PAD;
    const dn1 = wrapText(doneStage.title, dAvail, dTitleFont).length;
    const dn2 = doneStage.sub ? wrapText(doneStage.sub, dAvail, dSubFont).length : 0;
    const dNeed = dn1 * 17 * TEXT_LH
      + (dn2 ? BLOCK_GAP + dn2 * 11 * SUB_LH : 0) + 20;
    const doneH = Math.max(doneStage.sub ? boxH : Math.max(minH, 64), Math.ceil(dNeed));
    const leftMost = pos2.length ? Math.min(...pos2.map((p) => p.x)) : x0;
    const x = pos2.length
      ? Math.max(M, leftMost - gap - doneW)
      : x0;
    const y = row2Y + (row2H - doneH) / 2;
    box(x, y, doneW, doneH, {
      color: stageColor(doneStage), width: stageWidth(doneStage),
      fill: stageFill(doneStage), label: doneStage.title, sub: doneStage.sub,
      size: 17, subSize: 11, mono: true, wrap: true, where: "终态",
    });
    if (pos2.length) {
      const last = pos2[pos2.length - 1];
      arrow(last.x - 1, row2Y + row2H / 2,
        x + doneW + 1, row2Y + row2H / 2,
        { color: C.link, width: 1.8, seed: 40 });
    } else if (pos1.length) {
      // 小流程全部在第一行时，从最后一个阶段拐角接到 done。
      const last = pos1[pos1.length - 1];
      elbowArrow(
        last.x + last.w / 2, row1Y + row1H + 3,
        x + doneW / 2, row2Y - 3,
        (row1Y + row1H + row2Y) / 2,
        { color: C.link, width: 1.8 });
    }
  }

  // 门禁标签
  function drawChip(stage, p, y) {
    if (!stage.gate) return;
    const kind = stage.gateKind || (stage.gate === "confirm" ? "entry" : "dec");
    const color = kindColor(kind);
    const chipW = Math.min(spec.chipWidth || 92, Math.max(72, p.w));
    const chipH = 26;
    chip(p.x + (p.w - chipW) / 2, y, chipW, chipH, stage.gate,
      { color, fill: fillFor(spec, color), size: 12.5 });
  }
  pos1.forEach((p, i) => {
    drawChip(row1[i], p, row1Y - 42);
  });
  pos2.forEach((p, i) => {
    drawChip(row2[i], p, row2Y + row2H + 14);
  });

  // 失败回路
  if (spec.failure) {
    const f = typeof spec.failure === "string" ? { text: spec.failure } : spec.failure;
    const fx = f.x || M;
    const fy = f.y || 640;
    const fw = f.w || 560;
    const fh = f.h || 78;
    box(fx, fy, fw, fh, {
      color: C.err, width: 1.9, dash: [7, 5],
      fill: fillFor(spec, C.err), where: "失败回路",
    });
    textEl(fx + fw / 2, fy + 32, f.text || "检查未通过 → 修正后重试",
      { size: 18, weight: "bold", anchor: "middle", color: C.err });
    if (f.sub) {
      textEl(fx + fw / 2, fy + 59, f.sub, {
        size: 12.5, anchor: "middle", color: C.err,
      });
    }
    const target = stages.find((s) => s.id === (f.target || "test"))
      || row2[0] || row1[row1.length - 1];
    if (target) {
      const idx = stages.indexOf(target);
      const isRow1 = idx < row1.length;
      const p = isRow1 ? pos1[idx] : pos2[idx - row1.length];
      if (p) {
        const tx = p.x + p.w / 2;
        const ty = p.y + p.h;
        const options = { color: C.err, width: 2.4, dash: [7, 5] };
        if (!isRow1 && target.gate) {
          // 从右侧间隙贴到节点，避开节点下方的门禁标签。
          const gutter = p.x + p.w + gap / 2;
          const middle = p.y + p.h * .72;
          const start = fy + 10;
          pathArrow([[fx + fw, start], [gutter, start], [gutter, middle],
            [p.x + p.w, middle]], options);
        } else {
          curveArrow(fx + fw, fy + 10, tx, ty,
            (fx + fw + tx) / 2, (fy + ty) / 2, options);
        }
      }
    }
  }

  // 级别路径
  if (spec.levels && spec.levels.length) {
    const lx = spec.levelsX || 680;
    const ly = spec.levelsY || 650;
    textEl(lx, ly, spec.levelsTitle || "级别决定路径", { size: 16, weight: "bold" });
    spec.levels.forEach((line, i) => {
      textEl(lx, ly + 28 + i * 24, line, { size: 13, font: MONO, color: C.muted });
    });
  }

  footer(spec);
}

/* 流程图按内容决定画布宽度：先量每块的自然宽度（不设上限），
 * 再加边距。这样 3 个阶段的短流程不会也占满 1440px。 */
function flowCanvasWidth(spec) {
  const M = spec.margin || 72;
  const columns = spec.columns || 6;
  const gap = spec.gap || 38;
  const stages = spec.stages || [];
  const row1 = stages.slice(0, columns);
  const row2 = stages.slice(columns);
  const intrinsic = (stage, number) => {
    const title = stage.title || stage.id || "";
    const sub = stage.sub || "";
    const label = stage.label || (number ? `${number} · ${stage.id || ""}` : (stage.id || ""));
    const textW = Math.max(
      measure(title, { size: 17, weight: "bold" }),
      sub ? measure(sub, { size: 11.5 }) : 0,
      measure(label, { size: 10.5, font: MONO }) + 20,
    );
    let w = textW + 2 * BOX_PAD + 8;
    if (spec.boxWidth) w = Math.max(w, spec.boxWidth);
    return Math.max(96, Math.round(w));
  };
  const rowW = (arr, offset) => arr.reduce((a, st, i) => a + intrinsic(st, offset + i), 0)
    + gap * Math.max(0, arr.length - 1);
  const w1 = rowW(row1, 1);
  const w2 = rowW(row2, columns + 1);
  // 标题 / 副标题 / 图例 / 脚注也要放得下，否则长脚注会被画布裁掉
  const tw = (s, size) => (s ? measure(s, { size }) : 0);
  const chromeW = Math.max(
    tw(spec.title, 34),
    tw(spec.subtitle, 15),
    tw(spec.footer, 14),
    tw(spec.legend, 12.5),
    spec.credit ? tw(spec.credit, 12) + 300 : 0,
  ) + 2 * M;
  return Math.max(720, Math.max(w1, w2) + 2 * M, chromeW);
}

function renderSpec(spec) {
  if (spec.type === "flow" && !spec.width) {
    spec.width = Math.ceil(flowCanvasWidth(spec));
  }
  const W = spec.width || 1440;
  const H = spec.height || 900;
  svg.setAttribute("width", W);
  svg.setAttribute("height", H);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  header(spec);
  if (spec.type === "flow") {
    renderFlow(spec);
  } else if (spec.type === "architecture") {
    renderArchitecture(spec);
  } else {
    throw new Error(`未知图类型：${spec.type}（支持 flow / architecture）`);
  }
}

function boot() {
  try {
    renderSpec(SPEC);
    runChecks(SPEC);
  } catch (err) {
    // 渲染失败时留一块可见的错误文本：截图会带出来，--dump-dom 也能读到。
    const pre = document.createElement("pre");
    pre.id = "render-error";
    pre.style.cssText = "color:#c0392b;font:14px monospace;padding:24px;"
      + "white-space:pre-wrap;line-height:1.6";
    pre.textContent = "渲染失败：" + (err && err.message ? err.message : String(err));
    document.body.appendChild(pre);
    throw err;
  }
}

/* 字体是异步加载的。不等它加载完，measureText 量的是回退字体，
 * 宽度会偏，几何检查就失去意义。先主动 load 目标字族，再等 fonts.ready。
 */
const FONT_PROBES = [
  '16px "LXGW WenKai"',
  'bold 16px "LXGW WenKai"',
  '16px "LXGW WenKai Mono"',
  'bold 16px "LXGW WenKai Mono"',
];

if (document.fonts && document.fonts.load) {
  Promise.all(FONT_PROBES.map((f) => document.fonts.load(f).catch(() => [])))
    .then(() => document.fonts.ready)
    .then(boot, boot);
} else {
  boot();
}
