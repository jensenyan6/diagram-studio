"""Resolve a drawing request and scaffold, render or verify its deliverable."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from intent import (VARIANTS, MERMAID_ALIASES, MERMAID_TO_IMAGE, KNOWLEDGE_ASSISTANT,
                    is_multiple_request, knowledge_interaction, preferences, requested, resolve, template_kind,
                    target_text, sections_for)
from mermaid_output import publish

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "assets" / "templates"
ALIASES = {
    "arch": "architecture-business", "architecture": "architecture-business",
    "runtime-lifecycle": "architecture-runtime-lifecycle",
    "agent-runtime": "architecture-runtime-agent", "runtime": "architecture-runtime", "global-runtime": "architecture-runtime",
    "flow": "flow-layout", "flowchart": "flow-layout",
    "context": "system-context", "impact": "change-impact",
    "er": "entity-relationship", "erd": "entity-relationship",
    "seq": "sequence", "layered": "layered-architecture", "state": "state-machine", "gantt": "gantt-week",
}
# Older approved editions remain addressable by file path. Drafts use the
# annotated editions; the output name stays compatible with existing projects.
DRAFT_EDITIONS = {
    "architecture-runtime": "architecture-runtime-order",
    "architecture-runtime-agent": "architecture-runtime-agent-resume",
    "architecture-tech": "architecture-tech-messaging",
    "service-interaction": "service-interaction-import",
}
SOURCE_NAMES = {
    "architecture-tech-matrix": "方案适用边界矩阵",
    "architecture-runtime-lifecycle": "运行架构-全生命周期",
    "architecture-runtime-order": "订单运行架构",
    "architecture-runtime-agent-resume": "Agent运行与恢复",
    "architecture-tech-messaging": "技术架构与消息总线",
    "service-interaction-import": "衣物导入交互",
    "architecture-runtime-agent": "Agent运行架构",
    "service-interaction-knowledge": "知识助手交互",
    "service-interaction-complex": "复杂系统交互", "business-interaction-hub": "采购协调",
    "business-interaction-returns": "破损退货协调", "business-interaction-settlement": "跨组织采购结算",
    "business-interaction-fulfillment": "跨组织履约", "incident-timeline-order": "事件顺序",
    "story-map": "用户故事地图", "incident-timeline": "故障事件时间线", "mind-map": "思维导图",
    "dependency-network": "任务依赖网络", "migration-cutover": "迁移与下线",
    "research-roadmap": "技术预研路线", "research-framework": "研究设计框架",
    "wbs": "工作分解结构", "gantt-week": "甘特图-按周", "gantt-date": "甘特图-按日期",
    "functional-tree": "系统功能结构", "release-swimlane": "发布回滚泳道",
    "architecture-functional": "功能架构", "architecture-business": "业务架构",
    "architecture-application": "应用架构", "architecture-tech": "技术架构",
    "architecture-data": "数据架构", "architecture-deploy": "部署架构", "architecture-runtime": "全局运行架构",
    "business-interaction": "业务交互", "service-interaction": "服务交互",
    "layered-architecture": "分层架构", "use-case": "用例图", "system-context": "系统上下文",
    "change-impact": "变更影响", "entity-relationship": "实体关系", "sequence": "时序图",
    "state-machine": "状态图", "flow-sequence": "顺序流程", "flow-layout": "分支流程", "swimlane": "泳道图",
}
FORMATS = (
    "png", "mermaid", "mermaid 图", "mermaid图", *MERMAID_ALIASES,
    *(f"{alias}图" for alias in MERMAID_ALIASES if not alias.endswith("图")),
)
STANDARD_ONLY = {"layered-architecture", "entity-relationship"}


def select_variant(family, request, plan=None):
    """Only choose a layout within an already selected family."""
    request = target_text(request)
    options = plan if plan is not None else preferences(family, request)
    if options.get("variant") and VARIANTS.get(options["variant"]) == family:
        return options["variant"]
    if family == "architecture-runtime":
        options = plan if plan is not None else resolve(request)
        return options.get("variant", "architecture-runtime-lifecycle" if options.get("startup") else family)
    layouts = (
        ("service-interaction-knowledge", KNOWLEDGE_ASSISTANT + r"|(?:客服|售后)助手.*(?:知识库|条款|规则目录)"),
        ("business-interaction-settlement", r"跨组织.*结算|跨企业.*付款"),
        ("business-interaction-fulfillment", r"跨组织.*履约|跨企业.*交付"),
        ("business-interaction-returns", r"破损退货|退货协调"),
        ("business-interaction-hub", r"协调型|采购协调|集中协调"),
        ("incident-timeline-order", r"等距|按事件顺序|按发生顺序"),
    )
    for name, pattern in layouts:
        if family == VARIANTS[name] and requested(request, pattern, ignore_references=True):
            return name
    if family == "service-interaction" and knowledge_interaction(request):
        return "service-interaction-knowledge"
    return family


def template_sources():
    sources = {}
    for path in sorted((TEMPLATES / "sources").iterdir()):
        if path.is_file() and path.suffix in (".json", ".mmd"):
            if path.stem in sources:
                raise ValueError(f"模板 ID 重复：{sources[path.stem].name} 和 {path.name}")
            sources[path.stem] = path
    return sources



def runtime_section(spec, startup_only=False):
    """Keep a requested section of the bundled runtime drafts only."""
    startup, *groups = spec["groups"]
    if startup_only:
        bottom = startup["y"] + startup["h"]
        spec["groups"] = [startup]
        spec["nodes"] = [n for n in spec["nodes"] if n["y"] < bottom]
        for node in spec["nodes"]:
            node.pop("lifecycleRole", None)
        ids = {n["id"] for n in spec["nodes"]}
        spec["edges"] = [e for e in spec["edges"] if e["from"] in ids and e["to"] in ids]
        spec["visual"]["minHeight"] = bottom + 24
        return (json.dumps(spec, ensure_ascii=False, indent=2) + "\n").encode()
    offset = groups[0]["y"] - startup["y"]
    spec["groups"] = groups
    spec["nodes"] = [n for n in spec["nodes"] if n["y"] >= groups[0]["y"]]
    ids = {n["id"] for n in spec["nodes"]}
    spec["edges"] = [e for e in spec["edges"] if e["from"] in ids and e["to"] in ids]
    for index, group in enumerate(groups, 1):
        group["label"] = re.sub(r"^\d+", f"{index:02}", group["label"])
    for box in groups + spec["nodes"]:
        box["y"] -= offset
    for edge in spec["edges"]:
        for point in edge["points"] + [edge["labelAt"]]:
            point[1] -= offset
    spec["visual"]["minHeight"] -= offset
    return (json.dumps(spec, ensure_ascii=False, indent=2) + "\n").encode()


def scaffold(template, out, plan, force=False):
    name = ALIASES.get(template, template)
    sources = template_sources()
    edition = DRAFT_EDITIONS.get(name, name)
    if edition not in sources:
        raise ValueError(f"未知模板：{template}；用 scaffold --list 查看")
    if plan["style"] == "hand" and name in STANDARD_ONLY:
        raise ValueError(f"{name} 只支持标准 PNG 或 Mermaid 输出")
    source = sources[edition]
    if out.suffix.lower() != source.suffix:
        raise ValueError(f"{name} 源码请保存为 {source.suffix} 文件")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.resolve() in {path.resolve() for path in sources.values()}:
        raise ValueError("起稿路径应为独立文件")
    data = source.read_bytes()
    if plan.get("startup_only") and name in {"architecture-runtime-agent", "architecture-runtime-agent-resume", "architecture-runtime-lifecycle"}:
        data = runtime_section(json.loads(data), startup_only=True)
    elif name in {"architecture-runtime-agent", "architecture-runtime-agent-resume"} and plan.get("startup") is False:
        data = runtime_section(json.loads(data))
    if source.suffix == ".json" and (plan.get("require_products") or plan.get("exclude_products")):
        from intent_review import adapt_products
        data = adapt_products(data, plan)
    if force:
        with tempfile.TemporaryDirectory(prefix=".scaffold-", dir=out.parent) as work:
            draft = Path(work) / source.name
            draft.write_bytes(data)
            draft.replace(out)
    else:
        try:
            with out.open("xb") as draft:
                draft.write(data)
        except FileExistsError:
            raise ValueError(f"起稿文件已存在：{out}；确需替换时使用 --force") from None
    print(f"已从 {source.stem} 起稿：{out}")


def default_source(template, name):
    key = ALIASES.get(template, template)
    source = template_sources().get(DRAFT_EDITIONS.get(key, key))
    if source is None:
        raise ValueError(f"未知模板：{template}；用 scaffold --list 查看")
    stem = name if name is not None else SOURCE_NAMES[key]
    if not stem or stem != stem.strip(" .") or re.search(r'[\\/:*?"<>|\x00-\x1f]', stem):
        raise ValueError("--name 需要不带路径的文件基名")
    return Path("diagrams/sources") / (stem + source.suffix)


def default_png(source):
    if source == Path("-"):
        raise ValueError("从标准输入读取时需要 -o")
    parent = source.parent
    diagrams = parent.parent if parent.name == "sources" and parent.parent.name == "diagrams" else parent / "diagrams"
    return diagrams / "png" / (source.stem + ".png")


def main(argv=None):
    from draw import retention_options

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--style", choices=("standard", "hand"))
    parser.add_argument("--request", default="", help="原始绘图要求，用于识别图种、风格与格式")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("resolve", help="查看模板、风格与格式")
    copy = commands.add_parser("scaffold", help="查看或复制共用模板")
    copy.add_argument("template", nargs="?")
    destination = copy.add_mutually_exclusive_group()
    destination.add_argument("-o", "--out", type=Path)
    destination.add_argument("--name", help="文件基名，例如 order-fulfillment-wbs")
    copy.add_argument("--list", action="store_true")
    copy.add_argument("--force", action="store_true", help="替换现有起稿文件")
    commands.add_parser("doctor", help="检查浏览器、Mermaid 和手绘字体资源")
    render = commands.add_parser("render", help="渲染和核验 PNG，或校验并输出 Mermaid")
    render.add_argument("source", type=Path)
    render.add_argument("-o", "--out", type=Path)
    render.add_argument("--format", type=str.lower, choices=FORMATS)
    render.add_argument("--preview", type=Path, help="保存实际渲染的 Mermaid SVG，供交付前目检")
    retention_options(render)
    render.add_argument("--monochrome", action="store_true", help="输出白底黑白线稿 PNG")
    render.add_argument("--only", type=int)
    render.add_argument("--no-repair", action="store_true")
    render.add_argument("--legacy-flow", action="store_true", help="仅重绘已有 Mermaid 流程图")
    delivery = commands.add_parser("deliver", help="按图种和正文约束交付或核验文档配图")
    delivery.add_argument("source", type=Path)
    delivery.add_argument("--contract", type=Path, required=True, help="正文约束清单，- 表示从标准输入读取")
    delivery.add_argument("-o", "--out", type=Path)
    delivery.add_argument("--format", type=str.lower, choices=FORMATS)
    delivery.add_argument("--only", type=int)
    retention_options(delivery)
    delivery.add_argument("--monochrome", action="store_true", help="交付白底黑白线稿 PNG")
    for command in (render, delivery):
        command.add_argument("--baseline", type=Path, help="仅改样式时，核对同格式旧图源的文字和关系")
        command.add_argument("--border", action=argparse.BooleanOptionalAction, default=None,
                             help="为 PNG 增加装饰边框，--no-border 显式关闭")
    batch = commands.add_parser("batch", help="按顺序渲染多个图源并复用浏览器")
    batch.add_argument("sources", nargs="+", type=Path)
    batch.add_argument("-o", "--out", type=Path, required=True, help="输出目录")
    batch.add_argument("--monochrome", action="store_true")
    batch.add_argument("--border", action="store_true")
    batch.add_argument("--display-width", type=int)
    batch.add_argument("--keep-receipts", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "batch":
            if args.request:
                raise ValueError("batch 只处理已确定图种的图源，按原文核对图种请逐张 render")
            from browser_runtime import browser_job
            outputs = [args.out / (source.stem + ".png") for source in args.sources]
            if len({str(p.resolve()).casefold() for p in outputs}) != len(outputs):
                raise ValueError("批量输出文件名重复，请先区分同名图源")
            flags = ["--style", args.style or "standard"]
            options = [flag for flag, enabled in (("--monochrome", args.monochrome),
                       ("--border", args.border), ("--keep-receipts", args.keep_receipts)) if enabled]
            if args.display_width is not None:
                options.extend(["--display-width", str(args.display_width)])
            with browser_job():
                for source, output in zip(args.sources, outputs):
                    if main([*flags, "render", str(source), "-o", str(output), *options]):
                        raise ValueError(f"批量绘图停止于 {source}，已完成的文件保留")
            return 0
        if args.command == "doctor":
            from draw import doctor
            print(json.dumps(doctor(), ensure_ascii=False, indent=2))
            return 0
        mono = getattr(args, "monochrome", False)
        plan = resolve(args.request, args.style, getattr(args, "format", None), monochrome=mono, border=getattr(args, "border", None))
        if getattr(args, "border", None) and plan["format"] == "mermaid":
            raise ValueError("--border 只用于 PNG")
        if mono and plan["format"] == "mermaid":
            raise ValueError("--monochrome 只用于 PNG")
        if args.command == "resolve":
            if is_multiple_request(args.request, plan):
                plan["multiple"] = True
            print(json.dumps(plan, ensure_ascii=False, indent=2))
        elif plan.get("skip"):
            raise ValueError("请求明确无需绘图，请核对当前指令")
        elif args.command == "scaffold":
            if args.list:
                for path in template_sources().values():
                    print(path.name)
            elif args.template or not is_multiple_request(args.request, plan) and len(plan["templates"]) == 1:
                name = args.template or plan["templates"][0]
                name = ALIASES.get(name, name)
                family = VARIANTS.get(name, name)
                if plan["templates"] and family not in plan["templates"]:
                    raise ValueError(f"起稿模板 {name} 与请求不符，请选 {' | '.join(plan['templates'])}")
                choices = [item for item in plan.get("diagrams", []) if item["template"] == family]
                if family == "architecture-runtime" and len(choices) > 1:
                    agent = name in {"architecture-runtime-agent", "architecture-runtime-agent-resume"}
                    choices = [item for item in choices if (item.get("variant") == "architecture-runtime-agent") == agent]
                options = choices[0] if len(choices) == 1 else plan
                if len(choices) > 1:
                    raise ValueError("同一图种有多个不同要求，请逐张传入对应的 --request")
                if name == family:
                    request = args.request
                    if len(plan["templates"]) > 1:
                        request = ",".join(part for t, part in sections_for(target_text(request), plan["templates"])
                                           if t == family)
                    name = select_variant(family, request, options)
                elif family == "architecture-runtime" and plan["templates"]:
                    agent = name in {"architecture-runtime-agent", "architecture-runtime-agent-resume"}
                    if not agent and "startup" in options and options["startup"] != (name == "architecture-runtime-lifecycle"):
                        raise ValueError("运行范围与模板不符，请用 runtime 按请求选择启动范围")
                    if agent != (options.get("variant") == "architecture-runtime-agent"):
                        raise ValueError("运行主体与请求不符，请区分通用与 Agent 模板")
                out = args.out if args.out is not None else default_source(name, args.name)
                scaffold(name, out, options, args.force)
            else:
                parser.error("scaffold 需要一个图种，或使用 --list")
        else:
            if is_multiple_request(args.request, plan):
                raise ValueError("本请求要求多张图；请逐张传入单图要求、独立图源和输出路径")
            expected = template_kind(plan["templates"][0], args.request) if plan["templates"] else None
            if args.request and not expected and args.command == "render":
                print("未识别图种，未核对请求类型，请按原文确认视图", file=sys.stderr)
            if args.request and (expected == "runtime" or plan.get("variant") or
                                 any(k in plan for k in ("require_products", "exclude_products", "require_text", "exclude_text"))):
                from intent_review import check_request
                check_request(args.source, args.only, plan, expected, args.request)
            if args.baseline is not None:
                from content_review import compare_sources
                for output in (args.out, getattr(args, "preview", None)):
                    if output and output.resolve() == args.baseline.resolve():
                        raise ValueError("输出路径不能覆盖 --baseline 旧图源")
                compare_sources(args.baseline, args.source)
            if args.out is None:
                if plan["format"] == "mermaid":
                    raise ValueError("Mermaid 输出需要指定 -o 文件.mmd，或 -o -")
                args.out = default_png(args.source)
            if args.command == "deliver":
                from document_delivery import deliver
                deliver(args, plan, ROOT / "scripts/route.py", expected=expected)
            else:
                return render_output(args, plan, expected)
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print(f"绘图未通过：{exc}", file=sys.stderr)
        return 1


def render_output(args, plan, expected):
    if plan["format"] == "mermaid":
        if args.verify or args.keep_receipts or args.finalize or args.no_repair or args.legacy_flow:
            raise ValueError("Mermaid 发布时会校验实际渲染，PNG 专用参数不可用于 Mermaid 源码交付")
        if args.only is not None and args.only < 1:
            raise ValueError("--only 需为正整数")
        publish(args.source, args.out, args.only, expected_kind=expected, preview=args.preview)
        return 0
    if args.preview is not None:
        raise ValueError("--preview 只用于 Mermaid 输出")
    if expected == "entity-relationship" and plan["style"] == "hand":
        raise ValueError("数据库关系图支持标准 PNG 或 Mermaid 源码")
    flags = [str(args.source), "-o", str(args.out), "--style", plan["style"]]
    if args.display_width is not None:
        flags.extend(("--display-width", str(args.display_width)))
    if args.verify:
        flags.append("--verify")
    if args.keep_receipts:
        flags.append("--keep-receipts")
    if args.finalize:
        flags.append("--finalize")
    if args.no_repair:
        flags.append("--no-repair")
    if plan.get("border"):
        flags.append("--border")
    if plan.get("monochrome"):
        flags.append("--monochrome")
    if args.only is not None:
        flags.extend(("--only", str(args.only)))
    if args.legacy_flow or requested(args.request, MERMAID_TO_IMAGE, ignore_references=True):
        flags.append("--legacy-flow")
    from draw import main as draw_png
    return draw_png(flags, expected=expected)


if __name__ == "__main__":
    from draw import run_cli
    sys.exit(run_cli(main))
