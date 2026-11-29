"""Refresh or verify the template PNGs and their source hashes."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from draw import fonts, run_cli, sha
from route import ROOT, STANDARD_ONLY, TEMPLATES, template_sources

MANIFEST = ROOT / "assets/preview-manifest.json"


def preview_inputs():
    for name, source in template_sources().items():
        styles = ("standard",) if name in STANDARD_ONLY else ("standard", "hand")
        for style in styles:
            yield source, style, f"{name}.{style}.png"


def renderer_hashes():
    assets = ROOT / "assets"
    files = [ROOT / "scripts/draw.py", ROOT / "scripts/release_info.py", ROOT / "scripts/mermaid_output.py",
             assets / "frame.js", assets / "edge-layout.js", assets / "view.js", assets / "mermaid.min.js"]
    for path in (assets / "renderers").rglob("*"):
        if path.suffix in (".py", ".js", ".html") and path.parent.name in ("scripts", "assets"):
            files.append(path)
    return {path.relative_to(ROOT).as_posix(): sha(path) for path in sorted(files)}


def manifest_for(folder, hand_font):
    images = {}
    for source, style, name in preview_inputs():
        png = folder / name
        with png.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"预览不是有效 PNG：{name}")
        images[name] = {"source": source.name, "source_sha256": sha(source), "png_sha256": sha(png)}
    return {"format": 1, "hand_font": hand_font, "renderers": renderer_hashes(), "images": images}


def check():
    expected = json.loads(MANIFEST.read_text(encoding="utf-8"))
    actual = manifest_for(TEMPLATES, expected["hand_font"])
    if expected["renderers"] != actual["renderers"]:
        raise ValueError("渲染器已变化，请运行 previews.py --refresh")
    for name in sorted(set(expected["images"]) | set(actual["images"])):
        if expected["images"].get(name) != actual["images"].get(name):
            raise ValueError(f"模板与预览不匹配：{name}；请运行 previews.py --refresh")
    if set(path.name for path in TEMPLATES.glob("*.png")) != set(actual["images"]):
        raise ValueError("存在未和模板绑定的 PNG 预览")
    if expected["format"] != actual["format"]:
        raise ValueError("预览清单格式不匹配")


def refresh():
    route = ROOT / "scripts/route.py"
    with tempfile.TemporaryDirectory(prefix=".diagram-studio-previews-", dir=ROOT.parent) as work:
        folder = Path(work)
        for source, style, name in preview_inputs():
            png = folder / name
            command = [sys.executable, str(route), "--style", style, "render", str(source), "-o", str(png)]
            subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
            subprocess.run([*command, "--verify"], check=True, stdout=subprocess.DEVNULL)
        manifest = manifest_for(folder, "LXGW WenKai" if fonts() else "system")
        pending = folder / MANIFEST.name
        pending.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for name in manifest["images"]:
            (folder / name).replace(TEMPLATES / name)
        pending.replace(MANIFEST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="重新渲染预览并保存指纹")
    args = parser.parse_args()
    try:
        if args.refresh:
            refresh()
        check()
        print("模板、渲染器和 PNG 预览指纹一致")
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f"模板预览检查失败：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(run_cli(main))
