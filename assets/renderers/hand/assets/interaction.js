/* 服务交互图（interaction）— 手绘皮肤
 * ---------------------------------------------------------------
 * 与 标准渲染器的 interaction 共用同一份 spec 与路由规则：
 * 自由坐标、编号边、形状（service / store / queue / actor / platform）、浅/深主题。
 */
(function () {
  const spec = JSON.parse(document.getElementById("spec").textContent);
  const dark = spec.theme === "dark";
  const P = dark ? {
    bg: "#0f1622", node: "#141d2e", nodeAlt: "#101827", accentFill: "#16301f",
    svcFill: "#141d2e", storeFill: "#1a2320", queueFill: "#2a2418", platformFill: "#101827",
    stroke: "#3c4c66", ink: "#e7eef8", muted: "#93a2b8", accent: "#3ecf7a",
    line: "#4a5a73",
  } : {
    bg: "#fbfaf6", node: "#ffffff", nodeAlt: "#f4f7fb", accentFill: "#E7F5EC",
    svcFill: "#F7FBFE", storeFill: "#e3f4ef", queueFill: "#FCF4E2", platformFill: "#e7edff",
    stroke: "#2f2f2f", ink: "#2f2f2f", muted: "#5b6470", accent: "#2e8b57",
    line: "#546d8c",
  };
  const FONT = "'LXGW WenKai', Kai, 'Kaiti SC', STKaiti, 'Bradley Hand', cursive";

  const nodes = (spec.nodes || []).map((n) => ({ ...n }));
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  if (!nodes.length) throw new Error("interaction 需要至少一个 node");
  const edges = spec.edges || [];
  const M = spec.margin || 48;

  function nodeSize(n) {
    const label = n.label || "";
    const sub = n.sub || "";
    const tw = Math.max(measure(label, { size: 14, weight: "bold" }), sub ? measure(sub, { size: 12 }) : 0);
    if (n.w && n.h) return { w: n.w, h: n.h };
    switch (n.shape) {
      case "store": return { w: Math.max(150, tw + 36), h: 84 };
      case "queue": return { w: Math.max(180, tw + 40), h: 76 };
      case "actor": return { w: Math.max(90, tw + 24), h: 104 };
      case "platform": return { w: Math.max(320, tw + 60), h: 68 };
      default: return { w: Math.max(180, tw + 40), h: sub ? 84 : 64 };
    }
  }

  let maxX = 0;
  let maxY = 0;
  nodes.forEach((n) => {
    Object.assign(n, nodeSize(n));
    maxX = Math.max(maxX, n.x + n.w);
    maxY = Math.max(maxY, n.y + n.h);
  });
  const W = Math.ceil(spec.width || (maxX + M));
  const H = Math.ceil(spec.height || (maxY + M + ((spec.showTitle === true && spec.title) ? 76 : 0)));
  canvas.setAttribute("width", W);
  canvas.setAttribute("height", H);
  canvas.setAttribute("viewBox", `0 0 ${W} ${H}`);

  canvas.closest(".frame").style.backgroundColor = P.bg;

  let seed = 5;
  const opts = (o) => ({
    stroke: o.stroke || P.stroke, strokeWidth: o.width == null ? 1.3 : o.width,
    fill: o.fill || "none", fillStyle: "solid",
    roughness: o.roughness == null ? 0.6 : o.roughness, seed: seed++,
    strokeLineDash: o.dash || undefined,
  });

  function label(x, y, s, o) {
    textEl(x, y, s, {
      size: o.size || 13, weight: o.weight || "normal",
      anchor: o.anchor || "start", color: o.color || P.ink,
    });
  }

  if (spec.showTitle === true && spec.title) {
    textEl(M, 34, spec.title, { size: 22, weight: "bold", color: P.ink });
    if (spec.subtitle) textEl(M, 58, spec.subtitle, { size: 13, color: P.muted });
  }

  /* ---------- 节点 ---------- */
  nodes.forEach((n) => {
    const stroke = n.accent ? P.accent : dark ? P.stroke
      : ({platform:"#617cc2",store:"#438d87",queue:"#aa7736"})[n.shape] || P.stroke;
    const fill = n.accent ? P.accentFill
      : n.shape === "store" ? P.storeFill
      : n.shape === "queue" ? P.queueFill
      : n.shape === "platform" ? P.platformFill
      : P.svcFill;
    const { x, y, w, h } = n;
    if (n.shape === "store") {
      const ry = 9;
      canvas.appendChild(rc.path(
        `M ${x},${y + ry} V ${y + h - ry} A ${w / 2},${ry} 0 0 0 ${x + w},${y + h - ry} V ${y + ry}`,
        opts({ stroke, fill }),
      ));
      canvas.appendChild(rc.ellipse(x + w / 2, y + ry, w, ry * 2, opts({ stroke, fill })));
    } else if (n.shape === "queue") {
      canvas.appendChild(rc.rectangle(x, y, w, h, opts({ stroke, fill, roughness: 0.4 })));
      canvas.appendChild(rc.line(x + 18, y + 5, x + 18, y + h - 5, opts({ stroke, width: 0.9 })));
      canvas.appendChild(rc.line(x + 30, y + 5, x + 30, y + h - 5, opts({ stroke, width: 0.9 })));
    } else if (n.shape === "platform") {
      canvas.appendChild(rc.rectangle(x, y, w, h, opts({ stroke, fill, roughness: 0.5 })));
    } else if (n.shape === "actor") {
      const cx = x + w / 2;
      canvas.appendChild(rc.circle(cx, y + 16, 20, opts({ stroke, fill: "none" })));
      canvas.appendChild(rc.line(cx, y + 26, cx, y + 56, opts({ stroke, width: 1.4 })));
      canvas.appendChild(rc.line(cx - 16, y + 36, cx + 16, y + 36, opts({ stroke, width: 1.4 })));
      canvas.appendChild(rc.line(cx, y + 56, cx - 14, y + 76, opts({ stroke, width: 1.4 })));
      canvas.appendChild(rc.line(cx, y + 56, cx + 14, y + 76, opts({ stroke, width: 1.4 })));
    } else {
      canvas.appendChild(rc.rectangle(x, y, w, h, opts({ stroke, fill })));
    }
    const cx = x + w / 2;
    if (n.sub) {
      label(cx, y + h / 2 - 4, n.label || "", { size: 14, weight: "bold", anchor: "middle" });
      label(cx, y + h / 2 + 16, n.sub, { size: 12, anchor: "middle", color: P.muted });
    } else {
      const ly = n.shape === "actor" ? y + h - 10 : y + h / 2 + 5;
      label(cx, ly, n.label || "", { size: 14, weight: "bold", anchor: "middle" });
    }
    recordNode(x, y, w, h, `节点「${n.label || n.id}」`);
  });

  /* ---------- 路由 ---------- */
  function route(a, b, e) {
    if (e.points) return e.points.map((p) => [...p]);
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
      const d = [
        [p[0] - x1, [x1, p[1]]], [x2 - p[0], [x2, p[1]]],
        [p[1] - y1, [p[0], y1]], [y2 - p[1], [p[0], y2]],
      ].sort((m, n) => m[0] - n[0]);
      return d[0][1];
    }
    return [Math.max(x1, Math.min(x2, p[0])), Math.max(y1, Math.min(y2, p[1]))];
  }



  const drawn = [];
  edges.forEach((e) => {
    const a = byId[e.from];
    const b = byId[e.to];
    if (!a || !b) return;
    const pts = route(a, b, e);
    const wasV0 = pts.length > 1 && Math.abs(pts[0][0] - pts[1][0]) < 0.5;
    const wasV1 = pts.length > 1 && Math.abs(pts[pts.length - 2][0] - pts[pts.length - 1][0]) < 0.5;
    pts[0] = clampToBox(a, pts[0]);
    pts[pts.length - 1] = clampToBox(b, pts[pts.length - 1]);
    if (pts.length > 1) {
      if (wasV0) pts[1][0] = pts[0][0]; else pts[1][1] = pts[0][1];
      if (wasV1) pts[pts.length - 2][0] = pts[pts.length - 1][0];
      else pts[pts.length - 2][1] = pts[pts.length - 1][1];
    }

    const accent = e.accent || e.color === "accent";
    const stroke = accent ? P.accent : (e.color || P.line);
    canvas.appendChild(rc.linearPath(pts, opts({
      stroke, width: accent ? 1.8 : 1.3, dash: e.dashed ? [5, 4] : undefined,
    })));
    // 箭头（不依赖 marker）
    const p1 = pts[pts.length - 2];
    const p2 = pts[pts.length - 1];
    const ang = Math.atan2(p2[1] - p1[1], p2[0] - p1[0]);
    for (const d of [Math.PI / 7, -Math.PI / 7]) {
      const t = ang + d;
      canvas.appendChild(rc.line(
        p2[0], p2[1], p2[0] - 12 * Math.cos(t), p2[1] - 12 * Math.sin(t),
        opts({ stroke, width: accent ? 1.6 : 1.2 }),
      ));
    }
    if (e.both) {
      const ang2 = Math.atan2(pts[0][1] - pts[1][1], pts[0][0] - pts[1][0]);
      for (const d of [Math.PI / 7, -Math.PI / 7]) {
        const t = ang2 + d;
        canvas.appendChild(rc.line(
          pts[0][0], pts[0][1], pts[0][0] - 12 * Math.cos(t), pts[0][1] - 12 * Math.sin(t),
          opts({ stroke, width: accent ? 1.6 : 1.2 }),
        ));
      }
    }
    recordArrow(pts, `边「${e.from}→${e.to}」`);
    drawn.push({e, pts});
  });

  placeInteractionLabels(drawn, nodes,
    label=>textEl(0, 0, label, {size:12, color:P.muted, anchor:"middle"}), message=>warn("交互图", message), W, H);
  runChecks({ ...spec, width: W, height: H });
})();
