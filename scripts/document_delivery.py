"""Check document-specific diagram requirements and publish a bound receipt."""
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile

from draw import (LIFECYCLE_VIEWS, check_finalize, check_sidecars, delivery_path,
                  metadata, proof_path, read_json, sha)
from mermaid_output import convert

ARCHITECTURES = {"functional", "business", "application", "tech", "data", "deploy", "business-interaction", "service-interaction"}
ARCHITECTURES |= LIFECYCLE_VIEWS
KINDS = sorted(ARCHITECTURES | {"flow", "sequence", "swimlane", "state", "entity-relationship"})


def items(data, field, required=False):
    value = data.get(field, [])
    if not isinstance(value, list) or (required and not value):
        raise ValueError(f"约束字段 {field} 需要非空数组" if required else f"{field} 需要数组")
    return value


def sequence_rules(body, contract):
    if not re.search(r"^\s*sequenceDiagram\s*$", body, re.M):
        raise ValueError("时序交付需要 sequenceDiagram")
    pattern = re.compile(r"^(\w+)\s*(-->>|->>|-\))\+?\s*(\w+)\s*:\s*(.+)$")
    stack, messages = [], []
    for index, raw in enumerate(body.splitlines()):
        line = raw.strip()
        if re.match(r"^(alt|opt|par|critical|loop|break|rect)\b", line):
            stack.append((index, 0, line.startswith("alt ")))
        elif line.startswith("else ") and stack and stack[-1][2]:
            frame, branch, alt = stack[-1]
            stack[-1] = (frame, branch + 1, alt)
        elif line == "end" and stack:
            stack.pop()
        match = pattern.match(line)
        if match:
            a, arrow, b, label = match.groups()
            messages.append((a, arrow, b, label, {frame: arm for frame, arm, alt in stack if alt}))

    remaining = iter(messages)
    for rule in items(contract, "messages", required=True):
        if not any(a == rule["from"] and b == rule["to"] and fragment(rule) in label
                   and arrow == rule.get("arrow", arrow)
                   for a, arrow, b, label, _ in remaining):
            raise ValueError(f"时序缺少约定消息或顺序不符：{rule['from']} → {rule['to']} · {fragment(rule)}")
    for pair in items(contract, "exclusive"):
        if not isinstance(pair, list) or len(pair) != 2 or any(not isinstance(x, str) or not x.strip() for x in pair):
            raise ValueError("exclusive 每项需要两个非空消息关键词")
        left, right = ([scope for *_, label, scope in messages if term in label] for term in pair)
        if not left or not right or any(not any(k in r and r[k] != arm for k, arm in l.items())
                                        for l in left for r in right):
            raise ValueError(f"时序结果缺失或未置于互斥 alt 分支：{pair[0]} / {pair[1]}")


def fragment(rule):
    value = rule["contains"]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("contains 需要非空文字")
    return value


def graph_rules(source, contract, kind):
    spec = read_json(source)
    expected = {"flow": "flow-view", "swimlane": "swimlane"}.get(kind, "architecture-view")
    if spec.get("type") != expected or kind in ARCHITECTURES and spec.get("view") != kind:
        raise ValueError(f"源码图种不符，交付要求为 {kind}")
    if kind == "flow" or kind in LIFECYCLE_VIEWS:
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
    for rule in items(contract, "connections", required=kind in (LIFECYCLE_VIEWS | {"deploy", "flow", "swimlane", "business-interaction", "service-interaction"})):
        if not any(e["from"] == rule["from"] and e["to"] == rule["to"] and
                   ("style" not in rule or e.get("style") == rule["style"])
                   and ("contains" not in rule or fragment(rule) in (e.get("label") or "")) for e in edges):
            raise ValueError(f"缺少约定连线：{rule['from']} → {rule['to']}")


def contract_state(source, spec_path, only, reference_root):
    digest = sha(spec_path)
    contract = read_json(spec_path)
    kind = contract["kind"]
    if kind not in KINDS:
        raise ValueError(f"未知交付图种：{kind}")
    rule_fields = {
        "sequence": {"messages", "exclusive"},
        "state": {"transitions"},
        "change-impact": {"nodes", "connections", "focus", "boundaries", "membership"},
        "entity-relationship": {"nodes", "relations"},
    }.get(kind, {"nodes", "boundaries", "membership", "connections"})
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


def deliver(args, plan, entry):
    if args.contract == Path("-"):
        if args.keep_receipts or args.verify:
            raise ValueError("留档或复核需要使用可保留的清单文件")
        with tempfile.TemporaryDirectory(prefix="diagram-contract-") as folder:
            spec = Path(folder) / "contract.json"
            spec.write_text(sys.stdin.read(), encoding="utf-8")
            deliver_contract(args, plan, entry, spec, Path.cwd())
        return
    spec = args.contract.resolve()
    deliver_contract(args, plan, entry, spec, spec.parent)


def deliver_contract(args, plan, entry, spec, reference_root):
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
    expected = set()
    for name in plan["templates"]:
        if name.startswith("architecture-"):
            expected.add(name[len("architecture-"):])
        elif name in {"flow-layout", "flow-sequence"}:
            expected.add("flow")
        elif name == "state-machine":
            expected.add("state")
        elif name in LIFECYCLE_VIEWS | {"business-interaction", "service-interaction", "sequence", "swimlane", "entity-relationship"}:
            expected.add(name)
    if expected and kind not in expected:
        raise ValueError(f"交付图种 {kind} 和原始绘图要求不一致：{'、'.join(sorted(expected))}")
    if sha(source) != source_hash:
        raise ValueError("检查期间源码已变更")
    receipt = delivery_path(out)
    record = {"version": 1, "skill_version": metadata()["version"],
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
        if version not in {record["skill_version"], "1.1.3", "1.1.5"} or existing != dict(
                record, skill_version=version, artifact_sha256=sha(out)):
            raise ValueError("交付凭据不匹配，请按当前正文约束重新交付")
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
            if spec == out.with_suffix(".contract.json") and not args.contract.is_symlink():
                spec.unlink()
            if args.finalize:
                source.unlink()
    print(f"文档配图：{out}")
    if args.keep_receipts:
        print(f"交付凭据：{receipt}")
