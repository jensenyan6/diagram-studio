#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""层带架构图渲染器（标准版）：JSON spec → PNG。

与手绘引擎的 bands 共用同一份 spec 格式和布局规则，
区别只在皮肤：浅色层带、白色模块卡片、宿主字体。

用法：
    python3 scripts/bands.py spec.json
    python3 scripts/bands.py spec.json -o bands.png --check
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
TEMPLATE = SKILL / "assets" / "bands.html"
BANDS_JS = SKILL / "assets" / "bands.js"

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
    print("bands: %s" % msg, file=sys.stderr)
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
    if not isinstance(spec, dict) or spec.get("type") != "bands":
        die("spec.type 必须是 bands")
    lanes = spec.get("lanes")
    if not isinstance(lanes, list) or not lanes:
        die("需要非空的 lanes 数组")
    for i, l in enumerate(lanes):
        if not isinstance(l, dict) or not l.get("title"):
            die("lanes[%d] 需要 title" % i)
        if not isinstance(l.get("items", []), list):
            die("lanes[%d].items 必须是数组" % i)
        cols = l.get("cols")
        if cols is not None and (not isinstance(cols, int) or cols < 1):
            die("lanes[%d].cols 必须是正整数" % i)
        groups = l.get("groups")
        if groups is not None:
            if not isinstance(groups, list) or not groups:
                die("lanes[%d].groups 必须是非空数组" % i)
            for j, g in enumerate(groups):
                if not isinstance(g, dict):
                    die("lanes[%d].groups[%d] 必须是对象" % (i, j))
                if not isinstance(g.get("items", []), list):
                    die("lanes[%d].groups[%d].items 必须是数组" % (i, j))
                gc = g.get("cols")
                if gc is not None and (not isinstance(gc, int) or gc < 1):
                    die("lanes[%d].groups[%d].cols 必须是正整数" % (i, j))
    rails = spec.get("rails") or []
    if not isinstance(rails, list):
        die("rails 必须是数组")
    for i, r in enumerate(rails):
        if not isinstance(r, dict) or not r.get("title"):
            die("rails[%d] 需要 title" % i)
        for k in ("from", "to"):
            v = r.get(k, r.get("from", 0) if k == "to" else 0)
            if not isinstance(v, int) or v < 0 or v >= len(lanes):
                die("rails[%d].%s 越界（共 %d 层）" % (i, k, len(lanes)))
    arrows = spec.get("layerArrows")
    if arrows not in (None, False, True, "down", "up"):
        die('layerArrows 只能是 false / true / "down" / "up"')
    sides = spec.get("sides") or []
    if not isinstance(sides, list):
        die("sides 必须是数组")
    for i, s in enumerate(sides):
        if not isinstance(s, dict):
            die("sides[%d] 必须是对象" % i)
        if s.get("side", "left") not in ("left", "right"):
            die("sides[%d].side 只能是 left / right" % i)
        if not isinstance(s.get("items", []), list):
            die("sides[%d].items 必须是数组" % i)
    return spec


def _item_label(it):
    return it.get("label", "") if isinstance(it, dict) else str(it)


def lint(spec):
    problems = []
    title = spec.get("title", "")
    if re.search(r"图\s*\d|（[^）]*(架构|流程|时序)[^）]*）", title):
        problems.append("title 带编号/括注（%r）——图名直写" % title)

    lanes = spec.get("lanes") or []
    if len(lanes) > 8:
        problems.append("层数 %d 超过 8——按子域拆成两张，别把一张图塞满" % len(lanes))

    colors = set()
    for i, l in enumerate(lanes):
        if l.get("color"):
            colors.add(l["color"].lower())
        if dwidth(l.get("title", "")) > 22:
            problems.append("lanes[%d].title「%s」过长——层名块会被撑宽" % (i, l["title"]))
        groups = l.get("groups")
        item_groups = groups if groups else [{"items": l.get("items") or [], "cols": l.get("cols")}]
        total = 0
        for j, g in enumerate(item_groups):
            items = g.get("items") or []
            total += len(items)
            for k, it in enumerate(items):
                label = _item_label(it)
                if dwidth(label) > 44:
                    problems.append("lanes[%d].items[%d] 折算 %d 单位（上限 44）——缩短或拆行"
                                    % (i, k, dwidth(label)))
            if g.get("cols") and g["cols"] > max(1, len(items)):
                problems.append("lanes[%d] 的 cols=%d 大于模块数 %d——按实际模块数写"
                                % (i, g["cols"], len(items)))
        if total > 8:
            problems.append("lanes[%d]「%s」有 %d 个模块——单层超过 8 个建议再分组或拆图"
                            % (i, l.get("title"), total))

    rails = spec.get("rails") or []
    for i, r in enumerate(rails):
        if r.get("color"):
            colors.add(r["color"].lower())
        if dwidth(r.get("title", "")) > 12:
            problems.append("rails[%d].title 过长（竖排条，建议 ≤ 6 个全角字符）" % i)

    sides = spec.get("sides") or []
    for i, s in enumerate(sides):
        if s.get("color"):
            colors.add(s["color"].lower())
        for it in s.get("items") or []:
            if dwidth(_item_label(it)) > 22:
                problems.append("sides[%d] 的模块「%s」过长——侧栏会被撑宽"
                                % (i, _item_label(it)))

    if len(colors) > 3:
        problems.append("用了 %d 种语义色（%s）——一张架构图建议 ≤ 3 种，"
                        "多余颜色会稀释重点" % (len(colors), "、".join(sorted(colors))))
    return problems


def build_html(spec, out_html):
    if not TEMPLATE.is_file() or not BANDS_JS.is_file():
        die("skill 不完整：缺 assets/bands.html 或 assets/bands.js")
    spec_json = json.dumps(spec, ensure_ascii=False, indent=2).replace("</", "<\\/")
    text = TEMPLATE.read_text(encoding="utf-8")
    frame_js = (SKILL.parents[2] / "assets/frame.js").as_uri()
    border = "true" if os.environ.get("DIAGRAM_STUDIO_BORDER") == "1" else "false"
    line_art = "true" if os.environ.get("DIAGRAM_STUDIO_LINE_ART") == "1" else "false"
    text = text.replace("</head>", f'<script src="{frame_js}" data-line-art="{line_art}" data-border="{border}"></script></head>')
    text = text.replace("__TITLE__", html.escape(spec.get("title", "bands")))
    text = text.replace("__SPEC__", spec_json)
    text = text.replace("__BANDS_JS__", BANDS_JS.as_uri())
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
    problems = lint(spec) + perspective_problems(spec, required=args.check)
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

    work = pathlib.Path(tempfile.mkdtemp(prefix="bands-"))
    profile = tempfile.mkdtemp(prefix="bands-chrome-")
    try:
        page = work / "diagram.html"
        build_html(spec, page)

        dom = run_chrome(chrome, page.as_uri(), profile, None, 1600, 1200, True)
        if 'id="render-error"' in dom:
            m = re.search(r'<pre[^>]*id="render-error"[^>]*>(.*?)</pre>', dom, re.S)
            detail = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))) if m else "页面渲染报错"
            die("层带图渲染失败：%s" % detail.strip()[:500])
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
