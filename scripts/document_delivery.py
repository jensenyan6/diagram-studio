"""Check document-specific diagram requirements and publish a bound receipt."""
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile

from draw import (LIFECYCLE_VIEWS, check_finalize, check_sidecars, delivery_path,
                  metadata, proof_path, read_json, sha, verify_png)
from mermaid_output import convert, require_kind
from project_views import KINDS as PROJECT_KINDS, calendar_spec, diagram_kind, tree_items
from extended_project import KINDS as EXTENDED_KINDS, prepare_extended

ARCHITECTURES = {"functional", "business", "application", "tech", "data", "deploy", "business-interaction", "service-interaction"}
ARCHITECTURES |= LIFECYCLE_VIEWS
KINDS = sorted(ARCHITECTURES | PROJECT_KINDS | EXTENDED_KINDS | {"flow", "sequence", "swimlane", "state", "entity-relationship",
                                              "release-swimlane"})


def items(data, field, required=False):
    value = data.get(field, [])
    if not isinstance(value, list) or (required and not value):
        raise ValueError(f"约束字段 {field} 需要非空数组" if required else f"{field} 需要数组")
    return value


def message_matches(message, rule):
    sender, arrow, target, label, _ = message
    return (sender == rule["from"] and target == rule["to"]
            and arrow == rule.get("arrow", arrow) and fragment(rule) in label)


def sequence_rules(body, contract):
    header = re.search(r"^\s*sequenceDiagram(?:[ \t]*;|[ \t]*$)", body, re.M)
    if not header:
        raise ValueError("时序交付需要 sequenceDiagram")

    pattern = re.compile(r"^([\w.-]+?)\s*(-{1,2}(?:>>?|[xX)]))\s*[+-]?\s*([\w.-]+)\s*:\s*(.+)$")
    stack, messages = [], []
    # Mermaid separates statements with semicolons and uses #59; for a literal one.
    body = re.sub(r"(?m)^[ \t]*%%.*$", "", body[header.end():])
    body = re.sub(r"#[\w]+;|;", lambda m: "\n" if m[0] == ";" else m[0], body)
    for index, raw in enumerate(body.splitlines()):
        line = raw.strip()
        if not line:
            continue
        command = line.split(maxsplit=1)[0]
        if command in {"alt", "opt", "par", "critical", "loop", "break", "rect", "box"}:
            stack.append((index, 0, command == "alt"))
        elif command == "else":
            if not stack or not stack[-1][2]:
                raise ValueError("时序 else 须位于对应的 alt 分支")
            frame, branch, alt = stack[-1]
            stack[-1] = (frame, branch + 1, alt)
        elif line == "end":
            if not stack:
                raise ValueError("时序 end 缺少对应的分组")
            stack.pop()
        match = pattern.match(line)
        if match:
            messages.append((*match.groups(), {frame: arm for frame, arm, alt in stack if alt}))
    if stack:
        raise ValueError("时序分组缺少对应的 end")

    remaining = iter(messages)
    for rule in items(contract, "messages", required=True):
        if not any(message_matches(message, rule) for message in remaining):
            raise ValueError(f"时序缺少约定消息或顺序不符：{rule['from']} → {rule['to']} · {fragment(rule)}")

    for pair in items(contract, "exclusive"):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("exclusive 每项需要两个消息约束")
        scopes, labels = [], []
        for rule in pair:
            if isinstance(rule, str) and rule.strip():
                labels.append(rule)
                scopes.append([scope for *_, label, scope in messages if rule in label])
            elif isinstance(rule, dict):
                labels.append(f"{rule['from']} → {rule['to']} · {fragment(rule)}")
                scopes.append([msg[-1] for msg in messages if message_matches(msg, rule)])
            else:
                raise ValueError("exclusive 支持非空关键词或带 from、to、contains 的消息对象")
        left, right = scopes
        if not left or not right or any(
                not any(frame in r and r[frame] != arm for frame, arm in l.items())
                for l in left for r in right):
            raise ValueError(f"时序结果缺失或未置于互斥 alt 分支：{' / '.join(labels)}")


def fragment(rule):
    value = rule["contains"]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("contains 需要非空文字")
    return value


def connection_matches(edge, rule):
    return (edge["from"] == rule["from"] and edge["to"] == rule["to"]
            and ("style" not in rule or edge.get("style") == rule["style"])
            and ("label" not in rule or (edge.get("label") or "") == rule["label"])
            and ("contains" not in rule or fragment(rule) in (edge.get("label") or "")))


def check_connections(edges, rules, *, exact=False, name="连线"):
    matched = set()
    for rule in rules:
        indexes = [i for i, edge in enumerate(edges) if connection_matches(edge, rule)]
        route = f"{rule['from']} → {rule['to']}"
        if not indexes:
            raise ValueError(f"缺少约定{name}：{route}")
        if exact and (len(indexes) != 1 or indexes[0] in matched):
            raise ValueError(f"{name}须与清单逐条对应，请区分重复关系：{route}")
        matched.update(indexes)
    if exact:
        for index, edge in enumerate(edges):
            if index not in matched:
                raise ValueError(f"出现未约定{name}：{edge['from']} → {edge['to']} · {edge.get('label') or ''}")


def flow_contract(spec, contract, nodes, edges):
    if "returns" in contract:
        returns = [edge for edge in edges if edge["style"] == "return"]
        check_connections(returns, items(contract, "returns"), exact=True, name="回退连线")

    checkpoints = items(contract, "required_checkpoints")
    if not checkpoints:
        return
    from draw import connected_ids

    forward = {name: set() for name in nodes}
    for edge in edges:
        forward[edge["from"]].add(edge["to"])
    for rule in checkpoints:
        target, checkpoint = rule["to"], rule["via"]
        origins = [rule["from"]] if "from" in rule else spec["entrypoints"]
        if not {target, checkpoint, *origins} <= nodes.keys() or target == checkpoint:
            raise ValueError("必经节点规则须引用真实节点，via 须与目标不同")
        if target not in connected_ids(forward, origins):
            raise ValueError(f"必经节点规则的目标不可达：{target}")
        without = {name: neighbors - {checkpoint} for name, neighbors in forward.items()}
        if target in connected_ids(without, [name for name in origins if name != checkpoint]):
            raise ValueError(f"流程存在绕过必经节点 {checkpoint} 到达 {target} 的路径")


def graph_rules(source, contract, kind):
    spec = read_json(source)
    if kind in PROJECT_KINDS | EXTENDED_KINDS:
        project_rules(spec, contract, kind)
        return
    expected = {"flow": "flow-view", "swimlane": "swimlane", "release-swimlane": "flow-view"}.get(kind, "architecture-view")
    if spec.get("type") != expected or kind in ARCHITECTURES and spec.get("view") != kind:
        raise ValueError(f"源码图种不符，交付要求为 {kind}")
    if kind == "release-swimlane" and spec.get("view") != kind:
        raise ValueError("源码图种不符，交付要求为 release-swimlane")
    if kind in {"flow", "release-swimlane"} or kind in LIFECYCLE_VIEWS:
        from draw import validate, repair_endpoints
        validate(repair_endpoints(spec)[0])
    nodes = {node["id"]: node for node in spec.get("nodes", [])}
    if not set(items(contract, "nodes", required=True)) <= nodes.keys():
        raise ValueError("缺少约定节点")
    groups = {g["id"]: g for g in spec.get("groups", [])}
    scoped = kind in {"use-case", "system-context"}
    boundaries = items(contract, "boundaries", required=kind == "deploy" or scoped)
    if scoped and spec["scope"] not in boundaries:
        raise ValueError("系统边界与正文约束不符")
    if kind == "change-impact" and spec["focus"] != contract.get("focus"):
        raise ValueError("变更起点与正文约束不符")
    for group in boundaries:
        if group not in groups or groups[group].get("style") != "boundary":
            raise ValueError(f"缺少约定的边界分组：{group}")
    if kind == "functional":
        styles = {g.get("style") for g in groups.values() if g.get("label", "").strip()}
        if not {"rail", "header"} <= styles:
            raise ValueError("功能结构图须区分端和功能域")
        for node in nodes.values():
            if len(re.findall(r"[、，；\n]", node.get("note", ""))) >= 2:
                raise ValueError(f"功能清单需拆成独立能力框：{node['label']}")
    for rule in items(contract, "membership", required=kind in {"functional", "deploy"} or scoped):
        group, node = groups.get(rule["group"]), nodes.get(rule["node"])
        style = {"functional": "header", "deploy": "boundary"}.get(kind)
        if not group or not node or style and group.get("style") != style or any(
                node[axis] < group[axis] or node[axis] + node[size] > group[axis] + group[size]
                for axis, size in (("x", "w"), ("y", "h"))):
            raise ValueError(f"节点不在约定分组：{rule['node']} → {rule['group']}")
    edges = spec.get("edges", [])
    exact = contract.get("exact_connections", False)
    if not isinstance(exact, bool):
        raise ValueError("exact_connections 须为布尔值")
    required = kind in LIFECYCLE_VIEWS | {"deploy", "flow", "swimlane", "release-swimlane",
                                         "business-interaction", "service-interaction"}
    check_connections(edges, items(contract, "connections", required=required), exact=exact)
    for rule in items(contract, "forbidden_connections"):
        if any(connection_matches(edge, rule) for edge in edges):
            raise ValueError(f"出现禁止连线：{rule['from']} → {rule['to']}")
    if kind in {"flow", "release-swimlane"}:
        flow_contract(spec, contract, nodes, edges)


def project_rules(spec, contract, kind):
    if diagram_kind(spec["type"]) != kind:
        raise ValueError(f"源码图种不符，交付要求为 {kind}")
    if kind in EXTENDED_KINDS:
        _, nodes, edges = prepare_extended(spec)
        if not set(items(contract, "nodes", required=kind != "incident-timeline")) <= nodes.keys():
            raise ValueError("缺少约定节点")
        if kind == "incident-timeline":
            for event in items(contract, "events", required=True):
                original = nodes.get(event["id"])
                if original is None or original["at"] != event["at"]:
                    raise ValueError(f"事件时间与约定不符：{event['id']}")
        check_connections(edges, items(contract, "connections"))
        return
    if kind == "gantt":
        calendar = calendar_spec(spec)
        tasks = [task for group in calendar["groups"] for task in group["tasks"]]
        milestones = calendar.get("milestones", [])
        if not any(field in contract for field in ("tasks", "milestones")):
            raise ValueError("甘特交付须约定 tasks 或 milestones")
        for field, actual, dates in (("tasks", tasks, ("start", "end")), ("milestones", milestones, ("date",))):
            index = {item["id"]: item for item in actual}
            for required in items(contract, field, required=field in contract):
                item = index.get(required["id"])
                if item is None or any(required[key] != item[key] for key in dates):
                    raise ValueError(f"甘特图日期与约定不符：{required['id']}")
        return
    nodes, edges = tree_items(spec)
    if not set(items(contract, "nodes", required=True)) <= nodes.keys():
        raise ValueError("缺少约定节点")
    check_connections(edges, items(contract, "connections"), name="归属关系")


def contract_state(source, spec_path, only, reference_root):
    digest = sha(spec_path)
    contract = read_json(spec_path)
    kind = contract["kind"]
    if kind not in KINDS:
        raise ValueError(f"未知交付图种：{kind}")
    graph_fields = {"nodes", "boundaries", "membership", "connections", "exact_connections", "forbidden_connections"}
    rule_fields = {
        "sequence": {"messages", "exclusive"},
        "state": {"transitions"},
        "change-impact": graph_fields | {"focus"},
        "entity-relationship": {"nodes", "relations"},
        "flow": graph_fields | {"returns", "required_checkpoints"},
        "release-swimlane": graph_fields | {"returns", "required_checkpoints"},
        "wbs": {"nodes", "connections"},
        "functional-tree": {"nodes", "connections"},
        "gantt": {"tasks", "milestones"},
        **{name: {"nodes", "connections"} for name in EXTENDED_KINDS},
        "incident-timeline": {"nodes", "connections", "events"},
    }.get(kind, graph_fields)
    unknown = contract.keys() - {"kind", "references"} - rule_fields
    if unknown:
        raise ValueError(f"未知交付字段：{'、'.join(sorted(unknown))}")
    for reference in items(contract, "references", required=True):
        path = reference_root / reference["file"]
        if fragment(reference) not in path.read_text(encoding="utf-8"):
            raise ValueError(f"正文引用已变更或找不到：{reference['file']} · {fragment(reference)}")
    if kind == "sequence":
        sequence_rules(convert(source, only), contract)
    elif kind == "entity-relationship":
        from entity_relationship import check_er
        check_er(convert(source, only), items(contract, "nodes", required=True),
                 items(contract, "relations", required=True))
    elif kind == "state":
        if source.suffix.lower() == ".json":
            spec = read_json(source)
            if spec.get("type") != "state-view":
                raise ValueError("状态图 JSON 交付需要 state-view")
            from draw import validate, repair_endpoints
            validate(repair_endpoints(spec)[0])
        body = convert(source, only)
        if not re.search(r"^\s*stateDiagram-v2\s*$", body, re.M):
            raise ValueError("状态图交付需要 stateDiagram-v2")
        for term in items(contract, "transitions", required=True):
            if not isinstance(term, str) or "-->" not in term or not any(
                    term == line.strip() for line in body.splitlines()):
                raise ValueError(f"缺少约定状态转换：{term}")
    else:
        if source.suffix.lower() != ".json" or only is not None:
            raise ValueError(f"{kind} 交付需要结构化 JSON")
        graph_rules(source, contract, kind)
    if sha(spec_path) != digest:
        raise ValueError("验收期间约束文件已变更")
    return kind, digest


def deliver(args, plan, entry, *, expected=None):
    if args.contract == Path("-"):
        if args.keep_receipts or args.verify:
            raise ValueError("留档或复核需要使用可保留的清单文件")
        with tempfile.TemporaryDirectory(prefix="diagram-contract-") as folder:
            spec = Path(folder) / "contract.json"
            spec.write_text(sys.stdin.read(), encoding="utf-8")
            deliver_contract(args, plan, entry, spec, Path.cwd(), expected)
        return
    spec = args.contract.resolve()
    deliver_contract(args, plan, entry, spec, spec.parent, expected)


def deliver_contract(args, plan, entry, spec, reference_root, expected):
    source, out = args.source.resolve(), args.out.resolve()
    fmt = plan["format"]
    if len({source, out, spec}) != 3 or out.suffix.lower() != (".png" if fmt == "png" else ".mmd"):
        raise ValueError("请用独立输出文件，PNG 使用 .png，Mermaid 使用 .mmd")
    if args.finalize:
        if fmt != "png":
            raise ValueError("--finalize 只用于 PNG")
        check_finalize(args.source)
    if args.only is not None and (args.only < 1 or source.suffix.lower() != ".md"):
        raise ValueError("--only 仅用于 Markdown 且需为正整数")
    source_hash = sha(source)
    kind, contract_hash = contract_state(source, spec, args.only, reference_root)
    require_kind(expected, kind)
    if kind == "gantt" and expected:
        from mermaid_output import check_source_kind
        check_source_kind(source, args.only, expected)
    if sha(source) != source_hash:
        raise ValueError("检查期间源码已变更")
    contract_name = out.with_suffix(".contract.json").name
    diagrams = out.parent.parent
    standard_layout = fmt == "png" and out.parent.name == "png" and diagrams.name == "diagrams"
    receipt = delivery_path(out)
    info = metadata()
    record = {"version": 1, "skill_version": info["version"],
              "kind": kind, "format": fmt, "style": plan["style"],
              "block": args.only, "source_sha256": source_hash, "contract_sha256": contract_hash,
              "checks": {"render": "passed", "layout": "passed" if fmt == "png" else "renderer-only",
                         "document_contract": "passed"}}
    if plan.get("monochrome"):
        record.update(monochrome=True, color_mode="line-art")
    if args.verify:
        if not receipt.is_file():
            raise ValueError("缺少交付凭据，请先使用 --keep-receipts 出图")
        existing = read_json(receipt)
        version = existing.get("skill_version")
        if version not in {record["skill_version"], "1.0.0", "1.1.0", "1.1.3", "1.1.5", "1.2.0"} or existing != dict(
                record, skill_version=version, artifact_sha256=sha(out)):
            raise ValueError("交付凭据不匹配，请按当前正文约束重新交付")
        if fmt == "png":
            proof = verify_png(source, out, info, style=plan["style"],
                               monochrome=plan.get("monochrome", False), only=args.only)
            if (proof["skill_version"] != version or proof["input_sha256"] != source_hash
                    or proof["png_sha256"] != existing["artifact_sha256"]):
                raise ValueError("PNG 渲染凭据和文档交付凭据不一致")
        print("图种、正文约束与产物凭据通过")
        return
    check_sidecars(out, source, spec)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".delivery-", dir=out.parent) as folder:
        product = Path(folder) / out.name
        cmd = [sys.executable, str(entry)]
        if plan["style"]:
            cmd.extend(("--style", plan["style"]))
        cmd.extend(("render", str(source), "-o", str(product), "--format", fmt))
        if args.only:
            cmd.extend(("--only", str(args.only)))
        if plan.get("monochrome"):
            cmd.append("--monochrome")
        if args.keep_receipts and fmt == "png":
            cmd.append("--keep-receipts")
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        if sha(source) != source_hash or contract_state(source, spec, args.only, reference_root) != (kind, contract_hash):
            raise ValueError("渲染期间源码或正文约束已变更")
        if args.keep_receipts:
            pending = Path(folder) / receipt.name
            pending.write_text(json.dumps(dict(record, artifact_sha256=sha(product)), ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
        product.replace(out)
        if args.keep_receipts:
            if fmt == "png":
                proof_path(product).replace(proof_path(out))
            pending.replace(receipt)
        else:
            receipt.unlink(missing_ok=True)
            if fmt == "png":
                proof_path(out).unlink(missing_ok=True)
            own_contract = spec == out.with_suffix(".contract.json") or (standard_layout and spec == diagrams / contract_name)
            if own_contract and not args.contract.is_symlink():
                spec.unlink()
            if args.finalize:
                source.unlink()
    print(f"文档配图：{out}")
    if args.keep_receipts:
        print(f"交付凭据：{receipt}")
