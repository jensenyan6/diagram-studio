"""Validate structured project and research diagrams and index their facts."""

from copy import deepcopy
from datetime import datetime, time
import re

from project_views import calendar_date, objects, text_field, tree_items

KINDS = {
    "story-map", "incident-timeline", "mind-map", "dependency-network",
    "migration-cutover", "research-roadmap", "research-framework",
}
TIME_FORMAT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})")
CLOCK_FORMAT = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?")


def required_items(data, field):
    values = objects(data.get(field), field)
    if not values:
        raise ValueError(f"{field} 需要非空对象数组")
    return values


def component(data, field):
    value = data.get(field)
    if not isinstance(value, dict):
        raise ValueError(f"{field} 需要对象")
    return value


def string_list(data, field):
    values = data.get(field)
    if not isinstance(values, list) or not values or any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError(f"{field} 需要非空文字数组")
    return values


def optional_text(item, *fields):
    for field in fields:
        if field in item:
            text_field(item, field)


def node_index(items):
    nodes = {}
    for item in items:
        key = text_field(item, "id")
        text_field(item, "label")
        if key in nodes:
            raise ValueError(f"节点 ID 重复：{key}")
        nodes[key] = item
    return nodes


def connection(source, target):
    return {"from": source, "to": target}


def matrix(spec):
    columns = required_items(spec, "columns")
    rows = required_items(spec, "rows")
    column_ids = node_index(columns).keys()
    cards, edges = [], []
    active_columns = set()
    for row in rows:
        optional_text(row, "note")
        cells = row.get("cells")
        if not isinstance(cells, dict) or not cells or cells.keys() - column_ids:
            raise ValueError("每一行的 cells 应引用实际列 ID")
        if spec["type"] == "migration-cutover" and cells.keys() != column_ids:
            raise ValueError("迁移矩阵的每一阶段都需要对应条件和处置项")
        for key, cell in cells.items():
            if not (values := objects(cell, "单元格")):
                raise ValueError("空单元格可省略，有内容的单元格需要对象数组")
            active_columns.add(key)
            for card in values:
                optional_text(card, "note")
                cards.append(card)
                edges.extend((connection(row["id"], card["id"]), connection(key, card["id"])))
    if active_columns != column_ids:
        raise ValueError("每个活动或迁移阶段至少需要一项内容")
    if spec["type"] == "migration-cutover":
        edges.extend(connection(first["id"], second["id"]) for first, second in zip(columns, columns[1:]))
    return node_index([*columns, *rows, *cards]), edges


def event_time(value):
    if not isinstance(value, str) or not TIME_FORMAT.fullmatch(value):
        raise ValueError("事件时间需要 ISO 8601 日期、时间和时区")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"事件时间无效：{value}") from None


def timeline(spec):
    if spec.get("spacing", "time") not in ("time", "order"):
        raise ValueError("spacing 请使用 time（按时间）或 order（按顺序）")
    events = required_items(spec, "events")
    nodes = node_index(events)
    times = [event_time(event.get("at")) for event in events]
    if times != sorted(times):
        raise ValueError("事件须按实际发生时间排序")
    timezone = times[0].tzinfo
    local_dates = [time.astimezone(timezone) for time in times]
    same_day = all(time.date() == local_dates[0].date() for time in local_dates)
    for event, original, local in zip(events, times, local_dates):
        if event.get("phase", "observation") not in {"observation", "impact", "response", "recovery"}:
            raise ValueError(f"事件阶段无效：{event['id']}")
        optional_text(event, "note")
        event["clock"] = local.strftime("%H:%M:%S" if local.second else "%H:%M")
        if not same_day:
            event["clock"] = f"{local:%Y-%m-%d}  {event['clock']}"
        event["offset"] = (original - times[0]).total_seconds()
    offset = times[0].strftime("%z")
    tz_text = f"UTC{offset[:3]}:{offset[3:]}"
    spec["axis"] = f"{local_dates[0]:%Y 年 %m 月 %d 日} · {tz_text}" if same_day else tz_text
    return nodes, [connection(a["id"], b["id"]) for a, b in zip(events, events[1:])]


def network(spec):
    groups = required_items(spec, "groups")
    tasks = []
    for group in groups:
        text_field(group, "label")
        tasks.extend(required_items(group, "tasks"))
    nodes = node_index(tasks)
    dates = {}
    parents = {}
    for key, task in nodes.items():
        if "start" in task or "end" in task:
            first, last = (calendar_date(task.get(field)) for field in ("start", "end"))
            if last < first:
                raise ValueError(f"任务结束日期早于开始日期：{key}")
            dates[key] = first, last
        after = task.get("after", [])
        if not isinstance(after, list) or any(not isinstance(id_, str) or id_ not in nodes for id_ in after):
            raise ValueError(f"任务前置关系无效：{key}")
        if len(after) != len(set(after)):
            raise ValueError(f"任务重复引用前置任务：{key}")
        parents[key] = after
    pending = dict(nodes)
    ranked = {}
    while pending:
        ready = [key for key in pending if all(parent in ranked for parent in parents[key])]
        if not ready:
            raise ValueError("任务依赖成环")
        for key in ready:
            task = pending.pop(key)
            minimum = max((ranked[parent] + 1 for parent in parents[key]), default=0)
            column = task.get("column", minimum)
            row = task.get("row")
            if type(column) is not int or not minimum <= column <= 32:
                raise ValueError(f"任务列需要在所有前置任务之后，请调整 column：{key}")
            if row is not None and (type(row) is not int or not 0 <= row <= 32):
                raise ValueError(f"任务的 row 必须是非负整数：{key}")
            task["column"] = ranked[key] = column
            if key in dates and any(
                parent in dates and dates[parent][1] >= dates[key][0] for parent in parents[key]
            ):
                raise ValueError(f"任务须在已排期的前置工作完成后开始：{key}")
    slots = {}
    for key, task in nodes.items():
        if (row := task.get("row")) is not None:
            used = slots.setdefault(task["column"], set())
            if row in used:
                raise ValueError(f"同一列的任务不得共用一行：{key}")
            used.add(row)
    edges = [connection(parent, key) for key in nodes for parent in parents[key]]
    if not edges:
        raise ValueError("任务依赖网络至少需要一条实际依赖")
    return nodes, edges


def roadmap(spec):
    question = component(spec, "question")
    integration = component(spec, "integration")
    string_list(integration, "items")
    tracks = required_items(spec, "tracks")
    metrics = required_items(spec, "metrics")
    nodes = [question, integration, *metrics]
    edges = [connection(integration["id"], item["id"]) for item in metrics]
    for track in tracks:
        issue, goal, experiment = (component(track, key) for key in ("issue", "goal", "experiment"))
        optional_text(issue, "note")
        optional_text(goal, "note")
        string_list(experiment, "items")
        nodes.extend((issue, goal, experiment))
        edges.extend((
            connection(question["id"], issue["id"]), connection(issue["id"], goal["id"]),
            connection(goal["id"], experiment["id"]), connection(experiment["id"], integration["id"]),
        ))
    for item in metrics:
        text_field(item, "note")
        optional_text(item, "criterion")
    return node_index(nodes), edges


def framework(spec):
    phases = required_items(spec, "phases")
    nodes = []
    edges = []
    for phase in phases:
        content, method = (component(phase, key) for key in ("content", "method"))
        nodes.extend((phase, content, method))
        optional_text(phase, "note")
        optional_text(content, "prompt", "note")
        string_list(method, "items")
        cards = objects(content.get("cards", []), "cards")
        events = objects(content.get("timeline", []), "timeline")
        if bool(cards) == bool(events):
            raise ValueError("研究内容每行应使用 cards 或 timeline")
        for card in cards:
            string_list(card, "items")
        times = [text_field(event, "time") for event in events]
        if any(not CLOCK_FORMAT.fullmatch(clock) for clock in times):
            raise ValueError("研究内容的时间点须使用 HH:MM 或 HH:MM:SS")
        parsed = [time.fromisoformat(clock) for clock in times]
        if parsed != sorted(parsed):
            raise ValueError("研究内容的时间点须按先后排序")
        nodes.extend((*cards, *events))
        edges.extend((connection(phase["id"], content["id"]), connection(content["id"], method["id"])))
        edges.extend(connection(content["id"], item["id"]) for item in cards + events)
    edges.extend(connection(a["id"], b["id"]) for a,b in zip(phases, phases[1:]))
    return node_index(nodes), edges


def mind_map(spec):
    nodes, edges = tree_items(spec)
    branches = spec["root"].get("children", [])
    if any(branch.get("side") not in ("left", "right") for branch in branches):
        raise ValueError("思维导图一级分支须指定 left 或 right")
    return nodes, edges


def prepare_extended(spec):
    """Return normalized render data, a node index, and the displayed relations."""
    prepared = deepcopy(spec)
    validators = {
        "story-map": matrix, "migration-cutover": matrix, "incident-timeline": timeline,
        "mind-map": mind_map, "dependency-network": network, "research-roadmap": roadmap,
        "research-framework": framework,
    }
    nodes, edges = validators[spec["type"]](prepared)
    return prepared, nodes, edges
