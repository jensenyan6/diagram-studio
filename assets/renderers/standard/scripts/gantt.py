#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""甘特图渲染器（标准线稿版）：JSON spec → PNG。

左侧阶段列 + 顶部时间轴 + 行内箭头条；支持一行多条、里程碑。
用法：
    python3 scripts/gantt.py spec.json
    python3 scripts/gantt.py spec.json -o gantt.png --check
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
TEMPLATE = SKILL / "assets" / "gantt.html"
GANTT_JS = SKILL / "assets" / "gantt.js"

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    shutil.which("google-chrome"),
    shutil.which("chromium"),
]


def die(msg, code=2):
    print("gantt: %s" % msg, file=sys.stderr)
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
    if not isinstance(spec, dict) or spec.get("type") != "gantt":
        die("spec.type 必须是 gantt")
    rows = spec.get("rows")
    if not isinstance(rows, list) or not rows:
        die("需要非空的 rows 数组")
    if len(rows) > 14:
        die("rows 超过 14 行——按阶段拆图，不要缩字号")
    scale = spec.get("scale") or {}
    count = scale.get("count", 12)
    if not isinstance(count, int) or not (1 <= count <= 24):
        die("scale.count 必须是 1–24 的整数")
    for i, r in enumerate(rows):
        if not isinstance(r, dict) or not r.get("label"):
            die("rows[%d] 需要 label" % i)
        bars = r.get("bars", [])
        if not isinstance(bars, list):
            die("rows[%d].bars 必须是数组" % i)
        for j, b in enumerate(bars):
            if not isinstance(b, dict):
                die("rows[%d].bars[%d] 必须是对象" % (i, j))
            if b.get("milestone"):
                at = b.get("at")
                if not isinstance(at, (int, float)) or at < 1 or at > count:
                    die("rows[%d].bars[%d].at 必须在 1–%d" % (i, j, count))
            else:
                for k in ("start", "end"):
                    v = b.get(k)
                    if not isinstance(v, (int, float)):
                        die("rows[%d].bars[%d].%s 必须是数字" % (i, j, k))
                if b["end"] <= b["start"]:
                    die("rows[%d].bars[%d] 的 end 必须大于 start" % (i, j))
    return spec


def lint(spec):
    problems = []
    rows = spec.get("rows") or []
    count = (spec.get("scale") or {}).get("count", 12)
    if len(rows) > 12:
        problems.append("rows %d 行，超过 12——按阶段拆图" % len(rows))
    for i, r in enumerate(rows):
        label = r.get("label", "")
        if dwidth(label) > 14:
            problems.append("rows[%d].label「%s」过长——左侧列会被撑宽" % (i, label))
        spans = []
        for j, b in enumerate(r.get("bars") or []):
            if b.get("milestone"):
                continue
            s = b.get("start")
            e = b.get("end")
            if isinstance(s, (int, float)) and isinstance(e, (int, float)):
                if s < 1 or s > count or e < 1 or e > count:
                    problems.append("rows[%d].bars[%d] 超出时间轴（1–%d）"
                                    % (i, j, count))
                spans.append((min(s, e), max(s, e), j))
            label = b.get("label", "")
            if dwidth(label) > 16:
                problems.append("rows[%d].bars[%d].label「%s」过长——条内放不下会移到条外"
                                % (i, j, label))
        spans.sort()
        for k in range(1, len(spans)):
            if spans[k][0] < spans[k - 1][1] - 0.01:
                problems.append("rows[%d]「%s」的 bars 有重叠" % (i, r.get("label")))
    return problems


def build_html(spec, out_html):
    if not TEMPLATE.is_file() or not GANTT_JS.is_file():
        die("skill 不完整：缺 assets/gantt.html 或 assets/gantt.js")
    spec_json = json.dumps(spec, ensure_ascii=False, indent=2).replace("</", "<\\/")
    text = TEMPLATE.read_text(encoding="utf-8")
    frame_js = (SKILL.parents[2] / "assets/frame.js").as_uri()
    border = "true" if os.environ.get("DIAGRAM_STUDIO_BORDER") == "1" else "false"
    line_art = "true" if os.environ.get("DIAGRAM_STUDIO_LINE_ART") == "1" else "false"
    text = text.replace("</head>", f'<script src="{frame_js}" data-line-art="{line_art}" data-border="{border}"></script></head>')
    text = text.replace("__TITLE__", html.escape(spec.get("title", "gantt")))
    text = text.replace("__SPEC__", spec_json)
    text = text.replace("__GANTT_JS__", GANTT_JS.as_uri())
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
        die("Chrome 渲染超时（180s）：图可能过大。先减少行数再试。")
    except OSError as e:
        die("Chrome 启动失败：%s（可用 $CHROME 指定路径）" % e)
    if p.returncode not in (0, None) and dump and not (p.stdout or "").strip():
        die("Chrome 退出码 %d，且没有输出：%s"
            % (p.returncode, (p.stderr or "").strip()[-400:]))
    return p.stdout


def main():
    ap = argparse.ArgumentParser(description="甘特图渲染器（标准线稿）")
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

    work = pathlib.Path(tempfile.mkdtemp(prefix="gantt-"))
    profile = tempfile.mkdtemp(prefix="gantt-chrome-")
    try:
        page = work / "diagram.html"
        build_html(spec, page)

        dom = run_chrome(chrome, page.as_uri(), profile, None, 1800, 1000, True)
        if 'id="render-error"' in dom:
            m = re.search(r'<pre[^>]*id="render-error"[^>]*>(.*?)</pre>', dom, re.S)
            detail = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))) if m else "页面渲染报错"
            die("甘特图渲染失败：%s" % detail.strip()[:500])
        m = re.search(r'<script[^>]*id="lint"[^>]*>(.*?)</script>', dom, re.S)
        if not m:
            die("没读到几何检查结果（页面脚本可能未执行）")
        report = json.loads(html.unescape(m.group(1)))
        warns = report.get("warnings") or []
        for w in warns:
            print("WARN  [几何] %s" % w, file=sys.stderr)
        size = (report.get("stats") or {}).get("canvas") or [1200, 700]
        outer = report.get("outer") or []
        if len(outer) == 2:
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
