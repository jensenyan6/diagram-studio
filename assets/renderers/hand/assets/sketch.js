/* 手绘图形基础库：rough.js + 语义色令牌。
 * 供 手绘渲染器的模板/渲染器使用，不依赖框架。
 */
const NS = "http://www.w3.org/2000/svg";
const svg = document.getElementById("canvas");
const rc = rough.svg(svg);
const INK = "#22344C";

/* 几何登记表：绘制时顺手记下每个形状/箭头的位置，渲染完统一做检查。
 * 布局在 JS 里是确定性的，所以这里量到的坐标就是最终坐标。
 */
const REG = { nodes: [], groups: [], arrows: [], texts: [], warns: [] };

/* 文字实测。SVG 里的换行/宽度靠猜永远不准，尤其中文；
 * 用 canvas 按同一套 font 语法量，结果和实际渲染一致。
 */
const _measureCtx = document.createElement("canvas").getContext("2d");
function measure(s, opts = {}) {
  const size = opts.size || 16;
  const weight = opts.weight || "normal";
  const font = opts.font || FONT;
  _measureCtx.font = `${weight} ${size}px ${font}`;
  return _measureCtx.measureText(String(s == null ? "" : s)).width;
}

const BOX_PAD = 14;   // 框内左右留白，测量可用宽度时用
const TEXT_LH = 1.25; // 标题行高倍数
const SUB_LH = 1.4;   // 说明行高倍数
const BLOCK_GAP = 6;  // 标题与说明之间

/* 按可用宽度折行：先按空格分词，单个词仍超宽时逐字断。
 * 中文没有空格，会走到逐字分支，所以长句也能在框内换行。 */
function wrapText(s, maxW, opts = {}) {
  const text = String(s == null ? "" : s);
  if (!text) return [];
  const out = [];
  let cur = "";
  const flush = () => { if (cur.trim()) out.push(cur.trim()); cur = ""; };
  for (const token of text.split(/(\s+)/)) {
    if (!token) continue;
    if (measure(cur + token, opts) <= maxW) { cur += token; continue; }
    if (measure(token.trim(), opts) <= maxW) {
      flush();
      cur = token.trimStart();
      continue;
    }
    flush();
    let buf = "";
    for (const ch of token) {
      if (buf && measure(buf + ch, opts) > maxW) {
        // 优先在中文标点后断行，避免把「通知」拆成「通 / 知」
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

function warn(where, msg) {
  REG.warns.push(`${where}：${msg}`);
}

function recordNode(x, y, w, h, where) {
  REG.nodes.push({ x, y, w, h, where });
}

function recordGroup(x, y, w, h, where) {
  REG.groups.push({ x, y, w, h, where: where || "分组框" });
}

function recordArrow(pts, where) {
  const a = pts[0];
  const b = pts[pts.length - 1];
  REG.arrows.push({
    pts,
    where: `${where} (${Math.round(a[0])},${Math.round(a[1])})`
      + `→(${Math.round(b[0])},${Math.round(b[1])})`,
  });
}

const FONT = "'LXGW WenKai', Kai, 'Kaiti SC', STKaiti, 'Bradley Hand', cursive";
const MONO = "'LXGW WenKai Mono', 'LXGW WenKai', monospace";

// 采用与结构化图一致的语义色。
const C = {
  core:"#244D81", svc:"#7295C4", entry:"#8799AD", store:"#6F9F91",
  mw:"#A28ABB", dec:"#B49150", err:"#963F36", ok:"#1F5B4E",
  link:"#526982", group:"#9CAEBE", ink:INK, muted:"#475971",
};

// 浅底保留字体对比，fills=false 使用纯线稿。
const T = {
  core:"#D6E6FA", svc:"#E9F1FD", entry:"#EDF2F7", store:"#E4F4EE",
  mw:"#F2EBFB", dec:"#FFF2D7", err:"#FBEDE6", ok:"#E4F4EE", group:"#F3F6FA",
};

const STROKE = {
  core: 2.4,
  svc: 1.7,
  entry: 1.4,
  store: 1.7,
  mw: 1.7,
  dec: 1.6,
  err: 1.9,
  ok: 2.1,
};

function kindColor(kind) {
  return C[kind] || C.svc;
}

function kindWidth(kind) {
  return STROKE[kind] || STROKE.svc;
}

function tint(color) {
  switch (color) {
    case C.core: return T.core;
    case C.svc: return T.svc;
    case C.entry: return T.entry;
    case C.store: return T.store;
    case C.mw: return T.mw;
    case C.dec: return T.dec;
    case C.err: return T.err;
    case C.ok: return T.ok;
    case C.group: return T.group;   // 分组框：极浅中性底，标出层级边界
    default: return "none";
  }
}

function textEl(x, y, s, opts = {}) {
  const t = document.createElementNS(NS, "text");
  t.setAttribute("x", x);
  t.setAttribute("y", y);
  t.setAttribute("font-family", opts.font || FONT);
  t.setAttribute("font-size", opts.size || 16);
  t.setAttribute("font-weight", opts.weight || "normal");
  t.setAttribute("text-anchor", opts.anchor || "start");
  t.setAttribute("fill", opts.color || INK);
  if (opts.opacity) t.setAttribute("opacity", opts.opacity);
  if (opts.rotate) t.setAttribute("transform", `rotate(${opts.rotate} ${x} ${y})`);
  t.textContent = s;
  (opts.parent || svg).appendChild(t);
  return t;
}

function roughOpts(opts = {}) {
  return {
    stroke: opts.color || INK,
    strokeWidth: opts.width || 1.7,
    roughness: opts.roughness == null ? 1.0 : opts.roughness,
    bowing: opts.bowing == null ? 0.9 : opts.bowing,
    seed: opts.seed || 7,
    strokeLineDash: opts.dash || undefined,
  };
}

function box(x, y, w, h, opts = {}) {
  svg.appendChild(rc.rectangle(x, y, w, h, {
    ...roughOpts({ ...opts, seed: opts.seed || (x * 13 + y * 7) % 997 }),
    fill: opts.fill || "none",
    fillStyle: "solid",
  }));
  if (opts.group) {
    recordGroup(x, y, w, h, opts.where);
  } else {
    recordNode(x, y, w, h, opts.where || opts.label || "");
  }
  if (opts.label) {
    const cx = x + w / 2;
    const topInset = opts.topInset || 0;   // 左上角编号占用的高度
    const cy = y + topInset + (h - topInset) / 2;
    const labelFont = opts.mono ? MONO : FONT;
    const labelSize = opts.size || (opts.sub ? 18 : 17);
    const subSize = opts.subSize || 12.5;
    const subFont = opts.subMono ? MONO : FONT;
    const where = opts.where || `「${opts.label}」`;
    const avail = w - 2 * BOX_PAD;

    if (opts.wrap) {
      // 按可用宽度折行；行数决定文字块高度（框高由调用方按同一套常量算）
      const lines = opts.lines
        || wrapText(opts.label, avail, { size: labelSize, weight: "bold", font: labelFont });
      const subLines = opts.subLines
        || (opts.sub ? wrapText(opts.sub, avail, { size: subSize, font: subFont }) : []);
      const lh = labelSize * TEXT_LH;
      const slh = subSize * SUB_LH;
      const total = lines.length * lh
        + (subLines.length ? BLOCK_GAP + subLines.length * slh : 0);
      let cursor = cy - total / 2;
      for (const line of lines) {
        textEl(cx, cursor + labelSize, line, {
          size: labelSize, weight: "bold", anchor: "middle", font: labelFont, color:opts.textColor,
        });
        cursor += lh;
      }
      if (subLines.length) {
        cursor += BLOCK_GAP;
        for (const line of subLines) {
          textEl(cx, cursor + subSize, line, {
            size: subSize, anchor: "middle", opacity: 0.78, font: subFont,
          });
          cursor += slh;
        }
      }
    } else {
      const labelW = measure(opts.label, {
        size: labelSize, weight: "bold", font: labelFont,
      });
      if (labelW > avail) {
        warn(where, `标题实测 ${Math.round(labelW)}px > 可用宽度 ${Math.round(avail)}px`
          + "——缩短标题，或把细节移到 sub");
      }
      if (opts.sub) {
        const subW = measure(opts.sub, { size: subSize, font: subFont });
        if (subW > avail) {
          warn(where, `说明实测 ${Math.round(subW)}px > 可用宽度 ${Math.round(avail)}px`
            + "——缩短 sub，或拆图");
        }
        textEl(cx, cy - 5, opts.label, {
          size: labelSize, weight: "bold", anchor: "middle", font: labelFont, color:opts.textColor,
        });
        textEl(cx, cy + 19, opts.sub, {
          size: subSize, anchor: "middle", opacity: 0.78, font: subFont,
        });
      } else {
        textEl(cx, cy + 6, opts.label, {
          size: labelSize, weight: opts.weight || "bold", anchor: "middle",
          font: labelFont,
        });
      }
    }
  }
}

function chip(x, y, w, h, label, opts = {}) {
  svg.appendChild(rc.rectangle(x, y, w, h, {
    ...roughOpts({ ...opts, seed: opts.seed || (x * 11 + y * 5) % 991,
      dash: opts.dash || [5, 4] }),
    fill: opts.fill || "none",
    fillStyle: "solid",
  }));
  recordNode(x, y, w, h, `门禁「${label}」`);
  const labelW = measure(label, {
    size: opts.size || 12.5, weight: "bold", font: MONO,
  });
  if (labelW > w - 12) {
    warn(`门禁「${label}」`, `标签实测 ${Math.round(labelW)}px > 可用宽度 ${w - 12}px`
      + "——调大 chipWidth 或缩短门禁名");
  }
  textEl(x + w / 2, y + h / 2 + 4.5, label, {
    size: opts.size || 12.5, anchor: "middle", weight: "bold", font: MONO,
    color: opts.labelColor || C.ink,
  });
}

function arrow(x1, y1, x2, y2, opts = {}) {
  svg.appendChild(rc.line(x1, y1, x2, y2, roughOpts(opts)));
  recordArrow([[x1, y1], [x2, y2]], "直线箭头");
  const ang = Math.atan2(y2 - y1, x2 - x1);
  const len = opts.head || 13;
  for (const d of [Math.PI / 7, -Math.PI / 7]) {
    const a = ang + d;
    svg.appendChild(rc.line(
      x2, y2, x2 - len * Math.cos(a), y2 - len * Math.sin(a),
      roughOpts({ ...opts, seed: (opts.seed || 7) + 3 })));
  }
}

function curveArrow(x1, y1, x2, y2, cx, cy, opts = {}) {
  const d = `M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}`;
  svg.appendChild(rc.path(d, { ...roughOpts(opts), fill: "none" }));
  recordArrow([[x1, y1], [x2, y2]], "曲线箭头");
  const ang = Math.atan2(y2 - cy, x2 - cx);
  const len = opts.head || 13;
  for (const dd of [Math.PI / 7, -Math.PI / 7]) {
    const a = ang + dd;
    svg.appendChild(rc.line(
      x2, y2, x2 - len * Math.cos(a), y2 - len * Math.sin(a),
      roughOpts({ ...opts, seed: (opts.seed || 7) + 5 })));
  }
}

function elbowArrow(x1, y1, x2, y2, midY, opts = {}) {
  pathArrow([[x1, y1], [x1, midY], [x2, midY], [x2, y2]], opts);
}

function pathArrow(pts, opts = {}) {
  svg.appendChild(rc.linearPath(pts, { ...roughOpts(opts), fill: "none" }));
  recordArrow(pts, "折线箭头");
  const [x2, y2] = pts.at(-1);
  const [px, py] = pts.at(-2);
  const ang = Math.atan2(y2 - py, x2 - px);
  const len = opts.head || 13;
  for (const dd of [Math.PI / 7, -Math.PI / 7]) {
    const a = ang + dd;
    svg.appendChild(rc.line(
      x2, y2, x2 - len * Math.cos(a), y2 - len * Math.sin(a),
      roughOpts({ ...opts, seed: (opts.seed || 7) + 5 })));
  }
}

function note(x, y, s, opts = {}) {
  textEl(x, y, s, {
    size: opts.size || 14, color: opts.color || C.muted,
    anchor: opts.anchor || "start", opacity: opts.opacity || 0.95,
  });
}

function header(spec) {
  const W = spec.width || 1440;
  textEl(72, 66, spec.title || "diagram", { size: 34, weight: "bold" });
  if (spec.subtitle) textEl(72, 98, spec.subtitle, { size: 15, color: C.muted });
  svg.appendChild(rc.line(72, 118, W - 72, 118,
    roughOpts({ width: 1.1, color: "#d8d3c7" })));
}

function footer(spec) {
  const W = spec.width || 1440;
  const legendY = spec.legendY || (spec.type === "flow" ? 800 : 690);
  if (spec.legend) note(72, legendY, spec.legend, { size: 12.5 });
  if (spec.footer) note(72, spec.footerY || 845, spec.footer, { size: 14, opacity: 0.85 });
  // 图下不默认加署名 / 说明；需要时显式写 spec.credit
  if (spec.credit) note(W - 290, spec.creditY || 845, spec.credit, { size: 12, opacity: 0.5 });
}

/* ---- 渲染后几何自检 ----------------------------------------------
 * 布局是确定性的，画完就能量：越界、节点重叠、箭头悬空、文字溢出。
 * 结果写进 <script id="lint">，由 render.py 用 --dump-dom 读回。
 * 这里只报告，不改布局——怎么修是人的决定。
 */
function rectsOverlap(a, b, tol = 2) {
  return a.x + tol < b.x + b.w && b.x + tol < a.x + a.w
      && a.y + tol < b.y + b.h && b.y + tol < a.y + a.h;
}

function rectContains(outer, inner, tol = 1) {
  return inner.x >= outer.x - tol && inner.y >= outer.y - tol
      && inner.x + inner.w <= outer.x + outer.w + tol
      && inner.y + inner.h <= outer.y + outer.h + tol;
}

function runChecks(spec) {
  const W = spec.width || 1440;
  const H = spec.height || 900;
  // viewBox 原点可能是画布的页面偏移（容器里的手绘层按页面坐标绘制）
  const vb = svg.viewBox && svg.viewBox.baseVal;
  const X0 = vb && vb.width ? vb.x : 0;
  const Y0 = vb && vb.height ? vb.y : 0;
  const seen = new Set();
  const add = (where, msg) => {
    const line = `${where}：${msg}`;
    if (!seen.has(line)) { seen.add(line); REG.warns.push(line); }
  };

  // 已有警告（文字溢出）先放进 seen，避免重复
  for (const w of REG.warns) seen.add(w);

  for (const n of REG.nodes) {
    if (n.x < X0 || n.y < Y0 || n.x + n.w > X0 + W || n.y + n.h > Y0 + H) {
      add(n.where || "节点",
        `超出画布（x=${Math.round(n.x)}, y=${Math.round(n.y)}, `
        + `${Math.round(n.w)}×${Math.round(n.h)}；画布 ${W}×${H}）`);
    }
  }

  for (let i = 0; i < REG.nodes.length; i++) {
    for (let j = i + 1; j < REG.nodes.length; j++) {
      const a = REG.nodes[i];
      const b = REG.nodes[j];
      if (rectsOverlap(a, b)) {
        add(`${a.where || "节点"} / ${b.where || "节点"}`,
          "两个节点重叠——调间距、缩短文字或拆图");
      }
    }
  }

  // 节点落在分组框内是正常的；跨在边框上说明布局串了
  for (const g of REG.groups) {
    for (const n of REG.nodes) {
      if (rectsOverlap(n, g) && !rectContains(g, n)) {
        add(`${n.where || "节点"} / ${g.where}`,
          "节点跨在分组框边界上——要么放进组里，要么挪开");
      }
    }
  }

  for (const a of REG.arrows) {
    for (const p of [a.pts[0], a.pts[a.pts.length - 1]]) {
      if (p[0] < X0 || p[1] < Y0 || p[0] > X0 + W || p[1] > Y0 + H) {
        add(a.where, `端点 (${Math.round(p[0])}, ${Math.round(p[1])}) 落在画布外`);
      }
    }
  }

  const frameEl = document.querySelector(".frame");
  const outer = frameEl ? fitLegacyFrame(frameEl) : null;

  const report = {
    warnings: REG.warns,
    stats: {
      nodes: REG.nodes.length,
      groups: REG.groups.length,
      arrows: REG.arrows.length,
      canvas: [W, H],
    },
    outer,
  };
  const el = document.createElement("script");
  el.type = "application/json";
  el.id = "lint";
  el.textContent = JSON.stringify(report).replace(/</g, "\\u003c");
  document.body.appendChild(el);
  return report;
}
