#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""绘图标准静态自查：把"渲染一次才看出来"之外的规则都提前查掉。

用法：
    python3 check.py <file.md|file.mmd>          # 报告
    python3 check.py <file.md> --fix             # 顺带修可自动修的部分
    python3 check.py <file.md> --json            # 机器可读
    python3 check.py <file.md> --neg-words 回退,失败

只查规则明确、能静态判定的问题；几何问题（末字被裁、层框不等宽、泳道悬空）
必须在渲染后查，见 references/render-and-check.md。

退出码：0 无 ERROR；1 有 ERROR；2 参数/文件错误。
"""
import argparse
import json
import re
import sys

# ---------- 令牌表（与 references/tokens.md 保持一致） ----------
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
    "stateOk":  "fill:none,stroke:#2E8B57,stroke-width:2.1px",
    "stateBad": "fill:none,stroke:#C0392B,stroke-width:1.9px",
    # 填色展示版：<kind>Fill = 浅底 + 同色描边 + 深色文字（color 必须写死，保证对比度）。
    # 色值 = 描边色的 13% 浅底；#2F2F2F 文字在所有浅底上对比度 > 7:1。
    "entryFill": "fill:#E8F1F9,stroke:#5B8DC0,stroke-width:1.4px,color:#2F2F2F",
    "svcFill":   "fill:#E2EEF9,stroke:#2E6DA4,stroke-width:1.7px,color:#2F2F2F",
    "coreFill":  "fill:#DCE9F7,stroke:#1F5FA9,stroke-width:2.4px,color:#2F2F2F",
    "mwFill":    "fill:#F8E9CE,stroke:#C9822B,stroke-width:1.7px,color:#2F2F2F",
    "storeFill": "fill:#DFF0E6,stroke:#3F8F5B,stroke-width:1.7px,color:#2F2F2F",
    "decFill":   "fill:#F7ECCE,stroke:#B8860B,stroke-width:1.6px,color:#2F2F2F",
    "errFill":   "fill:#F7E2DF,stroke:#C0392B,stroke-width:1.9px,color:#2F2F2F",
    "okFill":    "fill:#DEECE5,stroke:#2E8B57,stroke-width:2.1px,color:#2F2F2F",
}
# 允许出现的 fill 值：不填色 + 令牌浅底（分组层框同用）
TINTS = ("#E8F1F9", "#E2EEF9", "#DCE9F7", "#F8E9CE",
         "#DFF0E6", "#F7ECCE", "#F7E2DF", "#DEECE5")
ALLOWED_FILLS = {"none", "transparent"} | set(TINTS) | {"#F1F5FA", "#F5F3EE"}
GROUP_TINT = "#F1F5FA"        # 分组层框（subgraph）中性浅底
MIN_FILL_LUMA = 0.70          # 浅底亮度下限：低于此值文字对比度不足（≈4.5:1 临界）
FONTSIZE = {"flow": "14px", "sequence": "13.5px", "state": "14px"}
MAX_PARTICIPANTS = 10
MAX_NOTE_LINES = 4
DEFAULT_NEG_WORDS = ("回退", "失败", "拒绝", "异常", "驳回", "超时", "不可取消")

# 视角术语边界：与 references/perspectives.md 第二节的词表保持一致，改词表两边同步改
PERSPECTIVE_TERMS = {
    "business": ("DB", "数据库", "MySQL", "Redis", "MQ", "SQL", "接口", "API",
                 "HTTP", "RPC", "同步", "异步", "并发", "缓存", "网关", "Nginx",
                 "微服务", "部署"),
    "application": ("Nginx", "LVS", "机房", "机型", "虚拟机", "磁盘", "内存规格"),
}
PERSPECTIVE_RE = re.compile(r"^%%\s*perspective:\s*([A-Za-z]+)\s*%%", re.M)
PERSPECTIVES = ("business", "application", "tech", "deploy")  # tech/deploy 无禁用词但仍合法
# 非默认视觉语义：负向/成败类着色、虚线边——用到就必须附图例
SPECIAL_SEMANTICS_RE = re.compile(r":::\s*(neg|err|ok)\b|^\s*class\s+\S+\s+(neg|err|ok)\b|-\.->", re.M)

SKIP_PREFIX = ("subgraph", "end", "direction", "classDef", "linkStyle",
               "style ", "%%", "note ", "participant", "actor", "activate",
               "deactivate", "alt ", "else", "opt ", "loop ", "par ", "rect ",
               "critical ", "break ", "state ", "[*]")

ARROWS = ("-.->", "-->", "==>", "--x", "--o", "~~~")


class Diag:
    def __init__(self, path):
        self.path = path
        self.items = []
        self.offset = 0          # 当前 mermaid 块正文第 0 行对应的文件行号

    def add(self, level, kind, block, line, msg, fixable=False):
        self.items.append(dict(level=level, kind=kind, block=block,
                               line=(line or 0) + self.offset,
                               message=msg, fixable=fixable))

    def ok(self):
        return not any(i["level"] == "ERROR" for i in self.items)


# ---------- 工具 ----------

def is_blank_label(s):
    """标签去掉空格类字符后为空 —— 撑宽用的空位。"""
    return s.replace("　", "").replace("​", "").replace(" ", "").strip() == ""


def block_kind(body):
    for line in body.split("\n"):
        st = line.strip()
        if not st or st.startswith("%%"):
            continue
        if st == "erDiagram":
            return "er"
        if st.startswith("sequenceDiagram"):
            return "sequence"
        if st.startswith("stateDiagram"):
            return "state"
        if st.startswith(("flowchart", "graph ")):
            return "flow"
        return "unknown"
    return "unknown"


def init_of(body):
    m = re.search(r"%%\{init:.*?\}%%", body, re.S)
    return m.group(0) if m else None


def code_lines(body):
    """参与"箭头/节点计数"的源码行（带原始行号）。"""
    out = []
    for i, line in enumerate(body.split("\n")):
        st = line.strip()
        if any(st.startswith(p) for p in SKIP_PREFIX):
            continue
        if not st:
            continue
        out.append((i, line))
    return out


ARROW_RE = "|".join(re.escape(a) for a in ARROWS)


def subgraph_ids(body):
    return set(re.findall(r'^\s*subgraph\s+([A-Za-z][A-Za-z0-9_]*)', body, re.M))


def edge_indices(body):
    """按源码顺序枚举箭头，返回 [{idx, label, line, arrow, exempt}]。

    `exempt` 指不该参与"负向箭头"判断的边：隐形占位边 `~~~`，以及**层与层之间**的
    流向箭头——分层图里 `B0 -->|"③ → ④ 失败怎么兜"| B1` 的标签是在描述那一层讲什么，
    不是在描述一条回退路径，标红反而是错的。
    """
    subs = subgraph_ids(body)
    out = []
    for i, line in code_lines(body):
        for m in re.finditer(ARROW_RE, line):
            arrow = m.group(0)
            after = line[m.end():]
            lm = re.match(r'\s*\|([^|]*)\|', after)
            left = re.search(r'([A-Za-z][A-Za-z0-9_]*)\s*$', line[:m.start()])
            right = re.match(r'\s*(?:\|[^|]*\|\s*)?([A-Za-z][A-Za-z0-9_]*)', after)
            exempt = (arrow == "~~~"
                      or (left and right and left.group(1) in subs and right.group(1) in subs))
            out.append({"idx": len(out), "label": lm.group(1) if lm else "",
                        "line": i, "arrow": arrow, "exempt": bool(exempt)})
    return out


def fill_luma(hexstr):
    """WCAG 相对亮度：判断浅底是否浅到「深色文字压在上面仍可读」。"""
    h = hexstr.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    except ValueError:
        return 1.0
    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def node_labels(body):
    """返回 {id: (label, line_no)}，只认标准里带引号的写法。"""
    out = {}
    pat = re.compile(r'([A-Za-z][A-Za-z0-9_]*)\s*'
                     r'(?:\(\[|\[\(|\[\[|\(\(|\{\{|\[|\{|\()\s*"([^"]*)"')
    for i, line in code_lines(body):
        for m in pat.finditer(line):
            out.setdefault(m.group(1), (m.group(2), i))
    return out


def connected_ids(body):
    """一行里出现箭头，就去掉引号标签后把该行所有标识符算作已连接。

    这样 `START(["起点"]) --> S1` 这类「左端是带标签的节点定义」也能算进去。
    """
    out = set()
    for _, line in code_lines(body):
        if not any(a in line for a in ARROWS):
            continue
        clean = re.sub(r'"[^"]*"', '""', line)
        out |= set(re.findall(r'[A-Za-z][A-Za-z0-9_]*', clean))
    return out


def declared_classes(body):
    """返回 {id: set(类名)}，来自 `class A,B cls` 与 `A:::cls` 两种写法。"""
    out = {}
    for _, line in code_lines(body):
        for m in re.finditer(r'^\s*class\s+([A-Za-z0-9_,\s]+?)\s+([A-Za-z][A-Za-z0-9_]*)\s*$', line):
            for nid in m.group(1).split(","):
                nid = nid.strip()
                if nid and not nid[0].isdigit():
                    out.setdefault(nid, set()).add(m.group(2))
        for m in re.finditer(r'([A-Za-z][A-Za-z0-9_]*):::([A-Za-z][A-Za-z0-9_]*)', line):
            out.setdefault(m.group(1), set()).add(m.group(2))
    return out


def declared_linkstyles(body):
    """返回 {'default': 行号} 与 {index: 行号}。"""
    default, indexed = None, {}
    for i, line in enumerate(body.split("\n")):
        m = re.match(r'\s*linkStyle\s+(default|[\d,\s]+)\s', line)
        if not m:
            continue
        key = m.group(1).strip()
        if key == "default":
            default = i
        else:
            for n in key.split(","):
                n = n.strip()
                if n.isdigit():
                    indexed[int(n)] = i
    return default, indexed


# ---------- 各类图的检查 ----------

def check_common(body, kind, d, blk):
    # 美观：密度与标签宽度。模板起稿合格不代表改完仍合格——这两项是后期劣化高发区，
    # 与 init 无关，先查（缺 init 的块也要报密度问题）。
    labels = node_labels(body)
    limit = {"flow": 25, "state": 18}.get(kind)
    if limit and len(labels) > limit:
        d.add("WARN", "too-many-nodes", blk, 0,
              "单图 %d 个节点（建议上限 %d）——读者一次记不住，按域拆成两张，"
              "或把细节下沉到正文" % (len(labels), limit))
    for nid, (lab, ln) in labels.items():
        if is_blank_label(lab):
            continue
        for seg in re.split(r"<br\s*/?>", lab):
            width = sum(2 if ord(ch) > 0x2E80 else 1 for ch in seg)
            if width > 44:
                d.add("WARN", "long-label", blk, ln,
                      "节点 %s 的标签单行折算 %d 单位（上限 44 ≈ 22 个全角字符），"
                      "图会被撑宽——用 <br/> 拆两行或缩短文案" % (nid, width))
                break

    # 视角术语越界：声明了 %% perspective: X %% 的块，按视角词表扫节点标签与泳道名
    pm = PERSPECTIVE_RE.search(body)
    if pm:
        persp = pm.group(1).lower()
        if persp not in PERSPECTIVES:
            d.add("WARN", "unknown-perspective", blk, 0,
                  "视角 %s 不在 business / application / tech / deploy 之内" % persp)
        else:
            banned = PERSPECTIVE_TERMS.get(persp, ())
            for nid, (lab, ln) in node_labels(body).items():
                hit = next((w for w in banned if w in lab), None)
                if hit:
                    d.add("WARN", "term-cross-border", blk, ln,
                          "节点 %s 标签含「%s」——%s 视角禁用此词"
                          "（术语边界见 references/perspectives.md）" % (nid, hit, persp))
            for sm in re.finditer(r"^\s*(?:participant|actor)\s+\w+\s+as\s+(.+)$", body, re.M):
                hit = next((w for w in banned if w in sm.group(1)), None)
                if hit:
                    d.add("WARN", "term-cross-border", blk, 0,
                          "泳道「%s」含「%s」——%s 视角禁用此词"
                          % (sm.group(1).strip(), hit, persp))

    # 填色规范：两种正式模式——线稿版（fill:none）与填色展示版（全图 <kind>Fill）。
    # 色值只用令牌浅底；浅底亮度不足会压掉文字对比度，机查兜住。
    for m in re.finditer(r"classDef\s+\S+\s+([^\n]+)", body):
        fm = re.search(r"fill:([^,\s]+)", m.group(1))
        if fm and fm.group(1) not in ALLOWED_FILLS:
            ln = body[:m.start()].count("\n")
            d.add("WARN", "fill-not-token", blk, ln,
                  "classDef 的 fill:%s 不在令牌浅底表里——填色展示版用 <kind>Fill 令牌类，"
                  "线稿版保持 fill:none（浅底表见 tokens.md）" % fm.group(1))
        elif fm and fm.group(1) not in ("none", "transparent") \
                and fill_luma(fm.group(1)) < MIN_FILL_LUMA:
            ln = body[:m.start()].count("\n")
            d.add("WARN", "fill-too-dark", blk, ln,
                  "fill:%s 太深（亮度 %.2f < %.2f），浅底上的深色文字对比度不足——"
                  "换成令牌浅底值" % (fm.group(1), fill_luma(fm.group(1)), MIN_FILL_LUMA))
    for m in re.finditer(r"^\s*style\s+\S+\s+([^\n]+)", body, re.M):
        fm = re.search(r"fill:([^,\s]+)", m.group(1))
        if fm and fm.group(1) not in ALLOWED_FILLS:
            ln = body[:m.start()].count("\n")
            d.add("WARN", "fill-not-token", blk, ln,
                  "style 的 fill:%s 不在令牌浅底表里（浅底表见 tokens.md）" % fm.group(1))
        elif fm and fill_luma(fm.group(1)) < MIN_FILL_LUMA:
            ln = body[:m.start()].count("\n")
            d.add("WARN", "fill-too-dark", blk, ln,
                  "style 的 fill:%s 太深（亮度 %.2f < %.2f），文字对比度不足"
                  % (fm.group(1), fill_luma(fm.group(1)), MIN_FILL_LUMA))

    # 填色覆盖率：要么全填（展示版），要么只填 ≤3 个强调点；中间态 = 半填半不填，风格不统一
    if kind == "flow":
        fill_classes = {c for c in CLASSDEF if c.endswith("Fill")}
        labeled = [nid for nid, (lab, _) in node_labels(body).items()
                   if not is_blank_label(lab)]
        filled = [nid for nid in labeled
                  if declared_classes(body).get(nid, set()) & fill_classes]
        if 3 < len(filled) < len(labeled):
            d.add("WARN", "fill-partial", blk, 0,
                  "%d/%d 个节点填了浅底——要么全图填色（展示版：所有节点用 <kind>Fill），"
                  "要么只填 ≤3 个强调点，不要半填半不填"
                  % (len(filled), len(labeled)))

    init = init_of(body)
    if not init:
        d.add("WARN", "no-init", blk, 0, "缺少 %%{init: ...}%% 指令，样式会退回 mermaid 默认值")
        return
    if "fontFamily" in init:
        d.add("ERROR", "font-family", blk, 0,
              "init 里写死 fontFamily 会导致文字被裁掉最后一字（量宽字体≠渲染字体），删掉它",
              fixable=True)
    want = FONTSIZE.get(kind)
    if want:
        m = re.search(r'"fontSize"\s*:\s*"([^"]+)"', init)
        if not m:
            d.add("WARN", "font-size", blk, 0, 'init 里缺 "fontSize":"%s"' % want, fixable=True)
        elif m.group(1) != want:
            d.add("WARN", "font-size", blk, 0,
                  'fontSize 是 %s，%s 图的档位是 %s' % (m.group(1), kind, want), fixable=True)


def check_flow(body, kind, d, blk, neg_words):
    labels = node_labels(body)
    classes = declared_classes(body)

    # 类名是否都在令牌表里（按类名聚合，否则一个越界类名会刷屏几十行）
    off_token = {}
    for nid, cs in classes.items():
        for c in cs:
            if c not in CLASSDEF:
                off_token.setdefault(c, []).append(nid)
    for c, nids in off_token.items():
        d.add("WARN", "unknown-class", blk, labels.get(nids[0], ("", 0))[1],
              "类名 %r 不在令牌表里（%d 个节点在用）——要么改用令牌里的类，要么把 %r 补进令牌表"
              % (c, len(nids), c))

    # 节点必须被某个 class 覆盖 + 空位必须挂 gap
    for nid, (lab, ln) in labels.items():
        cs = classes.get(nid, set())
        if is_blank_label(lab):
            if "gap" not in cs:
                d.add("ERROR", "gap-class", blk, ln,
                      '空位节点 %s 没挂 gap 类，会渲染成实心小方块' % nid, fixable=True)
        elif not cs:
            d.add("ERROR", "no-class", blk, ln,
                  "节点 %s 没被任何 class 覆盖，会退回 mermaid 默认配色" % nid)
        elif "gap" in cs:
            d.add("WARN", "gap-on-text", blk, ln,
                  "节点 %s 挂了 gap 类但有文字，会被渲染成白字看不见" % nid)

    # 孤立节点
    connected = connected_ids(body)
    for nid, (lab, ln) in labels.items():
        if nid not in connected:
            d.add("WARN", "orphan", blk, ln,
                  "节点 %s 没有任何连线出入，要么连上要么删掉" % nid)

    # 负向箭头 + linkStyle
    edges = edge_indices(body)
    neg = [e["idx"] for e in edges
           if not e["exempt"] and any(w in e["label"] for w in neg_words)]
    d_default, d_indexed = declared_linkstyles(body)

    if d_default is None:
        d.add("WARN", "linkstyle-default", blk, len(body.split("\n")) - 1,
              "缺 `linkStyle default stroke-width:1.8px`", fixable=True)

    if neg:
        uncovered = [i for i in neg if i not in d_indexed]
        if uncovered:
            by_idx = {e["idx"]: e for e in edges}
            lines = [str(by_idx[i]["line"] + 1) for i in uncovered]
            labels = [by_idx[i]["label"] for i in uncovered][:3]
            d.add("ERROR", "neg-not-red", blk, by_idx[uncovered[0]]["line"],
                  "负向箭头（序号 %s，块内第 %s 行）没进 linkStyle 标红：%s"
                  % (", ".join(map(str, uncovered)), ", ".join(lines),
                     "、".join(repr(x) for x in labels)), fixable=True)
        extra = sorted(set(d_indexed) - set(neg))
        if extra:
            d.add("WARN", "linkstyle-extra", blk, d_indexed[extra[0]],
                  "linkStyle 里序号 %s 指向的不是负向箭头——大概率是改图后序号漂了"
                  % ", ".join(map(str, extra)), fixable=True)


def check_sequence(body, kind, d, blk):
    for i, line in enumerate(body.split("\n")):
        st = line.strip()
        if st.startswith("box "):
            d.add("WARN", "seq-box", blk, i,
                  "时序图不用 box 分组竖框，分段请用 `Note over A,B: 阶段 N：…`")
        m = re.match(r'participant\s+(\w+)\s+as\s+(.+)', st)
        if m:
            alias = m.group(2).strip()
            if re.fullmatch(r'(?i)(db|database|mysql|sql|数据库)', alias):
                d.add("WARN", "seq-participant-name", blk, i,
                      "参与者只写了 %r，要写成「系统名 + 库名」，如 MySQL order_db" % alias)

    n = len(re.findall(r'^\s*participant\s', body, re.M))
    if n > MAX_PARTICIPANTS:
        d.add("WARN", "seq-too-many", blk, 0,
              "参与者 %d 条，超过 %d 条图会宽到 3000px+，缩略后不可读"
              % (n, MAX_PARTICIPANTS))

    # 消息编号：按阶段分组、单阶段 ≤ 8 条、阶段内连续
    msgs = []
    for i, line in enumerate(body.split("\n")):
        m = re.match(r'^\s*[\w.-]+?\s*-{1,2}[\)>xX]{1,2}\s*[\w.-]+\s*:\s*(.+)$', line)
        if m:
            msgs.append((i, m.group(1).strip()))
    if msgs:
        numbered = [re.match(r'(\d+)\.(\d+)\b', t) for _, t in msgs]
        if any(numbered):
            stages = {}
            unnumbered = []
            for i, t in msgs:
                mm = re.match(r'(\d+)\.(\d+)\b', t)
                if not mm:
                    unnumbered.append(i)
                    continue
                stages.setdefault(int(mm.group(1)), []).append((int(mm.group(2)), i))
            for st, seqs in stages.items():
                if len(seqs) > 8:
                    d.add("WARN", "seq-numbering", blk, seqs[0][1],
                          "阶段 %d 有 %d 条消息——单阶段超过 8 条，按业务再分段或拆图"
                          % (st, len(seqs)))
                for (prev, _), (cur, ln) in zip(seqs, seqs[1:]):
                    if cur != prev + 1:
                        d.add("WARN", "seq-numbering", blk, ln,
                              "阶段 %d 的编号不连续（%d.%d → %d.%d）"
                              % (st, st, prev, st, cur))
                        break
            if unnumbered:
                d.add("WARN", "seq-numbering", blk, unnumbered[0],
                      "%d 条消息没有编号——同一张图里编号要统一" % len(unnumbered))
        elif len(msgs) > 12:
            d.add("WARN", "seq-numbering", blk, 0,
                  "有 %d 条消息、只有连续编号——建议按阶段写成 1.1 / 2.1" % len(msgs))

    # 箭头落点：每条消息的两端都必须落在激活条上
    lines = body.split("\n")

    def next_activates(i):
        """消息之后紧邻的 activate（mermaid 允许先写消息再 activate）"""
        out = set()
        for j in range(i + 1, min(i + 4, len(lines))):
            st = lines[j].strip()
            if not st or st.startswith("%%"):
                continue
            mm = re.match(r'^activate\s+([\w.-]+)', st)
            if mm:
                out.add(mm.group(1))
                continue
            break
        return out

    active = set()
    off_bar = []
    for i, line in enumerate(lines):
        st = line.strip()
        m = re.match(r'^activate\s+([\w.-]+)', st)
        if m:
            active.add(m.group(1))
            continue
        m = re.match(r'^deactivate\s+([\w.-]+)', st)
        if m:
            active.discard(m.group(1))
            continue
        m = re.match(r'^([\w.-]+?)\s*-{1,2}[\)>xX]{1,2}\s*([\w.-]+)\s*:\s*(.*)$', st)
        if not m:
            continue
        a, b, text = m.group(1), m.group(2), m.group(3).strip()
        pend = next_activates(i)
        if a not in active and a not in pend:
            off_bar.append((i, "起点 %s" % a, text))
        if b != a and b not in active and b not in pend:
            off_bar.append((i, "终点 %s" % b, text))

    for i, where, text in off_bar[:6]:
        d.add("WARN", "seq-arrow-off-bar", blk, i,
              "消息「%s」的%s不在激活条上——箭头会落在裸生命线上；"
              "给该参与者补 activate/deactivate" % (text[:20], where))
    if len(off_bar) > 6:
        d.add("WARN", "seq-arrow-off-bar", blk, off_bar[6][0],
              "还有 %d 处箭头不在激活条上（略）" % (len(off_bar) - 6))


def check_state(body, kind, d, blk):
    bad = []
    for i, line in enumerate(body.split("\n")):
        m = re.match(r'\s*state\s+"([^"]+)"\s+as\s+(\w+)', line)
        if m:
            lab = m.group(1)
            if "〈" in lab:
                continue                   # 骨架模板里的占位符，跳过
            if not re.search(r'\(\s*\d+\s*\)', lab) or not re.search(r'\)\s*\S', lab):
                bad.append((i, lab))
    if bad:
        eg = "、".join(repr(l) for _, l in bad[:3])
        d.add("WARN", "state-label", blk, bad[0][0],
              "%d 个状态标签不是「中文名(码值) 枚举名」格式（%s%s）——读代码时对不上号"
              % (len(bad), eg, " 等" if len(bad) > 3 else ""))

    lines = body.split("\n")
    i = 0
    while i < len(lines):
        if re.match(r'\s*note\s', lines[i]):
            j = i + 1
            while j < len(lines) and not re.match(r'\s*end note', lines[j]):
                j += 1
            n = len([l for l in lines[i + 1:j] if l.strip()])
            if n > MAX_NOTE_LINES:
                d.add("WARN", "state-note", blk, i,
                      "note 有 %d 行，超过 %d 行——note 只写「看错会出事」的辨析"
                      % (n, MAX_NOTE_LINES))
            i = j
        i += 1


# ---------- Markdown 层检查 ----------

def check_doc(text, d):
    for i, line in enumerate(text.split("\n")):
        st = line.strip()
        if not (st.startswith("**") and st.endswith("**")):
            continue
        if re.match(r'^\*\*图\s*[0-9]', st):
            d.add("ERROR", "titled-numbered", None, i,
                  "图名不编号，直写名称：`**订单创建与确认：人工下单 / xxl-job 自动下单**`")
        elif re.search(r'（\s*[^）]*?(时序图|流程图|架构图|状态机|时序)[^）]*?）\s*\*\*$', st):
            d.add("WARN", "titled-kind", None, i,
                  "图名不写图类型后缀（`（时序图）`），名称本身就说明了它是什么")


def check_three_part(lines, d, spans):
    """图名 → 图 → 说明，之间各留一个空行（图名直写、不编号）。"""
    for idx, sp in enumerate(spans):
        blk = block_label(lines, sp, idx)

        prev = sp["start"] - 1
        while prev >= 0 and not lines[prev].strip():
            prev -= 1
        if prev < 0 or not (lines[prev].strip().startswith("**") and lines[prev].strip().endswith("**")):
            d.add("WARN", "three-part-title", blk, sp["start"],
                  "``` 上一行不是 `**图名**`，图名要直写在这张图的正上方")

        nxt = sp["end"] + 1
        if nxt < len(lines) and lines[nxt].strip():
            d.add("WARN", "three-part-blank", blk, sp["end"],
                  "``` 之后应留一个空行再写说明")
        elif nxt + 1 < len(lines) and not lines[nxt + 1].strip():
            d.add("WARN", "three-part-desc", blk, sp["end"],
                  "图后面缺说明段——说明只讲「图上看不出来的」，2~4 段短句")


# ---------- 自动修复 ----------

def fix_init(body, kind):
    def repl(m):
        init = m.group(0)
        init = re.sub(r'"fontFamily"\s*:\s*"[^"]*"\s*,\s*', "", init)
        init = re.sub(r',\s*"fontFamily"\s*:\s*"[^"]*"', "", init)
        want = FONTSIZE.get(kind)
        if want:
            if re.search(r'"fontSize"\s*:\s*"[^"]+"', init):
                init = re.sub(r'"fontSize"\s*:\s*"[^"]+"', '"fontSize":"%s"' % want, init)
            else:
                init = init.replace('"themeVariables":{', '"themeVariables":{"fontSize":"%s",' % want, 1)
        return init
    return re.sub(r"%%\{init:.*?\}%%", repl, body, count=1, flags=re.S)


def fix_gap_classes(body):
    labels = node_labels(body)
    classes = declared_classes(body)
    missing = [nid for nid, (lab, _) in labels.items()
               if is_blank_label(lab) and "gap" not in classes.get(nid, set())]
    if not missing:
        return body, False
    lines = body.split("\n")
    for i, line in enumerate(lines):
        if re.match(r'\s*class\s+\S+\s+gap\s*$', line):
            indent = line[:len(line) - len(line.lstrip())]
            exist = [x.strip() for x in re.match(r'\s*class\s+(.+?)\s+gap\s*$', line).group(1).split(",")]
            merged = sorted(set(exist) | set(missing), key=lambda s: (len(s), s))
            lines[i] = "%sclass %s gap" % (indent, ",".join(merged))
            return "\n".join(lines), True
    return body, False


def fix_linkstyle(body, neg_words):
    body = fix_gap_classes(body)[0]
    edges = edge_indices(body)
    neg = [e["idx"] for e in edges
           if not e["exempt"] and any(w in e["label"] for w in neg_words)]
    indent = "    "

    # 只摘掉「本工具生成」的两类行：上一轮算出的负向红线和 default 行。
    # 用户自己写的其它 linkStyle（例如给某条成功路径上色）必须原样保留——
    # 自动修复擅自删掉用户的意图，比不修更危险。序号可能因改图漂移，
    # 所以保留时给出提示，让人对一眼。
    default_re = re.compile(r'^\s*linkStyle\s+default\b')
    auto_neg_re = re.compile(r'^\s*linkStyle\s+[\d,\s]+\s+stroke:#C0392B\b')
    custom = 0
    lines = []
    for l in body.split("\n"):
        if default_re.match(l) or auto_neg_re.match(l):
            continue
        if re.match(r'\s*linkStyle\s+[\d,\s]+\s', l):
            custom += 1
        lines.append(l)
    if custom:
        print("提示：保留了 %d 条自定义 linkStyle（序号可能因改图漂移，请核对）"
              % custom, file=sys.stderr)

    # default 要排在用户自定义行之前，否则会把它设的线宽/颜色覆盖掉；
    # 负向红线排最后，保证红色覆盖 default。
    idx = next((i for i, l in enumerate(lines) if re.match(r'\s*linkStyle\s', l)), len(lines))
    lines.insert(idx, "%slinkStyle default stroke-width:1.8px" % indent)
    if neg:
        lines.append("%slinkStyle %s stroke:#C0392B,stroke-width:2.4px"
                     % (indent, ",".join(map(str, neg))))
    return "\n".join(lines)


# ---------- 主流程 ----------

def split_blocks(text):
    """切出 ```mermaid 块，返回 [{kind, body, start, end}]（start/end 为 0 起的行号）。"""
    out = []
    for m in re.finditer(r'^([ \t]*)```mermaid[ \t]*\n(.*?)\n[ \t]*```[ \t]*$', text, re.S | re.M):
        out.append({"kind": "md", "body": m.group(2),
                    "start": text[:m.start()].count("\n"),
                    "end": text[:m.end()].count("\n")})
    return out


def block_label(lines, sp, idx):
    """给报告用的短标签：`#3 **端到端主流程：…**`，比贴一段源码有用。"""
    t = sp["start"] - 1
    while t >= 0 and not lines[t].strip():
        t -= 1
    title = lines[t].strip().strip("*").strip() if t >= 0 else ""
    return "#%d %s" % (idx + 1, title[:26])


def check_text(text, path, neg_words):
    d = Diag(path)
    lines = text.split("\n")
    if path.endswith(".md"):
        d.offset = 0
        check_doc(text, d)
        spans = split_blocks(text)
        if not spans:
            d.add("WARN", "no-mermaid", None, 0, "文件里没有 ```mermaid 代码块")
        check_three_part(lines, d, spans)
    else:
        spans = [{"kind": "mmd", "body": text, "start": 0, "end": len(lines) - 1}]

    for idx, sp in enumerate(spans):
        blk = block_label(lines, sp, idx) if sp["kind"] == "md" else ""
        # 块内行号 + init 行偏移 = 文件行号
        d.offset = sp["start"] + 1
        kind = block_kind(sp["body"])
        check_common(sp["body"], kind, d, blk)
        if kind == "flow":
            check_flow(sp["body"], kind, d, blk, neg_words)
        elif kind == "sequence":
            check_sequence(sp["body"], kind, d, blk)
        elif kind == "state":
            check_state(sp["body"], kind, d, blk)
        elif kind != "er":
            d.add("WARN", "unknown-type", blk, sp["start"],
                  "认不出图类型（应以 flowchart / sequenceDiagram / stateDiagram-v2 开头）")

    # 图例不再是必需项：颜色 / 线型的含义写在正文，图下不加说明。
    return d


def apply_fixes(text, path, neg_words):
    if path.endswith(".md"):
        def repl(m):
            body = m.group(2)
            kind = block_kind(body)
            body = fix_init(body, kind)
            if kind == "flow":
                body = fix_linkstyle(body, neg_words)
            return m.group(1) + "```mermaid\n" + body + "\n```"
        return re.sub(r'^([ \t]*)```mermaid[ \t]*\n(.*?)\n[ \t]*```[ \t]*$',
                      repl, text, flags=re.S | re.M)
    kind = block_kind(text)
    text = fix_init(text, kind)
    if kind == "flow":
        text = fix_linkstyle(text, neg_words)
    return text


def main():
    ap = argparse.ArgumentParser(description="绘图标准静态自查")
    ap.add_argument("file")
    ap.add_argument("--fix", action="store_true", help="修可自动修的部分并写回")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--strict", action="store_true",
                    help="WARN 也算不通过（定稿验收用；CI 里加这个参数）")
    ap.add_argument("--neg-words", default=",".join(DEFAULT_NEG_WORDS),
                    help="判定负向箭头的关键词，逗号分隔")
    args = ap.parse_args()

    neg_words = tuple(w for w in args.neg_words.split(",") if w)
    try:
        with open(args.file, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("读不到文件：%s" % e, file=sys.stderr)
        return 2

    if args.fix:
        fixed = apply_fixes(text, args.file, neg_words)
        if fixed != text:
            with open(args.file, "w", encoding="utf-8") as f:
                f.write(fixed)
            text = fixed
            print("已修复并写回 %s" % args.file)

    d = check_text(text, args.file, neg_words)

    if args.json:
        print(json.dumps({"file": args.file, "strict": args.strict,
                          "ok": (not d.items) if args.strict else d.ok(),
                          "items": d.items},
                         ensure_ascii=False, indent=2))
    else:
        if not d.items:
            print("%s：全部通过" % args.file)
        else:
            for it in sorted(d.items, key=lambda x: (x["line"] or 0)):
                loc = "%s:%d" % (args.file, (it["line"] or 0) + 1)
                blk = " [%s]" % it["block"] if it["block"] else ""
                print("%-5s %s%s  %s" % (it["level"], loc, blk, it["message"]))
            n_err = sum(1 for i in d.items if i["level"] == "ERROR")
            n_warn = sum(1 for i in d.items if i["level"] == "WARN")
            print("\n%d 个 ERROR，%d 个 WARN" % (n_err, n_warn))
    return 0 if (not d.items if args.strict else d.ok()) else 1


if __name__ == "__main__":
    sys.exit(main())
