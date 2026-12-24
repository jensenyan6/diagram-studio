"""Render a diagram, run the applicable checks and publish a verified PNG."""
import argparse
from copy import deepcopy
import hashlib
import html
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile

from browser_runtime import browser_job, find_browser, is_shell, run_browser, run_renderer
from logical_layout import arrange
from semantics import check_graph, choice, SHAPES, GROUP_STYLES
from release_info import ROOT, mermaid_path, metadata, rough_path
from project_views import TYPES as PROJECT_TYPES, prepare_project
from extended_project import KINDS as EXTENDED_TYPES, prepare_extended
ASSETS = ROOT / "assets"
RENDERERS = ASSETS / "renderers"
VIEWS = {"functional": "business", "business": "business", "application": "application", "tech": "tech",
         "data": "tech", "deploy": "deploy", "runtime": "runtime",
         "business-interaction": "business", "service-interaction": "tech",
         "use-case": "business", "system-context": "application", "change-impact": "tech"}
RUNTIME_PERSPECTIVES = {"runtime", "application", "tech", "business", "deploy"}
LIFECYCLE_VIEWS = {"use-case", "system-context", "change-impact"}
TONES = ("gray", "blue", "sand", "sage", "plum", "indigo", "rust")
USE_CASE_LINKS = ("association", "include", "extend", "generalization")
ROUTES = ("normal", "async", "negative", "return", *USE_CASE_LINKS)
SEMANTIC_REGISTRY_PATH = ASSETS / "components" / "semantic-components.json"
SEMANTIC_THEMES_DIR = ASSETS / "themes"


def semantic_registry():
    if SEMANTIC_REGISTRY_PATH.is_file():
        return json.loads(SEMANTIC_REGISTRY_PATH.read_text(encoding="utf-8"))
    return {"version": 1, "contours": {}, "components": {}}


def semantic_theme(name):
    if not name:
        return None
    path = SEMANTIC_THEMES_DIR / f"{name}.json"
    if not path.is_file():
        raise ValueError(f"未知主题：{name}")
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def proof_path(path):
    return path.with_suffix(path.suffix + ".evidence.json")


def delivery_path(path):
    return path.with_suffix(path.suffix + ".delivery.json")


def retention_options(parser):
    parser.add_argument("--display-width", type=int, help="预计正文展示宽度（CSS px），最小字号低于 10px 时阻止交付")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", action="store_true", help="复核已有凭据")
    mode.add_argument("--keep-receipts", action="store_true", help="保留凭据供后续复核")
    mode.add_argument("--finalize", action="store_true", help="验收并发布 PNG 后删除指定的单图源文件")


def check_finalize(path):
    if (path.is_symlink() or path.suffix.lower() not in (".json", ".mmd")
            or path.resolve().is_relative_to(ASSETS)):
        raise ValueError("--finalize 仅用于项目中的单图 JSON 或 MMD 源文件，不能用于内置资源或符号链接")


def check_sidecars(out, *inputs):
    for path in (proof_path(out), delivery_path(out)):
        if path.is_symlink() or path in inputs or path.resolve() in inputs or path.is_dir():
            raise ValueError(f"凭据路径与输入或目录冲突：{path}")
        if path.exists():
            record = read_json(path)
            digest = "png_sha256" if path == proof_path(out) else "artifact_sha256"
            if record.get("version") != 1 or not record.get("skill_version") or not record.get(digest):
                raise ValueError(f"无法识别已有凭据，不覆盖或清理：{path}")


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"JSON 字段重复：{key}")
            result[key] = value
        return result
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ValueError("JSON 必须是对象")
    return value


def checked_items(spec, key):
    items = spec.get(key, [])
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        raise ValueError(f"{key} 必须是对象数组")
    return items


def number(value):
    return type(value) in (int, float) and math.isfinite(value) and abs(value) <= 8000


def point(value):
    return isinstance(value, list) and len(value) == 2 and all(map(number, value))


def points(value):
    return (isinstance(value, list) and len(value) >= 2 and all(map(point, value))
            and all((a[0] == b[0]) != (a[1] == b[1]) for a, b in zip(value, value[1:])))


def touches(node, tip, neighbor):
    x, y, w, h = (node[key] for key in ("x", "y", "w", "h"))
    tx, ty = tip
    nx, ny = neighbor
    if ty == ny:
        side = x if (nx < tx) else x + w
        if node.get("shape") in ("decision", "initial", "final", "ellipse"):
            return abs(tx - side) < .5 and abs(ty - y - h / 2) < .5
        return abs(tx - side) < .5 and y + 3 <= ty <= y + h - 3
    side = y if (ny < ty) else y + h
    if node.get("shape") in ("decision", "initial", "final", "ellipse"):
        return abs(ty - side) < .5 and abs(tx - x - w / 2) < .5
    return abs(ty - side) < .5 and x + 3 <= tx <= x + w - 3


def repair_endpoints(spec):
    """Snap small axial offsets while preserving every semantic field and turn."""
    fixed = deepcopy(arrange(spec))
    nodes = {n["id"]: n for n in checked_items(fixed, "nodes")
             if isinstance(n.get("id"), str)
             and all(number(n.get(key)) for key in ("x", "y", "w", "h"))}
    changes = []
    for i, edge in enumerate(checked_items(fixed, "edges"), 1):
        route = edge.get("points")
        if not points(route):
            continue
        for key, end, adjacent in (("from", 0, 1), ("to", -1, -2)):
            ident = edge.get(key)
            if not isinstance(ident, str) or ident not in nodes:
                continue
            node = nodes[ident]
            tip, neighbor = route[end], route[adjacent]
            if touches(node, tip, neighbor):
                continue
            axis = 0 if tip[1] == neighbor[1] else 1
            origin, span = (("x", "w") if axis == 0 else ("y", "h"))
            snap = tip.copy()
            outward = neighbor[axis] - tip[axis]
            snap[axis] = node[origin] + (node[span] if outward > 0 else 0)
            if (abs(snap[axis] - tip[axis]) <= 8
                    and (neighbor[axis] - snap[axis]) * outward > 0
                    and touches(node, snap, neighbor)):
                route[end] = snap
                changes.append({"edge": i, "endpoint": key, "before": tip, "after": snap})
    return fixed, changes


def connected_ids(neighbors, origins):
    seen = set(origins)
    pending = list(origins)
    while pending:
        for neighbor in neighbors[pending.pop()] - seen:
            seen.add(neighbor)
            pending.append(neighbor)
    return seen


def validate_flow(spec, node_ids, edges, decisions, *, require_endpoints=False):
    forward = {name: set() for name in node_ids}
    backward = {name: set() for name in node_ids}
    for edge in edges:
        forward[edge["from"]].add(edge["to"])
        backward[edge["to"]].add(edge["from"])
    undirected = {name: forward[name] | backward[name] for name in node_ids}
    if connected_ids(undirected, [next(iter(node_ids))]) != node_ids:
        raise ValueError("流程存在断开的节点或分支，请补齐主流程连线或拆图")
    for field, neighbors, message in (
        ("entrypoints", forward, "从起点无法到达"),
        ("terminals", backward, "无法到达任何终点"),
    ):
        if not require_endpoints and field not in spec:
            continue
        ids = spec.get(field)
        if not isinstance(ids, list) or not ids or any(
                not isinstance(name, str) or name not in node_ids for name in ids):
            raise ValueError(f"{field} 须为引用真实节点的非空 ID 数组")
        if require_endpoints and field == "terminals" and any(forward[name] for name in ids):
            raise ValueError("终点不能有出边，请把回线连到实际步骤并另标终点")
        unreachable = node_ids - connected_ids(neighbors, ids)
        if unreachable:
            raise ValueError(f"{message}：{'、'.join(sorted(unreachable))}")
    for decision, exits in decisions.items():
        if len(exits) < 2 or any(not label or not label.strip() for label in exits) or len(set(exits)) != len(exits):
            raise ValueError(f"判定 {decision} 至少需要两个不同且带条件标签的出口")


def validate_lifecycle_view(spec, groups, nodes, edges):
    view = spec["view"]
    if not edges:
        raise ValueError(f"{view} 必须明确节点之间的关系")
    if view == "change-impact":
        focus = spec.get("focus")
        if not isinstance(focus, str) or focus not in nodes:
            raise ValueError("变更影响图须用 focus 指定真实变更节点")
        forward = {name: set() for name in nodes}
        for edge in edges:
            forward[edge["from"]].add(edge["to"])
        if connected_ids(forward, [focus]) != nodes.keys():
            raise ValueError("每个影响节点都须从变更节点可达")
        return

    scope = next((g for g in groups if g["id"] == spec.get("scope") and g["style"] == "boundary"), None)
    if scope is None:
        raise ValueError(f"{view} 须用 scope 指定系统边界")
    inside = {
        key for key, node in nodes.items()
        if all(scope[axis] <= node[axis] <= node[axis] + node[size] <= scope[axis] + scope[size]
               for axis, size in (("x", "w"), ("y", "h")))
    }
    if view == "system-context" and len(inside) != 1:
        raise ValueError("系统上下文的系统边界内只放一个目标系统节点")
    if not inside or inside == nodes.keys():
        raise ValueError("系统边界内和边界外都需要节点")
    for edge in edges:
        a, b = edge["from"], edge["to"]
        relation = edge["style"]
        if view == "use-case" and relation != "association":
            if a == b or (a in inside) != (b in inside):
                raise ValueError(f"{a} → {b} 的 {relation} 须连接同类的两个不同主体")
            if relation in ("include", "extend") and a not in inside:
                raise ValueError(f"{relation} 只用于系统边界内的用例")
        elif (a in inside) == (b in inside):
            raise ValueError("每条关系须连接边界内与边界外的节点")
    connected = {edge[end] for edge in edges for end in ("from", "to")}
    if connected != nodes.keys():
        raise ValueError("每个参与者、用例或外部系统都须有关系")


def validate_visual(spec):
    visual = spec.get("visual", {})
    if not isinstance(visual, dict):
        raise ValueError("visual 必须是对象")
    ranges = {"minWidth": (1, 6000), "minHeight": (1, 8000), "columnWidth": (80, 800),
              "columnGap": (4, 160), "headerHeight": (32, 120), "dayWidth": (12, 120),
              "lineWidth": (1, 4), "branchWidth": (2, 12), "borderWidth": (1, 4)}
    for role in ("title", "note", "edge", "group", "rail", "component", "decision"):
        ranges[role + "Size"] = (12, 36)

    def color(value):
        return isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value)

    for key, value in visual.items():
        if key in ranges:
            lo, hi = ranges[key]
            if not number(value) or not lo <= value <= hi:
                raise ValueError(f"visual.{key} 需要 {lo} 到 {hi} 之间的数字")
        elif key in ("emphasis", "noteColor", "panelColor", "success"):
            if not color(value):
                raise ValueError(f"visual.{key} 需要 #RRGGBB 色值")
        elif key == "headerColors":
            if not isinstance(value, dict) or any(t not in TONES or not color(c) for t,c in value.items()):
                raise ValueError("visual.headerColors 按 tone 提供 #RRGGBB 色值")
        elif key == "nodeColors":
            if not isinstance(value, dict) or any(
                    tone not in TONES or not isinstance(colors, list) or len(colors) != 3
                    or not all(map(color, colors)) for tone, colors in value.items()):
                raise ValueError("visual.nodeColors 按 tone 提供底色、描边、标题三个 #RRGGBB 色值")
        elif key == "branchColors":
            if not isinstance(value, list) or not value or not all(map(color, value)):
                raise ValueError("visual.branchColors 需要非空 #RRGGBB 色值列表")
        elif key != "centerGroups" or not isinstance(value, bool):
            raise ValueError(f"visual.{key} 不支持或类型错误")


def validate(spec):
    validate_visual(spec)
    spec = arrange(spec)
    if spec["type"] in EXTENDED_TYPES:
        return prepare_extended(spec)[0]
    if spec["type"] in PROJECT_TYPES:
        return prepare_project(spec)
    choice("type", spec["type"], ("architecture-view", "state-view", "flow-view"))
    if spec["type"] == "architecture-view":
        view = spec.get("view")
        choice("view", view, VIEWS)
        if view == "runtime":
            if spec.get("perspective") not in (None, *RUNTIME_PERSPECTIVES):
                raise ValueError(f"全局运行架构图的 perspective 无效，可用 {' | '.join(sorted(RUNTIME_PERSPECTIVES))}")
        elif spec.get("perspective") != VIEWS[view]:
            raise ValueError(f"架构图的 view 与 perspective 不匹配，{view} 需要 {VIEWS[view]}")
    elif spec["type"] == "state-view":
        if spec.get("perspective") is not None and spec.get("perspective") not in VIEWS.values():
            raise ValueError("状态图的 perspective 无效")
    elif spec.get("perspective") not in VIEWS.values():
        raise ValueError("流程图须声明 perspective，可用 business | application | tech | deploy")
    registry = semantic_registry()
    valid_contours = set(registry.get("contours", {}))
    custom_components = spec.get("components")
    if custom_components is not None:
        if not isinstance(custom_components, dict) or any(not isinstance(v, dict) for v in custom_components.values()):
            raise ValueError("components 必须是组件名到配置对象的映射")
        for cname, cdef in custom_components.items():
            if "contour" in cdef and cdef["contour"] not in valid_contours:
                raise ValueError(f"components.{cname}.contour 无效，合法值 {' | '.join(sorted(valid_contours))}")
            if "tone" in cdef:
                choice(f"components.{cname}.tone", cdef["tone"], TONES)
    merged_components = {**registry.get("components", {}), **(custom_components or {})}
    theme_name = spec.get("theme") or spec.get("profile")
    if theme_name is not None:
        if not isinstance(theme_name, str) or not theme_name.strip():
            raise ValueError("theme / profile 必须是非空主题名")
        semantic_theme(theme_name)
    if "sectionColors" in spec:
        sc = spec["sectionColors"]
        if not isinstance(sc, list) or any(
            not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in pair)
            for pair in sc
        ):
            raise ValueError("sectionColors 须为 [#边框色, #标题色] 二元组数组")
    if "frames" in spec:
        frames = spec["frames"]
        if not isinstance(frames, list) or any(
            not isinstance(item, list) or len(item) not in (4, 5)
            or not all(number(v) for v in item[:4])
            or (len(item) == 5 and not isinstance(item[4], str))
            for item in frames
        ):
            raise ValueError("frames 须为 [x, y, w, h, label?] 数组")
    groups = checked_items(spec, "groups")
    nodes = checked_items(spec, "nodes")
    edges = checked_items(spec, "edges")
    if not nodes:
        raise ValueError("至少需要一个节点")
    seen = set()
    for block in groups + nodes:
        key = block.get("id")
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError(f"框的 id 缺失或重复：{key!r}")
        seen.add(key)
        label = block.get("label")
        is_header = block.get("role") == "header" or block.get("header") is True or key == "header"
        max_len = 80 if is_header else 48
        if not isinstance(label, str) or len(label) > max_len:
            raise ValueError(f"{key}.label 缺失或过长")
        if any(not number(block.get(k)) for k in ("x", "y", "w", "h")) or min(block["w"], block["h"]) < 16:
            raise ValueError(f"{key} 的坐标无效，框宽高须至少 16 px")
        comp_def = merged_components.get(block.get("component")) if isinstance(block.get("component"), str) else None
        if block.get("tone") is None and comp_def and comp_def.get("tone"):
            block["tone"] = comp_def["tone"]
        elif block.get("tone") is None and block.get("component") is not None:
            block["tone"] = "blue"
        choice(f"{key}.tone", block.get("tone"), TONES)
    for group in groups:
        choice(f"{group['id']}.style", group.get("style"), GROUP_STYLES)
    by_id = {n["id"]: n for n in nodes}
    for node in nodes:
        if "semanticRole" in node and (not isinstance(node["semanticRole"], str) or not node["semanticRole"].strip()):
            raise ValueError(f"{node['id']}.semanticRole 需要非空角色名称")
        if "component" in node and (not isinstance(node["component"], str) or not node["component"].strip()):
            raise ValueError(f"{node['id']}.component 需要非空组件标识")
        if "contour" in node and node["contour"] is not None:
            if not isinstance(node["contour"], str) or node["contour"] not in valid_contours:
                raise ValueError(f"[INVALID_CONTOUR] {node['id']}.contour 无效，收到 {node['contour']!r}，合法值 {' | '.join(sorted(valid_contours))}")
        if "contourSize" in node and node["contourSize"] is not None:
            cs = node["contourSize"]
            if not isinstance(cs, list) or len(cs) != 2 or not all(number(v) and v > 0 for v in cs):
                raise ValueError(f"{node['id']}.contourSize 需要 [宽, 高] 正数数组")
        if "brands" in node and node["brands"] is not None:
            if not isinstance(node["brands"], list) or any(not isinstance(b, str) for b in node["brands"]):
                raise ValueError(f"{node['id']}.brands 需要字符串数组")
        if "brand" in node and node["brand"] is not None and not isinstance(node["brand"], str):
            raise ValueError(f"{node['id']}.brand 需要字符串")
        shape = node.get("shape", "box")
        choice(f"{node['id']}.shape", shape, SHAPES, "判定分支用 decision，保留条件出口")
        if shape not in ("initial", "final") and not node["label"].strip():
            raise ValueError(f"{node['id']} 需要有效的 label 和 note")
        if not isinstance(node.get("note", ""), str):
            raise ValueError(f"{node['id']} 需要有效的 label 和 note")
    decision_routes = {n["id"]: [] for n in nodes if n.get("shape") == "decision"}
    for index, edge in enumerate(edges, 1):
        start, end = edge.get("from"), edge.get("to")
        if not isinstance(start, str) or not isinstance(end, str) or start not in by_id or end not in by_id:
            raise ValueError(f"第 {index} 条边的 from/to 必须引用真实节点")
        route = edge.get("points")
        if "tone" in edge:
            choice(f"edges[{index-1}].tone", edge["tone"], TONES)
        choice(f"edges[{index-1}].style", edge.get("style"), ROUTES, "业务回退用 return")
        if not points(route):
            raise ValueError(f"第 {index} 条边需要有效的正交路径和线型")
        if not (touches(by_id[start], route[0], route[1])
                and touches(by_id[end], route[-1], route[-2])):
            raise ValueError(f"第 {index} 条边未贴住源节点或目标节点边缘")
        view = spec.get("view")
        if view == "use-case" and edge["style"] not in USE_CASE_LINKS:
            raise ValueError("用例参与关系须使用无箭头的 association")
        if edge["style"] in USE_CASE_LINKS and view != "use-case":
            raise ValueError("association、include、extend、generalization 只用于用例图")
        if edge["style"] in ("include", "extend") and edge.get("label") != f"«{edge['style']}»":
            raise ValueError(f"用例关系请标注 «{edge['style']}» 并设置 labelAt")
        if "keepBends" in edge and not isinstance(edge["keepBends"], bool):
            raise ValueError(f"edges[{index-1}].keepBends 须为布尔值，普通分支请省略")
        if "bundle" in edge and (not isinstance(edge["bundle"], str) or not edge["bundle"].strip()):
            raise ValueError(f"edges[{index-1}].bundle 须为非空的共享线段名")
        if view in {"business-interaction", "service-interaction", "system-context", "change-impact"} and not str(edge.get("label") or "").strip():
            raise ValueError(f"第 {index} 条边须标注交互或影响对象")
        if edge.get("label") and (not isinstance(edge["label"], str) or not point(edge.get("labelAt"))):
            raise ValueError(f"第 {index} 条边的标签须有有效的 labelAt")
        if start in decision_routes:
            decision_routes[start].append(edge.get("label"))
    if spec.get("view") in LIFECYCLE_VIEWS:
        validate_lifecycle_view(spec, groups, by_id, edges)
    for guide in checked_items(spec, "guides"):
        if not points(guide.get("points")):
            raise ValueError("guides 只允许有效的正交路径")
    legend = spec.get("legend", [])
    if not isinstance(legend, list) or any(not isinstance(item, list) or len(item) != 2
            or item[0] not in (*ROUTES, "boundary") or not isinstance(item[1], str) for item in legend):
        raise ValueError("legend 应为 [线型, 说明] 的数组")
    if spec["type"] in ("flow-view", "state-view"):
        if any(n["label"].lstrip().startswith("↪") for n in nodes):
            raise ValueError("流程回线须连接实际节点，不能用 ↪ 同名节点代替")
        validate_flow(spec, set(by_id), edges, decision_routes, require_endpoints=True)
    check_graph(spec)
    if spec["type"] == "flow-view" and spec.get("view") == "release-swimlane":
        lanes = {group["id"]: group for group in groups if group["style"] == "header" and group["label"].strip()}
        if len(lanes) < 2:
            raise ValueError("发布回滚泳道须划分至少两条责任泳道")
        for node in nodes:
            lane = lanes.get(node.get("lane"))
            if lane is None or not (
                lane["x"] <= node["x"] <= node["x"] + node["w"] <= lane["x"] + lane["w"]
                and lane["y"] + 37 <= node["y"] <= node["y"] + node["h"] <= lane["y"] + lane["h"]
            ):
                raise ValueError(f"发布节点不在指定泳道内：{node['id']}")
        if not decision_routes or not any(edge["style"] == "return" for edge in edges):
            raise ValueError("发布回滚泳道需要明确放行判定和回滚连线")
    if spec.get("perspective") == "business":
        for element in groups + nodes:
            value = element["label"] + (element.get("note") or "")
            if re.search(r"\b(?:MySQL|PostgreSQL|Redis|Kafka|Kubernetes|RPC|API)\b", value, re.I):
                raise ValueError(f"业务视角含技术词：{value}")


def browser_run(browser, page, profile, *arguments):
    result = run_browser(
        [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
         "--virtual-time-budget=6000", f"--user-data-dir={profile}", *arguments, page.as_uri()],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
    )
    if result.returncode:
        raise ValueError(f"浏览器退出 {result.returncode}，{result.stderr.strip()[-350:]}")
    return result.stdout


def fonts():
    for path in (ROOT / "vendor/lxgw-wenkai-webfont", ROOT / "vendor/node_modules/lxgw-wenkai-webfont"):
        if path.is_dir():
            return sorted(p for name in ("lxgwwenkai-regular.css", "lxgwwenkai-bold.css")
                          for p in path.rglob(name))
    return []


def doctor():
    browser = find_browser()
    return {"browser": browser, "browser_mode": "headless-shell" if is_shell(browser) else "desktop-headless",
            "mermaid": str(mermaid_path()),
            "rough": str(rough_path()),
            "hand_font": [str(path) for path in fonts()] or "系统字体回退"}


def render_view(spec, style, png, work, allow_repair=True, *, monochrome=False, border=False):
    spec = arrange(spec)
    normalized = validate(spec)
    if spec["type"] in EXTENDED_TYPES:
        spec = normalized
        renderers = ("frame.js", "extended-project-view.js", "project-view.js")
    elif spec["type"] in PROJECT_TYPES:
        spec = normalized
        renderers = ("frame.js", "project-view.js")
    else:
        renderers = ("frame.js", "edge-layout.js", "components/semantic-shapes.js", "view.js")
        spec = dict(spec, _semanticRegistry=semantic_registry())
        theme_name = spec.get("theme") or spec.get("profile") or ("semantic-runtime" if spec.get("sectionColors") else None)
        if theme_name:
            spec["_semanticTheme"] = semantic_theme(theme_name)
    hand = style == "hand"
    scripts = [ASSETS / name for name in renderers]
    css_files = fonts() if hand else []
    if hand:
        scripts.insert(0, rough_path())
        if not css_files:
            print("字体：缺少霞鹜文楷资源，使用本机楷体回退", file=sys.stderr)
    for script in scripts:
        if not script.is_file():
            raise ValueError(f"绘图 Skill 资源缺失：{script}")
    links = "".join(f'<link rel="stylesheet" href="{path.as_uri()}">' for path in css_files)
    tags = "".join(f'<script src="{path.as_uri()}"></script>' for path in scripts)
    if spec.get("view") == "deploy":
        from mermaid_output import DEPLOY_LINES, deployment_colors
        spec = dict(spec, deployColors={} if monochrome else {
            "lines": DEPLOY_LINES,
            "groups": [deployment_colors(g) for g in spec.get("groups", [])],
            "nodes": [deployment_colors(n) for n in spec["nodes"]],
        })
    data = json.dumps(spec, ensure_ascii=False).replace("<", "\\u003c")
    page = work / "diagram.html"
    page.write_text(
        '<!doctype html><html lang="zh"><meta charset="utf-8">' + links
        + '<style>body{margin:0}svg{display:block;font-family:system-ui,"PingFang SC",'
          '"Microsoft YaHei",sans-serif}</style>'
        + f'<body data-border="{str(border).lower()}" data-style="{"hand" if hand else "standard"}" data-repair="{str(allow_repair).lower()}" data-line-art="{str(monochrome).lower()}">'
        + '<svg id="canvas" xmlns="http://www.w3.org/2000/svg"></svg>'
        + f'<script type="application/json" id="spec">{data}</script>{tags}</body>', encoding="utf-8",
    )
    browser = find_browser()
    profile = work / "chrome"
    dom = browser_run(browser, page, profile, "--force-device-scale-factor=2",
                      "--window-size=1600,1200", "--dump-dom")
    error = re.search(r'<pre id="render-error">(.*?)</pre>', dom, re.S)
    if error:
        raise ValueError(html.unescape(error.group(1)))
    match = re.search(r'<script id="lint" type="application/json">(.*?)</script>', dom, re.S)
    if not match:
        raise ValueError("浏览器未返回几何检查报告")
    report = json.loads(match.group(1))
    for note in report.get("review", []):
        print(f"视觉复核：{note}", file=sys.stderr)
    if report["warnings"]:
        raise ValueError("\n".join(report["warnings"]))
    width, height = report["canvas"]
    if not (0 < width <= 6000 and 0 < height <= 8000):
        raise ValueError(f"画布 {width}×{height} 超出交付范围，请拆图")
    browser_run(browser, page, profile, "--force-device-scale-factor=2",
                f"--window-size={width},{height}", f"--screenshot={png}")
    # Chrome 的截图最小视口随平台不同，至少要验证画布未裁切。
    with png.open("rb") as f:
        header = f.read(24)
    if not header.startswith(b"\x89PNG\r\n\x1a\n") or len(header) != 24:
        raise ValueError("浏览器未生成有效 PNG")
    if any(actual < expected * 2 for actual, expected in zip(struct.unpack(">II", header[16:24]), (width, height))):
        raise ValueError("截图小于检查后的画布")
    print(f"几何通过，{report['nodes']} 节点、{report['edges']} 连线，四边留白 24 px")
    return report


def run_script(style, name, *arguments, work, browser=None, monochrome=False, border=False):
    script = RENDERERS / style / "scripts" / name
    env = dict(os.environ, TMPDIR=str(work), TEMP=str(work), TMP=str(work))
    env["DIAGRAM_STUDIO_BORDER"] = "1" if border else "0"
    env["DIAGRAM_STUDIO_LINE_ART"] = "1" if monochrome else "0"
    if browser:
        env["CHROME"] = browser
    result = run_renderer(
        [sys.executable, "-B", str(script), *map(str, arguments)], env=env,
        stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode:
        if result.stdout.strip():
            print(result.stdout.strip()[-2000:], file=sys.stderr)
        result.check_returncode()


def check_legacy_flow(body):
    if not re.search(r"^\s*(?:flowchart|graph)\b", body, re.M | re.I):
        return
    layout = re.sub(r'%%[^\n]*|"[^"\n]*"', "", body)
    layered = len(re.findall(r"^\s*subgraph\b", layout, re.M)) >= 3 and "~~~" in layout
    visible_edges = re.search(r"--|==|\.->|<--", layout)
    if not layered or visible_edges:
        raise ValueError("流程图 PNG 使用 flow-layout 或 flow-sequence JSON；"
                         "重绘已有 Mermaid 图可显式指定 --legacy-flow")


def render_legacy(source, spec, style, png, work, only, legacy_flow, *, monochrome=False, border=False):
    if spec and spec.get("type") == "swimlane":
        check_graph(spec)
    if spec is None or spec.get("type") == "mermaid":
        from mermaid_output import convert, mermaid_kind
        content = convert(source, only)
        mermaid_kind(content)
        if re.search(r"^\s*erDiagram\s*$", content, re.M):
            from entity_relationship import check_er
            check_er(content)
        if not legacy_flow:
            check_legacy_flow(content)
        if spec is None and style == "hand":
            wrapped = {"type": "mermaid", "frame": "none", "source": content}
            source = work / "source.json"
            source.write_text(json.dumps(wrapped, ensure_ascii=False), encoding="utf-8")
        elif spec is None and source.suffix.lower() == ".md":
            extracted = work / "selected.mmd"
            extracted.write_text(content, encoding="utf-8")
            source = extracted
    browser = find_browser()
    if style == "hand":
        run_script(style, "render.py", source, "-o", png, "--strict", work=work, browser=browser,
                   monochrome=monochrome, border=border)
    elif spec is not None:
        kind = spec.get("type")
        if kind not in ("bands", "interaction", "swimlane", "gantt", "summary"):
            raise ValueError(f"标准版无法渲染此 JSON 图种：{kind!r}")
        run_script(style, f"{kind}.py", source, "-o", png, "--check", work=work, browser=browser,
                   monochrome=monochrome, border=border)
        run_script(style, "diagram_evidence.py", source, png, work=work)
    else:
        check_flags = () if legacy_flow else ("--strict",)
        run_script(style, "check.py", source, *check_flags, work=work)
        folder = work / "mermaid"
        run_script(style, "render.py", source, "-o", folder, "--check", "--strict-routing", work=work,
                   browser=browser, monochrome=monochrome, border=border)
        images = list(folder.glob("*.png"))
        if len(images) != 1:
            raise ValueError("交付入口一次输出一张图，多块 Mermaid 使用 --only N")
        images[0].replace(png)


def run_cli(command):
    def terminate(signum, _frame):
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, terminate)
    try:
        return command()
    except KeyboardInterrupt:
        return 130


def verify_png(source, out, info, *, style, monochrome, only, border=False):
    receipt = proof_path(out)
    if not receipt.is_file():
        raise ValueError(f"缺少 PNG 渲染凭据：{receipt}")
    record = read_json(receipt)
    if (record.get("version") != 1 or record.get("skill") not in {info["name"], "diagram-person"}
            or record.get("skill_version") not in {info["version"], "1.0.0", "1.1.0", "1.1.1", "1.1.3", "1.1.5", "1.2.0"}
            or record.get("style") != style
            or record.get("border", False) != border
            or record.get("monochrome", False) != monochrome
            or (monochrome and record.get("color_mode") != "line-art")
            or record.get("checks") != "passed" or record.get("block") != only
            or record.get("input_sha256") != sha(source) or record.get("png_sha256") != sha(out)):
        raise ValueError("源码或 PNG 与检查凭据不一致")
    if record.get("repairs"):
        _, expected = repair_endpoints(read_json(source))
        if expected != record["repairs"]:
            raise ValueError("自动修复记录与源文件不一致")
    return record


def main(argv=None, *, expected=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--style", choices=("standard", "hand"), default="standard")
    parser.add_argument("-o", "--out", required=True, type=Path)
    retention_options(parser)
    parser.add_argument("--border", action="store_true", help="添加画布装饰边框")
    parser.add_argument("--monochrome", action="store_true", help="输出白底黑白线稿 PNG")
    parser.add_argument("--no-repair", action="store_true", help="禁用临近端点的自动吸附")
    parser.add_argument("--only", type=int, help="Markdown 多图时选择第 N 个 Mermaid 块")
    parser.add_argument("--legacy-flow", action="store_true", help="仅重绘已有 Mermaid 流程图")
    args = parser.parse_args(argv)
    source, out = args.source.resolve(), args.out.resolve()
    try:
        if args.display_width is not None and args.display_width <= 0:
            raise ValueError("--display-width 需要正整数")
        if out.suffix.lower() != ".png" or source == out:
            raise ValueError("输出必须是独立的 .png 文件")
        if args.finalize:
            check_finalize(args.source)
        info = metadata()
        original_hash = sha(source)
        if expected is not None:
            from mermaid_output import check_source_kind

            check_source_kind(source, args.only, expected)
        if args.verify:
            if not proof_path(out).is_file():
                raise ValueError("缺少渲染凭据，请先使用 --keep-receipts 出图")
            record = verify_png(source, out, info, style=args.style, border=args.border, monochrome=args.monochrome, only=args.only)
            if record["input_sha256"] != original_hash:
                raise ValueError("验收期间源码已变化，请重新运行")
            if record["skill_version"] == info["version"]:
                print("渲染凭据通过")
            else:
                print(f'渲染凭据通过（历史技能版本 {record["skill_version"]}）')
            return 0
        if source.suffix.lower() not in (".json", ".md", ".mmd"):
            raise ValueError("源码必须是 .json / .md / .mmd")
        if args.only is not None and (args.only < 1 or source.suffix.lower() != ".md"):
            raise ValueError("--only 只用于 Markdown，且必须为正整数")
        check_sidecars(out, source)
        spec = read_json(source) if source.suffix.lower() == ".json" else None
        if spec and spec.get("type") == "swimlane":
            validate_visual(spec)
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".diagram-", dir=out.parent) as path, browser_job():
            work = Path(path)
            png = work / "diagram.png"
            changes = []
            layout = {}
            if spec and spec.get("type") in PROJECT_TYPES | EXTENDED_TYPES | {"architecture-view", "flow-view", "state-view"}:
                if not args.no_repair and spec["type"] not in PROJECT_TYPES | EXTENDED_TYPES:
                    spec, changes = repair_endpoints(spec)
                layout = render_view(spec, args.style, png, work, not args.no_repair,
                                     border=args.border, monochrome=args.monochrome)
            else:
                render_legacy(source, spec, args.style, png, work, args.only, args.legacy_flow,
                              border=args.border, monochrome=args.monochrome)
            if args.display_width:
                if layout.get("minFont"):
                    effective = layout["minFont"] * args.display_width / layout["canvas"][0]
                    if effective < 10:
                        raise ValueError(f"[UNREADABLE] 按 {args.display_width}px 展示时最小字号仅 {effective:.1f}px，请增加栏宽或拆图")
                    if effective < 12:
                        print(f"可读性提醒：按 {args.display_width}px 展示时最小字号约 {effective:.1f}px，建议扩大栏宽或拆分详图", file=sys.stderr)
                else:
                    print("当前渲染器未返回字号，请按目标宽度目检", file=sys.stderr)
            if sha(source) != original_hash:
                raise ValueError("检查期间源码已变化，请重新运行")
            if args.keep_receipts:
                record = {"version": 1, "skill": info["name"], "skill_version": info["version"],
                          "input_sha256": original_hash, "png_sha256": sha(png),
                          "checks": "passed", "style": args.style, "block": args.only}
                if args.legacy_flow:
                    record["legacy_flow"] = True
                if args.border:
                    record["border"] = True
                if args.monochrome:
                    record.update(monochrome=True, color_mode="line-art")
                if changes:
                    record["repairs"] = changes
                for key, field in (
                    ("alignmentRepairs", "alignment_repairs"),
                    ("spacingRepairs", "spacing_repairs"),
                    ("routeRepairs", "route_repairs"),
                    ("labelRepairs", "label_repairs"),
                    ("merges", "merges"),
                    ("review", "visual_review"),
                ):
                    if layout.get(key):
                        record[field] = layout[key]
                proof = work / "evidence.json"
                proof.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            png.replace(out)
            delivery_path(out).unlink(missing_ok=True)
            if args.keep_receipts:
                proof.replace(proof_path(out))
            else:
                proof_path(out).unlink(missing_ok=True)
            if args.finalize:
                source.unlink()
        print(f"PNG：{out}（渲染检查完成，原文和实际成图仍需复核）")
        if args.keep_receipts:
            print(f"凭据：{proof_path(out)}")
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f"未通过出图验收：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(run_cli(main))
