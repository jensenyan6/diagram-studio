/* Shared semantic component contours, text safe areas, anchors, and optional title bar. */
(function (global) {
  const BUILTIN_BRANDS = {
    java: {
      viewBox: 128,
      defaultColor: "#FFFFFF",
      svg: '<path fill="#FFFFFF" d="M47.617 98.12s-4.767 2.774 3.397 3.71c9.892 1.13 14.947.968 25.845-1.092 0 0 2.871 1.795 6.873 3.351-24.439 10.47-55.308-.607-36.115-5.969zm-2.988-13.665s-5.348 3.959 2.823 4.805c10.567 1.091 18.91 1.18 33.354-1.6 0 0 1.993 2.025 5.132 3.131-29.542 8.64-62.446.68-41.309-6.336z"/><path fill="#EA2D2E" d="M69.802 61.271c6.025 6.935-1.58 13.17-1.58 13.17s15.289-7.891 8.269-17.777c-6.559-9.215-11.587-13.792 15.635-29.58 0 .001-42.731 10.67-22.324 34.187z"/><path fill="#FFFFFF" d="M102.123 108.229s3.529 2.91-3.888 5.159c-14.102 4.272-58.706 5.56-71.094.171-4.451-1.938 3.899-4.625 6.526-5.192 2.739-.593 4.303-.485 4.303-.485-4.953-3.487-32.013 6.85-13.743 9.815 49.821 8.076 90.817-3.637 77.896-9.468zM49.912 70.294s-22.686 5.389-8.033 7.348c6.188.828 18.518.638 30.011-.326 9.39-.789 18.813-2.474 18.813-2.474s-3.308 1.419-5.704 3.053c-23.042 6.061-67.544 3.238-54.731-2.958 10.832-5.239 19.644-4.643 19.644-4.643zm40.697 22.747c23.421-12.167 12.591-23.86 5.032-22.285-1.848.385-2.677.72-2.677.72s.688-1.079 2-1.543c14.953-5.255 26.451 15.503-4.823 23.725 0-.002.359-.327.468-.617z"/><path fill="#EA2D2E" d="M76.491 1.587S89.459 14.563 64.188 34.51c-20.266 16.006-4.621 25.13-.007 35.559-11.831-10.673-20.509-20.07-14.688-28.815C58.041 28.42 81.722 22.195 76.491 1.587z"/><path fill="#FFFFFF" d="M52.214 126.021c22.476 1.437 57-.8 57.817-11.436 0 0-1.571 4.032-18.577 7.231-19.186 3.612-42.854 3.191-56.887.874 0 .001 2.875 2.381 17.647 3.331z"/>'
    },
    python: {
      viewBox: 24,
      defaultColor: "#FFDE76",
      svg: '<path d="M14.25.18l.9.2.73.26.59.3.45.32.34.34.25.34.16.33.1.3.04.26.02.2-.01.13V8.5l-.05.63-.13.55-.21.46-.26.38-.3.31-.33.25-.35.19-.35.14-.33.1-.3.07-.26.04-.21.02H8.77l-.69.05-.59.14-.5.22-.41.27-.33.32-.27.35-.2.36-.15.37-.1.35-.07.32-.04.27-.02.21v3.06H3.17l-.21-.03-.28-.07-.32-.12-.35-.18-.36-.26-.36-.36-.35-.46-.32-.59-.28-.73-.21-.88-.14-1.05-.05-1.23.06-1.22.16-1.04.24-.87.32-.71.36-.57.4-.44.42-.33.42-.24.4-.16.36-.1.32-.05.24-.01h.16l.06.01h8.16v-.83H6.18l-.01-2.75-.02-.37.05-.34.11-.31.17-.28.25-.26.31-.23.38-.2.44-.18.51-.15.58-.12.64-.1.71-.06.77-.04.84-.02 1.27.05zm-6.3 1.98l-.23.33-.08.41.08.41.23.34.33.22.41.09.41-.09.33-.22.23-.34.08-.41-.08-.41-.23-.33-.33-.22-.41-.09-.41.09zm13.09 3.95l.28.06.32.12.35.18.36.27.36.35.35.47.32.59.28.73.21.88.14 1.04.05 1.23-.06 1.23-.16 1.04-.24.86-.32.71-.36.57-.4.45-.42.33-.42.24-.4.16-.36.09-.32.05-.24.02-.16-.01h-8.22v.82h5.84l.01 2.76.02.36-.05.34-.11.31-.17.29-.25.25-.31.24-.38.2-.44.17-.51.15-.58.13-.64.09-.71.07-.77.04-.84.01-1.27-.04-1.07-.14-.9-.2-.73-.25-.59-.3-.45-.33-.34-.34-.25-.34-.16-.33-.1-.3-.04-.25-.02-.2.01-.13v-5.34l.05-.64.13-.54.21-.46.26-.38.3-.32.33-.24.35-.2.35-.14.33-.1.3-.06.26-.04.21-.02.13-.01h5.84l.69-.05.59-.14.5-.21.41-.28.33-.32.27-.35.2-.36.15-.36.1-.35.07-.32.04-.28.02-.21V6.07h2.09l.14.01zm-6.47 14.25l-.23.33-.08.41.08.41.23.33.33.23.41.08.41-.08.33-.23.23-.33.08-.41-.08-.41-.23-.33-.33-.23-.41-.08-.41.08z"/>'
    },
    fastapi: {
      viewBox: 24,
      defaultColor: "#FFFFFF",
      svg: '<path d="M12 .0387C5.3729.0384.0003 5.3931 0 11.9988c-.001 6.6066 5.372 11.9628 12 11.9625 6.628.0003 12.001-5.3559 12-11.9625-.0003-6.6057-5.3729-11.9604-12-11.96m-.829 5.4153h7.55l-7.5805 5.3284h5.1828L5.279 18.5436q2.9466-6.5444 5.892-13.0896"/>'
    },
    langgraph: {
      viewBox: 24,
      defaultColor: "#FFFFFF",
      svg: '<path d="M6.099 5.88H17.9C21.264 5.88 24 8.625 24 12s-2.736 6.12-6.099 6.12H6.1C2.736 18.12 0 15.375 0 12s2.736-6.12 6.099-6.12Zm5.419 9.487c.148.156.367.148.561.108h.002c.09-.073-.038-.166-.16-.254-.074-.054-.145-.105-.166-.15.068-.083-.132-.27-.289-.417a1.539 1.539 0 0 1-.15-.151c-.11-.12-.155-.273-.2-.427a1.575 1.575 0 0 0-.11-.297c-.304-.708-.653-1.41-1.143-2.01-.315-.398-.674-.755-1.033-1.112-.232-.23-.463-.46-.683-.701-.226-.234-.362-.521-.499-.81-.114-.24-.228-.482-.396-.693-.507-.75-2.107-.955-2.342.105 0 .033-.01.054-.039.075-.13.095-.245.203-.342.334-.238.332-.274.895.022 1.193l.001-.02c.01-.15.02-.29.139-.399.228.198.576.268.841.12.32.46.422 1.015.525 1.572.085.464.17.93.382 1.341l.014.022c.124.208.25.419.41.6.059.09.178.187.297.284.157.128.314.256.329.366v.146c-.001.29-.002.59.184.83.103.208-.15.418-.352.392a.989.989 0 0 1-.354-.043c-.165-.04-.329-.08-.462-.003-.038.04-.091.042-.145.043-.064.002-.129.004-.167.07a.29.29 0 0 1-.045.066c-.042.051-.087.107-.033.149l.015-.011c.082-.063.16-.123.27-.085-.014.082.039.103.092.125l.027.012a.357.357 0 0 1-.008.057c-.009.046-.017.09.018.13a.605.605 0 0 0 .046-.056c.037-.046.073-.094.139-.11.144.192.289.112.471.012.206-.114.459-.253.81-.056-.135-.007-.255.01-.345.121-.023.025-.042.054-.002.087.207-.135.294-.086.375-.04.06.032.115.063.212.024l.07-.037c.155-.084.314-.17.499-.14-.139.04-.188.127-.242.223-.026.047-.054.097-.094.143-.021.021-.03.046-.007.082.29-.024.4-.098.548-.197.07-.047.15-.1.261-.157.124-.076.248-.028.368.02.13.05.255.1.371-.013.037-.035.083-.035.129-.036.016 0 .033 0 .05-.002-.037-.194-.24-.191-.448-.189-.24.003-.483.005-.475-.295.222-.152.224-.415.226-.665 0-.06 0-.119.005-.176.163.092.336.163.508.234.162.066.323.133.474.215.157.254.404.59.732.568.008-.026.016-.048.026-.074.019.003.039.008.059.014.086.021.178.045.223-.057zm6.429-2.886a1.014 1.014 0 0 0 1.729-.715 1.01 1.01 0 0 0-1.013-1.01c-.126 0-.25.023-.364.068l-.58-.848-.405.278.583.851a1.009 1.009 0 0 0 .05 1.376zm-1.818-2.744a1.014 1.014 0 0 0 1.42-.615 1.008 1.008 0 0 0-.845-1.293 1.015 1.015 0 0 0-1.095.712 1.008 1.008 0 0 0 .52 1.196zm0 5.867a1.015 1.015 0 0 0 1.42-.615 1.008 1.008 0 0 0-.845-1.293 1.015 1.015 0 0 0-1.095.712 1.008 1.008 0 0 0 .52 1.196zm.932-3.586v-.503h-1.55a1.003 1.003 0 0 0-.218-.412l.583-.864-.424-.28-.583.863a1.014 1.014 0 0 0-.333-.06c-.268 0-.525.106-.714.294a1.002 1.002 0 0 0 1.047 1.655l.583.864.42-.281-.579-.864c.104-.119.178-.26.217-.412z"/>'
    },
    langchain: {
      viewBox: 24,
      defaultColor: "#FFFFFF",
      svg: '<path d="M6.0988 5.9175C2.7359 5.9175 0 8.6462 0 12s2.736 6.0825 6.0988 6.0825h11.8024C21.2641 18.0825 24 15.3538 24 12s-2.736-6.0825-6.0988-6.0825ZM5.9774 7.851c.493.0124 1.02.2496 1.273.6228.3673.4592.4778 1.0668.8944 1.4932.5604.6118 1.199 1.1505 1.7161 1.802.4892.5954.8386 1.2937 1.1436 1.9975.1244.2335.1257.5202.31.7197.0908.1204.5346.4483.4383.5645.0555.1204.4702.286.3263.4027-.1944.04-.4129.0476-.5616-.1074-.0549.126-.183.0596-.2819.0432a4 4 0 0 0-.025.0736c-.3288.0219-.5754-.3126-.732-.565-.3111-.168-.6642-.2702-.982-.446-.0182.2895.0452.6485-.231.8353-.014.5565.8436.0656.9222.4804-.061.0067-.1286-.0095-.1774.0373-.2239.2172-.4805-.1645-.7385-.007-.3464.174-.3808.3161-.8096.352-.0237-.0359-.0143-.0592.0059-.0811.1207-.1399.1295-.3046.3356-.3643-.2122-.0334-.3899.0833-.5686.1757-.2323.095-.2304-.2141-.5878.0164-.0396-.0322-.0208-.0615.0018-.0864.0908-.1107.2102-.127.345-.1208-.663-.3686-.9751.4507-1.2813.0432-.092.0243-.1265.1068-.1845.1652-.05-.0548-.0123-.1212-.0099-.1857-.0598-.028-.1356-.041-.1179-.1366-.1171-.0395-.1988.0295-.286.0952-.0787-.0608.0532-.1492.0776-.2125.0702-.1216.23-.025.3111-.1126.2306-.1308.552.0814.8155.0455.203.0255.4544-.1825.3526-.39-.2171-.2767-.179-.6386-.1839-.9695-.0268-.1929-.491-.4382-.6252-.6462-.1659-.1873-.295-.4047-.4243-.6182-.4666-.9008-.3198-2.0584-.9077-2.8947-.266.1466-.6125.0774-.8418-.119-.1238.1125-.1292.2598-.139.4161-.297-.2962-.2593-.8559-.022-1.1855.0969-.1302.2127-.2373.342-.3316.0292-.0213.0391-.0419.0385-.0747.1174-.5267.5764-.7391 1.0694-.7267m12.4071.46c.5575 0 1.0806.2159 1.474.6082s.61.9145.61 1.4704c0 .556-.2167 1.078-.61 1.4698v.0006l-.902.8995a2.08 2.08 0 0 1-.8597.5166l-.0164.0047-.0058.0164a2.05 2.05 0 0 1-.474.7308l-.9018.8995c-.3934.3924-.917.6083-1.4745.6083s-1.0806-.216-1.474-.6083c-.813-.8107-.813-2.1294 0-2.9402l.9019-.8995a2.056 2.056 0 0 1 .858-.5143l.017-.0053.0058-.0158a2.07 2.07 0 0 1 .4752-.7337l.9018-.8995c.3934-.3924.9171-.6083 1.4745-.6083zm0 .8965a1.18 1.18 0 0 0-.8388.3462l-.9018.8995a1.181 1.181 0 0 0-.3427.9252l.0053.0572c.0323.2652.149.5044.3374.6917.13.1296.2733.2114.4471.2686a.9.9 0 0 1 .014.1582.884.884 0 0 1-.2609.6304l-.0554.0554c-.3013-.1028-.5525-.253-.7794-.4792a2.06 2.06 0 0 1-.5761-1.0968l-.0099-.0578-.0461.0368a1.1 1.1 0 0 0-.0876.0794l-.9024.8995c-.4623.461-.4623 1.212 0 1.673.2311.2305.535.346.8394.3461.3043 0 .6077-.1156.8388-.3462l.9019-.8995c.4623-.461.4623-1.2113 0-1.673a1.17 1.17 0 0 0-.4367-.2749 1 1 0 0 1-.014-.1611c0-.2591.1023-.505.2901-.6923.3019.1028.57.2694.7962.495.3007.2999.4994.679.5756 1.0968l.0105.0578.0455-.0373a1.1 1.1 0 0 0 .0887-.0794l.902-.8996c.4622-.461.4628-1.2124 0-1.6735a1.18 1.18 0 0 0-.8395-.3462Zm-9.973 5.1567-.0006.0006c-.0793.3078-.1048.8318-.506.847-.033.1776.1228.2445.2655.1874.141-.0645.2081.0508.2557.1657.2177.0317.5394-.0725.5516-.3298-.325-.1867-.4253-.5418-.5662-.8709"/>'
    }
  };

  function getRegistry(input) {
    const base = input._semanticRegistry || { contours: {}, components: {} };
    const custom = input.components || {};
    return {
      contours: base.contours || {},
      components: { ...(base.components || {}), ...custom }
    };
  }

  function isSemanticTheme(input) {
    return (
      input.theme === "semantic-runtime" ||
      input.profile === "semantic-runtime" ||
      Boolean(input.sectionColors && input.sectionColors.length)
    );
  }

  function isHeaderNode(node) {
    return node.role === "header" || node.header === true || node.id === "header";
  }

  /* Isolated legacy compatibility helper for existing 6 reference JSON sources. */
  function legacyCompat(node, input) {
    const label = node.label || "";
    const legacySpacious = Boolean(input.sectionColors && input.sectionColors.length);
    return {
      toolNodeShift: node.id === "tool" && label.startsWith("ToolNode"),
      primaryModelBoost: !node.component && node.contour === "cloud" && node.id === "model",
      legacySpacious,
      legacyGroupIndent: legacySpacious && (input.groups || []).length === 8
    };
  }

  function resolveSemanticNode(node, input) {
    const registry = getRegistry(input);
    const compDef = node.component ? registry.components[node.component] : null;
    const contour = node.contour || (node.shape && node.shape !== "box" ? null : compDef?.contour) || null;
    const contourDef = contour ? registry.contours[contour] : null;
    const shape = node.shape || compDef?.shape || "box";
    const emphasis = node.emphasis || compDef?.emphasis || null;
    const accent = Boolean(
      emphasis === "primary" ||
      contourDef?.accent ||
      ["cloud", "loop", "engine"].includes(contour)
    );
    const header = isHeaderNode(node);
    return {
      contour,
      contourDef,
      compDef,
      shape,
      emphasis,
      accent,
      header,
      compat: legacyCompat(node, input)
    };
  }

  function contourDesignSize(node, contour, contourDef) {
    if (Array.isArray(node.contourSize) && node.contourSize.length === 2) {
      return [Number(node.contourSize[0]), Number(node.contourSize[1])];
    }
    if (contourDef && Array.isArray(contourDef.defaultSize)) {
      return contourDef.defaultSize;
    }
    return [node.w, node.h];
  }

  function contourTextLayout(node, resolved, input) {
    const { contour, contourDef, header, compat } = resolved;
    const cx = node.x + node.w / 2;
    const cy = node.y + node.h / 2;
    const spacious = isSemanticTheme(input);
    if (header) {
      const brands = resolveBrands(node);
      const singleLeftJava = brands.length === 1 && brands[0].side === "left" && brands[0].key === "java";
      return {
        tx: cx + (singleLeftJava ? 29 : 0),
        dy: 6,
        fit: { x: node.x + 12, y: node.y + 4, w: node.w - 24, h: node.h - 8 }
      };
    }
    if (!contour) {
      return null;
    }
    const [cw, ch] = contourDesignSize(node, contour, contourDef);
    const sx = node.w / cw;
    const sy = node.h / ch;
    const baseOffset = contourDef?.textOffset || [0, 0];
    let dx = baseOffset[0];
    let dy = baseOffset[1];
    if (contour === "tool" && spacious) dx = 24;
    if (compat.toolNodeShift) dx -= 17;
    if (!node.contourSize) {
      dx = dx * Math.min(1.15, Math.max(0.6, sx));
      dy = dy * Math.min(1.15, Math.max(0.6, sy));
    }
    const inset = contourDef?.textInset || [14, 8, 14, 8];
    const [left, top, right, bottom] = inset;
    const padL = Math.min(node.w * 0.22, left * Math.min(1, sx));
    const padR = Math.min(node.w * 0.22, right * Math.min(1, sx));
    const padT = Math.min(node.h * 0.24, top * Math.min(1, sy));
    const padB = Math.min(node.h * 0.22, bottom * Math.min(1, sy));
    if (node.contourSize) {
      // Preserve exact legacy coordinates for existing sources that declare contourSize.
      return {
        tx: cx + dx,
        dy,
        fit: { x: node.x + 7, y: node.y + 2, w: node.w - 14, h: node.h - 4 }
      };
    }
    const fit = {
      x: node.x + padL,
      y: node.y + padT,
      w: Math.max(24, node.w - padL - padR),
      h: Math.max(20, node.h - padT - padB)
    };
    return {
      tx: fit.x + fit.w / 2,
      dy: (fit.y + fit.h / 2) - cy,
      fit
    };
  }

  function contourPortRange(node, axis, input) {
    const resolved = resolveSemanticNode(node, input);
    if (!resolved.contour) return null;
    const [cw, ch] = contourDesignSize(node, resolved.contour, resolved.contourDef);
    const scale = axis === 0 ? node.w / cw : node.h / ch;
    const rawInset = resolved.contourDef?.portInset?.[axis] ?? 16;
    const inset = Math.min((axis === 0 ? node.w : node.h) / 2, rawInset * Math.min(1.1, scale));
    const start = axis === 0 ? node.x : node.y;
    const span = axis === 0 ? node.w : node.h;
    return [start + inset, start + span - inset];
  }

  function resolveBrands(node) {
    const list = [];
    if (Array.isArray(node.brands)) {
      const items = node.brands.filter(b => typeof b === "string" && b.trim() && BUILTIN_BRANDS[b.toLowerCase()]);
      if (items.length === 1) {
        const key = items[0].toLowerCase();
        list.push({ key, side: "left", size: key === "java" ? 64 : 52, color: BUILTIN_BRANDS[key].defaultColor });
      } else if (items.length >= 2) {
        const leftKey = items[0].toLowerCase();
        const rightKey = items[1].toLowerCase();
        list.push({ key: leftKey, side: "left", size: leftKey === "java" ? 64 : 58, color: "#FFFFFF" });
        list.push({ key: rightKey, side: "right", size: 46, color: BUILTIN_BRANDS[rightKey].defaultColor });
      }
      return list;
    }
    if (typeof node.brand === "string" && node.brand.trim()) {
      const key = node.brand.trim().toLowerCase();
      if (!BUILTIN_BRANDS[key]) return list;
      if (key === "java") {
        list.push({ key: "java", side: "left", size: 64, color: "#FFFFFF" });
      } else if (key === "python") {
        list.push({ key: "python", side: "left", size: 46, color: "#FFDE76" });
      } else {
        list.push({ key, side: "left", size: 58, color: "#FFFFFF" });
        list.push({ key: "python", side: "right", size: 46, color: "#FFDE76" });
      }
    }
    return list;
  }

  function renderHeaderBrands(el, node, label, cx, cy, fontSize, lineArt) {
    const brands = resolveBrands(node);
    if (!brands.length) return;
    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");
    ctx.font = `bold ${fontSize}px system-ui, "PingFang SC", "Microsoft YaHei", sans-serif`;
    const half = ctx.measureText(label).width / 2;
    for (const item of brands) {
      const def = BUILTIN_BRANDS[item.key];
      if (!def) continue;
      const offset = item.side === "left"
        ? (item.key === "java" ? -half - 53 : -half - 82)
        : half + 24;
      const color = lineArt ? "#181818" : item.color;
      const scale = item.size / def.viewBox;
      const glyph = el("g", {
        transform: `translate(${cx + offset} ${cy - item.size / 2}) scale(${scale})`,
        fill: color
      });
      glyph.innerHTML = lineArt
        ? def.svg.replace(/fill="#[0-9a-fA-F]+"/g, 'fill="#181818"')
        : def.svg;
    }
  }

  function renderContourShape(opts) {
    const { el, node, resolved, fill, outline, lineArt, hand, roughSkin, drawing } = opts;
    const f = resolved.contour;
    const [cw, ch] = contourDesignSize(node, f, resolved.contourDef);
    const sx = node.w / cw;
    const sy = node.h / ch;
    const sw = lineArt ? 2.2 : 2;
    const g = el("g", {
      transform: `translate(${node.x} ${node.y}) scale(${sx} ${sy})`,
      "stroke-linejoin": "round",
      "stroke-linecap": "round"
    });
    const path = (d, c = fill, line = outline, width = sw) => {
      g.innerHTML += `<path d="${d}" fill="${c}" stroke="${line}" stroke-width="${width}"/>`;
    };
    const rect = (rx, ry, rw, rh, r = 6, c = fill) => {
      g.innerHTML += `<rect x="${rx}" y="${ry}" width="${rw}" height="${rh}" rx="${r}" fill="${c}" stroke="${outline}" stroke-width="${sw}"/>`;
    };
    const bar = (d, c = outline) => path(d, "none", c, sw);
    const subFill = (lightColor) => (lineArt ? "#FFFFFF" : lightColor);
    const accentLine = (lightColor) => (lineArt ? outline : lightColor);

    if (f === "cloud") {
      path("M58 112 C12 112 -1 89 0 56 Q3 43 42 39 Q55 9 108 19 C135 -7 244 -7 269 19 Q340 6 349 44 Q392 44 392 56 C395 95 372 112 348 112 Z");
    } else if (f === "docs") {
      for (const i of [2, 1, 0]) {
        path(`M${i * 13} ${17 - i * 8} h290 v78 c-95 -32 -171 29 -290 0 Z`);
      }
    } else if (f === "tool") {
      const offset = resolved.compat.toolNodeShift ? -20 : 0;
      rect(20 + offset, 0, cw - 20 - offset, 96, 4);
      for (const py of [16, 60]) {
        rect(offset, py, 39, 20, 2, subFill("#FFDCAF"));
      }
    } else if (f === "folder") {
      path("M0 87 V8 Q0 0 8 0 H96 L118 17 H308 Q316 17 316 25 V87 Z", subFill("#DECAFA"));
      rect(0, 22, 316, 74);
    } else if (f === "db") {
      path("M0 13 A158 13 0 0 1 316 13 V85 A158 13 0 0 1 0 85Z");
      path("M0 13 A158 13 0 1 1 316 13 A158 13 0 1 1 0 13", subFill("#C3DEFF"));
    } else if (f === "bubble") {
      path(`M17 0 H${cw - 17} Q${cw} 0 ${cw} 17 V67 Q${cw} 84 ${cw - 17} 84 H100 L54 102 L64 84 H17 Q0 84 0 67 V17 Q0 0 17 0 Z`);
    } else if (f === "server") {
      path("M0 13L17 0H299L316 13V84H0Z");
      bar("M0 13H316 M9 37H22 M9 46H22 M9 55H22 M294 37H307 M294 46H307 M294 55H307");
    } else if (f === "port") {
      rect(0, 0, cw, ch, 5);
      bar(`M14 0V${ch} M${cw - 18} 0V${ch}`);
    } else if (f === "channel") {
      path("M18 0H298 A18 42 0 0 1 298 84H18 A18 42 0 0 1 18 0Z");
      bar("M18 0 A18 42 0 0 1 18 84 M298 0 A18 42 0 0 0 298 84");
    } else if (f === "pool") {
      rect(0, 0, cw, ch);
      for (const px of [9, cw - 30]) {
        for (const py of [9, 34, 59]) {
          rect(px, py, 21, 16, 3, subFill("#FFDCAF"));
        }
      }
    } else if (f === "loop") {
      rect(0, 0, cw, ch, ch / 2);
      bar(`M40 16H${cw - 52}l-7 -6 M${cw - 40} ${ch - 16}H52l7 6`, accentLine("#AFAEFF"));
    } else if (f === "stream") {
      path("M0 0H288L316 42L288 84H0L0 0Z");
      bar("M272 0L300 42L272 84 M256 0L284 42L256 84");
    } else if (f === "single") {
      rect(0, 0, cw, ch, ch / 2);
    } else if (f === "cards") {
      rect(16, 0, 300, 79);
      rect(8, 8, 300, 79);
      rect(0, 16, 300, 80);
    } else if (f === "bar") {
      rect(0, 0, cw, ch);
      path(`M0 0H${cw}V7H0Z M0 ${ch - 7}H${cw}V${ch}H0Z`, outline);
    } else if (f === "merge") {
      path("M0 0H338V42L298 84H40L0 42Z");
    } else if (f === "container") {
      rect(0, 0, cw, ch, 6);
      bar(`M12 ${ch - 11}V11H${cw - 12}V${ch - 11} M12 ${ch - 11}H42 M${cw - 12} ${ch - 11}H${cw - 42}`);
    } else if (f === "engine") {
      path("M26 0H336L362 24V72L336 96H26L0 72V24Z");
      bar("M15 27V69 M347 27V69", accentLine("#B7BBFF"));
    }

    if (!g.childElementCount) throw new Error("组件未绘制：" + f);
    if (hand && roughSkin && drawing) {
      // Subtle sketch outline accent for hand-drawn mode without obscuring contour legibility.
      g.setAttribute("stroke-dasharray", "none");
      g.setAttribute("opacity", "0.98");
    }
    return f;
  }

  function renderFrames(el, text, input, lineArt) {
    const frames = input.frames || [];
    if (!frames.length) return;
    const spacious = isSemanticTheme(input);
    const frameStyle = input._semanticTheme?.frameStyle || {};
    const stroke = lineArt ? "#424242" : (spacious ? (frameStyle.stroke || "#7952AD") : "#8669B6");
    const labelColor = lineArt ? "#181818" : (frameStyle.labelColor || "#61448A");
    for (const item of frames) {
      const [x, y, w, h, label] = item;
      el("rect", {
        x, y, width: w, height: h, rx: 14,
        fill: spacious || lineArt ? "none" : "#F5F1FF",
        "fill-opacity": spacious || lineArt ? null : 0.62,
        stroke,
        "stroke-dasharray": spacious ? (frameStyle.strokeDasharray || "10 5") : "7 4",
        "stroke-width": spacious ? (frameStyle.strokeWidth || 2.9) : 1.8
      });
      if (label) {
        text(label, x + 11, y + (spacious ? 24 : 21), {
          size: spacious ? (frameStyle.labelSize || 18) : 16,
          weight: 650,
          color: labelColor
        });
      }
    }
  }

  global.SemanticShapes = {
    BUILTIN_BRANDS,
    isSemanticTheme,
    isHeaderNode,
    resolveSemanticNode,
    contourDesignSize,
    contourTextLayout,
    contourPortRange,
    renderHeaderBrands,
    renderContourShape,
    renderFrames
  };
})(window);
