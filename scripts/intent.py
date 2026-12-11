"""Resolve explicit diagram requests without treating format as diagram type."""
import re
import unicodedata

MERMAID_ALIASES = ("美人鱼图", "默梅德", "马瑞", "马么瑞", "马咩瑞")
MERMAID = r"(?<![a-z])mermaid(?![a-z])|" + "|".join(map(re.escape, MERMAID_ALIASES))
MONOCHROME = r"不(?:要)?(?:配色|上色|着色|填色)|无配色|黑白(?:线稿)?|灰度(?:线稿|风格|配色|图像|图)|(?:用|使用|输出)灰度(?=\s*(?:[，,。；;]|$))|单色线稿"
HAND = r"手绘|白板(?:风|图)?|草图(?:风|版|式)?"
PNG = r"(?<![a-z])png(?![a-z])"
MERMAID_TO_IMAGE = (
    rf"(?:把|将)?\s*(?:{MERMAID})\s*(?:代码块|代码|源码|[\w-]{{0,12}}图)?\s*"
    rf"(?:绘制成|画成|转成|转换成|转为|导出为|渲染成|渲染为|输出为|生成)\s*(?:{PNG}|图片|图像)"
)
STANDARD = r"标准(?:线稿|版|的?图|(?=(?:功能|业务|应用|技术|数据|部署)?(?:架构|流程|泳道|时序)))"
NEGATED = re.compile(
    r"(?:不要|不使用|不用|不需要|无需|不是|不画|不出|别|拒绝|取消|禁止)"
    r"(?:\s*(?:绘制|画|生成|输出|使用|用|采用|转成|做成|出|任何|成|的|为))*[\s「『“‘`]*$"
)
CLAUSE = re.compile(r"[，,。；;！？\n]+")
REQUESTS = re.compile(r"[，,。；;！？\n]+|以及|另外|(?:另|再)(?=(?:出|画|生成|给))|[和与](?!回滚泳道|下线|补偿图)")
REFERENCE = re.compile(r"(?:现有|已有|原有|旧的|原来的|已经有|参考|保留|沿用)")
KEEP = re.compile(r"保留|沿用|保持|不动|不改|参考")
SHARED = re.compile(r"都(?:要|用|画|出)?|一律|统一|全部|均(?:用|以)?")
GANTT = r"甘特(?:图)?|\bgantt\b"
GANTT_DATE = r"按(?:日(?:期|历)?|天)|日粒度|日版|日期版"
GANTT_WEEK = r"按周|周粒度|周版"
TYPES = (
    ("story-map", r"用户故事地图|故事地图|story\s*map"),
    ("incident-timeline", r"(?:故障|事故|事件|复盘)(?:事件)?(?:时间线|时间轴)|incident[ -]*timeline"),
    ("mind-map", r"思维导图|脑图|mind[ -]*map|xmind"),
    ("dependency-network", r"(?:任务|工作包|项目)?依赖网络图|任务依赖图|dependency[ -]*network"),
    ("migration-cutover", r"迁移(?:[与和及/、])?下线(?:图|视图)?|迁移切换图|切换与下线图"),
    ("research-roadmap", r"(?:技术(?:预研)?|课题|预研)(?:技术)?路线图|research[ -]*roadmap"),
    ("research-framework", r"(?:研究设计|研究|预研)框架图|research[ -]*framework"),
    ("wbs", r"(?<![a-z])wbs(?![a-z])(?:图)?|工作分解结构(?:图)?|项目工作分解图"),
    ("functional-tree", r"树[形状](?:的)?(?:系统)?功能(?:结构|分解)(?:图)?|(?:系统)?功能(?:结构|分解)树"),
    ("release-swimlane", r"(?:发布|上线)(?:[与和及/、])?回滚泳道(?:图)?"),
    ("use-case", r"用例图|用例视图|用户场景图|需求场景图|场景用例图"),
    ("system-context", r"系统上下文(?:架构)?图|系统边界图|上下文图|c4\s*(?:l1|context)"),
    ("change-impact", r"变更影响(?:范围)?图|改动影响图|变更波及图|影响链路图"),
    ("service-interaction", r"(?:服务(?:调用|交互)|系统(?:间)?交互)(?:架构)?图"),
    ("business-interaction", r"业务交互(?:架构)?图|(?<!服务)(?<!系统)(?<!系统间)交互架构图"),
    ("architecture-functional", r"系统功能结构(?:图)?|功能(?:架构|分解|结构)图"),
    ("architecture-business", r"业务架构(?:图)?"),
    ("architecture-application", r"应用架构(?:图)?"),
    ("architecture-tech", r"方案适用边界(?:矩阵|图)|方案(?:选型|边界)矩阵|技术(?:分层)?架构(?:图)?"),
    ("entity-relationship", r"数据库(?:表)?关系(?:图)?|数据表关系图|表关系图|实体关系图|(?:er|e-r)\s*(?:图|d\b|diagram\b)"),
    ("architecture-data", r"(?:数据模型|权限模型)演进图|数据架构(?:图)?"),
    ("architecture-deploy", r"(?:运行时)?部署(?:架构|拓扑|图)(?:图)?|运行时拓扑图"),
    ("swimlane", r"泳道(?:图)?|跨角色(?:流程|交接)"),
    ("sequence", r"时序(?:图)?|顺序图|调用时序"),
    ("state-machine", r"状态机(?:图)?|状态转换图"),
    ("flow-layout", r"(?:数据一致性[与和]|一致性[与和]?|退款|数据)?补偿图|方案(?:选型|适用边界)决策树"),
    ("flow-sequence", r"(?:顺序|线性|单线)流程(?:图)?"),
)

# Remove only the named reference; a request to draw another diagram can follow
# in the same clause. Keep unqualified names and explicit redraws routable.
REFERENCE_TYPE = "(?:" + "|".join(pattern for _, pattern in TYPES) + "|" + GANTT + "|架构图|流程图)"
NAMED_REFERENCE = re.compile(
    r"(?:仅供参考的|(?:参考|参照)(?:已有|现有|原有|附录中)(?:的)?)\s*" + REFERENCE_TYPE,
    re.I,
)
STYLE_REFERENCE = re.compile(
    r"(?:参考|参照|沿用|借用)(?:一下)?\s*(?:这张|那张|一张|已有的?|现有的?)?\s*"
    + REFERENCE_TYPE + r"(?:的)?(?:配色|色调|样式|风格|布局|颜色)",
    re.I,
)


def requested(text, pattern, *, ignore_references=False):
    for clause in CLAUSE.split(text):
        for match in re.finditer(pattern, clause, re.I):
            before, after = clause[:match.start()], clause[match.end():]
            if NEGATED.search(before):
                continue
            if ignore_references and REFERENCE.search(before) and KEEP.search(clause):
                continue
            if ignore_references and re.match(r"\s*(?:原样)?(?:保留|不动|不改)", after):
                continue
            return True
    return False


# Paired cues describe the relationship the reader wants to see. Ambiguous
# requests stay open for the skill to interpret with the conversation.
SCENE_CUES = (
    ("incident-timeline", r"复盘|事故回顾|事后还原", r"时间点|先后经过|几点|\d{1,2}:\d{2}"),
    ("migration-cutover", r"切流|切换主写|双写|镜像核对", r"关停旧|关闭旧|下线旧|旧(?:库|服务|入口|通道)下线"),
    ("sequence", r"请求|消息|服务调用", r"调用先后|调用顺序|先发给谁|谁先请求|谁先响应"),
    ("architecture-deploy", r"可用区|机房|故障域", r"接管流量|流量切到|摘除实例|部署在哪"),
    ("research-framework", r"假设|研究问题", r"(?:方法|证据|实验).*逐项对应|分别用什么方法|如何取证"),
    ("story-map", r"用户旅程|用户活动|从注册到|从邀请到", r"首版|版本切片|分几版"),
    ("dependency-network", r"任务|工作包", r"哪些.*并行|哪些.*阻塞|前置依赖"),
    ("swimlane", r"谁负责|谁执行|谁处理", r"谁接手|谁复验|交给谁"),
    ("research-roadmap", r"并行实验|分别验证|分别做实验", r"共同基线|同一批.*比较|汇合验证"),
)


def templates_for(text, infer=False):
    text = NAMED_REFERENCE.sub("", text)
    templates = [name for name, pattern in TYPES if requested(text, pattern)]
    for specific, general in (("functional-tree", "architecture-functional"), ("release-swimlane", "swimlane")):
        if specific in templates and general in templates:
            templates.remove(general)
    if requested(text, GANTT):
        daily = requested(text, GANTT_DATE)
        if not daily or requested(text, GANTT_WEEK):
            templates.append("gantt-week")
        if daily:
            templates.append("gantt-date")
    if not {"entity-relationship", "system-context", "change-impact", "use-case"}.intersection(templates) and not any(
            name.startswith("architecture-") for name in templates):
        if requested(text, r"分层(?:架构)?图"):
            templates.append("layered-architecture")
        elif requested(text, r"(?<!交互)(?<!调用)架构图"):
            templates.append("architecture-application")
    if "flow-sequence" in templates and requested(text, r"分支|判定|多条回退"):
        templates[templates.index("flow-sequence")] = "flow-layout"
    if not set(templates) & {"flow-sequence", "flow-layout", "swimlane", "release-swimlane"} and requested(text, r"流程图"):
        templates.append("flow-layout")
    if infer and not templates:
        matches = [name for name, subject, relation in SCENE_CUES
                   if requested(text, subject) and requested(text, relation)
                   and not re.search(dict(TYPES)[name], text, re.I)]
        # Actual clocked incident events also identify a timeline without a chart name.
        if ("incident-timeline" not in matches and requested(text, r"昨晚|昨天|今早|刚才|事发时")
                and not re.search(dict(TYPES)["incident-timeline"], text, re.I)
                and not re.search(r"计划|预计|演练安排", text)
                and len(re.findall(r"(?<!\d)\d{1,2}:\d{2}\s*(?:告警|报警|切回|回滚|恢复|止损)", text)) >= 2):
            matches.append("incident-timeline")
        if len(matches) == 1:
            templates.extend(matches)
        elif not matches:
            if requested(text, r"(?:业务|售后|退款|审批)流程|判定分支|异常回退"):
                templates.append("flow-layout")
            elif requested(text, r"服务(?:调用|交互)|系统(?:间)?交互"):
                templates.append("service-interaction")
            elif requested(text, r"业务交互"):
                templates.append("business-interaction")
    return templates


def output_for(text, style=None, output_format=None):
    if output_format is None and requested(text, MERMAID_TO_IMAGE, ignore_references=True):
        output_format = "png"
    formats = [name for name, pattern in (("png", PNG), ("mermaid", MERMAID))
               if requested(text, pattern, ignore_references=True)]
    if not output_format and len(formats) > 1:
        raise ValueError("本图包含 PNG 和 Mermaid，请分别出图或指定 --format")
    output_format = output_format or next(iter(formats), "png")
    if output_format != "png":
        return "mermaid", None
    styles = [name for name, pattern in (("standard", STANDARD), ("hand", HAND))
              if requested(text, pattern, ignore_references=True)]
    if not style and len(styles) > 1:
        raise ValueError("本图包含标准和手绘两种风格，请分别出图或指定 --style")
    return "png", style or next(iter(styles), "standard")


def template_kind(template, request=""):
    if template == "architecture-application" and request and not requested(request, dict(TYPES)[template]):
        return "architecture"
    if template.startswith("architecture-"):
        return template[len("architecture-"):]
    if template in {"flow-layout", "flow-sequence"}:
        return "flow"
    return "state" if template == "state-machine" else template


def is_multiple_request(request, plan):
    if "diagrams" in plan or len(plan["templates"]) > 1:
        return True
    text = STYLE_REFERENCE.sub("", unicodedata.normalize("NFKC", request).casefold())
    count = r"(?:[2-9]|[1-9]\d+|[两二三四五六七八九十多]+)"
    drawing = r"[张幅]\s*[^，,。；;！!？?\n和与]{0,16}?图(?!片|像)"
    if requested(text, count + r"\s*" + drawing, ignore_references=True):
        return True
    single = r"(?:一|1)\s*" + drawing
    if sum(requested(part, single, ignore_references=True) for part in REQUESTS.split(text)) > 1:
        return True
    another = r"(?:另外|另|再)(?:画|绘制|生成|给|出)"
    return any(templates_for(text[:match.start()]) and templates_for(text[match.end():])
               for match in re.finditer(another, text))


def resolve(request="", style=None, output_format=None, *, monochrome=False):
    text = STYLE_REFERENCE.sub("", unicodedata.normalize("NFKC", request).casefold())
    service_terms = r"(?<![a-z0-9])(?:mq|api|rabbitmq|kafka)(?![a-z0-9])|接口|回调|消息队列|消息总线|中间件|网关|服务调用"
    technical_interaction = requested(text, service_terms, ignore_references=True)
    parts = [(part, templates_for(part)) for part in REQUESTS.split(text) if part.strip()]
    gantt_parts = [names for _, names in parts if {"gantt-week", "gantt-date"}.intersection(names)]
    if len(gantt_parts) == 1:
        daily = requested(text, GANTT_DATE)
        names = gantt_parts[0]
        names[:] = [name for name in names if name not in {"gantt-week", "gantt-date"}]
        if not daily or requested(text, GANTT_WEEK):
            names.append("gantt-week")
        if daily:
            names.append("gantt-date")
    has_service = any("service-interaction" in names for _, names in parts)
    diagram_parts = []
    for part, names in parts:
        if "business-interaction" in names and not requested(part, r"业务交互(?:架构)?图"):
            if "service-interaction" in names:
                names.remove("business-interaction")
            elif requested(part, service_terms) or (technical_interaction and not has_service):
                names[names.index("business-interaction")] = "service-interaction"
        if names:
            diagram_parts.append((part, names))
    if len(diagram_parts) <= 1:
        fmt, skin = output_for(text, style, output_format)
        names = diagram_parts[0][1] if diagram_parts else templates_for(text, infer=True)
        if (set(names) == {"entity-relationship", "architecture-data"}
                and requested(text, r"(?:用|以|按)\s*(?:er\s*图|实体关系图)\s*(?:来|绘制|画|表示|展示)*\s*(?:数据模型|权限模型)演进图")
                and not requested(text, r"数据架构图")):
            names = ["entity-relationship"]
        if (names == ["architecture-tech"] and requested(text, r"方案适用边界图")
                and requested(text, r"决策树|条件树")):
            names = ["flow-layout"]
        if names == ["flow-sequence"] and requested(text, r"分支|判定|多条回退"):
            names = ["flow-layout"]
        plan = {"format": fmt, "style": skin, "templates": names}
        if fmt == "png" and (monochrome or requested(text, MONOCHROME, ignore_references=True)):
            plan["monochrome"] = True
        return plan

    # Format-only clauses can set a default for multiple diagrams. Local wording wins.
    defaults = "，".join(part for part, names in parts if not names or SHARED.search(part))
    leading_mermaid = bool(re.match(
        rf"^\s*(?:请\s*)?(?:(?:用|使用|以)\s*)?(?:{MERMAID})\s*(?:来\s*)?(?:画|绘制|生成|输出)", text,
    ))
    diagrams = []
    for part, names in diagram_parts:
        local_format = output_format
        if not local_format and not requested(part, f"{PNG}|{MERMAID}", ignore_references=True):
            if leading_mermaid and not requested(part, f"{STANDARD}|{HAND}", ignore_references=True):
                local_format = "mermaid"
            else:
                local_format, _ = output_for(defaults, style, None)
        local_style = style
        if not local_style and not requested(part, f"{STANDARD}|{HAND}", ignore_references=True):
            _, local_style = output_for(defaults, None, "png")
        fmt, skin = output_for(part, local_style, local_format)
        for name in names:
            plan = {"template": name, "format": fmt, "style": skin}
            if fmt == "png" and (monochrome or requested(part + "，" + defaults, MONOCHROME, ignore_references=True)):
                plan["monochrome"] = True
            if plan not in diagrams:
                diagrams.append(plan)

    # A later clause can set monochrome for a diagram named earlier in the request.
    mono_keys = {(p["template"], p["format"], p["style"]) for p in diagrams if p.get("monochrome")}
    unique = {}
    for plan in diagrams:
        key = (plan["template"], plan["format"], plan["style"])
        if key in mono_keys:
            plan["monochrome"] = True
        unique[key] = plan
    diagrams = list(unique.values())
    names = list(dict.fromkeys(plan["template"] for plan in diagrams))
    modes = {(p["format"], p["style"], p.get("monochrome", False)) for p in diagrams}
    if len(modes) == 1:
        fmt, skin, mono = next(iter(modes))
        return {"format": fmt, "style": skin, "templates": names, **({"monochrome": True} if mono else {})}
    return {"format": None, "style": None, "templates": names, "diagrams": diagrams}
