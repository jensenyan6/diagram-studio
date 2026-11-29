"""Metadata and integrity checks for the standalone distribution."""
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MERMAID_VERSION = "10.9.8"
MERMAID_SHA256 = "8d607d7ef1d077a8aa202e18e62212bfa992c68bfeabc5cf45d51a128fe6675d"
ROUGH_SHA256 = "6853af8619532f3939b156cd16824d2e14f31e71d3df306ad5558eeafacab194"


def metadata():
    sections = (ROOT / "SKILL.md").read_text(encoding="utf-8").split("---", 2)
    if len(sections) != 3 or sections[0].strip():
        raise ValueError("SKILL.md 缺少有效的 frontmatter")
    front = sections[1]
    name = re.search(r"(?m)^name: ([a-z0-9-]+)$", front)
    extra = re.search(r"(?m)^metadata:\n((?:^[ \t]+[^\n]*\n)+)", front + "\n")
    version = re.search(r'(?m)^  version: "(\d+\.\d+\.\d+)"$', extra[1]) if extra else None
    if not name or not version:
        raise ValueError('SKILL.md 缺少有效的 name 或 metadata.version')
    return {"name": name[1], "version": version[1]}


def checked_asset(relative, digest):
    path = ROOT / relative
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"发行包资源缺失或校验失败：{relative}。请重新安装。")
    return path


def mermaid_path():
    return checked_asset("assets/mermaid.min.js", MERMAID_SHA256)


def rough_path():
    return checked_asset("assets/renderers/hand/assets/rough.js", ROUGH_SHA256)


if __name__ == "__main__":
    print(metadata()["version"])
