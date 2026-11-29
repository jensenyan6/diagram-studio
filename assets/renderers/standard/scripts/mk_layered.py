#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分层架构图生成器：只写内容，自动补齐全角空格让各层等宽。

用法：
    python3 mk_layered.py spec.json > out.mmd
    python3 mk_layered.py spec.json --width 30 > out.mmd

spec.json：
{
  "width": 34,                      # 每个格位的目标显示宽度（半角计），默认 34
  "layers": [
    {"name": "① 客户端", "nodes": [["浏览器 · 三端","entry"], ["移动端","entry"], ["","gap"]]},
    {"name": "② 接入",   "nodes": [["Nginx / 网关","svc"], ["","gap"], ["","gap"]]},
    {"name": "③ 应用",   "nodes": [["服务 A","core"], ["服务 B","svc"], ["服务 C","svc"]]}
  ],
  "edges": ["HTTP / REST", "RPC", "JDBC / MQ"],
  "spacing": [26, 44, 10],          # nodeSpacing / rankSpacing / padding，可选，默认 [18,28,8]
  "fills": true                     # 默认浅底填色；写 false 出线稿版
}

节点文字用 "｜" 分隔出第二行（"order-service｜订单 / 订单 / 支付"），会转成 <br/>。
类名用样式令牌里的：entry / svc / core / mw / store / dec / err / ok / gap
"""
import argparse
import json
import sys

ZW = '​'   # 零宽空格：防止 mermaid 把行尾的全角空格 trim 掉
SP = '　'   # 全角空格（2 单位）
NBSP = ' '  # 不换行半角空格（1 单位），奇数余量靠它补齐，不产生新的宽度差

CLASSDEF = {
    "entry": "fill:none,stroke:#5B8DC0,stroke-width:1.4px",
    "svc":   "fill:none,stroke:#2E6DA4,stroke-width:1.7px",
    "core":  "fill:none,stroke:#1F5FA9,stroke-width:2.4px",
    "mw":    "fill:none,stroke:#C9822B,stroke-width:1.7px",
    "store": "fill:none,stroke:#3F8F5B,stroke-width:1.7px",
    "dec":   "fill:none,stroke:#B8860B,stroke-width:1.6px",
    "err":   "fill:none,stroke:#C0392B,stroke-width:1.9px",
    "ok":    "fill:none,stroke:#2E8B57,stroke-width:2.1px",
    "gap":   "fill:none,stroke:none,color:#ffffff",
    # 填色展示版类（spec "fills": true 或节点第三元素 "fill" 触发）：
    # 浅底 = 描边色 13%，文字写死 #2F2F2F 保证对比度 > 7:1，与 tokens.md 一致
    "entryFill": "fill:#E8F1F9,stroke:#5B8DC0,stroke-width:1.4px,color:#2F2F2F",
    "svcFill":   "fill:#E2EEF9,stroke:#2E6DA4,stroke-width:1.7px,color:#2F2F2F",
    "coreFill":  "fill:#DCE9F7,stroke:#1F5FA9,stroke-width:2.4px,color:#2F2F2F",
    "mwFill":    "fill:#F8E9CE,stroke:#C9822B,stroke-width:1.7px,color:#2F2F2F",
    "storeFill": "fill:#DFF0E6,stroke:#3F8F5B,stroke-width:1.7px,color:#2F2F2F",
    "decFill":   "fill:#F7ECCE,stroke:#B8860B,stroke-width:1.6px,color:#2F2F2F",
    "errFill":   "fill:#F7E2DF,stroke:#C0392B,stroke-width:1.9px,color:#2F2F2F",
    "okFill":    "fill:#DEECE5,stroke:#2E8B57,stroke-width:2.1px,color:#2F2F2F",
}
GROUP_TINT = "#F1F5FA"   # 分组层框中性浅底（填色展示版）
ORDER = ["entry", "svc", "core", "mw", "store", "dec", "err", "ok", "gap"]
FILL_ORDER = ["entryFill", "svcFill", "coreFill", "mwFill",
              "storeFill", "decFill", "errFill", "okFill"]

def init_line(ns, rs, pd):
    """整条 init 用字符串拼接，不用 % 格式化 —— `%%{init … }%%` 里的百分号
    会被 % 格式化当成转义吃掉一个，出来的图直接解析失败。"""
    return ('%%{init: {"themeVariables":{"fontSize":"14px","lineColor":"#8894A2",'
            '"clusterBkg":"transparent","clusterBorder":"#9AA7B4"},'
            '"flowchart":{"curve":"basis","nodeSpacing":' + str(ns) +
            ',"rankSpacing":' + str(rs) +
            ',"padding":' + str(pd) + ',"htmlLabels":true}}}%%')


def dwidth(s):
    """显示宽度：CJK / 全角算 2，其余算 1。"""
    return sum(2 if ord(c) > 0x2E80 else 1 for c in s)


def pad(s, target):
    """把 s 补到 target 显示宽度（精确，不多不少），两侧留零宽空格保住补齐的空格。"""
    d = max(0, target - dwidth(s))
    n, rem = divmod(max(1, d), 2)   # 全角空格铺偶数部分；奇数余量用不换行半角空格补 1 单位
    left = n // 2
    mid = NBSP if rem else ""
    return ZW + SP * left + mid + s + SP * (n - left) + ZW


def main():
    ap = argparse.ArgumentParser(description="分层架构图生成器")
    ap.add_argument("spec", help="spec JSON 路径")
    ap.add_argument("--width", type=int, help="覆盖 spec 里的 width")
    ap.add_argument("--spacing", help="覆盖 spec 里的 spacing，如 26,44,10")
    ap.add_argument("-o", "--out", help="输出文件，默认 stdout")
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    # 默认浅底填色（与当前架构图标准一致）；显式写 "fills": false 才出线稿版
    fills_on = spec.get("fills", True) is not False

    target = args.width or spec.get("width", 34)
    if args.spacing:
        ns, rs, pd = (int(x) for x in args.spacing.split(","))
    else:
        ns, rs, pd = spec.get("spacing", [18, 28, 8])

    out = [init_line(ns, rs, pd), "flowchart TB"]
    buckets = {}
    for li, layer in enumerate(spec["layers"]):
        gid = "L%d" % li
        out.append('    subgraph %s["%s"]' % (gid, layer["name"]))
        out.append("        direction LR")
        ids = []
        for ni, node in enumerate(layer["nodes"]):
            text, cls = (node + ["svc"])[:2] if len(node) < 2 else node[:2]
            want_fill = (len(node) >= 3 and node[2] == "fill") or fills_on
            if want_fill and cls != "gap":
                cls = cls + "Fill"   # 填色展示版：<kind>Fill 令牌类（文字色写死保证对比度）
            nid = "%s%d" % (gid, ni)
            ids.append(nid)
            # 先按 ｜ 拆行、每行分别补齐再拼回：整串补齐会把左右留白全部堆到首末行，
            # 双行节点会窄于单行节点，层框等宽直接破功。
            label = "<br/>".join(pad(seg, target) for seg in text.split("｜"))
            out.append('        %s["%s"]' % (nid, label))
            buckets.setdefault(cls, []).append(nid)
        out.append("        " + " ~~~ ".join(ids))
        out.append("    end")

    # 只画显式声明的层间箭头；缺省/为空 = 静态组成图，不画可见箭头（不虚构「流向 N」占位）。
    # 无可见边时 dagre 对不相连 subgraph 的堆叠方向不稳定（时横时纵），
    # 用隐形连线 ~~~ 串起层框强制纵向堆叠——不可见，不影响静态组成图的语义。
    labels = spec.get("edges") or []
    if labels:
        for i, lbl in enumerate(labels):
            if i + 1 < len(spec["layers"]):
                out.append('    L%d -->|"%s"| L%d' % (i, lbl, i + 1))
    elif len(spec["layers"]) > 1:
        out.append("    " + " ~~~ ".join("L%d" % i for i in range(len(spec["layers"]))))

    if fills_on:   # 分组层框上中性浅底：层级边界一眼可见
        for li in range(len(spec["layers"])):
            out.append("    style L%d fill:%s,stroke:#9AA7B4" % (li, GROUP_TINT))

    # 只输出实际用到的 classDef：没用的 err / ok / dec 不出现，
    # 避免生成源码里留着一条没人用的红色 #C0392B 让人误以为图会变红。
    used = [c for c in ORDER if c in buckets]
    used_fills = [c for c in FILL_ORDER if c in buckets]
    for c in used:
        out.append("    classDef %-5s %s" % (c, CLASSDEF[c]))
    for c in used_fills:   # 浅底类只在用到时输出
        out.append("    classDef %-9s %s" % (c, CLASSDEF[c]))
    for c in used + used_fills:
        out.append("    class %s %s" % (",".join(buckets[c]), c))
    out.append("    linkStyle default stroke-width:1.8px")

    text = "\n".join(out) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
