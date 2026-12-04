"""Resolve a drawing request and scaffold, render or verify its deliverable."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from intent import MERMAID_ALIASES, MERMAID_TO_IMAGE, requested, resolve
from mermaid_output import publish

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "assets" / "templates"
ALIASES = {
    "arch": "architecture-business", "architecture": "architecture-business",
    "flow": "flow-layout", "flowchart": "flow-layout",
    "context": "system-context", "impact": "change-impact",
    "er": "entity-relationship", "erd": "entity-relationship",
    "seq": "sequence", "layered": "layered-architecture", "state": "state-machine",
}
FORMATS = (
    "png", "mermaid", "mermaid 图", "mermaid图", *MERMAID_ALIASES,
    *(f"{alias}图" for alias in MERMAID_ALIASES if not alias.endswith("图")),
)
STANDARD_ONLY = {"layered-architecture", "state-machine", "entity-relationship"}
MERMAID_TYPES = {
    "sequence": ("sequence",),
    "state-machine": ("stateDiagram", "stateDiagram-v2"),
    "flow-layout": ("flowchart", "flowchart-v2"),
    "flow-sequence": ("flowchart", "flowchart-v2"),
}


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


def main():
    from draw import retention_options

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--style", choices=("standard", "hand"))
    parser.add_argument("--request", default="", help="原始绘图要求，用于识别图种、风格与格式")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("resolve", help="查看模板、风格与格式")
    copy = commands.add_parser("scaffold", help="查看或复制共用模板")
    copy.add_argument("template", nargs="?")
    copy.add_argument("-o", "--out", type=Path)
    copy.add_argument("--list", action="store_true")
    copy.add_argument("--force", action="store_true", help="替换现有起稿文件")
    commands.add_parser("doctor", help="检查浏览器、Mermaid 和手绘字体资源")
    render = commands.add_parser("render", help="渲染和核验 PNG，或校验并输出 Mermaid")
    render.add_argument("source", type=Path)
    render.add_argument("-o", "--out", type=Path, required=True)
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
    delivery.add_argument("-o", "--out", type=Path, required=True)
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
            print(json.dumps(plan, ensure_ascii=False, indent=2))
        elif args.command == "scaffold":
            if args.list:
                for path in template_sources().values():
                    print(path.name)
            elif args.out and (args.template or len(plan["templates"]) == 1):
                name = args.template or plan["templates"][0]
                choices = [item for item in plan.get("diagrams", []) if item["template"] == ALIASES.get(name, name)]
                scaffold(name, args.out, choices[0] if len(choices) == 1 else plan, args.force)
            else:
                parser.error("scaffold 需要一个图种和 -o，或使用 --list")
        elif "diagrams" in plan:
            raise ValueError("本请求包含不同风格或格式；请按 resolve 的 diagrams 逐张调用 render")
        elif args.command == "deliver":
            from document_delivery import deliver
            deliver(args, plan, ROOT / "scripts/route.py")
        else:
            if ("entity-relationship" in plan["templates"]
                    and plan["format"] == "png" and not args.verify):
                from entity_relationship import check_er
                from mermaid_output import convert
                check_er(convert(args.source, args.only))
                if plan["style"] == "hand":
                    raise ValueError("数据库关系图支持标准 PNG 或 Mermaid 源码")
            return render_output(args, plan)
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print(f"绘图未通过：{exc}", file=sys.stderr)
        return 1


def render_output(args, plan):
    if plan["format"] == "mermaid":
        if args.verify or args.keep_receipts or args.finalize or args.no_repair or args.legacy_flow:
            raise ValueError("Mermaid 发布时会校验实际渲染，PNG 专用参数不可用于 Mermaid 源码交付")
        if args.only is not None and args.only < 1:
            raise ValueError("--only 需为正整数")
        templates = plan["templates"]
        expected = MERMAID_TYPES.get(templates[0], ()) if len(templates) == 1 else ()
        publish(args.source, args.out, args.only, require_er="entity-relationship" in templates,
                expected_types=expected, preview=args.preview)
        return 0
    if args.preview is not None:
        raise ValueError("--preview 只用于 Mermaid 输出")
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
    return draw_png(flags)


if __name__ == "__main__":
    from draw import run_cli
    sys.exit(run_cli(main))
