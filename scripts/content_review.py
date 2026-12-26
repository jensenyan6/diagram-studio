"""On-demand checks for a content-preserving redraw or a document contract."""
from collections import Counter
import re

from draw import read_json
from semantics import fact_match

PLACEHOLDER = re.compile(r"(?:通用说明|暂无说明|待补充|待填写|占位(?:文字|符)?|示例说明|todo|tbd|placeholder)[。.!！…]*", re.I)


def compact(text):
    # A line break in a long caption may change when the box is resized.
    return re.sub(r"\s+", "", text)


def check_content(nodes, contract, *, swimlane=False):
    """notes pins a caption; facts permits rephrasing around required fragments."""
    for field in ("notes", "facts"):
        rules = contract.get(field, {})
        if not isinstance(rules, dict):
            raise ValueError(f"{field} 需要节点 ID 到说明或事实的映射")
        for key, expected in rules.items():
            if key not in nodes:
                raise ValueError(f"[CONTENT] {field}.{key} 缺少节点")
            node = nodes[key]
            note = node.get("sub" if swimlane else "note") or ""
            if field == "notes":
                if (not isinstance(expected, str) or not expected.strip() or
                        PLACEHOLDER.fullmatch(expected.strip()) or compact(note) != compact(expected)):
                    raise ValueError(f"[NOTE] {key} 请保留完整说明 {expected!r}，当前为 {note!r}")
            else:
                if not isinstance(expected, list) or not expected:
                    raise ValueError(f"facts.{key} 需要非空事实片段数组")
                for term in expected:
                    if (not isinstance(term, str) or not term.strip() or PLACEHOLDER.fullmatch(term.strip())
                            or not any(fact_match(" ".join(text.split()), " ".join(term.split())) for text in
                                       (node.get("label") or node.get("title") or "", note))):
                        raise ValueError(f"[FACT] {key} 缺少或否定关键事实 {term!r}，请核对名称和说明")


# Ignore presentation fields, never the direction or conditions of an edge.
PRESENTATION = {
    "visual", "tone", "filled", "strong", "x", "y", "w", "h", "points", "labelAt", "keepPosition",
    "keepBends", "bundle", "layout", "theme", "profile", "sectionColors", "actorScale", "shape",
    "component", "components", "contour", "contourSize", "emphasis", "storageKind", "guides",
    "frame", "fills", "orientation", "spacing", "labelSide", "border", "foldEnds",
}


def content(value, path=""):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in PRESENTATION and not path.endswith("/cells"):
                continue
            if key == "style" and "from" not in value:
                continue
            if key == "frames":
                yield from content([frame[4] for frame in child if len(frame) > 4], path + "/frames")
            else:
                yield from content(child, f"{path}/{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            if isinstance(item, dict) and "from" in item and "to" in item:
                # Compare parallel edges as individual records, even if reordered.
                fields = ("from", "to", "style", "label", "event", "guard", "condition", "protocol", "topic")
                yield (f"{path}/{item['from']} → {item['to']}",
                       tuple(compact(str(item.get(k) or ("normal" if k == "style" else ""))) for k in fields))
            else:
                key = item.get("id", index) if isinstance(item, dict) else index
                yield from content(item, f"{path}/{key}")
    elif value is not None and str(value).strip():
        yield path, compact(str(value))


def compare_sources(before, after):
    """Run before publication, without changing a source or producing a sidecar."""
    if before.resolve() == after.resolve() or before.suffix != after.suffix:
        raise ValueError("--baseline 需要独立保存的同格式旧图源")
    if before.suffix == ".json":
        missing = Counter(content(read_json(before))) - Counter(content(read_json(after)))
        if not missing:
            return
        details = [f"{path} 原值 {val!r}" for path, val in list(missing)[:5]]
    elif before.suffix in {".mmd", ".mermaid"}:
        def statements(path):
            return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
                    if line.strip() and not re.match(r"^(?:%%|(?:classDef|class|style|linkStyle)\s)", line.strip())]
        previous, current = statements(before), statements(after)
        if previous == current:
            return
        index = next((i for i, (a, b) in enumerate(zip(previous, current)) if a != b),
                     min(len(previous), len(current)))
        details = [f"第 {index+1} 条原语句 {previous[index:index+1]}，当前 {current[index:index+1]}"]
    else:
        raise ValueError("--baseline 支持 JSON 或 Mermaid 图源")
    raise ValueError("[CONTENT_DIFF] 改绘时内容缺失或变化，请核对原文和旧图源：" + "；".join(details))
