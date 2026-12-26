"""Convert supported drawing sources to validated Mermaid text."""
import html
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from extended_project import KINDS as EXTENDED_KINDS


def plain_label(value):
    return html.escape(str(value), quote=True).replace("|", "&#124;").replace("\n", "<br/>")


# Use the same named roles for native diagrams. Colours are selected only
# from this palette, never interpolated from user-supplied CSS.
TONES = {
    "blue": ("#ECF4FF", "#7DA4D2", "#285580"),
    "plum": ("#F3EFFB", "#AB94CF", "#74519B"),
    "sage": ("#E6F6F0", "#6AAF9E", "#136B5C"),
    "sand": ("#FFF5DF", "#D7A661", "#915819"),
    "rust": ("#FFF0EA", "#D68068", "#AC4832"),
    "gray": ("#EDF2F7", "#8799AD", "#364E67"),
    "indigo": ("#EDF0FC", "#8998C4", "#414F86"),
}


# Shared deployment colours for native, sketch and Mermaid output.
DEPLOY_NODES = {
    "blue": ("#EAF3FF", "#729ED5", "#14549E"),
    "sage": ("#E9F7F2", "#64A990", "#076B60"),
    "gray": ("#F6F9FC", "#829EB8", "#183C64"),
}
DEPLOY_LINES = {"gray": "#425F7E", "blue": "#14549E", "sage": "#076B60", "plum": "#654798"}


def deployment_colors(item):
    tone = item.get("tone")
    if item.get("style") == "boundary":
        if tone == "blue":
            if item.get("filled") is False:
                return "#FFFFFF", "#7697BE", "#183C64"
            return "#F0F6FF", "#6D96C5", "#14549E"
        if tone == "gray":
            return "#F6F9FC", "#7794AF", "#183C64"
    if item.get("style") == "panel":
        return {"blue": ("#EAF3FF", "#C5DAF2", "#14549E"),
                "sage": ("#E9F7F2", "#BBDECF", "#076B60")}.get(tone)
    if "style" in item or tone not in DEPLOY_NODES:
        return None
    fill, stroke, ink = DEPLOY_NODES[tone]
    if item.get("strong"):
        emphasis = "#205799" if tone == "blue" else ink
        return emphasis, emphasis, "#FFFFFF"
    return fill if item.get("filled") else "#FFFFFF", stroke, ink


def node_style(node, cobalt=False, deploy=False):
    kind = node.get("kind")
    tone = node.get("tone") or {"mw":"plum", "ok":"sage", "err":"rust", "dec":"sand"}.get(kind,"blue")
    fill, stroke, ink = TONES.get(tone, TONES["blue"])
    if cobalt and tone == "blue":
        ink = "#2053BE"
    if node.get("strong") or node.get("shape") in ("start", "end"):
        fill, stroke, ink = ink, ink, "#FFFFFF"
    elif node.get("filled") is False:
        fill = "#FFFFFF"
    if deploy:
        fill, stroke, ink = deployment_colors(node) or (fill, stroke, ink)
    return f"fill:{fill},stroke:{stroke},color:{ink}"


def graph(data):
    from logical_layout import arrange
    data = arrange(data)
    nodes = data["nodes"]
    if not nodes:
        raise ValueError("Mermaid 图至少需要一个节点")
    groups = [dict(group) for group in data.get("groups", [])]
    # Layer labels in business and technical PNGs sit beside their contents.
    # Extend their bounds to enclose the row before converting it to a subgraph.
    rails = [group for group in groups if group.get("style") == "rail" and group.get("label")]
    for rail in rails:
        right = rail["x"] + rail["w"]
        bottom = rail["y"] + rail["h"]
        siblings = [item for item in (*groups, *nodes)
                    if item["x"] >= right and item["y"] >= rail["y"]
                    and item["y"] + item["h"] <= bottom]
        if siblings:
            rail["w"] = max(item["x"] + item["w"] for item in siblings) - rail["x"]
    if data["type"] == "swimlane":
        groups = [{"id": (item.get("id") or item["title"]) if isinstance(item, dict) else item,
                   "label": item["title"] if isinstance(item, dict) else item}
                  for item in data["lanes"]]
    ids = {node["id"]: f"N{i}" for i, node in enumerate(nodes, 1)}
    if len(ids) != len(nodes):
        raise ValueError("Mermaid 转换要求每个节点有唯一 ID")
    edges = data.get("edges", [])
    if any(edge["from"] not in ids or edge["to"] not in ids for edge in edges):
        raise ValueError("Mermaid 转换要求连线引用真实节点")
    from semantics import check_graph, choice, SHAPES, node_symbol, symbol_advice
    if data["type"] in {"architecture-view", "flow-view"}:
        for node in nodes:
            choice(f"{node['id']}.shape", node.get("shape", "box"), SHAPES, "判断请用 decision")
    check_graph(data)
    for node in nodes:
        if warning := symbol_advice(data, node, node_symbol(node)):
            print("视觉复核：" + warning, file=sys.stderr)
    if data.get("view") == "use-case" and any(e.get("style") in ("include","extend","generalization") for e in edges):
        from draw import validate
        validate(data)
    if data["type"] == "flow-view":
        from draw import validate_flow
        decisions = {node["id"]: [] for node in nodes if node.get("shape") == "decision"}
        for edge in edges:
            if edge["from"] in decisions:
                decisions[edge["from"]].append(edge.get("label"))
        validate_flow(data, set(ids), edges, decisions)

    def contains(outer, inner):
        return (outer["x"] <= inner["x"] and outer["y"] <= inner["y"]
                and outer["x"] + outer["w"] >= inner["x"] + inner["w"]
                and outer["y"] + outer["h"] >= inner["y"] + inner["h"])

    def owner(obj):
        if data["type"] == "swimlane":
            lane = obj.get("lane")
            return next((g["id"] for g in groups if lane in (g["id"], g["label"])), lane)
        if not all(key in obj for key in ("x", "y", "w", "h")):
            return None
        candidates = [g for g in groups if g is not obj and g.get("label") and contains(g, obj)
                      and g["w"] * g["h"] > obj["w"] * obj["h"]]
        return min(candidates, key=lambda g: g["w"] * g["h"])["id"] if candidates else None

    items = {g["id"]: [] for g in groups}
    items[None] = []
    for i, group in enumerate(groups, 1):
        if group.get("label"):
            items[owner(group)].append(("group", group, f"G{i}"))
    for node in nodes:
        items[owner(node)].append(("node", node, ids[node["id"]]))

    def render_group(parent, indent):
        lines = []
        for kind, item, tag in items[parent]:
            if kind == "group":
                children = render_group(item["id"], indent + "    ")
                if children:
                    lines.extend([f'{indent}subgraph {tag}["{plain_label(item["label"])}"]', *children,
                                  indent + "end"])
            else:
                name = plain_label(item.get("label") or item.get("title") or item["id"])
                note = item.get("note") or item.get("sub")
                if note:
                    name += "<br/>" + plain_label(note)
                contour = item.get("contour")
                contour_pairs = {
                    "db": ("[(", ")]"), "channel": ("([", "])"), "loop": ("([", "])"),
                    "single": ("([", "])"), "bubble": ("([", "])"),
                    "engine": ("[[", "]]"), "container": ("[[", "]]"), "server": ("[[", "]]"),
                    "tool": ("[[", "]]"), "cloud": ("[[", "]]"),
                }
                pair = contour_pairs.get(contour) or {"store": ("[(", ")]"), "queue": ("([", "])"),
                        "subprocess": ("[[", "]]"), "decision": ("{", "}"), "pill": ("([", "])"),
                        "start": ("([", "])"), "end": ("([", "])")}.get(item.get("shape"), ("[", "]"))
                lines.append(f'{indent}{tag}{pair[0]}"{name}"{pair[1]}')
        return lines

    view = "swimlane" if data["type"] == "swimlane" else data.get("view")
    lines = []
    if view in FLOWCHART_KINDS - {"flow"}:
        template = f"architecture-{view}" if view in ARCHITECTURE_KINDS else view
        lines.append(f"%% diagram-studio: {template}")
    lines.append("flowchart " + ("TB" if view in {"swimlane", "release-swimlane", "tech"} else "LR"))
    if matrix := data.get("matrix"):
        # Preserve both axes even if the Mermaid host reorders row groups.
        index = {n["id"]: n for n in nodes}
        def caption(key):
            n = index[key]
            return "<br/>".join(plain_label(t) for t in (n["label"], n.get("note")) if t)
        lines.append(f'    subgraph Matrix["{caption(matrix["axes"])}"]')
        for i, (row, cells) in enumerate(zip(matrix["rows"], matrix["cells"])):
            lines.append(f'        subgraph Row{i}["{caption(row)}"]')
            for col, key in zip(matrix["columns"], cells):
                lines.append(f'            {ids[key]}["{caption(col)}<br/>{caption(key)}"]')
            lines.append("        end")
        lines.append("    end")
        nodes = [index[key] for row in matrix["cells"] for key in row]
    else:
        lines.extend(render_group(None, "    "))
    if view == "deploy":
        for i, group in enumerate(groups, 1):
            if group.get("label") and items[group["id"]] and deployment_colors(group):
                lines.append(f"    style G{i} {node_style(group, deploy=True)}")
    for node in nodes:
        lines.append(f'    style {ids[node["id"]]} {node_style(node, data.get("accent") == "cobalt", view == "deploy")}')
    for index, edge in enumerate(edges):
        style = edge.get("style", "normal")
        dashed = style in ("async", "return", "include", "extend") or edge.get("dashed")
        arrow = "---" if style == "association" else "-.->" if dashed else "-->"
        label = f'|"{plain_label(edge["label"])}"|' if edge.get("label") else ""
        if style == "generalization" and not label:
            label = '|"泛化"|'
        lines.append(f'    {ids[edge["from"]]} {arrow}{label} {ids[edge["to"]]}')
        tone = edge.get("tone") or {"negative":"rust", "return":"rust", "async":"plum"}.get(style)
        if tone in TONES:
            ink = DEPLOY_LINES.get(tone, TONES[tone][2]) if view == "deploy" else TONES[tone][2]
            lines.append(f"    linkStyle {index} stroke:{ink},stroke-width:2px")
    return "\n".join(lines) + "\n"


def state_graph(data):
    from draw import validate_flow
    from semantics import prepare_components
    data = prepare_components(data)
    nodes = data["nodes"]
    if not nodes:
        raise ValueError("Mermaid 图至少需要一个节点")
    by_id = {node["id"]: node for node in nodes}
    if len(by_id) != len(nodes):
        raise ValueError("Mermaid 转换要求每个节点有唯一 ID")
    edges = data.get("edges", [])
    if any(edge["from"] not in by_id or edge["to"] not in by_id for edge in edges):
        raise ValueError("Mermaid 转换要求连线引用真实节点")
    validate_flow(data, set(by_id), edges, {}, require_endpoints=True)
    from semantics import check_graph
    check_graph(data)
    lines = ["stateDiagram-v2"]
    for node in nodes:
        if node.get("shape") in ("initial", "final"):
            continue
        title = plain_label(node.get("label") or node["id"])
        lines.append(f'    state "{title}" as {node["id"]}')
        role = f"tone{len(lines)}"
        lines.append(f'    classDef {role} {node_style(node)}')
        lines.append(f'    class {node["id"]} {role}')
    for edge in edges:
        src = "[*]" if by_id[edge["from"]].get("shape") in ("initial", "final") else edge["from"]
        dst = "[*]" if by_id[edge["to"]].get("shape") in ("initial", "final") else edge["to"]
        label = edge.get("label")
        if label:
            lines.append(f'    {src} --> {dst}: {plain_label(label)}')
        else:
            lines.append(f"    {src} --> {dst}")
    return "\n".join(lines) + "\n"


def convert(source, only):
    raw = source.read_text(encoding="utf-8")
    suffix = source.suffix.lower()
    if suffix == ".json":
        if only is not None:
            raise ValueError("--only 只用于 Markdown")
        from draw import read_json
        data = read_json(source)
        if data["type"] == "mermaid":
            return data["source"].strip() + "\n"
        if data["type"] == "state-view":
            return state_graph(data)
        if data["type"] in ("architecture-view", "flow-view", "swimlane", "interaction"):
            return graph(data)
        raise ValueError("此 JSON 图种请使用原生 Mermaid 源码起稿")
    if suffix == ".md":
        blocks = re.findall(r"^\s*```mermaid[ \t]*\n(.*?)^\s*```[ \t]*$", raw, re.M | re.S)
        if only is None and len(blocks) != 1:
            raise ValueError("Markdown 需含一个 Mermaid 块，多块时用 --only N")
        index = (only or 1) - 1
        if not 0 <= index < len(blocks):
            raise ValueError("未找到所选 Mermaid 块")
        raw = blocks[index]
    elif suffix != ".mmd" or only is not None:
        raise ValueError("请提供 .json、.mmd 或包含 Mermaid 代码块的 .md 文件")
    return raw.strip() + "\n"


ARCHITECTURE_KINDS = {"functional", "business", "application", "tech", "data", "deploy", "runtime", "layered-architecture"}
FLOWCHART_KINDS = ARCHITECTURE_KINDS | {
    "flow", "swimlane", "use-case", "system-context", "change-impact", "business-interaction", "service-interaction",
    "wbs", "functional-tree", "release-swimlane",
} | (EXTENDED_KINDS - {"incident-timeline", "mind-map"})


def require_kind(expected, actual):
    compatible = (expected == "architecture" and actual in ARCHITECTURE_KINDS
                  or expected in {"gantt-week", "gantt-date"} and actual == "gantt")
    if expected and actual != expected and not compatible:
        hint = "；架构、泳道等 Mermaid flowchart 视图请用首部注释声明图种" if actual == "flow" else ""
        raise ValueError(f"图种与要求不符：期望 {expected}，实际 {actual}{hint}")


def mermaid_kind(body):
    from intent import template_kind

    body = re.sub(r"\A\s*---[ \t]*\r?\n.*?^---[ \t]*\r?\n", "", body, count=1, flags=re.M | re.S)
    body = re.sub(r"(?ms)^\s*%%\{.*?\}%%", "", body)
    declaration = None
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("%%"):
            match = re.fullmatch(r"%%\s*diagram-studio:\s*([a-z-]+)", line)
            if match:
                if declaration is not None:
                    raise ValueError("Mermaid 源码只能声明一个 diagram-studio 图种")
                declaration = template_kind(match[1])
            continue
        header = re.match(r"^(flowchart|graph|sequenceDiagram|stateDiagram(?:-v2)?|erDiagram|gantt|timeline|mindmap)(?=\s|;|$)", line)
        break
    else:
        header = None
    kinds = {"graph": "flow", "flowchart": "flow", "sequenceDiagram": "sequence",
             "stateDiagram": "state", "stateDiagram-v2": "state", "erDiagram": "entity-relationship", "gantt": "gantt",
             "timeline": "incident-timeline", "mindmap": "mind-map"}
    kind = kinds.get(header[1] if header else "", "未知 Mermaid 图种")
    if declaration is not None:
        if kind != "flow" or declaration not in FLOWCHART_KINDS:
            raise ValueError(f"图种与要求不符：Mermaid 声明 {declaration} 与语法 {kind} 不一致")
        syntax = re.sub(r'(?m)%%[^\n]*|"[^"\n]*"', '', body)
        groups = len(re.findall(r"(?m)(?:^|;)\s*subgraph\s+", syntax))
        if declaration in {"business-interaction", "service-interaction"}:
            if not re.search(r"(?:-->|==>|-\.->|--[^;\n]+-->)", syntax):
                raise ValueError("交互图声明需要实际有向消息")
            relations = re.sub(r'(?m)^\s*%%.*$|"[^"\n]+"', 'X', body)
            if not re.search(r'(?:-->|==>|-\.->)\s*\|[^|\n]*\S[^|\n]*\||(?:--|==|-\.)\s*[^>\s=-][^\n;]*?(?:-->|==>|\.->)', relations):
                raise ValueError("交互图需要为有向消息补充实际交接内容")
        if declaration in {"swimlane", "release-swimlane"} and groups < 2:
            raise ValueError("泳道图至少需要两条 subgraph 责任泳道")
        if declaration in ARCHITECTURE_KINDS and not groups and not re.search(r"\w\s*[\[({]", syntax):
            raise ValueError("架构图声明缺少结构，请用 subgraph 表达归属或显式定义模块")
        return declaration
    return kind


def check_source_kind(source, only, expected, body=None):
    if expected is None:
        return
    if source.suffix.lower() == ".json":
        from draw import read_json

        data = read_json(source)
        kind = data["type"]
        if kind != "mermaid":
            actual = {
                "architecture-view": data.get("view"),
                "flow-view": "release-swimlane" if data.get("view") == "release-swimlane" else "flow",
                "state-view": "state", "gantt-view": f"gantt-{data.get('scale')}",
            }.get(kind, kind)
            require_kind(expected, actual)
            return
    content = body if body is not None else convert(source, only)
    actual = mermaid_kind(content)
    require_kind(expected, actual)
    if expected in {"gantt-week", "gantt-date"}:
        unit = "week" if expected == "gantt-week" else "day"
        if not re.search(rf"(?m)^[ \t]*tickInterval\s+1{unit}s?\s*$", content):
            raise ValueError(f"期望 {expected}，请明确设置 tickInterval 1{unit}")


def publish(source, out, only=None, *, expected_kind=None, preview=None):
    from draw import browser_run, find_browser
    inline = out == Path("-")
    stdin = source == Path("-")
    if not inline and (out.suffix.lower() != ".mmd" or out.resolve() == source.resolve()):
        raise ValueError("Mermaid 输出使用独立的 .mmd 文件或 -o -")
    if stdin and only is not None:
        raise ValueError("标准输入只接收一张 Mermaid 图，不能使用 --only")
    if preview is not None:
        preview = preview.resolve()
        if preview.suffix.lower() != ".svg" or preview in (source.resolve(), out.resolve()):
            raise ValueError("Mermaid 预览须使用独立的 .svg 路径")
    result = sys.stdin.read().strip() + "\n" if stdin else convert(source, only)
    mermaid_kind(result)
    check_source_kind(source, only, expected_kind, result)
    if expected_kind == "entity-relationship" or re.search(r"^\s*erDiagram\s*$", result, re.M):
        from entity_relationship import check_er
        check_er(result)
    if not result.strip():
        raise ValueError("Mermaid 源码为空")
    from release_info import mermaid_path
    mermaid = mermaid_path()
    browser = find_browser()
    if not inline:
        out = out.resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".mermaid-", dir=None if inline else out.parent) as work:
        folder = Path(work)
        page = folder / "check.html"
        source_json = json.dumps(result, ensure_ascii=False).replace("<", "\\u003c")
        page.write_text(f'''<!doctype html><meta charset="utf-8">
<script src="{mermaid.resolve().as_uri()}"></script>
<script id="source" type="application/json">{source_json}</script><pre id="check"></pre>
{'<pre id="preview" hidden></pre>' if preview else ''}
<script>
(async () => {{
  try {{
    mermaid.initialize({{startOnLoad:false,securityLevel:"strict",suppressErrorRendering:true}});
    const source = JSON.parse(document.getElementById("source").textContent);
    const result = await mermaid.render("diagram-preview", source);
    const preview = document.createElement("template");
    preview.innerHTML = result.svg;
    const svg = preview.content.firstElementChild;
    if (!svg || svg.namespaceURI !== "http://www.w3.org/2000/svg" || svg.localName !== "svg")
      throw new Error("Mermaid 未生成有效 SVG");
    document.body.appendChild(svg);
    const view = svg.viewBox.baseVal;
    const bounds = svg.getBBox();
    if (![view.width, view.height, bounds.width, bounds.height].every(value => Number.isFinite(value) && value > 0))
      throw new Error("Mermaid SVG 缺少可见图形或尺寸无效");
    await document.fonts.ready;
    const frame = svg.getBoundingClientRect();
    const activationBars = Array.from(svg.querySelectorAll("rect[class^='activation']"),
      bar => bar.getBoundingClientRect()).filter(box => box.width && box.height);
    for (const label of svg.querySelectorAll("text, foreignObject")) {{
      if (label.closest("defs") || getComputedStyle(label).visibility !== "visible") continue;
      const box = label.getBoundingClientRect();
      if (label.matches("text.messageText") && activationBars.some(bar =>
          Math.min(box.right, bar.right) - Math.max(box.left, bar.left) > 1 &&
          Math.min(box.bottom, bar.bottom) - Math.max(box.top, bar.top) > 1))
        throw new Error(`Mermaid 消息文字遮挡激活条：${{label.textContent.trim().slice(0, 60)}}`);
      if (box.width > 0 && box.height > 0 &&
          (box.left < frame.left - 2 || box.top < frame.top - 2 ||
           box.right > frame.right + 2 || box.bottom > frame.bottom + 2))
        throw new Error(`Mermaid 标签超出画布：${{label.textContent.trim().slice(0, 60)}}`);
    }}
    const previewOutput = document.getElementById("preview");
    if (previewOutput) previewOutput.textContent = new XMLSerializer().serializeToString(svg);
    svg.remove();
    document.getElementById("check").textContent = "PASS";
  }} catch (e) {{ document.getElementById("check").textContent = e.message || e.str || String(e); }}
}})();
</script>''', encoding="utf-8")
        dom = browser_run(browser, page, folder / "chrome", "--dump-dom")
        status = re.search(r'<pre id="check">(.*?)</pre>', dom, re.S)
        report = html.unescape(status.group(1)).strip() if status else ""
        if report != "PASS":
            raise ValueError(report or "未获得 Mermaid 渲染校验结果")
        if preview is not None:
            rendered = re.search(r'<pre id="preview"[^>]*>(.*?)</pre>', dom, re.S)
            if not rendered or not rendered.group(1).strip():
                raise ValueError("未获得 Mermaid SVG 预览")
            preview.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix=".mermaid-", dir=preview.parent) as preview_work:
                pending = Path(preview_work) / "preview.svg"
                pending.write_text(html.unescape(rendered.group(1)), encoding="utf-8")
                os.replace(pending, preview)
        if inline:
            sys.stdout.write(result)
            return
        target = folder / "diagram.mmd"
        target.write_text(result, encoding="utf-8")
        os.replace(target, out)
    print(f"Mermaid 渲染通过：{out}")
