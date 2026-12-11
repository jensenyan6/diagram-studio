"""Resolve a drawing request and scaffold, render or verify its deliverable."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from intent import MERMAID_ALIASES, MERMAID_TO_IMAGE, is_multiple_request, requested, resolve, template_kind
from mermaid_output import publish

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "assets" / "templates"
ALIASES = {
    "arch": "architecture-business", "architecture": "architecture-business",
    "flow": "flow-layout", "flowchart": "flow-layout",
    "context": "system-context", "impact": "change-impact",
    "er": "entity-relationship", "erd": "entity-relationship",
    "seq": "sequence", "layered": "layered-architecture", "state": "state-machine", "gantt": "gantt-week",
}
SOURCE_NAMES = {
    "story-map": "用户故事地图", "incident-timeline": "故障事件时间线", "mind-map": "思维导图",
    "dependency-network": "任务依赖网络", "migration-cutover": "迁移与下线",
    "research-roadmap": "技术预研路线", "research-framework": "研究设计框架",
    "wbs": "工作分解结构", "gantt-week": "甘特图-按周", "gantt-date": "甘特图-按日期",
    "functional-tree": "系统功能结构", "release-swimlane": "发布回滚泳道",
    "architecture-functional": "功能架构", "architecture-business": "业务架构",
    "architecture-application": "应用架构", "architecture-tech": "技术架构",
    "architecture-data": "数据架构", "architecture-deploy": "部署架构",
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


def template_sources():
    return {p.stem: p for p in sorted(TEMPLATES.iterdir()) if p.is_file()
            and p.suffix in (".json", ".mmd")}


def scaffold(template, out, plan, force=False):
    name = ALIASES.get(template, template)
    sources = template_sources()
    if name not in sources:
        raise ValueError(f"未知模板：{template}；用 scaffold --list 查看")
    if plan["style"] == "hand" and name in STANDARD_ONLY:
        raise ValueError(f"{name} 只支持标准 PNG 或 Mermaid 输出")
    source = sources[name]
    if out.suffix.lower() != source.suffix:
        raise ValueError(f"{name} 源码请保存为 {source.suffix} 文件")
    out.parent.mkdir(parents=True, exist_ok=True)
    if source.resolve() == out.resolve():
        raise ValueError("起稿路径应为独立文件")
    if force:
        with tempfile.TemporaryDirectory(prefix=".scaffold-", dir=out.parent) as work:
            draft = Path(work) / source.name
            shutil.copyfile(source, draft)
            draft.replace(out)
    else:
        try:
            with out.open("xb") as draft:
                draft.write(source.read_bytes())
        except FileExistsError:
            raise ValueError(f"起稿文件已存在：{out}；确需替换时使用 --force") from None
    print(f"已从 {name} 起稿：{out}")


def default_source(template, name):
    key = ALIASES.get(template, template)
    source = template_sources().get(key)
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


def main():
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
    args = parser.parse_args()
    try:
        if args.command == "doctor":
            from draw import doctor
            print(json.dumps(doctor(), ensure_ascii=False, indent=2))
            return 0
        mono = getattr(args, "monochrome", False)
        plan = resolve(args.request, args.style, getattr(args, "format", None), monochrome=mono)
        if mono and plan["format"] == "mermaid":
            raise ValueError("--monochrome 只用于 PNG")
        if args.command == "resolve":
            if is_multiple_request(args.request, plan):
                plan["multiple"] = True
            print(json.dumps(plan, ensure_ascii=False, indent=2))
        elif args.command == "scaffold":
            if args.list:
                for path in template_sources().values():
                    print(path.name)
            elif args.template or not is_multiple_request(args.request, plan) and len(plan["templates"]) == 1:
                name = args.template or plan["templates"][0]
                choices = [item for item in plan.get("diagrams", []) if item["template"] == ALIASES.get(name, name)]
                out = args.out if args.out is not None else default_source(name, args.name)
                scaffold(name, out, choices[0] if len(choices) == 1 else plan, args.force)
            else:
                parser.error("scaffold 需要一个图种，或使用 --list")
        else:
            if is_multiple_request(args.request, plan):
                raise ValueError("本请求要求多张图；请逐张传入单图要求、独立图源和输出路径")
            expected = template_kind(plan["templates"][0], args.request) if plan["templates"] else None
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
    if args.verify:
        flags.append("--verify")
    if args.keep_receipts:
        flags.append("--keep-receipts")
    if args.finalize:
        flags.append("--finalize")
    if args.no_repair:
        flags.append("--no-repair")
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
