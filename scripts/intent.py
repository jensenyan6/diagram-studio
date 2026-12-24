"""Resolve explicit diagram requests without treating format as diagram type."""
import re
import unicodedata

MERMAID_ALIASES = ("美人鱼图", "默梅德", "马瑞", "马么瑞", "马咩瑞")
MERMAID = r"(?<![a-z])mermaid(?![a-z])|" + "|".join(map(re.escape, MERMAID_ALIASES))
MONOCHROME = r"不(?:要|需要)?(?:配色|上色|着色|填色)|无配色|黑白(?:线稿)?|灰度(?:线稿|风格|配色|图像|图)|(?:用|使用|输出)灰度(?=\s*(?:[，,。；;]|$))|单色线稿"
HAND = r"手绘|白板(?:风|图)?|草图(?:风|版|式)?"
PNG = r"(?<![a-z])png(?![a-z])"
MERMAID_TO_IMAGE = (
    rf"(?:把|将)?\s*(?:{MERMAID})\s*(?:代码块|代码|源码|[\w-]{{0,12}}图)?\s*"
    rf"(?:绘制成|画成|转成|转换成|转为|导出为|渲染成|渲染为|输出为|生成)\s*(?:{PNG}|图片|图像)"
)
STANDARD = r"标准(?:线稿|版|的?图|(?=(?:功能|业务|应用|技术|数据|部署)?(?:架构|流程|泳道|时序)))"
SEMANTIC_THEME = r"宽松白底(?:架构)?风格|彩色虚线分区|语义化运行架构风格|semantic[- ]runtime"
SEMANTIC_COMPONENTS = r"语义化组件(?:图形|库)?|特殊组件轮廓|核心组件使用不同形状|公共语义化组件(?:图形|库)?"
NEGATED = re.compile(
    r"(?:不要|不使用|不用|不需要|无需|不是|不画|不出|(?<!分)别|拒绝|取消|禁止)"
    r"(?:\s*(?:绘制|画|生成|输出|使用|用|采用|转成|做成|出|任何|成|的|为))*[\s「『“‘`]*$"
)
CLAUSE = re.compile(r"[，,。；;！？\n]+")
REQUESTS = re.compile(r"[，,。；;！？\n]+|以及|另外|(?:另|再)(?=(?:出|画|生成|给))|[和与](?!回滚泳道|下线|补偿图)")
REFERENCE = re.compile(r"(?:现有|已有|原有|旧的|原来的|已经有|参考|保留|沿用)")
KEEP = re.compile(r"保留|沿用|保持|不动|不改|参考")
SHARED = re.compile(r"都(?:要|用|画|出)?|一律|统一|全部|均(?:用|以)?")
GANTT = r"甘特(?:图)?|(?<![a-z])gantt(?: chart)?(?![a-z])"
GANTT_DATE = r"按(?:日(?:期|历)?|天)|日粒度|日版|日期版|(?<=按周)[和与、/]日期|daily"
GANTT_WEEK = r"按周|周粒度|周版|weekly"
ENGLISH = {
    "sequence": "sequence diagram", "state-machine": "state machine(?: diagram)?|state diagram",
    "flow-layout": "flowchart|flow chart", "swimlane": "swimlane(?: diagram)?",
    "system-context": "system context diagram", "architecture-deploy": "deployment diagram",
    "architecture-business": "business architecture", "architecture-functional": "functional architecture",
    "architecture-application": "application architecture", "architecture-tech": "technical architecture",
    "architecture-data": "data architecture", "architecture-runtime": "global runtime architecture(?: diagram)?|runtime architecture(?: overview| diagram)?",
    "use-case": "use case diagram",
    "service-interaction": "(?:system|service) interaction diagram", "business-interaction": "business interaction diagram",
    "functional-tree": "functional tree", "change-impact": "change impact diagram",
}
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
    ("architecture-runtime", r"(?:全局|整体|完整|系统全局|全生命周期)运行(?:流程)?(?:架构|机制)(?:全景)?(?:图)?|运行时架构全景(?:图)?|框架运行全景(?:图)?|全局组件运行交互(?:图)?|(?<!部署)(?<!拓扑)运行架构(?:全景)?(?:图)?"),
    ("swimlane", r"泳道(?:图)?|跨角色(?:流程|交接)"),
    ("sequence", r"时序(?:图)?|顺序图|调用时序"),
    ("state-machine", r"状态机(?:图)?|状态(?:转换|迁移)图|状态图"),
    ("flow-layout", r"(?:数据一致性[与和]|一致性[与和]?|退款|数据)?补偿图|方案(?:选型|适用边界)决策树"),
    ("flow-sequence", r"(?:顺序|线性|单线)流程(?:图)?"),
)

TYPES = tuple((key, pattern + (rf"|(?<![a-z])(?:{ENGLISH[key]})(?![a-z])" if key in ENGLISH else ""))
              for key, pattern in TYPES)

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


# Match full names before stripping modifiers so no generic suffix survives.
NON_TARGET = re.compile(
    r"(?:不要|不用|无需|不需要|(?<!分)别|不要再|不|禁止)\s*(?:绘制|生成|画|出|做|使用)?\s*" + REFERENCE_TYPE
    + r"(?:\s*(?:和|与|、|以及)\s*" + REFERENCE_TYPE + r")*"
    + "|" + REFERENCE_TYPE + r"\s*(?:仅供参考|只供参考|不用画|不需要(?=\s*[,。;!?]|\s*$)|(?:不(?:要|用|必|需要)?|别|无需)(?:再)?(?:改动|修改|改|动|调整)(?!为|成)|保持不变)"
    + "|" + REFERENCE_TYPE + r"\s*(?:改成|改为|换成|改画成|转换成|转换为|转成|转为|画成)\s*"
    + r"(?=(?:(?:一张|一个|手绘|标准|mermaid|png)\s*)*" + REFERENCE_TYPE + ")"
)
NO_DRAW = re.compile(r"不画图|(?:不要|不用|无需|不需要|暂不|先别|(?<!分)别)(?:再)?(?:绘图|画图|出图|配图)|仅讨论|只讨论|只用文字|只要文字")


def target_text(request):
    text = STYLE_REFERENCE.sub("", unicodedata.normalize("NFKC", request).casefold())
    text = NAMED_REFERENCE.sub("", text)
    text = re.sub(r"(" + REFERENCE_TYPE + r")\s*(?:替换|取代)(?:原来的?|原有的?|之前的?|已有的?|旧的?)?\s*" + REFERENCE_TYPE, r"\1", text)
    text = NON_TARGET.sub("", text)
    text = re.sub(r"业务流程(?=[和与、](?:一张)?" + REFERENCE_TYPE + ")", "业务流程图", text)
    return text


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
    ("business-interaction", r"部门|岗位|供应商|商家", r"协作关系|交接哪些单据|交换哪些单据|业务往来"),
    ("service-interaction", r"服务|系统", r"发布.*订阅|生产者.*消费者|同步调用.*异步"),
    ("release-swimlane", r"灰度|发布", r"谁.*回滚|回滚.*谁|谁.*放行.*谁.*验收"),
    ("functional-tree", r"模块|菜单", r"功能点.*树|逐级拆到功能点"),
    ("mind-map", r"中心主题|中心词", r"左右展开|发散.*分支"),
    ("use-case", r"参与者|角色", r"能做哪些操作|各自能做什么"),
    ("system-context", r"系统|平台", r"边界在哪里|外部参与者|边界内外"),
    ("architecture-business", r"业务域", r"业务能力|能力归属"),
    ("architecture-functional", r"功能", r"子功能|功能层次"),
    ("service-interaction", r"系统之间|系统间|跨系统", r"怎样调用|交换数据|谁调用谁"),
    ("sequence", r"参与者|调用方", r"先后顺序|调用顺序"),
    ("swimlane", r"角色|部门", r"各自负责|分别承担|责任交接"),
    ("state-machine", r"状态", r"流转|什么条件下.*变化|触发.*迁移"),
    ("entity-relationship", r"数据表|实体之间", r"基数|实体关系|主外键"),
    ("architecture-data", r"数据模型|字段归属", r"升级前后|迁移前后"),
    ("architecture-deploy", r"部署|实例", r"故障后.*接管|故障切换"),
    ("flow-layout", r"驳回|退回|退补", r"重新提交|再次提交|再提交|补齐后重提"),
    ("flow-layout", r"不一致|未知结果", r"补偿|查证.*重试"),
    ("architecture-tech", r"技术方案|备选方案", r"哪些场景适合|适用范围"),
    ("wbs", r"项目|工作包", r"交付哪些工作成果|按交付物分解"),
    ("gantt-week", r"项目|工作包", r"何时开始.*何时完成|开始日期.*结束日期"),
    ("dependency-network", r"任务", r"依赖其他任务|依赖哪些任务"),
    ("incident-timeline", r"故障", r"发现.*处置.*恢复"),
    ("research-roadmap", r"技术调研|技术预研", r"验证哪些假设|验证哪些猜想"),

    ("incident-timeline", r"复盘|事故回顾|事后还原", r"时间点|先后经过|几点|\d{1,2}:\d{2}"),
    ("migration-cutover", r"切流|切换主写|双写|镜像核对", r"关停旧|关闭旧|下线旧|旧(?:库|服务|入口|通道)下线"),
    ("sequence", r"请求|消息|服务调用", r"调用先后|调用顺序|先发给谁|谁先请求|谁先响应"),
    ("architecture-deploy", r"可用区|机房|故障域", r"接管流量|流量切到|摘除实例|部署在哪"),
    ("architecture-runtime", r"运行机制|生命周期|调度器|执行引擎|内核|运行时", r"初始化.*执行|接收.*处理.*释放|全生命周期|运行全景|组件协作"),
    ("research-framework", r"假设|研究问题", r"(?:方法|证据|实验).*逐项对应|分别用什么方法|如何取证"),
    ("story-map", r"用户旅程|用户活动|从注册到|从邀请到", r"首版|版本切片|分几版"),
    ("dependency-network", r"任务|工作包", r"哪些.*并行|哪些.*阻塞|前置依赖"),
    ("swimlane", r"谁负责|谁执行|谁处理", r"谁接手|谁复验|交给谁"),
    ("research-roadmap", r"并行实验|分别验证|分别做实验", r"共同基线|同一批.*比较|汇合验证"),
)


def templates_for(text, infer=False):
    text = NAMED_REFERENCE.sub("", text)
    templates = [name for name, pattern in TYPES if requested(text, pattern)]
    for specific, general in (("functional-tree", "architecture-functional"), ("release-swimlane", "swimlane"), ("architecture-deploy", "architecture-runtime")):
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
        matches = list(dict.fromkeys(name for name, subject, relation in SCENE_CUES
                   if requested(text, subject) and requested(text, relation)
                   and not re.search(dict(TYPES).get(name, GANTT), text, re.I)))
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


VARIANTS = {
    "service-interaction-complex": "service-interaction",
    "business-interaction-hub": "business-interaction",
    "business-interaction-returns": "business-interaction",
    "business-interaction-settlement": "business-interaction",
    "business-interaction-fulfillment": "business-interaction",
    "incident-timeline-order": "incident-timeline",
}


def template_kind(template, request=""):
    template = VARIANTS.get(template, template)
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
    text = target_text(request)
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


def resolve(request="", style=None, output_format=None, *, monochrome=False, border=None):
    plan = _resolve(request, style, output_format, monochrome=monochrome)
    names = plan["templates"]
    overrides = {}
    if border is None:
        for part in REQUESTS.split(target_text(request)):
            if re.search(r"(?:不要|不加|无|取消|移除|去掉|不需要|去除).{0,6}(?:外框|边框)|without (?:a )?border", part, re.I):
                enabled = False
            elif re.search(r"(?:有|带|加|显示|保留|需要|绘制|使用)上?(?:个|一圈|一个)?(?:图片|画布|整图|最外层|装饰性?)*(?:外框|边框)|with (?:a )?border", part, re.I):
                enabled = True
            else:
                continue
            targets = set(templates_for(part)).intersection(names) if len(names)>1 else set()
            if targets and not SHARED.search(part):
                overrides.update(dict.fromkeys(targets, enabled))
            else:
                border = enabled
    if overrides and not plan.get("diagrams") and len({overrides.get(n, bool(border)) for n in names})>1:
        base = {k:v for k,v in plan.items() if k!="templates"}
        plan = {"templates":names, "format":None, "style":None,
                "diagrams":[dict(base, template=n) for n in names]}
    for item in plan.get("diagrams") or [plan]:
        if item.get("format") == "png" and overrides.get(item.get("template") or next(iter(names), None), border):
            item["border"] = True
    raw_target = target_text(request)
    if requested(raw_target, SEMANTIC_THEME, ignore_references=True):
        plan["theme"] = "semantic-runtime"
    if requested(raw_target, SEMANTIC_COMPONENTS, ignore_references=True):
        plan["semantic_components"] = True
    return plan


def _resolve(request="", style=None, output_format=None, *, monochrome=False):
    text = target_text(request)
    if NO_DRAW.search(text) or (not text.strip(" 请,。;!?") and NON_TARGET.search(request.casefold())):
        return {"format": None, "style": None, "templates": [], "skip": True}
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
        if not diagram_parts:
            names = [name for name in names if not (name in dict(TYPES) and re.search(dict(TYPES)[name], request, re.I))]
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
