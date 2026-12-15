#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""手绘渲染器：JSON spec → 手绘风 PNG。

只依赖 Python 标准库；rough.js 已内置；渲染需要本机 Chrome。
`mermaid` 模式额外需要 mermaid.min.js（10.9.8），从发行包内加载。
可选安装霞鹜文楷（LXGW WenKai）以获得最佳中文字形，不装则回退系统楷体。

用法：
    python3 scripts/render.py diagram.json
    python3 scripts/render.py diagram.json -o out.png --html out.html
    python3 scripts/render.py --install-fonts
    python3 scripts/render.py --check
"""

import argparse
import contextlib
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

SKILL_DIR = pathlib.Path(__file__).resolve().parents[1]
ASSETS = SKILL_DIR / "assets"
PACKAGE = SKILL_DIR.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(PACKAGE / "scripts"))
from release_info import mermaid_path, rough_path
TEMPLATE = ASSETS / "template.html"
TEMPLATE_MERMAID = ASSETS / "template-mermaid.html"
ROUGH_JS = ASSETS / "rough.js"
SKETCH_JS = ASSETS / "sketch.js"
DIAGRAM_JS = ASSETS / "diagram.js"
SWIMLANE_JS = ASSETS / "swimlane.js"
BANDS_JS = ASSETS / "bands.js"
INTERACTION_JS = ASSETS / "interaction.js"
GANTT_JS = ASSETS / "gantt.js"
SKIN_JS = ASSETS / "mermaid-skin.js"
# --install-fonts 用 npm --prefix vendor 安装，字体落在 node_modules 下；
# 也接受手动放到 vendor/ 的情况。
FONT_VENDOR_CANDIDATES = (
    PACKAGE / "vendor" / "lxgw-wenkai-webfont",
    PACKAGE / "vendor" / "node_modules" / "lxgw-wenkai-webfont",
)


def font_vendor():
    for p in FONT_VENDOR_CANDIDATES:
        if p.is_dir():
            return p
    return None

CHROME_CANDIDATES = [
    os.environ.get("CHROME"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    shutil.which("google-chrome"),
    shutil.which("chromium"),
]


def find_chrome():
    for c in CHROME_CANDIDATES:
        if c and pathlib.Path(c).exists():
            return c
    return None


def font_css():
    vendor = font_vendor()
    if not vendor:
        return "<!-- 未安装 LXGW WenKai，使用系统楷体回退；可跑 --install-fonts -->"
    links = []
    for name in (
        "lxgwwenkai-regular.css",
        "lxgwwenkai-bold.css",
        "lxgwwenkaimono-regular.css",
        "lxgwwenkaimono-bold.css",
    ):
        path = vendor / name
        if path.is_file():
            links.append('<link rel="stylesheet" href="%s">' % path.as_uri())
    return "\n".join(links) or "<!-- 字体目录为空，使用系统楷体回退 -->"


def load_spec(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            spec = json.load(f)
    except (OSError, ValueError) as exc:
        die("读取 spec 失败：%s" % exc)
    if not isinstance(spec, dict):
        die("spec 顶层必须是对象")
    kind = spec.get("type")
    if kind not in ("flow", "architecture", "mermaid", "swimlane", "bands", "interaction", "gantt"):
        die("spec.type 必须是 flow / architecture / mermaid / swimlane / bands / interaction / gantt（当前：%s）" % kind)
    width = spec.get("width", 1440)
    if not isinstance(width, int) or width < 600:
        die("width 必须是 >= 600 的整数")
    if kind == "mermaid":
        src = spec.get("source")
        if not isinstance(src, str) or not src.strip():
            die("mermaid 模式需要非空的 source 字段（mermaid 源码字符串）")
        # 只有 flowchart / sequenceDiagram 有手绘皮肤与画布自适应。
        # 其它图型（stateDiagram / classDiagram / erDiagram / pie …）不拒绝的话，
        # mermaid 会正常画出内容、尺寸却不按内容收，得到的是一张大片空白的废图，
        # 而 lint 与几何自查都会报「通过」——必须在入口拦掉。
        # 先去掉 %%{init:…}%% 这类指令（可能和流程图写在同一条），再跳过整行注释。
        body = re.sub(r"%%\{.*?\}%%", "", src, flags=re.S)
        body = "\n".join(l for l in body.split("\n") if not l.strip().startswith("%%"))
        first = next((l.strip() for l in body.split("\n") if l.strip()), "")
        kind_word = first.split()[0].rstrip(";") if first.split() else ""
        if kind_word not in ("flowchart", "graph", "sequenceDiagram"):
            die("mermaid 模式只支持 flowchart / sequenceDiagram（当前：%s）。\n"
                "  状态机使用标准风格的 state-machine 模板；\n"
                "  类图 / ER 图不属于这套风格体系。"
                % (kind_word or "空源码"))
        return spec
    if kind == "interaction":
        nodes = spec.get("nodes")
        if not isinstance(nodes, list) or not nodes:
            die("interaction 需要非空的 nodes 数组")
        ids = set()
        for i, n in enumerate(nodes):
            if not isinstance(n, dict) or not n.get("id"):
                die("nodes[%d] 需要 id" % i)
            if n["id"] in ids:
                die("节点 id 重复：%s" % n["id"])
            ids.add(n["id"])
            for k in ("x", "y"):
                if not isinstance(n.get(k), (int, float)):
                    die("nodes[%d].%s 必须是数字" % (i, k))
        for i, e in enumerate(spec.get("edges") or []):
            if e.get("from") not in ids or e.get("to") not in ids:
                die("edges[%d] 的 from/to 必须指向已有节点" % i)
        return spec
    if kind == "bands":
        lanes = spec.get("lanes")
        if not isinstance(lanes, list) or not lanes:
            die("bands 需要非空的 lanes 数组")
        for i, l in enumerate(lanes):
            if not isinstance(l, dict) or not l.get("title"):
                die("lanes[%d] 需要 title" % i)
        if not isinstance(spec.get("rails", []), list):
            die("bands.rails 必须是数组")
        if not isinstance(spec.get("sides", []), list):
            die("bands.sides 必须是数组")
        return spec
    if kind == "gantt":
        rows = spec.get("rows")
        if not isinstance(rows, list) or not rows:
            die("gantt 需要非空的 rows 数组")
        count = (spec.get("scale") or {}).get("count", 12)
        if not isinstance(count, int) or not (1 <= count <= 24):
            die("gantt.scale.count 必须是 1–24 的整数")
        for i, r in enumerate(rows):
            if not isinstance(r, dict) or not r.get("label"):
                die("rows[%d] 需要 label" % i)
            if not isinstance(r.get("bars", []), list):
                die("rows[%d].bars 必须是数组" % i)
        return spec
    if kind == "swimlane":
        lanes = spec.get("lanes")
        nodes = spec.get("nodes")
        if not isinstance(lanes, list) or not lanes:
            die("swimlane 需要非空的 lanes 数组")
        if not isinstance(nodes, list) or not nodes:
            die("swimlane 需要非空的 nodes 数组")
        if not isinstance(spec.get("edges", []), list):
            die("swimlane.edges 必须是数组")
        names = set()
        for l in lanes:
            if isinstance(l, dict):
                names.add(l.get("id") or l.get("title"))
                names.add(l.get("title"))
            else:
                names.add(l)
        for n in nodes:
            if not isinstance(n, dict) or not n.get("id"):
                die("swimlane.nodes 的每一项都要有 id")
            if n.get("lane") not in names:
                die("节点「%s」的 lane「%s」不在 lanes 里" % (n["id"], n.get("lane")))
        return spec
    height = spec.get("height", 900)
    if not isinstance(height, int) or height < 400:
        die("height 必须是 >= 400 的整数")
    if kind == "flow":
        stages = spec.get("stages")
        if not isinstance(stages, list) or not stages:
            die("flow 需要非空的 stages 数组")
        columns = spec.get("columns", 6)
        if not isinstance(columns, int) or columns < 3:
            die("flow.columns 必须是 >= 3 的整数")
        if len(stages) > 2 * columns - 2:
            need = (len(stages) + 3) // 2   # ceil((n+2)/2)：满足 n <= 2*columns-2
            die("flow 布局放不下：stages=%d，columns=%d；最多 %d 个阶段。"
                "把 columns 调到 %d，或拆成两张图。"
                % (len(stages), columns, 2 * columns - 2, need))
        failure = spec.get("failure")
        if isinstance(failure, dict) and "target" in failure:
            if not isinstance(failure["target"], str) or not failure["target"] or not any(
                stage.get("id") == failure["target"] for stage in stages
            ):
                die("failure.target 必须引用已有阶段 ID")
    else:
        if not isinstance(spec.get("tools", []), list):
            die("architecture.tools 必须是数组")
        if not isinstance(spec.get("core", {}), dict):
            die("architecture.core 必须是对象")
    return spec


# 视角术语边界：与标准渲染器 references/perspectives.md 的词表保持一致
PERSPECTIVE_TERMS = {
    "business": ("DB", "数据库", "MySQL", "Redis", "MQ", "SQL", "接口", "API",
                 "HTTP", "RPC", "同步", "异步", "并发", "缓存", "网关", "Nginx",
                 "微服务", "部署"),
    "application": ("Nginx", "LVS", "机房", "机型", "虚拟机", "磁盘", "内存规格"),
}
PERSPECTIVES = ("business", "application", "tech", "deploy")
KINDS = ("entry", "svc", "core", "mw", "store", "dec", "err", "ok")


def dwidth(s):
    """显示宽度：CJK / 全角算 2，其余算 1。"""
    return sum(2 if ord(c) > 0x2E80 else 1 for c in s)


def collect_texts(spec):
    """收集 spec 里所有会画到图上的文字，返回 (位置, 文本) 列表。"""
    out = []

    def add(where, value):
        if isinstance(value, str) and value.strip():
            out.append((where, value))

    add("title", spec.get("title"))
    for i, st in enumerate(spec.get("stages") or []):
        add("stages[%d].title" % i, st.get("title"))
        add("stages[%d].sub" % i, st.get("sub"))
        add("stages[%d].gate" % i, st.get("gate"))
    for i, l in enumerate(spec.get("lanes") or []):
        add("lanes[%d]" % i, l.get("title") if isinstance(l, dict) else l)
    for i, n in enumerate(spec.get("nodes") or []):
        add("nodes[%d].title" % i, n.get("title"))
        add("nodes[%d].sub" % i, n.get("sub"))
    for i, e in enumerate(spec.get("edges") or []):
        add("edges[%d].label" % i, e.get("label"))
    for i, ph in enumerate(spec.get("phases") or []):
        add("phases[%d].title" % i, ph.get("title"))
    for i, t in enumerate(spec.get("tools") or []):
        add("tools[%d]" % i, t)
    core = spec.get("core") or {}
    add("core.title", core.get("title"))
    add("core.subtitle", core.get("subtitle"))
    for i, t in enumerate(core.get("items") or []):
        add("core.items[%d]" % i, t)
    for section in ("store", "gates"):
        sec = spec.get(section) or {}
        add("%s.title" % section, sec.get("title"))
        for i, it in enumerate(sec.get("items") or []):
            add("%s.items[%d].label" % (section, i), it.get("label"))
            add("%s.items[%d].sub" % (section, i), it.get("sub"))
    failure = spec.get("failure") or {}
    add("failure.text", failure.get("text"))
    return out


def lint_spec(spec):
    """WARN 级检查：结构之外的质量规则（不阻断渲染）。返回问题列表。"""
    problems = []
    texts = collect_texts(spec)

    # 图名不带编号
    title = spec.get("title", "")
    if re.search(r"图\s*\d|（[^）]*(架构|流程|时序)[^）]*）", title):
        problems.append("title 带编号/括注（%r）——图名直写，编号由文档管理" % title)

    # 视角术语越界
    persp = (spec.get("perspective") or "").lower()
    if persp:
        if persp not in PERSPECTIVES:
            problems.append("perspective %r 不在 business / application / tech / deploy 之内" % persp)
        else:
            banned = PERSPECTIVE_TERMS.get(persp, ())
            for where, text in texts:
                hit = next((w for w in banned if w in text), None)
                if hit:
                    problems.append("%s 含「%s」——%s 视角禁用此词"
                                    "（术语边界见标准引擎 references/perspectives.md）"
                                    % (where, hit, persp))

    # 标签宽度（≈22 全角字符封顶；写不下用 sub 分担或拆图，不缩字号）
    for where, text in texts:
        if where == "failure.text":
            continue
        if dwidth(text) > 44:
            problems.append("%s 折算 %d 单位（上限 44 ≈ 22 全角字符）——缩短或拆到 sub"
                            % (where, dwidth(text)))

    # kind 合法性 + 红色只给失败路径
    for i, st in enumerate(spec.get("stages") or []):
        k = st.get("kind")
        if k is not None and k not in KINDS:
            problems.append("stages[%d].kind %r 不在 %s 之内" % (i, k, "/".join(KINDS)))
        if k == "err":
            problems.append("stages[%d] 用 err（红色）——红色只给失败路径，"
                            "正常阶段不要用 err；失败回路请用 failure 字段" % i)
    for section in ("store", "gates"):
        for i, it in enumerate((spec.get(section) or {}).get("items") or []):
            k = it.get("kind")
            if k is not None and k not in KINDS:
                problems.append("%s.items[%d].kind %r 不在 %s 之内"
                                % (section, i, k, "/".join(KINDS)))

    # architecture 内容预算：块内项数超了会挤，布局不会替你兜底
    if spec.get("type") == "architecture":
        sections = (
            ("工具层", spec.get("tools") or [], 4, 5),
            ("存储项", (spec.get("store") or {}).get("items") or [], 4, 6),
            ("门禁项", (spec.get("gates") or {}).get("items") or [], 4, 6),
        )
        for name, items, recommend, hard in sections:
            n = len(items)
            if n > hard:
                problems.append("%s %d 个，超过上限 %d——拆图：结构一张、门禁/存储一张"
                                % (name, n, hard))
            elif n > recommend:
                problems.append("%s %d 个，超过推荐 %d——排版会变挤，考虑合并同类项或拆图"
                                % (name, n, recommend))

    # 层带架构图：颜色 ≤ 3、层数 ≤ 8、单层模块 ≤ 8
    if spec.get("type") == "bands":
        lanes = spec.get("lanes") or []
        if len(lanes) > 8:
            problems.append("层数 %d 超过 8——按子域拆成两张" % len(lanes))
        colors = set()

        def _label(it):
            return it.get("label", "") if isinstance(it, dict) else str(it)

        for i, l in enumerate(lanes):
            if l.get("color"):
                colors.add(l["color"].lower())
            items = list(l.get("items") or [])
            for g in l.get("groups") or []:
                items += list(g.get("items") or [])
            if len(items) > 8:
                problems.append("lanes[%d] 有 %d 个模块——单层超过 8 个建议分组或拆图"
                                % (i, len(items)))
            for it in items:
                if dwidth(_label(it)) > 44:
                    problems.append("lanes[%d] 的模块「%s」过长" % (i, _label(it)))
        for r in spec.get("rails") or []:
            if r.get("color"):
                colors.add(r["color"].lower())
        for sd in spec.get("sides") or []:
            if sd.get("color"):
                colors.add(sd["color"].lower())
        if len(colors) > 3:
            problems.append("用了 %d 种语义色——一张架构图建议 ≤ 3 种，多余颜色会稀释重点"
                            % len(colors))

    # 泳道图的节点与形状（interaction 的 nodes 用另一套形状，不在这里查）
    for i, n in (enumerate(spec.get("nodes") or []) if spec.get("type") == "swimlane" else []):
        k = n.get("kind")
        if k is not None and k not in KINDS:
            problems.append("nodes[%d].kind %r 不在 %s 之内" % (i, k, "/".join(KINDS)))
        shp = n.get("shape")
        if shp is not None and shp not in ("box", "decision", "start", "end"):
            problems.append("nodes[%d].shape %r 不在 box / decision / start / end 之内"
                            % (i, shp))

    # 泳道图上指向前面的边会画成红色回退
    has_back = False
    if spec.get("type") == "swimlane":
        order = {n.get("id"): i for i, n in enumerate(spec.get("nodes") or [])}
        has_back = any(
            order[e["to"]] <= order[e["from"]]
            for e in (spec.get("edges") or [])
            if e.get("from") in order and e.get("to") in order
        )

    # 时序图编号：按阶段分组、每阶段条数合理、编号连续
    src = spec.get("source") or ""
    if "sequenceDiagram" in src:
        msgs = []
        for line in src.splitlines():
            m = re.match(r"^\s*[\w-]+\s*-{1,2}[\)>xX]{1,2}\s*[\w-]+\s*:\s*(.+)$", line)
            if m:
                msgs.append(m.group(1).strip())
        numbered = [re.match(r"(\d+)\.(\d+)\b", t) for t in msgs]
        if any(numbered):
            stages = {}
            unnumbered = 0
            for t in msgs:
                mm = re.match(r"(\d+)\.(\d+)\b", t)
                if not mm:
                    unnumbered += 1
                    continue
                stages.setdefault(int(mm.group(1)), []).append(int(mm.group(2)))
            for st, seqs in stages.items():
                if len(seqs) > 8:
                    problems.append("时序图阶段 %d 有 %d 条消息——单阶段超过 8 条，"
                                    "按业务再分段或拆成两张图" % (st, len(seqs)))
                for prev, cur in zip(seqs, seqs[1:]):
                    if cur != prev + 1:
                        problems.append("时序图阶段 %d 的编号不连续（%d.%d → %d.%d）"
                                        % (st, st, prev, st, cur))
                        break
            if unnumbered:
                problems.append("同一张时序图里 %d 条消息没有编号——编号要统一"
                                % unnumbered)
        elif len(msgs) > 12:
            problems.append("时序图有 %d 条消息、只有连续编号——建议按阶段写成 1.1 / 2.1"
                            % len(msgs))

    # 图下不强制图例：颜色 / 线型的含义由正文说明，图里只保留结构。
    return problems


def print_lint(spec):
    problems = lint_spec(spec)
    for p in problems:
        print("WARN  %s" % p, file=sys.stderr)
    if not problems:
        print("lint: 全部通过")
    return len(problems)


def build_html(spec, out_html):
    is_mermaid = spec.get("type") == "mermaid"
    template = TEMPLATE_MERMAID if is_mermaid else TEMPLATE
    if not template.is_file():
        die("模板不存在：%s" % template)
    needed = [(ROUGH_JS, "rough.js"), (SKETCH_JS, "sketch.js")]
    if is_mermaid:
        needed.append((SKIN_JS, "mermaid-skin.js"))
    elif spec.get("type") == "swimlane":
        needed.append((SWIMLANE_JS, "swimlane.js"))
    elif spec.get("type") == "bands":
        needed.append((BANDS_JS, "bands.js"))
    elif spec.get("type") == "interaction":
        needed.append((INTERACTION_JS, "interaction.js"))
    elif spec.get("type") == "gantt":
        needed.append((GANTT_JS, "gantt.js"))
    else:
        needed.append((DIAGRAM_JS, "diagram.js"))
    if is_mermaid:
        mjs = mermaid_path()
        needed.append((mjs, "mermaid.min.js"))
    for path, label in needed:
        if not path.is_file():
            die("skill 不完整：缺 %s（%s）" % (label, path))
    rough_path()
    spec_json = json.dumps(spec, ensure_ascii=False, indent=2)
    # 防止 spec 里的字符串提前闭合 <script>
    spec_json = spec_json.replace("</", "<\\/")
    text = template.read_text(encoding="utf-8")
    frame_js = (PACKAGE / "assets/frame.js").as_uri()
    border = "true" if os.environ.get("DIAGRAM_STUDIO_BORDER") == "1" else "false"
    line_art = "true" if os.environ.get("DIAGRAM_STUDIO_LINE_ART") == "1" else "false"
    text = text.replace("</head>", f'<script src="{frame_js}" data-line-art="{line_art}" data-border="{border}"></script></head>')
    edge_js = (PACKAGE / "assets/edge-layout.js").as_uri()
    if spec.get("type") in ("interaction", "swimlane"):
        text = text.replace("</head>", f'<script src="{edge_js}"></script></head>')
    text = text.replace("__TITLE__", html.escape(spec.get("title", "diagram")))
    text = text.replace("__FONT_CSS__", font_css())
    text = text.replace("__ROUGH_JS__", ROUGH_JS.as_uri())
    text = text.replace("__SKETCH_JS__", SKETCH_JS.as_uri())
    if is_mermaid:
        text = text.replace("__MERMAID_JS__", mjs.as_uri())
        text = text.replace("__SKIN_JS__", SKIN_JS.as_uri())
    elif spec.get("type") == "swimlane":
        text = text.replace("__DIAGRAM_JS__", SWIMLANE_JS.as_uri())
    elif spec.get("type") == "bands":
        text = text.replace("__DIAGRAM_JS__", BANDS_JS.as_uri())
    elif spec.get("type") == "interaction":
        text = text.replace("__DIAGRAM_JS__", INTERACTION_JS.as_uri())
    elif spec.get("type") == "gantt":
        text = text.replace("__DIAGRAM_JS__", GANTT_JS.as_uri())
    else:
        text = text.replace("__DIAGRAM_JS__", DIAGRAM_JS.as_uri())
    text = text.replace("__SPEC__", spec_json)
    out_html.write_text(text, encoding="utf-8")


def render_checks(chrome, html_out, width, height, scale=2):
    """跑一次 headless Chrome 取渲染后的 DOM，读回页面里的几何检查结果。

    布局在浏览器里算，Python 侧拿不到坐标，所以让 JS 画完自己量、
    把结果写进 <script id="lint">，这里用 --dump-dom 读回来。
    """
    profile = tempfile.mkdtemp(prefix="diagram-hand-chrome-")
    cmd = [
        chrome, "--headless=new", "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=%s" % scale,
        "--window-size=%d,%d" % (width, height),
        "--virtual-time-budget=4000",
        "--user-data-dir=%s" % profile,
        "--dump-dom", html_out.as_uri(),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=180)
    except subprocess.TimeoutExpired:
        die("Chrome 几何检查超时（180s）：图可能过大，或 Chrome 卡住了。"
            "先减少节点 / 泳道再试，仍不行就停下人工确认。")
    except OSError as e:
        die("Chrome 启动失败：%s（可用 $CHROME 指定路径）" % e)
    finally:
        shutil.rmtree(profile, ignore_errors=True)

    dom = proc.stdout or ""
    if 'id="render-error"' in dom:
        m = re.search(r'<pre[^>]*id="render-error"[^>]*>(.*?)</pre>', dom, re.S)
        detail = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))) if m else "页面渲染报错"
        die(detail.strip()[:500])

    m = re.search(r'<script[^>]*id="lint"[^>]*>(.*?)</script>', dom, re.S)
    if not m:
        return None
    try:
        return json.loads(html.unescape(m.group(1)))
    except ValueError:
        return None


def print_geometry(report):
    """打印几何检查结果，返回问题条数。"""
    if report is None:
        print("WARN  没读到几何检查结果（页面脚本可能未执行）", file=sys.stderr)
        return 1
    warns = report.get("warnings") or []
    st = report.get("stats") or {}
    for w in warns:
        print("WARN  [几何] %s" % w, file=sys.stderr)
    if not warns:
        print("几何: 通过（%d 节点 / %d 箭头 / 画布 %s）"
              % (st.get("nodes", 0), st.get("arrows", 0),
                 "×".join(str(v) for v in st.get("canvas", []))))
    return len(warns)


def render(spec_path, out, html_path, scale, strict=False):
    chrome = find_chrome()
    if not chrome:
        die("找不到 Chrome。用 $CHROME 指定可执行文件路径，或安装 Google Chrome。")
    spec = load_spec(spec_path)
    if print_lint(spec) and strict:
        return 1
    width, height = spec.get("width", 1440), spec.get("height", 900)
    out = pathlib.Path(out) if out else spec_path.with_suffix(".png")
    out.parent.mkdir(parents=True, exist_ok=True)

    # Explicit HTML output belongs to the caller; only the generated page is temporary.
    with contextlib.nullcontext() if html_path else tempfile.TemporaryDirectory(prefix="diagram-hand-") as tmp:
        if html_path:
            html_out = pathlib.Path(html_path).resolve()
            html_out.parent.mkdir(parents=True, exist_ok=True)
        else:
            html_out = pathlib.Path(tmp) / (spec_path.stem + ".html")
        build_html(spec, html_out)
        report = render_checks(chrome, html_out, width, height, scale)
        if print_geometry(report) and strict:
            return 1
        canvas = ((report or {}).get("stats") or {}).get("canvas") or []
        if spec.get("type") in ("mermaid", "swimlane") and len(canvas) == 2:
            # 画布尺寸由内容排版决定
            width, height = int(canvas[0]), int(canvas[1])
        outer = (report or {}).get("outer") or []
        if len(outer) == 2:
            # 截图要连外框、内边距和外边距一起算
            width, height = int(outer[0]), int(outer[1])
            if not (0 < width <= 6000 and 0 < height <= 8000):
                die("画布超出交付范围，请拆图")

        profile = tempfile.mkdtemp(prefix="diagram-hand-chrome-")
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=%s" % scale,
            "--window-size=%d,%d" % (width, height),
            "--virtual-time-budget=4000",
            "--user-data-dir=%s" % profile,
            "--screenshot=%s" % out,
            html_out.as_uri(),
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=180)
        except subprocess.TimeoutExpired:
            die("Chrome 渲染超时（180s）：图可能过大，或 Chrome 卡住了。"
                "先减少节点 / 泳道再试，仍不行就停下人工确认。")
        except OSError as e:
            die("Chrome 启动失败：%s（可用 $CHROME 指定路径）" % e)
        finally:
            shutil.rmtree(profile, ignore_errors=True)

        if proc.returncode != 0 or not out.is_file():
            tail = (proc.stderr or proc.stdout or "").strip().split("\n")[-1]
            die("Chrome 渲染失败（退出码 %d）：%s" % (proc.returncode, tail[:400]))
        print("PNG: %s  (%d×%d @%sx)" % (out, width, height, scale))
        if html_path:
            print("HTML: %s" % html_out)
        return 0


def install_fonts():
    npm = shutil.which("npm")
    if not npm:
        die("找不到 npm；请先安装 Node.js，或手动把 lxgw-wenkai-webfont 放到 %s"
            % (PACKAGE / "vendor"))
    vendor = PACKAGE / "vendor"
    vendor.mkdir(parents=True, exist_ok=True)
    print("安装霞鹜文楷到 %s …" % vendor)
    proc = subprocess.run(
        [npm, "ci", "--prefix", str(vendor), "--no-audit", "--no-fund", "--ignore-scripts"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().split("\n")[-1]
        die("字体安装失败：%s" % tail[:400])
    print("完成：%s" % (vendor / "node_modules" / "lxgw-wenkai-webfont"))
    return 0


def check():
    problems = []
    if not ROUGH_JS.is_file():
        problems.append("缺内置 rough.js：%s" % ROUGH_JS)
    if not TEMPLATE.is_file():
        problems.append("缺模板：%s" % TEMPLATE)
    if not SKETCH_JS.is_file() or not DIAGRAM_JS.is_file():
        problems.append("缺 sketch.js / diagram.js")
    chrome = find_chrome()
    if not chrome:
        problems.append("找不到 Chrome（可用 $CHROME 指定）")
    print("skill: %s" % SKILL_DIR)
    print("chrome: %s" % (chrome or "未找到"))
    print("rough.js: %s" % ("已内置" if ROUGH_JS.is_file() else "缺失"))
    try:
        mjs = mermaid_path()
    except ValueError:
        mjs = None
    print("mermaid: %s" % (str(mjs) if mjs else
                           "未找到（mermaid 模式不可用，flow / architecture 不受影响）"))
    print("字体: %s" % ("霞鹜文楷（vendor）" if font_vendor()
                        else "系统楷体回退（可 --install-fonts）"))
    if problems:
        for p in problems:
            print("✗ %s" % p, file=sys.stderr)
        return 1
    print("✓ 可以渲染")
    return 0


def die(msg, code=2):
    print("diagram-studio (hand): %s" % msg, file=sys.stderr)
    sys.exit(code)


def main():
    ap = argparse.ArgumentParser(description="手绘风架构图 / 流程图渲染器")
    ap.add_argument("spec", nargs="?", help="JSON spec（flow / architecture / mermaid）")
    ap.add_argument("-o", "--out", default=None, help="输出 PNG，默认与 spec 同名")
    ap.add_argument("--html", default=None, help="保留生成的 HTML 到这个路径")
    ap.add_argument("--scale", type=float, default=2,
                    help="设备像素比，默认 2（输出 2x）")
    ap.add_argument("--install-fonts", action="store_true",
                    help="安装 LXGW WenKai 字体到 skill 的 vendor/（可选）")
    ap.add_argument("--check", action="store_true", help="检查 Chrome / 资源 / 字体")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--lint", action="store_true", help="完整自检：spec 和浏览器几何")
    mode.add_argument("--static-only", action="store_true", help="仅检查 spec，未执行浏览器验收")
    mode.add_argument("--strict", action="store_true", help="仅在 spec 和几何都合格时写出 PNG")
    args = ap.parse_args()

    if args.install_fonts:
        return install_fonts()
    if args.check:
        return check()
    if args.lint or args.static_only:
        if not args.spec:
            ap.error("检查需要一个 spec.json")
        spec_path = pathlib.Path(args.spec)
        spec = load_spec(spec_path)
        problems = print_lint(spec)
        if args.static_only:
            print("仅完成静态检查，未运行浏览器几何验收")
            return int(bool(problems))
        chrome = find_chrome()
        if not chrome:
            die("找不到 Chrome，完整自检无法执行；仅静态检查请用 --static-only")
        else:
            tmp = tempfile.mkdtemp(prefix="diagram-hand-lint-")
            try:
                html_out = pathlib.Path(tmp) / (spec_path.stem + ".html")
                build_html(spec, html_out)
                problems += print_geometry(render_checks(
                    chrome, html_out,
                    spec.get("width", 1440), spec.get("height", 900)))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        return 1 if problems else 0
    if not args.spec:
        ap.error("需要一个 spec.json，或使用 --check / --install-fonts / --lint")
    return render(pathlib.Path(args.spec), args.out, args.html, args.scale, args.strict)


if __name__ == "__main__":
    sys.exit(main())
