"""JSON 图视角检查与 PNG 交付证据。"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from check import PERSPECTIVES, PERSPECTIVE_TERMS

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
from release_info import metadata


def perspective_problems(spec, required=False):
    perspective = spec.get("perspective")
    if perspective is None and not required:
        return []
    if perspective not in PERSPECTIVES:
        return ["perspective 必须是 business / application / tech / deploy"]
    banned = PERSPECTIVE_TERMS.get(perspective, ())

    def scan(value, path, visible=False):
        if isinstance(value, dict):
            for key, child in value.items():
                yield from scan(child, f"{path}.{key}", key in {
                    "title", "label", "subtitle", "text", "name", "items", "description"
                })
        elif isinstance(value, list):
            for i, child in enumerate(value):
                yield from scan(child, f"{path}[{i}]", visible)
        elif visible and isinstance(value, str):
            for word in banned:
                if word in value:
                    yield f"{path} 含 {perspective} 视角禁用词「{word}」"

    return list(scan(spec, "spec"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evidence_path(png):
    return png.with_suffix(png.suffix + ".evidence.json")


def write_evidence(source_hash, png, command):
    entry = {"version": 1, "skill_version": metadata()["version"], "input_sha256": source_hash, "png_sha256": sha256(png),
             "command": command, "checks": "passed"}
    evidence_path(png).write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="校验图源码和最终 PNG 的生成证据")
    parser.add_argument("source", type=Path)
    parser.add_argument("png", type=Path)
    args = parser.parse_args()
    try:
        entry = json.loads(evidence_path(args.png).read_text(encoding="utf-8"))
        valid = (entry["version"] == 1 and entry["checks"] == "passed"
                 and entry["input_sha256"] == sha256(args.source)
                 and entry["png_sha256"] == sha256(args.png))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"证据读取失败：{exc}\n")
    if not valid:
        parser.exit(1, "输入或 PNG 与交付证据不一致\n")
    print("图交付证据通过")


if __name__ == "__main__":
    main()
