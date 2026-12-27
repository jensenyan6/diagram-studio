"""Layout-independent invariants shared by PNG and Mermaid conversion."""
from collections import defaultdict
import json
from pathlib import Path
import re

TONES = ("gray", "blue", "sand", "sage", "plum", "indigo", "rust")
SHAPES = ("box", "pill", "store", "queue", "actor", "ellipse", "document", "folder", "subprocess", "decision", "initial", "final")
GROUP_STYLES = ("rail", "header", "panel", "boundary")
INTERACTIONS = {"business-interaction", "service-interaction"}
REGISTRY = Path(__file__).resolve().parents[1] / "assets/components/semantic-components.json"


def semantic_registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def node_symbol(node):
    if node.get("storageKind") == "object":
        return "object-storage"
    return node.get("contour") or node.get("shape", "box")


def prepare_components(data):
    """Resolve the same symbols before layout, graph checks and both exports."""
    nodes = data.get("nodes")
    if not isinstance(nodes, list) or not all(isinstance(n, dict) for n in nodes):
        return data  # structural validation reports malformed node lists
    if "components" not in data and not any(
            "component" in n or "contour" in n or "storageKind" in n for n in nodes):
        return data
    registry = semantic_registry()
    local = data.get("components", {})
    if not isinstance(local, dict) or any(not isinstance(k, str) or not k.strip()
                                          or not isinstance(v, dict) for k, v in local.items()):
        raise ValueError("components 必须是组件名到配置对象的映射")
    for key, definition in local.items():
        for field, options in (("shape", SHAPES), ("tone", TONES), ("contour", tuple(registry["contours"]))):
            if field in definition:
                choice(f"components.{key}.{field}", definition[field], options)
        if definition.get("contour") and definition.get("shape", "box") != "box":
            raise ValueError(f"components.{key} 请只指定 shape 或 contour")
    definitions = {**registry["components"], **local}
    result = []
    for original in nodes:
        n = original.copy()
        result.append(n)
        key = n.get("id", "?")
        component = n.get("component")
        if "component" in n and (not isinstance(component, str) or not component.strip()):
            raise ValueError(f"{key}.component 需要非空组件标识")
        # Resolve explicit product IDs only. Local definitions always win.
        if component and component not in definitions and component.casefold() in PRODUCT_ROLES:
            n["component"] = component = PRODUCT_ROLES[component.casefold()]
        definition = definitions.get(component, {})
        if component and n.get("tone") is None:
            n["tone"] = definition.get("tone", "blue")
        for field in ("shape", "storageKind"):
            if field in definition:
                n.setdefault(field, definition[field])
        shape = n.get("shape", "box")
        choice(f"{key}.shape", shape, SHAPES, "判定分支用 decision，保留条件出口")
        if n.get("contour") is not None and (not isinstance(n["contour"], str) or n["contour"] not in registry["contours"]):
            raise ValueError(f"[INVALID_CONTOUR] {key}.contour 无效，收到 {n['contour']!r}，合法值 {' | '.join(registry['contours'])}")
        if n.get("contour") and shape != "box":
            raise ValueError(f"[COMPONENT_SHAPE] {key} 同时指定 {shape} 和 {n['contour']}，请只保留一种形状")
        if "storageKind" in n and (shape != "store" or n["storageKind"] != "object"):
            raise ValueError(f"[COMPONENT_SHAPE] {key} 对象存储须用 shape=store 和 storageKind=object")
        if definition.get("contour") and not n.get("contour") and shape == "box":
            n["contour"] = definition["contour"]
        if definition.get("shape") or definition.get("contour"):
            expected = node_symbol(definition)
            actual = node_symbol(n)
            # Native symbols and their runtime counterparts carry the same meaning.
            if actual != expected and (expected, actual) not in {("db", "store"), ("channel", "queue")}:
                raise ValueError(f"[COMPONENT_SHAPE] {key} 的 {component} 应为 {expected}，收到 {actual}。"
                                 "请删除冲突形状或核对组件职责")
    return dict(data, nodes=result)


# A product is evidence of a resource only when the head of the phrase
# denotes that resource. Do not turn readers, verbs or business roles into stores.
PRODUCTS = {
    "database": ("mysql", "postgresql", "mongodb", "mariadb", "oracle", "sql server", "sqlite"),
    "cache": ("redis", "memcached"),
    "message-queue": ("kafka", "rabbitmq", "rocketmq", "mq", "pulsar", "nats"),
    "object-storage": ("s3", "minio", "oss"),
}
PRODUCT_ROLES = {name: role for role, names in PRODUCTS.items() for name in names}
PRODUCT = re.compile(r"(?<![a-z0-9])(?:" + "|".join(map(re.escape, PRODUCT_ROLES)) + r")(?![a-z0-9])", re.I)
RESOURCE_ENDINGS = (
    (r"对象存储(?:桶)?|文件桶|object storage|bucket", ("object-storage",)),
    (r"知识库|文档库|knowledge base", ("docs",)),
    (r"数据目录|规则目录|技能目录|文件夹", ("folder",)),
    (r"消息通道|消息主题|事件主题|队列|事件总线|消息总线|topic|queue|event bus", ("channel", "queue")),
    (r"数据库|缓存|主库|备库|从库|读库|写库|database|cache|data store", ("db", "store")),
)
ACTION = re.compile(r"^(?:向|从|将|把)?(?:写入|保存到|更新|读取|读写|查询|清理|删除|同步到|连接|访问|"
                    r"接收|发送|投递|消费|发布|订阅|推送|调用|加载|刷新|失效|read|write|fetch|publish|consume|send|update)", re.I)
PROCESS = re.compile(r"(?:服务|接口|处理器|消费者|生产者|适配器|连接器|客户端|任务|作业|监听器|代理|"
                     r"service|client|consumer|producer|adapter|handler|worker|job)$", re.I)
RESOURCE_SHAPES = {"db", "store", "queue", "channel", "object-storage", "docs", "folder"}


def role_symbols(label, note=""):
    """Advise on ambiguous names. Never rewrite user-specified geometry."""
    name = re.sub(r"\s+", " ", label).strip(" ·（）()[]").casefold()
    if not name or name.endswith(("?", "？")):
        return ()
    if PROCESS.search(name):
        return ("box", "subprocess")
    action = ACTION.match(name)
    if action and (PRODUCT.search(name) or re.search(
            r"消息|事件|指令|通知|主题|缓存|队列|库|存储|目录|message|event|topic|cache|database", name)):
        return ("box", "subprocess")
    for ending, allowed in RESOURCE_ENDINGS:
        if re.search(r"(?:" + ending + r")$", name):
            return allowed
    # A suffix 库 includes 仓库, 素材库 and other business concepts. Require
    # independent storage evidence unless the term already names the resource.
    matches = list(PRODUCT.finditer(name))
    if not matches and re.search(r"库|消息|事件|指令|存储|数据|主题|队列|缓存", name):
        matches = list(PRODUCT.finditer(note))
    roles = {PRODUCT_ROLES[m[0].casefold()] for m in matches}
    if len(roles) == 1:
        role = roles.pop()
        if role == "message-queue":
            return ("channel", "queue")
        if role == "object-storage":
            return ("object-storage",)
        return ("db", "store")
    return ()


def symbol_advice(spec, node, actual):
    if (spec.get("view") not in {"tech", "application", "data", "deploy", "runtime", "service-interaction"}
            and spec.get("type") != "flow-view"):
        return None
    label = node.get("label", "")
    if not isinstance(label, str):
        return None
    allowed = role_symbols(label, node.get("note") or "")
    if not allowed and spec.get("view") in {"service-interaction", "runtime"} and label.endswith("主题"):
        allowed = ("channel", "queue")
    if not allowed or actual in allowed or (allowed[0] == "box" and actual not in RESOURCE_SHAPES):
        return None
    return (f"[RESOURCE_SYMBOL] {node['id']}「{node['label']}」绘为 {actual}，"
            f"请区分资源与动作，核对 {' / '.join(allowed)}")


def check_rendered_symbols(spec, report):
    """Compare the actual SVG drawing branches with the resolved node declarations."""
    rendered = report.get("symbols", {})
    known = spec["_semanticRegistry"]["components"]
    local = spec.get("components", {})
    review = report.setdefault("review", [])
    for n in spec["nodes"]:
        key, expected = n["id"], node_symbol(n)
        actual = rendered.get(key)
        if actual != expected:
            raise ValueError(f"[RENDERED_SYMBOL] {key} 应绘制 {expected}，实际 {actual or '未绘制'}，请核对组件与渲染器")
        component = n.get("component")
        if component and component not in known and component not in local:
            review.append(f"[UNKNOWN_COMPONENT] {key} 未注册 {component}，已回退到 {actual}，请核对标识或定义局部组件")
        if warning := symbol_advice(spec, n, actual):
            review.append(warning)


def choice(path, value, options, hint=""):
    if value not in options:
        code = {"shape": "INVALID_NODE_SHAPE", "style": "INVALID_STYLE"}.get(path.split(".")[-1], "INVALID_ENUM")
        raise ValueError(f"[{code}] {path} 无效，收到 {value!r}，合法值 {' | '.join(options)}。{hint}")


def check_bundles(spec, nodes, edges):
    groups = defaultdict(list)
    for edge in edges:
        key = edge.get("bundle")
        if isinstance(key, str) and key:
            groups[key].append(edge)
    for key, members in groups.items():
        sources = {e["from"] for e in members}
        targets = {e["to"] for e in members}
        first = members[0]
        join = len(targets) == 1
        fields = ["style", "protocol", "event", "topic", "condition", "transaction",
                  "securityBoundary", "messageType", "causality", "outcome", "direction", "relation"]
        if first.get("style") in ("return", "async") or spec.get("view") in INTERACTIONS:
            fields.append("label")
        if (spec["type"] == "state-view" or spec.get("view") == "use-case"
                or sorted((len(sources),len(targets))) != [1,len(members)] or len(members)<2
                or sources.intersection(targets)
                or not join and nodes[first["from"]].get("shape") == "decision"
                or any(e.get(k) != first.get(k) for k in fields for e in members)):
            raise ValueError(f"[UNSAFE_BUNDLE] {key} 仅允许同源或同目标且语义相容的分支，请拆开独立关系")


def check_matrix(matrix, nodes):
    """Require a rectangular correspondence, not a particular example or size."""
    if not isinstance(matrix, dict):
        raise ValueError("[MATRIX] 需要 axes、rows、columns 和 cells")
    rows, cols, cells = (matrix.get(k) for k in ("rows", "columns", "cells"))
    if (not all(isinstance(a, list) and len(a) >= 2 for a in (rows, cols, cells))
            or len(cells) != len(rows) or any(not isinstance(r, list) or len(r) != len(cols) for r in cells)):
        raise ValueError("[MATRIX] 两个维度各需至少两个取值，每个交点都要有判断")
    keys = [matrix.get("axes"), *rows, *cols, *(k for r in cells for k in r)]
    if (any(not isinstance(k, str) or not nodes.get(k, {}).get("label", "").strip() for k in keys)
            or len(keys) != len(set(keys)) or set(nodes) != set(keys)):
        raise ValueError("[MATRIX] 维度、行列与各交点须对应不同的具名节点，完整覆盖图源")
    for headers in (rows, cols):
        if len({nodes[k]["label"].strip() for k in headers}) != len(headers):
            raise ValueError("[MATRIX] 同一维度的取值不可重复")
    for row, line in zip(rows, cells):
        for col, key in zip(cols, line):
            cell = nodes[key]
            for axis, size, ref in (("x", "w", nodes[col]), ("y", "h", nodes[row])):
                if axis in cell and axis in ref:
                    center = cell[axis] + cell[size] / 2
                    if not ref[axis] <= center <= ref[axis] + ref[size]:
                        raise ValueError(f"[MATRIX] {key} 未对齐 {row} 与 {col} 的交点")


def check_lifecycle(nodes, links):
    """Check declared lifecycle paths without guessing phases from IDs or coordinates."""
    roles = {key: n["lifecycleRole"] for key, n in nodes.items() if "lifecycleRole" in n}
    if not roles:
        return
    # Stop at the next declared phase. A retry through execution and success
    # cannot stand in for cleanup after an unrecoverable failure.
    transitions = {"start": ("ready",), "ready": ("input",), "input": ("execute",),
                   "execute": ("result", "recover"), "result": ("release",),
                   "recover": ("execute", "release"), "release": ()}
    for key, role in roles.items():
        if not isinstance(role, str) or role not in transitions:
            raise ValueError(f"[LIFECYCLE] {key}.lifecycleRole 可用 {' | '.join(transitions)}")
    missing = transitions.keys() - set(roles.values())
    if missing:
        raise ValueError(f"[LIFECYCLE] 缺少阶段 {sorted(missing)}，请核对运行范围")
    graph = defaultdict(set)
    for edge in links:
        graph[edge["from"]].add(edge["to"])
    phases = defaultdict(set)
    for key, role in roles.items():
        pending, seen, reached = [key], set(), set()
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            if current in roles and current != key:
                reached.add(roles[current])
                if roles[current] in transitions[role]:
                    phases[key].add(current)
                continue
            pending.extend(graph[current])
        for target in transitions[role]:
            if target not in reached:
                raise ValueError(f"[LIFECYCLE] {key} 缺少 {role} → {target} 路径，请核对方向和终点")
    reachable = set()
    pending = [key for key in roles if roles[key] == "start"]
    while pending:
        key = pending.pop()
        if key not in reachable:
            reachable.add(key)
            pending.extend(phases[key])
    for key in roles:
        if key not in reachable:
            raise ValueError(f"[LIFECYCLE] {key} 缺少上游衔接，请核对 {roles[key]} 的触发方")


def check_graph(spec):
    nodes = {node["id"]: node for node in spec["nodes"]}
    edges = spec.get("edges", [])
    if "matrix" in spec:
        if spec.get("view") != "tech" or edges:
            raise ValueError("[MATRIX] 适用边界矩阵用技术视图且不含流程连线")
        check_matrix(spec["matrix"], nodes)
    check_bundles(spec, nodes, edges)
    view = spec.get("view")
    kind = spec["type"]
    if kind == "swimlane":
        lanes = {}
        for lane in spec["lanes"]:
            title = lane["title"] if isinstance(lane, dict) else lane
            key = (lane.get("id") or title) if isinstance(lane, dict) else title
            if not title.strip() or title in lanes or key in lanes:
                raise ValueError(f"泳道名称或 ID 重复或为空：{title}")
            lanes[title] = lanes[key] = key
        owners = {key: lanes.get(n.get("lane")) for key, n in nodes.items()}
        if None in owners.values() or len(nodes) != len(spec["nodes"]):
            raise ValueError("泳道节点须有唯一 ID 并归属真实泳道")
        if not any(owners[e["from"]] != owners[e["to"]] for e in edges):
            raise ValueError("泳道图缺少责任交接，请核对节点归属和跨泳道连线")
        return
    if kind == "architecture-view":
        if view == "runtime":
            body = {k for k, n in nodes.items() if k != "header" and n.get("role") != "header" and not n.get("header")}
            links = [e for e in edges if e["from"] in body and e["to"] in body]
            check_lifecycle({k: nodes[k] for k in body}, links)
            if not any(e["from"] != e["to"] for e in links):
                raise ValueError("[RUNTIME_PATH] 运行架构需要主体间的有向关系，请核对触发、执行与结果")
            for e in links:
                if not isinstance(e.get("label"), str) or not e["label"].strip():
                    raise ValueError(f"[RUNTIME_LABEL] {e['from']} → {e['to']} 请标明动作、事件或条件")
        if view in INTERACTIONS:
            if not any(e["from"] != e["to"] for e in edges):
                raise ValueError(f"{view} 需要不同主体间的交互，请按原文补充方向和消息")
            if any(not isinstance(e.get("label"), str) or not e["label"].strip() for e in edges):
                raise ValueError("交互连线需要明确的消息标签")
            missing = nodes.keys() - {e[k] for e in edges for k in ("from", "to")}
            if missing:
                raise ValueError(f"[ISOLATED_ACTOR] {sorted(missing)} 缺少交互，请核对参与者和消息")
        if len(nodes) == 1 and not edges:
            raise ValueError("孤立单节点无法说明架构，请核对系统范围与组成")
        return
    if kind not in {"flow-view", "state-view"}:
        return
    outgoing = defaultdict(list)
    for edge in edges:
        outgoing[edge["from"]].append(edge)
    if kind == "state-view":
        if view not in (None, "state", "state-machine"):
            raise ValueError(f"状态图不能使用 view={view!r}")
        for key, node in nodes.items():
            choice(f"{key}.shape", node.get("shape", "box"), SHAPES)
        if any(n.get("shape") == "decision" for n in nodes.values()):
            raise ValueError("状态图请使用状态与迁移条件，不可用流程判定节点替代")
        for key, node in nodes.items():
            shape = node.get("shape")
            if shape == "initial" and key not in spec.get("entrypoints", []):
                raise ValueError(f"{key} 初始状态须列入 entrypoints")
            if shape == "final" and key not in spec.get("terminals", []):
                raise ValueError(f"{key} 终止状态须列入 terminals")
        for e in edges:
            src, dst = e["from"], e["to"]
            a, b = nodes[src].get("shape"), nodes[dst].get("shape")
            if b == "initial" or a == "final":
                raise ValueError(f"{src} → {dst} 初始状态不能有入边，终止状态不能有出边")
            if (a != "initial" and b != "final" and not (e.get("label") or "").strip()
                    and e.get("automatic") is not True):
                raise ValueError(f"{src} → {dst} 缺少迁移事件，确为自动迁移才标 automatic: true")
        return
    if view not in (None, "flow-layout", "flow-sequence", "release-swimlane", "flow"):
        raise ValueError(f"流程图不支持 view={view!r}，请核对模板")
    for key, node in nodes.items():
        exits = outgoing[key]
        labels = {(e.get("label") or "").strip().casefold() for e in exits}
        if node.get("shape") == "decision":
            if len(labels) != len(exits):
                raise ValueError(f"判定 {key} 需要不同的条件标签")
            continue
        pairs = ({"是", "否"}, {"yes", "no"}, {"通过", "不通过"}, {"成功", "失败"}, {"达标", "未达标"})
        if len(exits) > 1 and (any(pair <= labels for pair in pairs)
                              or re.search(r"[?？]\s*$", node.get("label", ""))):
            raise ValueError(f"{key} 有判定分支，请用 shape: decision 并保留条件标签")


def fact_match(text, phrase):
    """Literal fragment with a conservative guard for directly negated occurrences."""
    neg = r"(?:尚未|并未|未能|未|不允许|不能|不得|不|禁止|没有|无需|无须|非|not\b|never\b)\s*$"
    for match in re.finditer(re.escape(phrase), text):
        if not re.search(neg, text[:match.start()], re.I):
            return True
    return False


def check_labels(nodes, contract):
    labels = contract.get("labels", {})
    if not isinstance(labels, dict):
        raise ValueError("labels 需要 ID 到可见名称的映射")
    for key, label in labels.items():
        node = nodes.get(key, {})
        if not isinstance(label, str) or not label.strip() or node.get("label", node.get("title")) != label:
            raise ValueError(f"{key} 显示名称与正文不符，应为 {label!r}")
