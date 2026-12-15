"""Layout-independent invariants shared by PNG and Mermaid conversion."""
from collections import defaultdict
import re

SHAPES = ("box", "pill", "store", "queue", "actor", "ellipse", "decision", "initial", "final")
GROUP_STYLES = ("rail", "header", "panel", "boundary")
INTERACTIONS = {"business-interaction", "service-interaction"}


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


def check_graph(spec):
    nodes = {node["id"]: node for node in spec["nodes"]}
    edges = spec.get("edges", [])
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
