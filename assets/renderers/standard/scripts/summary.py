#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""总结图渲染器（标准线稿版）：JSON spec → PNG。

支持 table / mindmap 两种布局；mindmap 默认单侧彩色树（orientation: right），
也可用 orientation: both 做左右展开的卡片式思维导图。

用法：
    python3 scripts/summary.py spec.json
    python3 scripts/summary.py spec.json -o summary.png --check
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
TEMPLATE = SKILL / "assets" / "summary.html"
SUMMARY_JS = SKILL / "assets" / "summary.js"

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
    print("summary: %s" % msg, file=sys.stderr)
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
    if not isinstance(spec, dict) or spec.get("type") != "summary":
        die("spec.type 必须是 summary")
    branches = spec.get("branches")
    if not isinstance(branches, list) or not branches:
        die("需要非空的 branches 数组")
    if not isinstance(spec.get("center", ""), str):
        die("center 必须是字符串")
    for i, b in enumerate(branches):
        if not isinstance(b, dict) or not b.get("title"):
            die("branches[%d] 需要 title" % i)
        cols = b.get("columns")
        if not isinstance(cols, list) or not cols:
            die("branches[%d] 需要非空的 columns" % i)
        for j, c in enumerate(cols):
            if not isinstance(c, dict):
                die("branches[%d].columns[%d] 必须是对象" % (i, j))
            if not isinstance(c.get("items", []), list):
                die("branches[%d].columns[%d].items 必须是数组" % (i, j))
    return spec


def lint(spec):
    problems = []
    if spec.get("layout") == "mindmap" and spec.get("orientation") not in (None, "right", "both"):
        problems.append('orientation 只能是 "right" / "both"（当前 %r）' % spec.get("orientation"))
    title = spec.get("title", "")
    if re.search(r"图\s*\d|（[^）]*(架构|流程|时序|总结)[^）]*）", title):
        problems.append("title 带编号/括注（%r）——图名直写" % title)
    branches = spec.get("branches") or []
    if len(branches) > 10:
        problems.append("分支 %d 个，超过 10——按主题拆成两张" % len(branches))
    for i, b in enumerate(branches):
        if dwidth(b.get("title", "")) > 30:
            problems.append("branches[%d].title 过长——标题条会被撑宽" % i)
        for j, c in enumerate(b.get("columns") or []):
            items = c.get("items") or []
            if len(items) > 8:
                problems.append("branches[%d].columns[%d] 有 %d 条——单列超过 8 条建议拆分支"
                                % (i, j, len(items)))
            for k, it in enumerate(items):
                if dwidth(it) > 44:
                    problems.append("branches[%d].columns[%d].items[%d] 折算 %d 单位（上限 44）"
                                    % (i, j, k, dwidth(it)))
    return problems


def build_html(spec, out_html):
    if not TEMPLATE.is_file() or not SUMMARY_JS.is_file():
        die("skill 不完整：缺 assets/summary.html 或 assets/summary.js")
    spec_json = json.dumps(spec, ensure_ascii=False, indent=2).replace("</", "<\\/")
    text = TEMPLATE.read_text(encoding="utf-8")
    frame_js = (SKILL.parents[2] / "assets/frame.js").as_uri()
    border = "true" if os.environ.get("DIAGRAM_STUDIO_BORDER") == "1" else "false"
    line_art = "true" if os.environ.get("DIAGRAM_STUDIO_LINE_ART") == "1" else "false"
    text = text.replace("</head>", f'<script src="{frame_js}" data-line-art="{line_art}" data-border="{border}"></script></head>')
    text = text.replace("__TITLE__", html.escape(spec.get("title", "summary")))
    text = text.replace("__SPEC__", spec_json)
    text = text.replace("__SUMMARY_JS__", SUMMARY_JS.as_uri())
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

    work = pathlib.Path(tempfile.mkdtemp(prefix="summary-"))
    profile = tempfile.mkdtemp(prefix="summary-chrome-")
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
