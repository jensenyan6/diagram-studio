#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 mermaid 图渲染成 PNG，并顺带跑四项几何自查。

用法：
    python3 render.py <file.md|file.mmd>              # 每个 mermaid 块出一张 PNG
    python3 render.py <file.md> -o /tmp/out           # 指定输出目录
    python3 render.py <file.md> --only 3              # 只渲染第 3 张（1 起）
    python3 render.py <file.md> --check               # 加跑几何自查
    python3 render.py <file.md> --width 1600          # 视口宽（默认 1300）

环境变量：
    CHROME       Chrome 可执行文件路径

渲染页面里内联了泳道补齐补丁（mermaid 10.x 把时序图泳道线写死到 y=2000，
图高超过 2000px 时底部箭头会悬空），所以出图即是修好的图。
"""
import argparse
import atexit
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILL.parents[2] / "scripts"))
from release_info import mermaid_path
CHROME_CANDIDATES = [
    os.environ.get("CHROME"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    shutil.which("google-chrome"),
    shutil.which("chromium"),
]

# 页面容器样式（与 references/tokens.md 的「图容器 / 打印」一致）
PAGE_CSS = """
  body { margin:0; padding:24px; background:#fff; }
  .diagram { background:#fcfdfe; border:1px solid #e3e7ec;
             border-radius:8px; padding:20px 24px; display:inline-block;
             font-family:-apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB",
                         "Microsoft YaHei", "Source Han Sans SC", "Noto Sans CJK SC", sans-serif; }
  .mermaid { text-align:center; }
  .mermaid svg { max-width:none !important; }   /* 别让 body 宽度反过来压缩图 */
  #__report { display:none; }
"""

# 四项几何自查：渲染后跑，结果写进 #__report 供 --dump-dom 取回
CHECK_JS = r"""
function __box(sel){ var e=document.querySelector(sel); return e? e.getBoundingClientRect():null; }
function __textBounds(node){
  var rs=[], w=document.createTreeWalker(node, NodeFilter.SHOW_TEXT), n;
  while((n=w.nextNode())){
    var s=n.nodeValue, a=0, b=s.length-1;
    while(a<s.length && !/\S/.test(s[a])) a++;
    while(b>=0 && !/\S/.test(s[b])) b--;
    if(b<a) continue;
    var r=document.createRange(); r.setStart(n,a); r.setEnd(n,b+1);
    var x=r.getBoundingClientRect(); if(x.width||x.height) rs.push([x.left,x.top,x.right,x.bottom]);
  }
  if(!rs.length) return null;
  return [Math.min.apply(null,rs.map(function(r){return r[0];})),
          Math.min.apply(null,rs.map(function(r){return r[1];})),
          Math.max.apply(null,rs.map(function(r){return r[2];})),
          Math.max.apply(null,rs.map(function(r){return r[3];}))];
}
function __runChecks(svg){
  var rep = {};
  if(!svg) return {error:'no svg'};

  // ① 分层图：各层框宽度（差 ≤1% 视为齐）
  //    只对分层架构图有意义 —— 流程图的子图本来就该宽窄不一
  if(__opts.layered){
    var clusters = [].slice.call(svg.querySelectorAll('g.cluster'));
    if(clusters.length > 1){
      var ws = clusters.map(function(c){
        var r = c.querySelector('rect');
        return r ? Math.round(+r.getAttribute('width')) : Math.round(c.getBBox().width);
      });
      var lo = Math.min.apply(null,ws), hi = Math.max.apply(null,ws);
      rep.layers = { widths: ws, spread_pct: +(((hi-lo)/hi)*100).toFixed(2) };
    }
  }

  // ② 时序图：泳道是否覆盖到最后一条消息
  if(svg.querySelector('.messageText')){
    var verts = sequenceLifelines(svg);
    var msgs = [].slice.call(svg.querySelectorAll('line[class^=messageLine]'));
    var bottom = function(els){ return els.length? Math.max.apply(null, els.map(function(l){
        return Math.max(+l.getAttribute('y1'), +l.getAttribute('y2')); })) : 0; };
    rep.lifelines = { covers_last_message: bottom(verts) >= bottom(msgs) - 0.5,
                      lifeline_bottom: +bottom(verts).toFixed(1),
                      last_message: +bottom(msgs).toFixed(1) };

    // ②b 消息端点是否都落在激活条上（渲染前已自动补齐）
    var acts = [].slice.call(svg.querySelectorAll('rect[class^=activation]'))
      .filter(function(r){ return getComputedStyle(r).display !== 'none'; });
    var eps = [];
    msgs.forEach(function(l){
      var x1 = +l.getAttribute('x1'), x2 = +l.getAttribute('x2');
      eps.push([x1, +l.getAttribute('y1'), x2 > x1 ? 'right' : 'left']);
      eps.push([x2, +l.getAttribute('y2'), x2 > x1 ? 'left' : 'right']);
    });
    [].slice.call(svg.querySelectorAll('path[class^=messageLine]')).forEach(function(p){
      var L = p.getTotalLength();
      var a = p.getPointAtLength(0), b = p.getPointAtLength(L);
      eps.push([a.x, a.y]); eps.push([b.x, b.y]);
    });
    var offPts = eps.filter(function(pt){
      return !acts.some(function(r){
        var x = +r.getAttribute('x'), w = +r.getAttribute('width');
        var y = +r.getAttribute('y'), h = +r.getAttribute('height');
        if(pt[2]){
          var edge = pt[2] === 'right' ? x + w : x;
          return Math.abs(pt[0] - edge) <= 0.25
            && pt[1] >= y - 0.25 && pt[1] <= y + h + 0.25;
        }
        return pt[0] >= x - 1.5 && pt[0] <= x + w + 1.5
            && pt[1] >= y - 1.5 && pt[1] <= y + h + 1.5;
      });
    });
    var sloped = msgs.filter(function(l){
      return Math.abs(+l.getAttribute('y1') - +l.getAttribute('y2')) > 0.25;
    }).length;
    var off = offPts.length;
    rep.activation = { endpoints: eps.length, off: off, sloped: sloped,
                       fixed: +(svg.getAttribute('data-act-fixed') || 0),
                       plated: +(svg.getAttribute('data-act-plated') || 0) };
  }

  // ③ 文字有没有被裁（>1.5px 就是裁了）
  var nodes = [].slice.call(svg.querySelectorAll('g.node'));
  var radii = [];
  nodes.forEach(function(nd){
    var t = __textBounds(nd), box = nd.querySelector('rect,circle,polygon');
    if(!t || !box) return;
    var b = box.getBoundingClientRect();
    radii.push(+Math.max(b.left-t[0], t[2]-b.right, b.top-t[1], t[3]-b.bottom).toFixed(1));
  });
  if(radii.length) rep.clipping = { max_px: Math.max.apply(null, radii),
                                    over_1_5px: radii.filter(function(r){ return r > 1.5; }).length };

  // ④ 孤立节点：mermaid 10.x 的连线是 <path id="L-<源>-<目标>-<n>">，
  //    没有 <a href> 可查，所以从连线 id 里反解出被连过的节点。
  //    只有流程图有这套 id，其它图型跳过（否则会把所有节点都报成孤立）
  var links = [].slice.call(svg.querySelectorAll('path[id^="L-"]'));
  if(links.length){
    var connected = {};
    links.forEach(function(p){
      (p.getAttribute('id') || '').replace(/^L-/, '').replace(/-\d+$/, '')
        .split('-').forEach(function(x){ if(x) connected[x] = 1; });
    });
    rep.orphans = nodes.map(function(n){
      return (n.getAttribute('id') || '').replace(/^flowchart-/, '').replace(/-\d+$/, '');
    }).filter(function(id){ return id && !connected[id]; });
  }

  // Sample curved SVG paths in the same screen coordinate system.
  var paths = links.filter(function(p){
    return getComputedStyle(p).stroke !== "none" && getComputedStyle(p).opacity !== "0";
  }).map(function(p){
    var matrix = p.getScreenCTM(), length = p.getTotalLength();
    var steps = Math.min(160, Math.max(2, Math.ceil(length / 5)));
    return {id: p.id, points: Array.from({length: steps + 1}, function(_, i){
      var point = p.getPointAtLength(length * i / steps);
      return point.matrixTransform(matrix);
    })};
  });
  function crosses(a,b,c,d){
    function side(p,q,r){ return (q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x); }
    if(Math.max(a.x,b.x)<Math.min(c.x,d.x) || Math.max(c.x,d.x)<Math.min(a.x,b.x) ||
       Math.max(a.y,b.y)<Math.min(c.y,d.y) || Math.max(c.y,d.y)<Math.min(a.y,b.y)) return false;
    var ac=side(a,b,c), ad=side(a,b,d), ca=side(c,d,a), cb=side(c,d,b);
    return ac*ad <= 0 && ca*cb <= 0 && (ac*ad < 0 || ca*cb < 0);
  }
  rep.crossings = [];
  paths.forEach(function(a, index){
    paths.slice(index + 1).forEach(function(b){
      var hit = a.points.slice(1).some(function(endA, i){
        return b.points.slice(1).some(function(endB, j){
          return crosses(a.points[i], endA, b.points[j], endB);
        });
      });
      if(hit) rep.crossings.push([a.id,b.id]);
    });
  });

  var vb = svg.viewBox && svg.viewBox.baseVal;
  rep.size = vb ? { width: Math.round(vb.width), height: Math.round(vb.height) } : null;
  return rep;
}
"""


def find_chrome():
    for c in CHROME_CANDIDATES:
        if c and pathlib.Path(c).exists():
            return c
    return None


def split_blocks(text):
    out = []
    for m in re.finditer(r'^([ \t]*)```mermaid[ \t]*\n(.*?)\n[ \t]*```[ \t]*$', text, re.S | re.M):
        start = text[:m.start()].count("\n")
        title = ""
        i = start - 1
        lines = text.split("\n")
        while i >= 0 and not lines[i].strip():
            i -= 1
        if i >= 0 and lines[i].strip().startswith("**"):
            title = lines[i].strip().strip("*").strip()
        out.append({"body": m.group(2), "start": start, "title": title})
    return out


def diagram_opts(body):
    """静态判断这张图该跑哪几项几何自查。

    层框等宽只对「分层架构图」有意义（流程图的子图本来就宽窄不一）；
    孤立节点只对流程图有意义（只有流程图有 `path[id^=L-]` 那套连线 id）。
    """
    kind = "unknown"
    for line in body.split("\n"):
        st = line.strip()
        if not st or st.startswith("%%"):
            continue
        if st.startswith("sequenceDiagram"):
            kind = "sequence"
        elif st.startswith("stateDiagram"):
            kind = "state"
        elif st.startswith(("flowchart", "graph ")):
            kind = "flow"
        break
    subs = len(re.findall(r'^\s*subgraph\s', body, re.M))
    has_decision = bool(re.search(r'\{\s*"', body))
    return {"kind": kind,
            "layered": kind == "flow" and "~~~" in body and subs >= 3 and not has_decision,
            "flowchart": kind == "flow"}


def build_page(bodies, mermaid_js, width, opts=None):
    blocks = "\n".join('<div class="diagram"><div class="mermaid">%s</div></div>'
                       % html.escape(b["body"]) for b in bodies)
    return """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<style>%s</style></head>
<body>
%s
<pre id="__report">{}</pre>
<script>var __opts = %s;</script>
<script>%s</script>
<script data-border="%s" data-line-art="%s">%s</script>
<script>
%s
%s
const erSources=Array.from(document.querySelectorAll(".mermaid"),el=>el.textContent);
function fixSequenceLifelines(){
  document.querySelectorAll('.mermaid svg').forEach(function(svg){
    if(!svg.querySelector('.messageText')) return;
    var vb = svg.viewBox && svg.viewBox.baseVal;
    if(!vb || !vb.height) return;
    var bottom = vb.y + vb.height - 6;
    sequenceLifelines(svg).forEach(function(l){
      var y2 = parseFloat(l.getAttribute('y2'));
      if(Math.abs(y2 - 2000) <= 2) l.setAttribute('y2', bottom.toFixed(1));
      l.style.stroke = "#000";
      l.style.strokeWidth = "1px";
      l.style.strokeDasharray = "4 4";
    });
  });
}
function fixSequenceActivation(){
  document.querySelectorAll('.mermaid svg').forEach(function(svg){
    if(!svg.querySelector('.messageText')) return;
    var NS='http://www.w3.org/2000/svg';
    var BW=10, MINH=26;
    var lanes=[];
    sequenceLifelines(svg).forEach(function(l){
      lanes.push(+l.getAttribute('x1'));
    });
    if(!lanes.length) return;
    function nearest(x){
      var best=null, bd=1e9;
      lanes.forEach(function(lx){ var d=Math.abs(lx-x); if(d<bd){bd=d;best=lx;} });
      return bd<=12 ? best : null;
    }
    var notes=[];
    svg.querySelectorAll('rect.note').forEach(function(r){
      notes.push([+r.getAttribute('y'), +r.getAttribute('y') + +r.getAttribute('height')]);
    });
    function inNote(y){
      return notes.some(function(n){ return y > n[0]+1 && y < n[1]-1; });
    }
    function blocked(a,b){
      var lo=Math.min(a,b), hi=Math.max(a,b);
      return notes.some(function(n){ return n[1] > lo+1 && n[0] < hi-1; });
    }
    var firstMsg=svg.querySelector(
      'line.messageLine0, line.messageLine1, path.messageLine0, path.messageLine1');
    var parent=firstMsg && firstMsg.parentNode ? firstMsg.parentNode : svg;
    function makeBar(lx, y, h){
      var r=document.createElementNS(NS,'rect');
      r.setAttribute('x', lx-BW/2); r.setAttribute('width', BW);
      r.setAttribute('y', y); r.setAttribute('height', h);
      r.setAttribute('class','activation0');
      r.style.fill=sequenceBarFill;
      r.style.stroke=sequenceBarOutline;
      r.style.strokeWidth='1';
      parent.insertBefore(r, firstMsg || null);
      return {el:r, x:lx-BW/2, y:y, h:h};
    }
    var msgs=[], paths=[];
    svg.querySelectorAll('line.messageLine0, line.messageLine1, line.messageLine2').forEach(function(l){
      var y = +l.getAttribute('y1');
      l.setAttribute('y2', y);
      msgs.push({el:l, x1:+l.getAttribute('x1'), y1:y,
                       x2:+l.getAttribute('x2'), y2:y});
    });
    svg.querySelectorAll('path.messageLine0, path.messageLine1').forEach(function(p){
      var L=p.getTotalLength();
      paths.push({a:p.getPointAtLength(0), b:p.getPointAtLength(L)});
    });
    var byLane={};
    function addEnd(x,y){
      var lx=nearest(x); if(lx===null || inNote(y)) return;
      (byLane[lx]=byLane[lx]||[]).push(y);
    }
    msgs.forEach(function(m){ addEnd(m.x1,m.y1); addEnd(m.x2,m.y2); });
    paths.forEach(function(p){ addEnd(p.a.x,p.a.y); addEnd(p.b.x,p.b.y); });

    /* 源码里的激活条只作参考，不再直接沿用：条完全按消息端点重建，
       每段首尾端点与条顶、条底对齐，阶段 Note 之间分段。 */
    svg.querySelectorAll('rect[class^="activation"]').forEach(function(r){
      r.style.display='none';
    });
    var bars=[];
    Object.keys(byLane).forEach(function(k){
      var lx=+k, ys=byLane[k].slice().sort(function(a,b){return a-b;});
      if(!ys.length) return;
      var groups=[], cur=[ys[0]];
      for(var i=1;i<ys.length;i++){
        if(blocked(cur[cur.length-1], ys[i])){
          groups.push(cur); cur=[ys[i]];
        } else {
          cur.push(ys[i]);
        }
      }
      groups.push(cur);
      groups.forEach(function(g){
        var y0=g[0], last=g[g.length-1];
        var y1=last > y0 ? last : y0+MINH;
        bars.push(makeBar(lx, y0, y1-y0));
      });
    });

    /* 箭头端点吸附到条边（条宽 10px） */
    msgs.forEach(function(m){
      var lx1=nearest(m.x1), lx2=nearest(m.x2);
      var dir=m.x2-m.x1;
      function inBar(lx,y){
        return bars.some(function(b){
          return Math.abs((b.x+BW/2)-lx)<=1 && y>=b.y-1 && y<=b.y+b.h+1;
        });
      }
      if(lx1!==null && inBar(lx1,m.y1)){
        m.el.setAttribute('x1', lx1 + (dir>0 ? BW/2 : -BW/2));
      }
      if(lx2!==null && inBar(lx2,m.y2)){
        m.el.setAttribute('x2', lx2 + (dir>0 ? -BW/2 : BW/2));
      }
    });
    /* 标签压在激活条上时，给文字垫一块纸色底：
       条不穿过字，字也不用改色，仍然按原来的位置读 */
    var barRects = bars.map(function(b){ return b.el.getBoundingClientRect(); });
    var plated = 0;
    svg.querySelectorAll('text.messageText, text.noteText').forEach(function(t){
      var r = t.getBoundingClientRect();
      var hit = barRects.some(function(br){
        return r.left < br.right + 1 && r.right > br.left - 1
            && r.top < br.bottom + 1 && r.bottom > br.top - 1;
      });
      if(!hit) return;
      var bb = t.getBBox();
      var plate = document.createElementNS(NS, 'rect');
      plate.setAttribute('x', (bb.x - 5).toFixed(1));
      plate.setAttribute('y', (bb.y - 1).toFixed(1));
      plate.setAttribute('width', (bb.width + 10).toFixed(1));
      plate.setAttribute('height', (bb.height + 3).toFixed(1));
      plate.setAttribute('rx', '3');
      plate.setAttribute('fill', '#fcfdfe');
      t.parentNode.insertBefore(plate, t);
      plated++;
    });
    svg.setAttribute('data-act-fixed', String(bars.length));
    svg.setAttribute('data-act-plated', String(plated));
  });
}
function finishSequence(svg) {
  svg.querySelectorAll('line[class^="messageLine"], path[class^="messageLine"]').forEach(function(line){
    line.style.stroke = sequenceSignalInk;
    line.style.strokeWidth = "1px";
    line.style.strokeLinecap = "butt";
  });
  svg.querySelectorAll('marker[id]:not([id="sequencenumber"]) path').forEach(function(head){
    var style = getComputedStyle(head);
    if(style.stroke !== "none") head.style.stroke = sequenceSignalInk;
    if(style.fill !== "none") head.style.fill = sequenceSignalInk;
  });
  // The marker reference is the painted tip, coinciding exactly with the snapped line endpoint.
  for(const marker of svg.querySelectorAll("marker#arrowhead, marker#arrowend")) {
    const head = marker.querySelector("path");
    const start = marker.id === "arrowend";
    marker.setAttribute("refX", start ? "0" : "10");
    marker.setAttribute("refY", "3");
    marker.setAttribute("markerWidth", "10");
    marker.setAttribute("markerHeight", "6");
    head.setAttribute("d", "M 0 2.5 H 3.5 V 0 L 10 3 L 3.5 6 V 3.5 H 0 Z");
    if(start) head.setAttribute("transform", "translate(10 0) scale(-1 1)");
    head.style.fill = sequenceSignalInk;
    head.style.stroke = "none";
  }
  const notes = [...svg.querySelectorAll("rect.note")];
  if(notes.length) {
    const ns = "http://www.w3.org/2000/svg";
    const mask = document.createElementNS(ns, "mask");
    const id = svg.id + "-phase-lifelines";
    const box = svg.viewBox.baseVal;
    mask.id = id;
    mask.setAttribute("maskUnits", "userSpaceOnUse");
    mask.setAttribute("x", box.x);
    mask.setAttribute("y", box.y);
    mask.setAttribute("width", box.width);
    mask.setAttribute("height", box.height);
    function maskRect(x, y, width, height, fill) {
      const rect = document.createElementNS(ns, "rect");
      for (const [key, value] of Object.entries({x, y, width, height, fill})) {
        rect.setAttribute(key, value);
      }
      mask.appendChild(rect);
    }
    maskRect(box.x, box.y, box.width, box.height, "white");
    for(const note of notes) {
      const rect = note.getBBox();
      maskRect(rect.x, rect.y, rect.width, rect.height, "black");
    }
    svg.prepend(mask);
    for(const line of sequenceLifelines(svg)) line.setAttribute("mask", "url(#" + id + ")");
  }
  styleSequenceFragments(svg);
  protectSequenceText(svg, "#fcfdfe");
}
var options = { startOnLoad:false, securityLevel:'strict' };
if(__opts.kind === "sequence") Object.assign(options, {
  theme:"base",
  themeVariables:{
    actorBkg:"#E9F1FD", actorBorder:"#7295C4", actorTextColor:"#244D81",
    noteBkgColor:"#FFF2D7", noteBorderColor:"#B49150", noteTextColor:"#70501A",
  },
  sequence:{noteMargin:2},
});
mermaid.initialize(options);
mermaid.run({ querySelector:'.mermaid' }).then(async function(){
  await document.fonts.ready;
  document.querySelectorAll('.mermaid svg').forEach(function(svg){
    if(!svg.querySelector('.messageText')) return;
    tightenSequenceNotes(svg);
    spaceSequenceOpening(svg);
    spaceSequenceMessageLabels(svg);
  });
  fixSequenceLifelines();
  fixSequenceActivation();
  document.querySelectorAll('.mermaid svg').forEach(function(svg){
    if(svg.querySelector('.messageText')) finishSequence(svg);
  });
  // 按 viewBox 给 svg 定死尺寸：mermaid 只给 viewBox + max-width，放在
  // display:inline-block 的容器里会按收缩宽度算，图被缩到一半、四周留大片空白
  var out = [].slice.call(document.querySelectorAll('.mermaid svg')).map(function(svg,index){
    layoutEntityTables(svg,erSources[index]||"",document.querySelector("[data-line-art]").dataset.lineArt==="true");
    var vb = svg.viewBox && svg.viewBox.baseVal;
    if(vb && vb.width){
      svg.setAttribute('width', vb.width);
      svg.setAttribute('height', vb.height);
    }
    const report = __runChecks(svg);
    report.outer = fitLegacyFrame(svg.closest(".diagram"));
    return report;
  });
  document.getElementById('__report').textContent = JSON.stringify(out);
  document.documentElement.setAttribute('data-ready','1');
}).catch(function(e){
  document.getElementById('__report').textContent =
    JSON.stringify([{error: (e && e.message) ? String(e.message) : String(e)}]);
});
</script>
</body></html>
""" % (PAGE_CSS, blocks, json.dumps(opts or {}, ensure_ascii=False), mermaid_js,
       "true" if os.environ.get("DIAGRAM_STUDIO_BORDER") == "1" else "false",
       "true" if os.environ.get("DIAGRAM_STUDIO_LINE_ART") == "1" else "false",
       (SKILL.parents[2] / "assets/frame.js").read_text(encoding="utf-8"), CHECK_JS,
       (SKILL / "assets/er-tables.js").read_text(encoding="utf-8"))


def run_chrome(chrome, url, profile, png, width, height, dump):
    args = [chrome, "--headless=new", "--disable-gpu",
            "--user-data-dir=" + profile,
            "--virtual-time-budget=9000", "--hide-scrollbars",
            "--force-device-scale-factor=2",
            "--window-size=%d,%d" % (width, height)]
    if png:
        args.append("--screenshot=" + png)
    if dump:
        args.append("--dump-dom")
    args.append(url)
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        print("Chrome 渲染超时（180s）：图可能过大，或 Chrome 卡住了。\n"
              "  先用 --only N 缩小到单张，或调小 --width 再试；仍不行就停下人工确认。",
              file=sys.stderr)
        return None
    except OSError as e:
        print("Chrome 启动失败：%s（可用 $CHROME 指定可执行文件）" % e, file=sys.stderr)
        return None
    if p.returncode not in (0, None) and dump and not (p.stdout or "").strip():
        print("Chrome 退出码 %d，且没有输出：%s"
              % (p.returncode, (p.stderr or "").strip()[-400:]), file=sys.stderr)
        return None
    return p.stdout


def safe_name(s, fallback):
    s = re.sub(r'[\\/:*?"<>|\s]+', "-", s).strip("-")
    return (s[:40] or fallback)


def main():
    ap = argparse.ArgumentParser(description="渲染 mermaid 图为 PNG")
    ap.add_argument("file")
    ap.add_argument("-o", "--out", help="输出目录，默认与输入文件同级的 <name>-diagrams/")
    ap.add_argument("--only", type=int, help="只渲染第 N 张（1 起）")
    ap.add_argument("--check", action="store_true", help="加跑四项几何自查")
    ap.add_argument("--width", type=int, default=2400,
                    help="测量视口宽度上限，默认 2400；出图尺寸按图本身自动定")
    ap.add_argument("--strict-routing", action="store_true", help="连线交叉时检查失败（需要 --check）")
    args = ap.parse_args()
    if args.strict_routing and not args.check:
        ap.error("--strict-routing 需要 --check")

    src = pathlib.Path(args.file)
    if not src.exists():
        print("读不到 %s" % src, file=sys.stderr)
        return 2

    chrome = find_chrome()
    if not chrome:
        print("找不到 Chrome，用 $CHROME 指定可执行文件路径", file=sys.stderr)
        return 2

    try:
        mjs = mermaid_path()
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    text = src.read_text(encoding="utf-8")
    blocks = split_blocks(text) if src.suffix == ".md" else \
        [{"body": text, "start": 0, "title": src.stem}]
    if not blocks:
        print("文件里没有 ```mermaid 代码块", file=sys.stderr)
        return 2

    outdir = pathlib.Path(args.out) if args.out else src.parent / (src.stem + "-diagrams")
    outdir.mkdir(parents=True, exist_ok=True)

    todo = [i for i in range(len(blocks))
            if args.only is None or i + 1 == args.only]
    if args.only and not todo:
        print("没有第 %d 张图（共 %d 张）" % (args.only, len(blocks)), file=sys.stderr)
        return 2

    work = pathlib.Path(tempfile.mkdtemp(prefix="diagram-render-"))
    profile = tempfile.mkdtemp(prefix="diagram-chrome-")

    def cleanup():
        # profile 是独立的临时目录，不随 work 一起消失；两个都要删，否则每次渲染漏一份。
        # 显式调用负责正常路径尽快释放；atexit 兜住异常、Ctrl-C 和提前退出，
        # 只有 SIGKILL / 断电这类进程来不及执行代码的情况才会留下残留。
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(profile, ignore_errors=True)

    atexit.register(cleanup)
    mjs_text = mjs.read_text(encoding="utf-8")
    reports = []
    for i in todo:
        b = blocks[i]
        page = work / ("d%d.html" % (i + 1))
        page.write_text(build_page([b], mjs_text, args.width, diagram_opts(b["body"])),
                        encoding="utf-8")
        png = outdir / ("%02d-%s.png" % (i + 1, safe_name(b["title"], "diagram")))

        # 第一趟：dump-dom 取回自查结果与 svg 尺寸。测量用宽视口，避免图被视口
        # 反压（Chrome 的 --screenshot 只截视口，所以要先知道图多大再按这个尺寸截，
        # 否则长图被切断、窄图四周留一大片空白）
        dom = run_chrome(chrome, page.as_uri(), profile, None, args.width, 1400, True)
        if dom is None:
            cleanup()
            return 2
        m = re.search(r'<pre id="__report">(.*?)</pre>', dom, re.S)
        try:
            rep = (json.loads(html.unescape(m.group(1))) or [{}])[0] if m else {"error": "未获得渲染检查报告"}
        except Exception:
            rep = {"error": "解析自查结果失败"}
        if rep.get("error") or not rep.get("outer"):
            print(rep.get("error") or "未获得外框尺寸", file=sys.stderr)
            return 1
        css_w, css_h = rep["outer"]
        if not (0 < css_w <= 6000 and 0 < css_h <= 8000):
            print("画布超出交付范围，请拆图", file=sys.stderr)
            return 1

        if run_chrome(chrome, page.as_uri(), profile, str(png), css_w, css_h, False) is None:
            cleanup()
            return 2
        if not png.is_file():
            print("截图没有生成：%s（Chrome 可能被系统拦截写文件）" % png, file=sys.stderr)
            cleanup()
            return 2
        reports.append((i + 1, b["title"], png, rep))
        print("%2d  %s  →  %s" % (i + 1, b["title"][:40] or "(无图名)", png))

    if args.check:
        print("\n四项几何自查：")
        bad = 0
        for n, title, png, rep in reports:
            print("\n  #%d %s" % (n, title[:40]))
            if rep.get("error"):
                print("     χ %s" % rep["error"])
                bad += 1
                continue
            if rep.get("size"):
                print("     尺寸 %d×%d px" % (rep["size"]["width"], rep["size"]["height"]))
            if "layers" in rep:
                l = rep["layers"]
                ok = l["spread_pct"] <= 1.0
                bad += 0 if ok else 1
                print("     %s 层框宽度 %s（最大差 %.2f%%）"
                      % ("✓" if ok else "χ", l["widths"], l["spread_pct"]))
            if "lifelines" in rep:
                l = rep["lifelines"]
                bad += 0 if l["covers_last_message"] else 1
                print("     %s 泳道覆盖到最后一条消息（最后一条 y=%s）"
                      % ("✓" if l["covers_last_message"] else "χ", l["last_message"]))
            if "activation" in rep:
                a = rep["activation"]
                ok = a["off"] == 0
                bad += 0 if ok else 1
                print("     %s 箭头落点：%d 个端点%s在激活条上（按箭头生成 %d 条）"
                      % ("✓" if ok else "χ", a["endpoints"],
                         "全部" if ok else "有 %d 个不" % a["off"], a["fixed"]))
                if a["sloped"]:
                    bad += 1
                    print("     χ 消息线倾斜：%d 条" % a["sloped"])
                if a.get("plated"):
                    print("     ✓ 文字压条：%d 处已垫纸色底" % a["plated"])
            if "clipping" in rep:
                c = rep["clipping"]
                ok = c["over_1_5px"] == 0
                bad += 0 if ok else 1
                print("     %s 末字裁切：最紧边距 %.1fpx，超 1.5px 的 %d 个"
                      % ("✓" if ok else "χ", c["max_px"], c["over_1_5px"]))
            if "crossings" in rep and not rep["crossings"]:
                print("     ✓ 连线交叉：0 处")
            for first, second in rep.get("crossings", []):
                print("     %s 连线交叉：%s × %s" %
                      ("χ" if args.strict_routing else "WARN", first, second))
                bad += int(args.strict_routing)
            if "orphans" in rep:
                if rep["orphans"]:
                    bad += 1
                    print("     χ 孤立节点 %s" % ", ".join(rep["orphans"]))
                else:
                    print("     ✓ 无孤立节点")
        print("\n%s" % ("全部通过" if bad == 0 else "%d 项待处理" % bad))
        cleanup()
        # 几何自查不过必须让调用方看见：只打印不返回非零，等于校验没发生。
        return 0 if bad == 0 else 1

    cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
