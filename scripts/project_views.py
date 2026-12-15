"""Validate project diagrams and prepare calendar coordinates for the SVG renderer."""
from copy import deepcopy
from datetime import date, timedelta

KINDS = {"wbs", "functional-tree", "gantt"}
TYPES = {"wbs", "functional-tree", "gantt-view"}


def diagram_kind(kind):
    return "gantt" if kind == "gantt-view" else kind


def text_field(item, field):
    value = item.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} 需要非空文字")
    return value


def objects(items, field):
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        raise ValueError(f"{field} 需要对象数组")
    return items


def tree_items(spec):
    root = spec.get("root")
    if not isinstance(root, dict):
        raise ValueError("树形图必须提供 root 节点")
    nodes = {}
    edges = []
    work = spec["type"] == "wbs"

    def visit(node, parent=None, depth=0):
        if depth > 16:
            raise ValueError("树形图层级过深，请拆图")
        key = text_field(node, "id")
        if key in nodes:
            raise ValueError(f"树节点 ID 重复：{key}")
        nodes[key] = node
        text_field(node, "label")
        if not work and node.get("orientation", spec.get("orientation", "auto")) not in ("auto", "vertical", "horizontal"):
            raise ValueError(f"{key}.orientation 需要 auto | vertical | horizontal")
        children = objects(node.get("children", []), "children")
        if parent:
            edges.append({"from": parent, "to": key})
        if work and (not children or "deliverable" in node):
            text_field(node, "deliverable")
        for child in children:
            visit(child, key, depth+1)

    visit(root)
    if len(nodes) < 2:
        raise ValueError("树形图至少需要一层分解")
    return nodes, edges


def calendar_date(value):
    if not isinstance(value, str):
        raise ValueError("甘特图日期必须使用 YYYY-MM-DD")
    try:
        day = date.fromisoformat(value)
    except ValueError:
        day = None
    if day is None or day.isoformat() != value:
        raise ValueError(f"甘特图日期无效：{value}，需用 YYYY-MM-DD")
    return day


def calendar_spec(spec):
    calendar = deepcopy(spec)
    scale = calendar.get("scale")
    if scale not in ("week", "date"):
        raise ValueError("甘特图 scale 需为 week 或 date")
    start, finish = (calendar_date(calendar.get(field)) for field in ("start", "end"))
    if finish < start:
        raise ValueError("甘特图结束日期早于开始日期")
    dates = {}
    groups = objects(calendar.get("groups"), "groups")
    if not groups:
        raise ValueError("甘特图需要工作包分组")
    for group in groups:
        text_field(group, "label")
        tasks = objects(group.get("tasks"), "tasks")
        if not tasks:
            raise ValueError("甘特分组至少需要一个工作包")
        for task in tasks:
            key = text_field(task, "id")
            text_field(task, "label")
            if key in dates:
                raise ValueError(f"甘特工作包 ID 重复：{key}")
            first, last = (calendar_date(task.get(field)) for field in ("start", "end"))
            if not start <= first <= last <= finish:
                raise ValueError(f"工作包起止顺序无效或超出日期轴：{key}")
            dates[key] = first, last
            task.update(offset=(first-start).days, duration=(last-first).days+1)
    for group in groups:
        for task in group["tasks"]:
            after = task.get("after", [])
            if not isinstance(after, list) or any(not isinstance(key, str) or key not in dates for key in after):
                raise ValueError(f"{task['id']} 的前置工作包不存在或 after 无效")
            if len(set(after)) != len(after):
                raise ValueError(f"{task['id']} 重复声明前置任务")
            if any(dates[key][1] >= dates[task["id"]][0] for key in after):
                raise ValueError(f"{task['id']} 须在前置工作包结束后开始")
    milestone_ids = set()
    for milestone in objects(calendar.get("milestones", []), "milestones"):
        key = text_field(milestone, "id")
        text_field(milestone, "label")
        if key in milestone_ids or key in dates:
            raise ValueError(f"甘特里程碑 ID 重复：{key}")
        milestone_ids.add(key)
        day = calendar_date(milestone.get("date"))
        if not start <= day <= finish:
            raise ValueError(f"里程碑超出日期轴：{key}")
        milestone["offset"] = (day-start).days
    calendar["dayCount"] = (finish-start).days+1
    step = 7 if scale == "week" else 1
    ticks = []
    offset = 0
    while offset < calendar["dayCount"]:
        day = start + timedelta(days=offset)
        count = min(step, calendar["dayCount"]-offset)
        last = day + timedelta(days=count-1)
        ticks.append({
            "offset": offset, "days": count,
            "label": day.strftime("%d") if scale == "date" else f"第 {len(ticks)+1} 周",
            "range": f"{day:%m/%d}–{last:%m/%d}",
            "weekend": day.weekday() >= 5,
            "month": f"{day.year} 年 {day.month} 月",
        })
        offset += count
        if len(ticks) > (160 if scale == "date" else 32):
            raise ValueError("日期轴过长，请按阶段拆图或改按周输出")
    calendar["ticks"] = ticks
    return calendar


def prepare_project(spec):
    if spec["type"] == "gantt-view":
        return calendar_spec(spec)
    tree_items(spec)
    return spec
