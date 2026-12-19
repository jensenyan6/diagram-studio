const sequenceSignalInk = "#000000";
const sequenceBarFill = "#C9DCEF";
const sequenceBarOutline = "#7C93B0";
const sequenceFragmentFill = "#EEE8F8";
const sequenceFragmentOutline = "#AA99C3";

function sequenceLifelines(svg) {
  return [...svg.querySelectorAll("line")].filter(
    line => /^actor\d+$/.test(line.id) || line.classList.contains("actor-line"),
  );
}

function spaceSequenceMessageLabels(svg) {
  const lanes = sequenceLifelines(svg).map(line => +line.getAttribute("x1"));
  const laneGap = 16;
  const arrowGap = 4;
  for (const arrow of svg.querySelectorAll("line[class^='messageLine'], path[class^='messageLine']")) {
    // Mermaid emits all lines of a message label immediately before its arrow.
    const labels = [];
    for (let label = arrow.previousElementSibling;
         label?.matches("text.messageText, foreignObject"); label = label.previousElementSibling) {
      labels.push(label);
    }
    if (!labels.length) continue;
    const boxes = labels.map(label => label.getBBox());
    const bottom = Math.max(...boxes.map(box => box.y + box.height));
    const shift = arrow.getBBox().y - arrowGap - bottom;
    // Wrapped self-call text can extend below the loop's top in Headless Shell.
    if (shift > 0 || (shift < 0 && arrow.matches("path"))) {
      for (const label of labels) {
        for (const row of [label, ...label.querySelectorAll("tspan[y]")]) {
          if (row.hasAttribute("y")) row.setAttribute("y", +row.getAttribute("y") + shift);
        }
      }
    }

    if (!arrow.matches("path")) continue;
    const start = arrow.getPointAtLength(0);
    const end = arrow.getPointAtLength(arrow.getTotalLength());
    if (Math.abs(end.x - start.x) > 2 || Math.abs(end.y - start.y) < 8) continue;
    if (boxes.every(box => box.x >= start.x + laneGap || box.x + box.width <= start.x - laneGap)) continue;
    const width = Math.max(...boxes.map(box => box.width));
    const next = Math.min(Infinity, ...lanes.filter(x => x > start.x + 12));
    const previous = Math.max(-Infinity, ...lanes.filter(x => x < start.x - 12));
    const rightRoom = next - start.x;
    const leftRoom = start.x - previous;
    const placeRight = rightRoom >= width + 2 * laneGap || rightRoom >= leftRoom;
    labels.forEach((label, index) => {
      const text = label.matches("text");
      const x = placeRight ? start.x + laneGap : start.x - laneGap;
      if (text) label.setAttribute("text-anchor", placeRight ? "start" : "end");
      label.setAttribute("x", !text && !placeRight ? x - boxes[index].width : x);
    });
    // The outer frame measures the relocated label, including space past the last lane.
    svg.style.overflow = "visible";
  }
}

function tightenSequenceNotes(svg) {
  for (const note of svg.querySelectorAll("rect.note")) {
    const title = note.parentNode.querySelector("text.noteText");
    if (!title) continue;
    const text = title.getBBox();
    if (!text.height) continue;
    note.setAttribute("y", text.y - 2);
    note.setAttribute("height", text.height + 4);
  }
}

function spaceSequenceOpening(svg) {
  const note = svg.querySelector("rect.note");
  const message = svg.querySelector("text.messageText");
  if (!note || !message) return;
  const noteBox = note.getBoundingClientRect();
  const messageTop = message.getBoundingClientRect().top;
  if (noteBox.bottom >= messageTop) return;
  const scale = svg.getScreenCTM().d;
  const actorBottom = Math.max(...[...svg.querySelectorAll("text.actor")].map(
    text => text.getBoundingClientRect().bottom,
  ).filter(bottom => bottom <= messageTop));
  const room = (messageTop - noteBox.bottom) / scale - 6;
  const shift = Math.min(room, (actorBottom - noteBox.top) / scale + 6);
  const title = note.parentNode.querySelector("text.noteText");
  if (!(shift > 0) || !title) return;
  for (const node of [note, title, ...title.querySelectorAll("tspan[y]")]) {
    if (node.hasAttribute("y")) node.setAttribute("y", +node.getAttribute("y") + shift);
  }
}

function styleSequenceFragments(svg) {
  for (const line of svg.querySelectorAll("line.loopLine")) {
    line.style.stroke = sequenceFragmentOutline;
    line.style.strokeWidth = "1px";
    line.style.strokeDasharray = "4 4";
  }
  for (const box of svg.querySelectorAll(".labelBox")) {
    const group = box.parentNode;
    const labels = [...group.querySelectorAll(":scope > text.labelText, :scope > text.loopText")];
    box.style.fill = sequenceFragmentFill;
    box.style.stroke = sequenceFragmentOutline;
    box.style.strokeWidth = "1px";
    if (group.parentNode === svg) {
      const foreground = group.cloneNode(false);
      svg.appendChild(foreground);
      foreground.append(box, ...labels);
    }
  }
}

function protectSequenceText(svg, paper, notePaper) {
  for (const text of svg.querySelectorAll("text.messageText, text.noteText, text.actor, text.labelText, text.loopText")) {
    // Keep the text above the geometry and mask only the immediate glyph edges.
    text.parentNode.appendChild(text);
    const note = text.classList.contains("noteText") && text.parentNode.querySelector("rect.note");
    const fill = note && getComputedStyle(note).fill;
    const halo = text.classList.contains("labelText") ? sequenceFragmentFill
      : note && notePaper ? notePaper : fill && fill !== "none" ? fill : paper;
    for (const glyphs of [text, ...text.querySelectorAll("tspan")]) {
      glyphs.dataset.sequenceHalo = "true";
      glyphs.style.paintOrder = "stroke fill";
      glyphs.style.stroke = halo;
      glyphs.style.strokeWidth = "2.5px";
      glyphs.style.strokeLinejoin = "round";
    }
  }
}

// A viewport decoration is independent of domain boundaries and lane grids.
const showBorder = (document.currentScript?.dataset.border ?? document.body?.dataset.border) === "true";
const diagramFrame = {inset:24, outside:showBorder?18:0, radius:12, stroke:"#78899a"};

function fitDiagramFrame(svg, content, paper, lineArt = false, visual = {}) {
  const ns = "http://www.w3.org/2000/svg";
  const {inset,outside,radius,stroke} = diagramFrame;
  const bounds = content.getBBox();
  const width = bounds.width + 2 * (inset + outside);
  const height = bounds.height + 2 * (inset + outside);
  const viewportW = Math.ceil(Math.max(width,(visual.minWidth||0)+2*outside));
  const viewportH = Math.ceil(Math.max(height,(visual.minHeight||0)+2*outside));
  const left = outside + (viewportW - width) / 2;
  const top = outside + (viewportH - height) / 2;
  const box = (attrs) => {
    const n = document.createElementNS(ns, "rect");
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    svg.insertBefore(n, content);
    return n;
  };
  box({ x: 0, y: 0, width: viewportW, height: viewportH, fill: paper });
  const frame = box({
    x: left, y: top, width: bounds.width + 2 * inset, height: bounds.height + 2 * inset,
    rx: radius, fill: "none", stroke: !showBorder ? "none" : lineArt ? "#424242" : stroke, "stroke-width": 1.5,
  });
  svg.setAttribute("width", viewportW);
  svg.setAttribute("height", viewportH);
  svg.setAttribute("viewBox", `0 0 ${viewportW} ${viewportH}`);
  content.setAttribute("transform", `translate(${left+inset-bounds.x},${top+inset-bounds.y})`);
  const outerBox = frame.getBoundingClientRect();
  const innerBox = content.getBoundingClientRect();
  const spacing = [
    innerBox.left-outerBox.left, innerBox.top-outerBox.top,
    outerBox.right-innerBox.right, outerBox.bottom-innerBox.bottom,
  ];
  if (spacing.some(n => Math.abs(n-inset) > .1))
    throw new Error(`外框留白不一致：${spacing.join(", ")}`);
  return [viewportW, viewportH];
}

const legacyLineArt = document.currentScript?.dataset.lineArt === "true";

function paintLegacyLineArt(container) {
  for (const node of container.querySelectorAll("*")) {
    const style = getComputedStyle(node);
    if (node instanceof HTMLElement) {
      node.style.setProperty("color", "#181818", "important");
      const background = style.backgroundColor;
      if (background !== "rgba(0, 0, 0, 0)") {
        node.style.setProperty("background", "#fff", "important");
      }
    } else if (node instanceof SVGGraphicsElement && !node.closest("mask")) {
      if (node.dataset.sequenceHalo) {
        node.style.setProperty("stroke", "#fff", "important");
      } else if (style.stroke !== "none" && style.stroke !== "rgb(0, 0, 0)") {
        node.style.setProperty("stroke", "#424242", "important");
      }
      if (style.fill !== "none" && !node.matches("g, svg, foreignObject")) {
        const ink = node.closest("marker, text")
          || node.matches("tspan, use, .arrowheadPath, .state-start, .start-state, .state-end, .fork-join");
        node.style.setProperty("fill", ink ? "#181818" : "#fff", "important");
      }
    }
  }
}

/* Compatibility renderers may paint more than one SVG in the same container. */
function fitLegacyFrame(container) {
  const {inset,outside,radius,stroke} = diagramFrame;
  const points = [];
  for (const svg of container.querySelectorAll("svg")) {
    if (svg.parentElement.closest("svg")) continue;
    const box=svg.getBBox(), scale=svg.getScreenCTM();
    if (!scale || !box.width || !box.height) continue;
    const corners = [];
    for (const x of [box.x,box.x+box.width])
      for (const y of [box.y,box.y+box.height])
        corners.push(new DOMPoint(x,y).matrixTransform(scale));
    const viewport=svg.getBoundingClientRect();
    const clip=getComputedStyle(svg).overflow!=="visible";
    const x0=Math.max(Math.min(...corners.map(p=>p.x)),clip?viewport.left:-Infinity);
    const y0=Math.max(Math.min(...corners.map(p=>p.y)),clip?viewport.top:-Infinity);
    const x1=Math.min(Math.max(...corners.map(p=>p.x)),clip?viewport.right:Infinity);
    const y1=Math.min(Math.max(...corners.map(p=>p.y)),clip?viewport.bottom:Infinity);
    if (x1>x0 && y1>y0) points.push({x:x0,y:y0},{x:x1,y:y1});
  }
  if (!points.length) throw new Error("无法测量外框内的绘图内容");
  const left=Math.min(...points.map(p=>p.x)), top=Math.min(...points.map(p=>p.y));
  const width=Math.max(...points.map(p=>p.x))-left;
  const height=Math.max(...points.map(p=>p.y))-top;
  const fullW=Math.ceil(width+2*(inset+outside));
  const fullH=Math.ceil(height+2*(inset+outside));
  const ringX=(fullW-width)/2-inset, ringY=(fullH-height)/2-inset;
  const old=container.getBoundingClientRect();
  const paper="#fff";
  if (legacyLineArt) paintLegacyLineArt(container);
  const outline=document.createElement("div");
  Object.assign(outline.style,{
    position:"absolute", left:`${ringX}px`, top:`${ringY}px`,
    boxSizing:"border-box", width:`${width+inset*2}px`, height:`${height+inset*2}px`,
    border:`1.5px solid ${legacyLineArt?"#424242":stroke}`, borderRadius:`${radius}px`, background:paper,
  });
  if (showBorder) container.before(outline);
  Object.assign(container.style,{
    position:"absolute", left:`${old.left+ringX+inset-left}px`, top:`${old.top+ringY+inset-top}px`,
    boxSizing:"border-box", margin:"0", width:`${old.width}px`, height:`${old.height}px`,
    overflow:"visible", background:"transparent", borderColor:"transparent",
  });
  document.documentElement.style.backgroundColor=paper;
  document.body.style.backgroundColor=paper;
  return [fullW,fullH];
}
