#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""泳道图渲染器（标准线稿版）：JSON spec → PNG。

与手绘引擎的 swimlane 共用同一份 spec 格式和布局规则，
区别只在皮肤：只描边不填色、细线、宿主字体。

用法：
    python3 scripts/swimlane.py spec.json
    python3 scripts/swimlane.py spec.json -o swimlane.png --check
"""
import argparse
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from diagram_evidence import evidence_path, perspective_problems, sha256, write_evidence

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
TEMPLATE = SKILL / "assets" / "swimlane.html"
SWIM_JS = SKILL / "assets" / "swimlane.js"

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    shutil.which("google-chrome"),
    shutil.which("chromium"),
]

KINDS = ("entry", "svc", "core", "mw", "store", "dec", "err", "ok")
SHAPES = ("box", "decision", "start", "end")


def die(msg, code=2):
    print("swimlane: %s" % msg, file=sys.stderr)
    sys.exit(code)


def find_chrome():
    env = os.environ.get("CHROME")
    for c in ([env] if env else []) + CHROME_CANDIDATES:
        if c and pathlib.Path(c).exists():
            return c
    return None


def dwidth(s):
    return sum(2 if ord(c) > 0x2E80 else 1 for c in str(s))


def load_spec(path):
    try:
        spec = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        die("读取 spec 失败：%s" % exc)
    if not isinstance(spec, dict) or spec.get("type") != "swimlane":
        die("spec.type 必须是 swimlane")
    lanes = spec.get("lanes")
    nodes = spec.get("nodes")
    if not isinstance(lanes, list) or not lanes:
        die("需要非空的 lanes 数组")
    if not isinstance(nodes, list) or not nodes:
        die("需要非空的 nodes 数组")
    names = set()
    for l in lanes:
        if isinstance(l, dict):
            names.add(l.get("id") or l.get("title"))
            names.add(l.get("title"))
        else:
            names.add(l)
    ids = set()
    for n in nodes:
        if not isinstance(n, dict) or not n.get("id"):
            die("nodes 的每一项都要有 id")
        if n["id"] in ids:
            die("节点 id 重复：%s" % n["id"])
        ids.add(n["id"])
        if n.get("lane") not in names:
            die("节点「%s」的 lane「%s」不在 lanes 里" % (n["id"], n.get("lane")))
    for e in spec.get("edges") or []:
        if e.get("from") not in ids or e.get("to") not in ids:
            die("边「%s → %s」的端点不存在" % (e.get("from"), e.get("to")))
    return spec


def lint(spec):
    problems = []
    title = spec.get("title", "")
    if re.search(r"图\s*\d|（[^）]*(架构|流程|时序)[^）]*）", title):
        problems.append("title 带编号/括注（%r）——图名直写" % title)
    order = {n["id"]: i for i, n in enumerate(spec.get("nodes") or [])}
    has_back = any(order[e["to"]] <= order[e["from"]]
                   for e in (spec.get("edges") or []))
    if has_back and not spec.get("legend"):
        problems.append("有回退边（红色虚线）但没有 legend 字段——读者不知道这条虚线什么意思")
    for i, n in enumerate(spec.get("nodes") or []):
        for field in ("title", "sub"):
            if dwidth(n.get(field, "")) > 44:
                problems.append("nodes[%d].%s 折算 %d 单位（上限 44）——缩短或拆行"
                                % (i, field, dwidth(n.get(field, ""))))
        if n.get("kind") and n["kind"] not in KINDS:
            problems.append("nodes[%d].kind %r 不在 %s 之内" % (i, n["kind"], "/".join(KINDS)))
        if n.get("shape") and n["shape"] not in SHAPES:
            problems.append("nodes[%d].shape %r 不在 %s 之内" % (i, n["shape"], "/".join(SHAPES)))
    for l in spec.get("lanes") or []:
        t = l.get("title") if isinstance(l, dict) else l
        if dwidth(t) > 22:
            problems.append("泳道名「%s」过长——图会被撑宽" % t)
    return problems


def build_html(spec, out_html):
    if not TEMPLATE.is_file() or not SWIM_JS.is_file():
        die("skill 不完整：缺 assets/swimlane.html 或 assets/swimlane.js")
    spec_json = json.dumps(spec, ensure_ascii=False, indent=2).replace("</", "<\\/")
    text = TEMPLATE.read_text(encoding="utf-8")
    frame_js = (SKILL.parents[2] / "assets/frame.js").as_uri()
    edge_js = (SKILL.parents[2] / "assets/edge-layout.js").as_uri()
    border = "true" if os.environ.get("DIAGRAM_STUDIO_BORDER") == "1" else "false"
    line_art = "true" if os.environ.get("DIAGRAM_STUDIO_LINE_ART") == "1" else "false"
    text = text.replace("</head>", f'<script src="{frame_js}" data-line-art="{line_art}" data-border="{border}"></script>'
                        f'<script src="{edge_js}"></script></head>')
    text = text.replace("__TITLE__", html.escape(spec.get("title", "swimlane")))
    text = text.replace("__SPEC__", spec_json)
    text = text.replace("__SWIM_JS__", SWIM_JS.as_uri())
    out_html.write_text(text, encoding="utf-8")


def run_chrome(chrome, url, profile, png, width, height, dump):
    args = [chrome, "--headless=new", "--disable-gpu",
            "--hide-scrollbars", "--force-device-scale-factor=2",
            "--window-size=%d,%d" % (width, height),
            "--virtual-time-budget=4000",
            "--user-data-dir=%s" % profile]
    if dump:
        args.append("--dump-dom")
    if png:
        args.append("--screenshot=%s" % png)
    args.append(url)
    try:
        p = subprocess.run(args, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=180)
    except subprocess.TimeoutExpired:
        die("Chrome 渲染超时（180s）：图可能过大，或 Chrome 卡住了。"
            "先减少节点/泳道再试，仍不行就停下人工确认。")
    except OSError as e:
        die("Chrome 启动失败：%s（可用 $CHROME 指定路径）" % e)
    if p.returncode not in (0, None) and dump and not (p.stdout or "").strip():
        die("Chrome 退出码 %d，且没有输出：%s"
            % (p.returncode, (p.stderr or "").strip()[-400:]))
    return p.stdout


def main():
    ap = argparse.ArgumentParser(description="泳道图渲染器（标准线稿）")
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default=None, help="输出 PNG，默认与 spec 同名")
    ap.add_argument("--check", action="store_true", help="打印几何自查")
    args = ap.parse_args()

    spec_path = pathlib.Path(args.spec)
    source_hash = sha256(spec_path) if args.check and spec_path.is_file() else None
    spec = load_spec(spec_path)
    problems = lint(spec) + perspective_problems(spec)
    for p in problems:
        print("WARN  %s" % p, file=sys.stderr)
    if args.check and problems:
        return 1
    if not problems:
        print("lint: 全部通过")

    chrome = find_chrome()
    if not chrome:
        die("找不到 Chrome；可用 $CHROME 指定路径")

    out = pathlib.Path(args.out) if args.out else spec_path.with_suffix(".png")
    out.parent.mkdir(parents=True, exist_ok=True)
    evidence_path(out).unlink(missing_ok=True)

    work = pathlib.Path(tempfile.mkdtemp(prefix="swimlane-"))
    profile = tempfile.mkdtemp(prefix="swimlane-chrome-")
    try:
        page = work / "diagram.html"
        build_html(spec, page)

        dom = run_chrome(chrome, page.as_uri(), profile, None, 1600, 1200, True)
        if 'id="render-error"' in dom:
            m = re.search(r'<pre[^>]*id="render-error"[^>]*>(.*?)</pre>', dom, re.S)
            detail = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))) if m else "页面渲染报错"
            die("泳道图渲染失败：%s" % detail.strip()[:500])
        m = re.search(r'<script[^>]*id="lint"[^>]*>(.*?)</script>', dom, re.S)
        if not m:
            die("没读到几何检查结果（页面脚本可能未执行）")
        report = json.loads(html.unescape(m.group(1)))
        warns = report.get("warnings") or []
        for w in warns:
            print("WARN  [几何] %s" % w, file=sys.stderr)
        if warns:
            return 1
        size = (report.get("stats") or {}).get("canvas") or [1200, 800]
        outer = report.get("outer") or []
        if len(outer) == 2:
            # 截图连外框、内边距和外边距一起算
            width, height = map(int, outer)
            if not (0 < width <= 6000 and 0 < height <= 8000):
                die("画布超出交付范围，请拆图")
        else:
            width = min(max(int(size[0]) + 8, 320), 6000)
            height = min(max(int(size[1]) + 8, 240), 8000)

        run_chrome(chrome, page.as_uri(), profile, str(out), width, height, False)
        if not out.is_file():
            die("Chrome 没有产出 PNG")
        if args.check:
            st = report.get("stats") or {}
            print("几何: %s（%d 节点 / %d 箭头 / 画布 %d×%d）"
                  % ("通过" if not warns else "%d 项待处理" % len(warns),
                     st.get("nodes", 0), st.get("arrows", 0), size[0], size[1]))
        print("PNG: %s  (%d×%d @2x)" % (out, width, height))
        if args.check and not (problems or warns):
            if source_hash != sha256(spec_path):
                die("渲染期间源码发生变化，请重跑")
            write_evidence(source_hash, out, [sys.executable, pathlib.Path(__file__).name, *sys.argv[1:]])
        return 1 if (problems or warns) else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
