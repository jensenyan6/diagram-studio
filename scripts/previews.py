"""Refresh or verify the template PNGs and their source hashes."""
import argparse
import json
from contextlib import redirect_stdout
import io
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from browser_runtime import browser_job
from draw import fonts, run_cli, sha
from route import main as route_main, ROOT, STANDARD_ONLY, TEMPLATES, template_sources

MANIFEST = ROOT / "assets/preview-manifest.json"


def preview_inputs():
    for name, source in template_sources().items():
        styles = ("standard",) if name in STANDARD_ONLY else ("standard", "hand")
        for style in styles:
            yield source, style, f"{style}/{name}.png"


def renderer_hashes():
    assets = ROOT / "assets"
    files = [ROOT / "scripts/semantics.py", ROOT / "scripts/logical_layout.py", ROOT / "scripts/entity_relationship.py",
             ROOT / "scripts/browser_runtime.py", ROOT / "scripts/browser_session.py", ROOT / "scripts/draw.py", ROOT / "scripts/release_info.py", ROOT / "scripts/mermaid_output.py",
             ROOT / "scripts/project_views.py", ROOT / "scripts/extended_project.py",
             assets / "frame.js", assets / "edge-layout.js", assets / "project-view.js",
             assets / "extended-project-view.js", assets / "view.js", assets / "mermaid.min.js",
             assets / "components/semantic-components.json", assets / "components/semantic-shapes.js",
             assets / "themes/semantic-runtime.json"]
    for path in (assets / "renderers").rglob("*"):
        if path.suffix in (".py", ".js", ".html") and path.parent.name in ("scripts", "assets"):
            files.append(path)
    return {path.relative_to(ROOT).as_posix(): sha(path) for path in sorted(files)}


def manifest_for(folder, hand_font, approved=()):
    images = {}
    for source, style, name in preview_inputs():
        png = folder / name
        with png.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"预览不是有效 PNG：{name}")
        images[name] = {"source": source.relative_to(TEMPLATES).as_posix(), "source_sha256": sha(source), "png_sha256": sha(png)}
        if name in approved:
            images[name]["approved"] = True
    return {"format": 2, "hand_font": hand_font, "renderers": renderer_hashes(), "images": images}


def check():
    expected = json.loads(MANIFEST.read_text(encoding="utf-8"))
    actual = manifest_for(TEMPLATES, expected["hand_font"], approved_names(expected))
    if expected["renderers"] != actual["renderers"]:
        raise ValueError("渲染器已变化，请运行 previews.py --refresh")
    for name in sorted(set(expected["images"]) | set(actual["images"])):
        if expected["images"].get(name) != actual["images"].get(name):
            raise ValueError(f"模板与预览不匹配：{name}；请运行 previews.py --refresh")
    if {path.relative_to(TEMPLATES).as_posix() for path in TEMPLATES.rglob("*.png")} != set(actual["images"]):
        raise ValueError("存在未和模板绑定的 PNG 预览")
    if expected["format"] != actual["format"]:
        raise ValueError("预览清单格式不匹配")


def render_previews(folder, *, include_monochrome=False):
    inputs = [(source, style, name, ()) for source, style, name in preview_inputs()]
    if include_monochrome:
        inputs.extend((source, "standard", f"monochrome/{source.stem}.png", ("--monochrome",))
                      for source in template_sources().values())
    with browser_job(), redirect_stdout(io.StringIO()):
        for source, style, name, flags in inputs:
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            command = ["--style", style, "render", str(source), "-o", str(folder / name), *flags]
            for mode in ("--keep-receipts", "--verify"):
                if route_main([*command, mode]):
                    raise ValueError(f"{name} {mode} 未通过")
    return len(inputs)


def approved_names(manifest):
    return {name for name, entry in manifest["images"].items() if entry.get("approved")}


def selected_previews(previous, imports=None):
    """Explicit imports replace approved artwork. Ordinary refresh must preserve it."""
    sources = {name: source for source, style, name in preview_inputs() if style == "standard"}
    selected = {}
    if imports is not None:
        for png in imports.glob("*.png"):
            if not png.is_file():
                continue
            # Keep accepting review folders exported before the directory split.
            name = "standard/" + png.stem.removesuffix(".standard") + ".png"
            if name in selected:
                raise ValueError(f"确认稿目录有重复图片：{name}")
            selected[name] = png
        if not selected or not selected.keys() <= sources.keys():
            raise ValueError("确认稿目录应只含与模板同名的 <模板名>.png")
    for name in approved_names(previous) - selected.keys():
        entry = previous["images"][name]
        if name not in sources or sha(sources[name]) != entry["source_sha256"]:
            raise ValueError(f"图源已变化，请复核并用 --approve-standard 重新导入确认稿：{name}")
        png = TEMPLATES / name
        if not png.is_file() or sha(png) != entry["png_sha256"]:
            raise ValueError(f"确认稿缺失或被修改，请恢复原图或通过 --approve-standard 明确更新：{name}")
        selected[name] = png
    return selected


def refresh(imports=None):
    previous = json.loads(MANIFEST.read_text(encoding="utf-8"))
    selected = selected_previews(previous, imports)
    with tempfile.TemporaryDirectory(prefix=".diagram-studio-previews-", dir=ROOT.parent) as work:
        folder = Path(work)
        render_previews(folder)
        # Always render and verify every source, then publish the reviewed artwork.
        for name, png in selected.items():
            shutil.copyfile(png, folder / name)
        manifest = manifest_for(folder, "LXGW WenKai" if fonts() else "system", selected)
        pending = folder / MANIFEST.name
        pending.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for name in manifest["images"]:
            (TEMPLATES / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).replace(TEMPLATES / name)
        pending.replace(MANIFEST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--refresh", action="store_true", help="重新渲染预览并保存指纹")
    modes.add_argument("--render-check", action="store_true", help="在临时目录实跑全部 PNG 模板并复核凭据")
    parser.add_argument("--approve-standard", type=Path, metavar="DIR", help="刷新时导入已确认的标准 PNG，后续刷新保留原图")
    args = parser.parse_args()
    if args.approve_standard and not args.refresh:
        parser.error("--approve-standard 必须与 --refresh 一起使用")
    try:
        if args.refresh:
            refresh(args.approve_standard)
        check()
        print("模板、渲染器和 PNG 预览指纹一致")
        if args.render_check:
            with tempfile.TemporaryDirectory(prefix="diagram-preview-check-") as work:
                count = render_previews(Path(work), include_monochrome=True)
            print(f"{count} 项 PNG 模板实渲染及凭据复核通过")
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f"模板预览检查失败：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(run_cli(main))
