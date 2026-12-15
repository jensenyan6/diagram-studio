/* mermaid 手绘皮肤
 * ---------------------------------------------------------------
 * 布局交给 mermaid（与标准版共用 Mermaid 源码），
 * 这里只把「框 / 分组 / 连线 / 箭头」换成 rough.js 手绘线条。
 * 文字保留 mermaid 的排版：初始化时把字体设成同一套手写体，
 * 量宽和渲染用同一字体，所以文本框不会错位。
 */
(async function () {
  const spec = JSON.parse(document.getElementById("spec").textContent);
  // 图下不输出任何说明 / 图例 / 署名；确需时显式写 "showBottomNotes": true
  if (spec.showBottomNotes !== true) {
    delete spec.footer; delete spec.legend; delete spec.credit;
  }
  const host = document.getElementById("mmd");
  const canvas = document.getElementById("canvas");

  function showError(msg) {
    const pre = document.createElement("pre");
    pre.id = "render-error";
    pre.textContent = String(msg);
    document.body.appendChild(pre);
  }

  function toHex(color) {
    if (!color || color === "none" || color === "transparent") return null;
    if (color[0] === "#") return color.toLowerCase();
    const m = String(color).match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)/);
    if (!m) return null;
    return "#" + [1, 2, 3]
      .map((i) => Math.round(+m[i]).toString(16).padStart(2, "0")).join("");
  }

  function kindOf(hex) {
    const want = (hex || "").toLowerCase();
    for (const k of Object.keys(C)) {
      if (C[k].toLowerCase() === want) return k;
    }
    return null;
  }

  function dashed(style) {
    const d = style.strokeDasharray;
    return d && d !== "none" && d !== "0px" && d !== "0" ? [6, 5] : undefined;
  }

  /* 时序图必须有消息序号。源码里既没有 autonumber、也没有手写「1.1 …」时，
   * 自动补一行 autonumber——编号是这类图的骨架，读者靠它对上正文。 */
  function ensureNumbering(src) {
    if (!/^\s*sequenceDiagram\b/m.test(src)) return src;
    if (/^\s*autonumber\b/m.test(src)) return src;
    const numbered = src.split("\n").some((l) => /:\s*\d+(\.\d+)?\s/.test(l));
    if (numbered) return src;
    return src.replace(/^(\s*sequenceDiagram[^\n]*)$/m, "$1\n    autonumber");
  }

  /* mermaid 源码自带的 %%{init}%% 会覆盖 initialize() 里的 themeVariables，
   * 字体不统一就会出现「量宽用一套字体、渲染用另一套」——中文直接溢出框。
   * 这里把 fontFamily 合并进源码的 init 指令，保证量宽与渲染同字体。
   * 节点尺寸由 mermaid 按标签实测计算，不需要也不应该再手工调。 */
  function prepareSource(src, font) {
    src = ensureNumbering(src);
    const m = src.match(/^\s*%%\{\s*init:\s*([\s\S]*?)\}%%/);
    if (m) {
      try {
        const conf = JSON.parse(m[1]);
        conf.themeVariables = conf.themeVariables || {};
        conf.themeVariables.fontFamily = font;
        return src.replace(m[0], `%%{init: ${JSON.stringify(conf)}}%%`);
      } catch (e) {
        /* 源码里的 init 不是严格 JSON，退回到不动它 */
      }
    }
    return `%%{init: ${JSON.stringify({ themeVariables: { fontFamily: font } })}}%%\n${src}`;
  }

  try {
    await Promise.all([400,700].map(weight =>
      document.fonts.load(weight + ' 16px "LXGW WenKai"', spec.source).catch(() => [])));
    await document.fonts.ready;

    const pre = document.createElement("pre");
    pre.className = "mermaid";
    // Quotes in a CSS font stack break Mermaid's init directive parser.
    const fontStack = FONT.replaceAll("'", "");
    pre.textContent = prepareSource(spec.source, fontStack);
    host.appendChild(pre);

    mermaid.initialize({
      startOnLoad: false,
      securityLevel: "strict",
      theme: "base",
      themeVariables: {
        fontFamily: FONT,
        fontSize: "14px",
        primaryTextColor: INK,
        lineColor: C.link,
        actorBkg: T.entry, actorBorder: C.entry, actorTextColor: INK,
        clusterBkg: "transparent",
        clusterBorder: C.group,
        edgeLabelBackground: "#fbfaf6",
        background: "#fbfaf6",
      },
      flowchart: { curve: "basis", htmlLabels: true },
      sequence: { mirrorActors: false, noteMargin: 2 },
    });

    await mermaid.run({ nodes: [pre] });

    const svgEl = host.querySelector("svg");
    if (!svgEl) throw new Error("mermaid 没有产出 SVG");

    const isSequence = svgEl.getAttribute("aria-roledescription") === "sequence";

    /* 让 viewBox 与像素 1:1，后面所有 getBoundingClientRect 的坐标
     * 就是画布坐标，不用再做换算。 */
    const vb = svgEl.viewBox.baseVal;
    // mermaid 10.x 把泳道线写死到 y=2000，长图会越出画布；先按 viewBox 收口
    if (isSequence) {
      svgEl.querySelectorAll("line").forEach((l) => {
        const x1 = parseFloat(l.getAttribute("x1"));
        const x2 = parseFloat(l.getAttribute("x2"));
        const y2 = parseFloat(l.getAttribute("y2"));
        if (Math.abs(x1 - x2) < 0.5 && Math.abs(y2 - 2000) < 2) {
          l.setAttribute("y2", String(vb.y + vb.height - 6));
        }
      });
    }
    svgEl.removeAttribute("style");
    svgEl.setAttribute("width", vb.width);
    svgEl.setAttribute("height", vb.height);

    const frame = spec.frame !== "none";   // none = 只出图，不画标题/图例/脚注
    const M = 56;
    const W = frame
      ? Math.max(spec.width || 1440, Math.ceil(vb.width) + 160)
      : Math.max(spec.width || 0, Math.ceil(vb.width) + M * 2);
    const HEAD = frame ? (spec.head || 160) : M;
    const left = Math.round((W - vb.width) / 2);
    // #mmd 相对 .frame 的 padding box 定位，要把容器内边距补回来
    const frameEl = document.querySelector(".frame");
    const fcs = frameEl ? getComputedStyle(frameEl) : null;
    const padX = fcs ? parseFloat(fcs.paddingLeft) || 0 : 0;
    const padY = fcs ? parseFloat(fcs.paddingTop) || 0 : 0;
    host.style.position = "absolute";
    host.style.left = (left + padX) + "px";
    host.style.top = (HEAD + padY) + "px";
    host.style.width = vb.width + "px";
    host.style.height = vb.height + "px";

    const legendY = HEAD + vb.height + 48;
    const footerY = legendY + 34;
    // 默认没有图下说明：画布不再预留底部文字区
    const hasNotes = !!(spec.legend || spec.footer || spec.credit);
    const H = frame
      ? Math.round(hasNotes ? footerY + 66 : HEAD + vb.height + M)
      : Math.ceil(vb.height) + M * 2;

    canvas.setAttribute("width", W);
    canvas.setAttribute("height", H);
    /* 手绘层是按页面坐标画的（getBoundingClientRect）；画布现在在容器里，
     * 把 viewBox 原点设成画布的页面偏移，页面坐标就能 1:1 落在画布上。 */
    const canvasRect = canvas.getBoundingClientRect();
    canvas.setAttribute("viewBox",
      `${canvasRect.left} ${canvasRect.top} ${W} ${H}`);

    const layoutSpec = { ...spec, width: W, height: H };
    if (frame) header(layoutSpec);

    const svgRect = () => svgEl.getBoundingClientRect();
    const scaleX = () => svgRect().width / vb.width;
    const scaleY = () => svgRect().height / vb.height;
    function pagePt(x, y) {
      const r = svgRect();
      return { x: r.left + (x - vb.x) * scaleX(), y: r.top + (y - vb.y) * scaleY() };
    }

    const fillsOn = spec.fills !== false;
    const paper = "#fbfaf6";

    /* ---------- 分组框 ---------- */
    svgEl.querySelectorAll("g.cluster").forEach((cl) => {
      const rect = cl.querySelector(":scope > rect");
      if (!rect) return;
      const b = rect.getBoundingClientRect();
      rect.style.visibility = "hidden";
      canvas.appendChild(rc.rectangle(b.left, b.top, b.width, b.height, {
        stroke: C.group, strokeWidth: 1.2, roughness: 0.9, bowing: 0.8,
        fill: fillsOn ? T.group : "none", fillStyle: "solid",
        strokeLineDash: [7, 6], seed: (b.left * 7 + b.top * 3) % 991,
      }));
      recordGroup(b.left, b.top, b.width, b.height, "分组框");
    });

    /* ---------- 连线 ---------- */
    svgEl.querySelectorAll("g.edgePaths path").forEach((p, i) => {
      const cs = getComputedStyle(p);
      // `~~~` 隐形连线没有可见描边（stroke:none 或 stroke-width:0），不能画出来
      const sw = parseFloat(cs.strokeWidth) || 0;
      if (!cs.stroke || cs.stroke === "none" || cs.stroke === "transparent"
          || cs.opacity === "0" || sw === 0
          || p.classList.contains("edge-thickness-invisible")) {
        p.style.visibility = "hidden";
        return;
      }
      const stroke = toHex(cs.stroke) || C.link;
      const L = p.getTotalLength();
      if (!L) return;
      const n = Math.max(6, Math.min(20, Math.round(L / 30)));
      const pts = [];
      for (let k = 0; k <= n; k++) {
        const pt = p.getPointAtLength((L * k) / n);
        pts.push(pagePt(pt.x, pt.y));
      }
      p.style.visibility = "hidden";

      // 内置的 rough.js 精简版没有 curve，用密采样折线近似曲线
      // （linearPath 只认 [x, y] 数组，不能直接传 {x, y}）
      canvas.appendChild(rc.linearPath(pts.map((pt) => [pt.x, pt.y]), {
        stroke, strokeWidth: 1.6, fill: "none", roughness: 0.7, bowing: 0.6,
        strokeLineDash: dashed(cs), seed: i * 13 + 5,
      }));

      // 手绘箭头：按最后一段的方向补两根短线
      const a = pts[pts.length - 2];
      const b = pts[pts.length - 1];
      const ang = Math.atan2(b.y - a.y, b.x - a.x);
      for (const d of [Math.PI / 7, -Math.PI / 7]) {
        const t = ang + d;
        canvas.appendChild(rc.line(
          b.x, b.y, b.x - 12 * Math.cos(t), b.y - 12 * Math.sin(t),
          { stroke, strokeWidth: 1.6, roughness: 0.6, seed: i * 13 + 9 },
        ));
      }
      recordArrow([[pts[0].x, pts[0].y], [b.x, b.y]], "连线");
    });

    /* ---------- 连线标签的底色 ---------- */
    svgEl.querySelectorAll("g.edgeLabels g.edgeLabel").forEach((g) => {
      const span = g.querySelector(".edgeLabel");
      if (!span || !span.textContent.trim()) return;
      const b = span.getBoundingClientRect();
      if (!b.width || !b.height) return;
      canvas.appendChild(rc.rectangle(b.left - 5, b.top - 1, b.width + 10, b.height + 2, {
        stroke: "none", fill: paper, fillStyle: "solid", roughness: 0.3,
      }));
    });

    /* ---------- 节点 ---------- */
    svgEl.querySelectorAll("g.nodes g.node").forEach((n, i) => {
      const shape = n.querySelector(
        ":scope > rect, :scope > polygon, :scope > circle, :scope > ellipse");
      if (!shape) return;
      const b = shape.getBoundingClientRect();
      const cs = getComputedStyle(shape);
      const stroke = toHex(cs.stroke) || C.svc;
      const kind = kindOf(stroke);
      const fill = fillsOn && kind ? T[kind] : "none";
      shape.style.visibility = "hidden";

      const opts = {
        stroke, strokeWidth: Math.max(1.4, parseFloat(cs.strokeWidth) || 1.7),
        fill, fillStyle: "solid", roughness: 0.9, bowing: 0.8, seed: i * 17 + 3,
      };
      const tag = shape.tagName.toLowerCase();
      const rx = parseFloat(shape.getAttribute("rx") || 0);
      const x = b.left - 3;
      const y = b.top - 3;
      const w = b.width + 6;
      const h = b.height + 6;
      if (tag === "polygon") {
        // 判定菱形：用外接框画四角
        canvas.appendChild(rc.polygon([
          [b.left + b.width / 2, b.top],
          [b.left + b.width, b.top + b.height / 2],
          [b.left + b.width / 2, b.top + b.height],
          [b.left, b.top + b.height / 2],
        ], opts));
      } else if (tag === "circle" || tag === "ellipse") {
        canvas.appendChild(rc.ellipse(
          b.left + b.width / 2, b.top + b.height / 2, b.width, b.height, opts));
      } else if (rx >= b.height / 2 - 1) {
        // 胶囊 / 起止节点：手绘一个两端半圆的跑道形
        const r = h / 2;
        const d = `M ${x + r},${y} H ${x + w - r} A ${r},${r} 0 0 1 ${x + w - r},${y + h}`
          + ` H ${x + r} A ${r},${r} 0 0 1 ${x + r},${y}`;
        canvas.appendChild(rc.path(d, opts));
      } else {
        // 手绘描边会外扩 1–2px，框略微放大，避免压到贴边的第二行文字
        canvas.appendChild(rc.rectangle(x, y, w, h, opts));
      }
      recordNode(b.left, b.top, b.width, b.height, "节点");
    });

    /* ---------- 时序图：参与者 / 泳道 / 消息 / Note ---------- */
    if (isSequence) {
      tightenSequenceNotes(svgEl);
      spaceSequenceOpening(svgEl);
      spaceSequenceMessageLabels(svgEl);
      // 参与者框（上下各一套，文字保留 mermaid 的）
      let topBottom = -Infinity;    // 顶部参与者框的下缘
      let bottomTop = Infinity;     // 底部参与者框的上缘
      svgEl.querySelectorAll("rect.actor").forEach((rect, i) => {
        const b = rect.getBoundingClientRect();
        const cs = getComputedStyle(rect);
        const stroke = toHex(cs.stroke) || C.entry;
        if (rect.classList.contains("actor-top")) {
          topBottom = Math.max(topBottom, b.bottom);
        } else if (rect.classList.contains("actor-bottom")) {
          bottomTop = Math.min(bottomTop, b.top);
        }
        rect.style.visibility = "hidden";
        canvas.appendChild(rc.rectangle(b.left, b.top, b.width, b.height, {
          stroke, strokeWidth: 1.7, roughness: 0.9, bowing: 0.7,
          fill: fillsOn ? (toHex(cs.fill) || T.entry) : "none", fillStyle: "solid", seed: i * 19 + 3,
        }));
        recordNode(b.left, b.top, b.width, b.height,
          `参与者 ${rect.getAttribute("name") || ""}`);
      });

      // 生命线：只画在上下参与者框之间，不穿进框里
      // rails 收集所有「箭头可以落脚」的 x（生命线中心）
      const rails = [];
      sequenceLifelines(svgEl).forEach((l, i) => {
        const x1 = +l.getAttribute("x1");
        const x2 = +l.getAttribute("x2");
        const y1 = +l.getAttribute("y1");
        const y2 = +l.getAttribute("y2");
        l.style.visibility = "hidden";
        const x = pagePt(x1, y1).x;
        rails.push(x);
        const yA = topBottom === -Infinity ? pagePt(x1, y1).y : topBottom + 4;
        const yB = bottomTop === Infinity ? pagePt(x2, y2).y : bottomTop - 4;
        if (yB > yA) {
          canvas.appendChild(rc.line(x, yA, x, yB, {
            stroke: "#000", strokeWidth: 1.1, roughness: 0.6,
            strokeLineDash: [4, 4], seed: i * 31 + 5,
          }));
        }
      });

      const BAR_W = 10;
      const nearestRail = (x) => {
        let best = null;
        for (const rx of rails) {
          if (best === null || Math.abs(rx - x) < Math.abs(best - x)) best = rx;
        }
        return best;
      };

      /* 每条消息的端点都必须落在激活条上：
       *   1. 先读源码 activate/deactivate 的段（一条生命线可以多段）；
       *   2. 再扫消息端点；端点没被任何段覆盖时，把最近的一段扩到它；
       *   3. 完全没有 activate 的列，用端点范围生成一段。
       * 这样不会出现「箭头落在裸生命线上」。 */
      const endsByRail = new Map();   // rx -> [y, ...]
      const addEnd = (px, py) => {
        const rx = nearestRail(px);
        if (rx === null || Math.abs(rx - px) > 12) return;
        if (!endsByRail.has(rx)) endsByRail.set(rx, []);
        endsByRail.get(rx).push(py);
      };
      svgEl.querySelectorAll(
        "line.messageLine0, line.messageLine1, line.messageLine2,"
        + " path.messageLine0, path.messageLine1, path.messageLine2",
      ).forEach((el) => {
        if (el.tagName.toLowerCase() === "line") {
          const y = +el.getAttribute("y1");
          el.setAttribute("y2", y);
          const p1 = pagePt(+el.getAttribute("x1"), y);
          const p2 = pagePt(+el.getAttribute("x2"), y);
          addEnd(p1.x, p1.y);
          addEnd(p2.x, p2.y);
        } else {
          const L = el.getTotalLength();
          const a = el.getPointAtLength(0);
          const b = el.getPointAtLength(L);
          const pa = pagePt(a.x, a.y);
          const pb = pagePt(b.x, b.y);
          addEnd(pa.x, pa.y);
          addEnd(pb.x, pb.y);
        }
      });

      // 激活条完全按消息端点生成：条顶 / 条底与首末箭头平齐，同列可多段
      svgEl.querySelectorAll("rect[class^='activation']").forEach((rect) => {
        rect.style.visibility = "hidden";
      });

      // 阶段 Note 带的页面 y 范围：分簇时不跨过它
      const noteBands = [...svgEl.querySelectorAll("rect.note")].map((r) => {
        const b = r.getBoundingClientRect();
        return [b.top, b.bottom];
      });
      const crossesNote = (a, b) => {
        const lo = Math.min(a, b);
        const hi = Math.max(a, b);
        return noteBands.some(([n0, n1]) => n1 > lo + 1 && n0 < hi - 1);
      };

      const clampTop = (y) => (topBottom === -Infinity ? y : Math.max(y, topBottom + 4));
      const clampBottom = (y) => (bottomTop === Infinity ? y : Math.min(y, bottomTop - 4));
      const MINH = 26;
      const barsByRail = new Map();   // rx -> [{x0,x1,y0,y1}, ...]
      endsByRail.forEach((ys, rx) => {
        const sorted = [...ys].sort((a, b) => a - b);
        if (!sorted.length) return;
        const groups = [];
        let cur = [sorted[0]];
        for (let i = 1; i < sorted.length; i++) {
          if (crossesNote(cur[cur.length - 1], sorted[i])) {
            groups.push(cur);
            cur = [sorted[i]];
          } else cur.push(sorted[i]);
        }
        groups.push(cur);
        barsByRail.set(rx, groups.map((g) => ({
          x0: rx - BAR_W / 2,
          x1: rx + BAR_W / 2,
          y0: clampTop(g[0]),
          y1: clampBottom(g[g.length - 1] > g[0] ? g[g.length - 1] : g[0] + MINH),
        })).filter((s) => s.y1 > s.y0));
      });

      // 统一绘制激活条
      let barSeed = 0;
      barsByRail.forEach((segs) => {
        segs.forEach((s) => {
          canvas.appendChild(rc.rectangle(s.x0, s.y0, s.x1 - s.x0, s.y1 - s.y0, {
            stroke: sequenceBarOutline, strokeWidth: 1.1, roughness: 0.5,
            fill: fillsOn ? sequenceBarFill : paper, fillStyle: "solid",
            seed: 29 + (barSeed++),
          }));
        });
      });

      // 文字压在激活条上时垫一块纸色底：条不穿过字，字仍按原位显示
      const barAreas = [];
      barsByRail.forEach((segs) => segs.forEach((s) => barAreas.push(s)));
      svgEl.querySelectorAll("text.messageText, text.noteText").forEach((t) => {
        const b = t.getBoundingClientRect();
        const hit = barAreas.some((s) => b.left < s.x1 + 1 && b.right > s.x0 - 1
          && b.top < s.y1 + 1 && b.bottom > s.y0 - 1);
        if (!hit) return;
        canvas.appendChild(rc.rectangle(b.left - 5, b.top - 1, b.width + 10, b.height + 3, {
          stroke: "none", fill: paper, fillStyle: "solid", roughness: 0,
        }));
      });

      // 给消息端点找「覆盖该 y 的激活条」
      const barAt = (x, y) => {
        let best = null;
        barsByRail.forEach((segs) => {
          segs.forEach((s) => {
            if (y < s.y0 - 14 || y > s.y1 + 14) return;
            const d = Math.min(Math.abs(x - s.x0), Math.abs(x - s.x1));
            if (d <= 24 && (!best || d < best.d)) best = { s, d };
          });
        });
        return best ? best.s : null;
      };

      // 分支框沿用 Mermaid 的边界，手绘线与标签使用同一套颜色。
      styleSequenceFragments(svgEl);
      svgEl.querySelectorAll("line.loopLine").forEach((l, i) => {
        const x1 = +l.getAttribute("x1");
        const y1 = +l.getAttribute("y1");
        const x2 = +l.getAttribute("x2");
        const y2 = +l.getAttribute("y2");
        const cs = getComputedStyle(l);
        l.style.visibility = "hidden";
        const a = pagePt(x1, y1);
        const b = pagePt(x2, y2);
        const dash = cs.strokeDasharray && cs.strokeDasharray !== "none" ? [5, 4] : undefined;
        canvas.appendChild(rc.line(a.x, a.y, b.x, b.y, {
          stroke: sequenceFragmentOutline, strokeWidth: 1.1, roughness: 0.5,
          strokeLineDash: dash, seed: i * 53 + 3,
        }));
      });
      // 小人图标（actor 关键字）
      svgEl.querySelectorAll("g.actor-man").forEach((g, i) => {
        const circle = g.querySelector("circle");
        if (circle) {
          const cx = +circle.getAttribute("cx");
          const cy = +circle.getAttribute("cy");
          const r = +circle.getAttribute("r");
          circle.style.visibility = "hidden";
          const c = pagePt(cx, cy);
          canvas.appendChild(rc.circle(c.x, c.y, r, {
            stroke: C.entry, strokeWidth: 1.5,
            fill: fillsOn ? T.entry : "none", fillStyle: "solid",
            roughness: 0.6, seed: i * 61 + 5,
          }));
        }
        g.querySelectorAll("line").forEach((l, j) => {
          const x1 = +l.getAttribute("x1");
          const y1 = +l.getAttribute("y1");
          const x2 = +l.getAttribute("x2");
          const y2 = +l.getAttribute("y2");
          l.style.visibility = "hidden";
          const a = pagePt(x1, y1);
          const b = pagePt(x2, y2);
          canvas.appendChild(rc.line(a.x, a.y, b.x, b.y, {
            stroke: C.entry, strokeWidth: 1.5, roughness: 0.5, seed: i * 67 + j,
          }));
        });
      });

      // Note（阶段分段）
      svgEl.querySelectorAll("rect.note").forEach((rect, i) => {
        const b = rect.getBoundingClientRect();
        rect.style.visibility = "hidden";
        canvas.appendChild(rc.rectangle(b.left, b.top, b.width, b.height, {
          stroke: C.dec, strokeWidth: 1.6, roughness: 0.9,
          fill: fillsOn ? T.dec : paper, fillStyle: "solid", seed: i * 23 + 7,
        }));
      });

      // 消息线与箭头（自调用是 path，普通消息是 line）
      svgEl.querySelectorAll(
        "line.messageLine0, line.messageLine1, line.messageLine2,"
        + " path.messageLine0, path.messageLine1, path.messageLine2",
      ).forEach((el, i) => {
        const cs = getComputedStyle(el);
        const stroke = sequenceSignalInk;
        el.style.visibility = "hidden";
        let pts;
        if (el.tagName.toLowerCase() === "path") {
          const L = el.getTotalLength();
          const n = Math.max(6, Math.min(18, Math.round(L / 24)));
          pts = [];
          for (let k = 0; k <= n; k++) {
            const p = el.getPointAtLength((L * k) / n);
            pts.push(pagePt(p.x, p.y));
          }
        } else {
          pts = [
            pagePt(+el.getAttribute("x1"), +el.getAttribute("y1")),
            pagePt(+el.getAttribute("x2"), +el.getAttribute("y2")),
          ];
        }
        /* 线型按源码语义，不按方向机械覆盖：
         *   ->>  = 请求 / 同步调用（实线）
         *   -->> = 返回 / 响应（虚线）
         * 同样的方向既可能是请求也可能是返回，所以以源码写法为准。 */
        const dash = dashed(cs);
        const x0 = pts[0].x;
        const xE = pts[pts.length - 1].x;
        const y0 = pts[0].y;
        const yE = pts[pts.length - 1].y;
        const selfCall = Math.abs(xE - x0) < 10 && Math.abs(yE - y0) > 8;

        if (selfCall) {
          // 自调用画成规整的矩形回环：从条右缘出去，回来指向条
          const bar = barAt(x0, y0);
          const bx = bar ? bar.x1 : (nearestRail(x0) ?? x0) + BAR_W / 2;
          const outX = bx + 26;
          pts = [{ x: bx, y: y0 }, { x: outX, y: y0 },
            { x: outX, y: yE }, { x: bx, y: yE }];
        } else {
          // mermaid 的路径在端点前预留了约 4px 的 marker 间距，补回来
          const last = pts[pts.length - 1];
          const prev = pts[pts.length - 2];
          const dx = last.x - prev.x;
          const dy = last.y - prev.y;
          const segLen = Math.hypot(dx, dy) || 1;
          const tip = { x: last.x + (dx / segLen) * 4, y: last.y + (dy / segLen) * 4 };
          pts[pts.length - 1] = tip;

          /* 端点贴激活条的边：起点贴源条外缘，终点贴目标条内缘 */
          const dirX = tip.x - pts[0].x;
          if (Math.abs(dirX) >= 2) {
            const b0 = barAt(pts[0].x, pts[0].y);
            if (b0) pts[0] = { x: dirX > 0 ? b0.x1 : b0.x0, y: pts[0].y };
            const b1 = barAt(tip.x, tip.y);
            if (b1) pts[pts.length - 1] = {
              x: dirX > 0 ? b1.x0 : b1.x1, y: tip.y,
            };
          }
        }
        const endPt = pts[pts.length - 1];
        // 箭头必须落在激活条上：x 贴条边，y 落在某一段区间内
        const onBar = (x, y) => {
          let hit = false;
          barsByRail.forEach((segs) => {
            segs.forEach((s) => {
              if (hit) return;
              if (y >= s.y0 - 1 && y <= s.y1 + 1
                  && (Math.abs(x - s.x0) <= 2.5 || Math.abs(x - s.x1) <= 2.5)) hit = true;
            });
          });
          return hit;
        };
        if (!onBar(pts[0].x, pts[0].y) || !onBar(endPt.x, endPt.y)) {
          warn(`第 ${i + 1} 条消息的箭头没有落在激活条上`,
            `start=(${Math.round(pts[0].x)},${Math.round(pts[0].y)}) `
            + `end=(${Math.round(endPt.x)},${Math.round(endPt.y)})`);
        }
        canvas.appendChild(rc.linearPath(pts.map((p) => [p.x, p.y]), {
          stroke, strokeWidth: 1, fill: "none", roughness: 0.45,
          preserveVertices: true, disableMultiStroke: true,
          strokeLineDash: dash, seed: i * 37 + 3,
        }));
        const a = pts[pts.length - 2];
        const b = pts[pts.length - 1];
        const ang = Math.atan2(b.y - a.y, b.x - a.x);
        for (const d of [Math.PI / 7, -Math.PI / 7]) {
          const t = ang + d;
          canvas.appendChild(rc.line(
            b.x, b.y, b.x - 8 * Math.cos(t), b.y - 8 * Math.sin(t),
            { stroke, strokeWidth: 1, roughness: 0, disableMultiStroke: true, seed: i * 41 + 7 },
          ));
        }
        recordArrow([[pts[0].x, pts[0].y], [b.x, b.y]], "消息");
      });

      protectSequenceText(svgEl, paper, fillsOn ? T.dec : paper);

      // 自动序号的小圆圈：原 marker 跟着消息线一起隐藏了
      svgEl.querySelectorAll("text.sequenceNumber").forEach((t, i) => {
        const b = t.getBoundingClientRect();
        canvas.appendChild(rc.circle(
          b.left + b.width / 2, b.top + b.height / 2, 9, {
            stroke: C.group, strokeWidth: 1.2, fill: paper,
            fillStyle: "solid", roughness: 0.6, seed: i * 43 + 5,
          }));
      });
    }

    /* ---------- 图例 / 脚注（默认不画；showBottomNotes 才画） ---------- */
    if (frame && hasNotes) {
      if (spec.legend) note(72, legendY, spec.legend, { size: 12.5 });
      if (spec.footer) note(72, footerY, spec.footer, { size: 14, opacity: 0.85 });
      if (spec.credit) {
        note(Math.max(72, W - 300), footerY + 26, spec.credit,
          { size: 12, opacity: 0.5 });
      }
    }

    runChecks(layoutSpec);
  } catch (err) {
    // mermaid 抛的不一定是 Error：parse 失败给的是 {str, message, hash} 普通对象，
    // 直接 String(err) 会变成 "[object Object]"，用户拿不到任何可定位的信息。
    var msg = err && err.message ? err.message
      : err && err.str ? err.str
      : (function () {
          try { return JSON.stringify(err); } catch (e) { return String(err); }
        })();
    if (err && err.stack && err instanceof Error) msg = err.stack;
    showError(msg);
  }
})();
