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
    "architecture-data": "data architecture", "architecture-runtime": "(?:full|complete)[ -]life[ -]?cycle architecture|global runtime architecture(?: diagram)?|runtime architecture(?: overview| diagram)?",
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
    ("architecture-runtime", r"(?:全|完整的?)生命周期(?:视图|架构图?)|(?:全局|整体|完整|系统全局|全生命周期)运行(?:流程)?(?:架构|机制)(?:全景)?(?:图)?|运行时架构全景(?:图)?|框架运行全景(?:图)?|运行机制图|全局组件运行交互(?:图)?|(?<!部署)(?<!拓扑)运行(?:时)?架构(?:全景)?(?:图)?"),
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
REFERENCE_TYPE = r"(?:(?:(?:ai\s*)?agent|智能体|通用|harness)\s*(?:的)?\s*(?:全局)?运行(?:时)?架构图?|" + "|".join(pattern for _, pattern in TYPES) + "|" + GANTT + "|架构图|流程图)"
NAMED_REFERENCE = re.compile(
    r"(?:仅供参考的|(?:参考|参照)(?:已有|现有|原有|附录中)(?:的)?)\s*" + REFERENCE_TYPE,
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
NO_DRAW = re.compile(r"(?:(?:暂时|先|现在|暂)?(?:不|不要|不用|无需|不需要|先别|(?<!分)别)(?:再)?"
                     r"(?:绘图|画图|出图|配图)(?!例|标|名|注|框|题|中|片)|"
                     r"(?:先|暂时|暂|现在)(?:不|别)(?:画|绘制|生成|出)(?=$|[\s,。;!?])|"
                     r"(?:仅|只)(?:讨论|聊聊|分析)|只用文字|只要文字)")


# A reference can occur before or after the object. Strip only the
# qualified diagram phrase, preserving the actual request and its modifiers.
REFERENCE_SUFFIX = re.compile(
    REFERENCE_TYPE + r"\s*(?:(?:仅|只)?(?:用作|用于|作为|作|供|用来)(?:配色|布局|样式|风格|颜色)?参考|"
    r"(?:里|中)的(?=.{0,16}(?:单据|职责|关系|节点|组件|数据|参与者)))")
EXCLUDED_VIEW = re.compile(
    r"(?:不要|不需要|不用|无需|不|(?<!分)别|省略|去掉|禁止)\s*(?:画|绘制|展示|显示|体现|包含|标注)?"
    r"(?:内部|外部|详细|具体|已有|原有|原来的|其他|任何|的|\s)*" + REFERENCE_TYPE)
STYLE_SOURCE = re.compile(
    r"(?:参考|参照|沿用|借用|套用|借鉴|使用|按照|按|用|以)\s*"
    r"(?:一下)?\s*(?:(?:我|你|我们)?(?:这张|那张|一张|已有|现有|原来|之前|原版|上次|上一张)(?:画的|的)?\s*)?"
    r"(?:(?:ai )?agent|智能体|通用|harness)?\s*" + REFERENCE_TYPE +
    r"(?:的)?(?:配色|色调|样式|风格|布局|颜色)")
EN_REFERENCE = re.compile(r"(?:using|like|match|following|in)\s+(?:the )?(?:style|colors?|layout) of (?:the )?"
                          + REFERENCE_TYPE)


def target_text(request):
    text = unicodedata.normalize("NFKC", request).casefold()
    text = STYLE_SOURCE.sub("", text)
    text = EN_REFERENCE.sub("", text)
    text = REFERENCE_SUFFIX.sub("", text)
    text = NAMED_REFERENCE.sub("", text)
    text = re.sub(r"(" + REFERENCE_TYPE + r")\s*(?:替换|取代)(?:原来的?|原有的?|之前的?|已有的?|旧的?)?\s*" + REFERENCE_TYPE, r"\1", text)
    text = NON_TARGET.sub("", text)
    text = EXCLUDED_VIEW.sub("", text)
    text = re.sub(r"业务流程(?=[和与、](?:一张)?" + REFERENCE_TYPE + ")", "业务流程图", text)
    if (re.search(r"(?:系统)?功能(?:结构|分解)图", text)
            and requested(text, r"树形|树状|按树|展开成树")):
        text = re.sub(r"(?:系统)?功能(?:结构|分解)图", "功能结构树", text)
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


BROKER = r"(?<![a-z0-9])(?:mq|rocketmq|rabbitmq|kafka)(?![a-z0-9])|消息队列|消息总线"
KNOWLEDGE_ASSISTANT = r"知识助手|知识问答|knowledge assistant"


def knowledge_interaction(text):
    """Identify both resources even when their calls appear in separate clauses."""
    return (requested(text, KNOWLEDGE_ASSISTANT + r"|客服助手|售后助手", ignore_references=True)
            and requested(text, r"检索|查询.*知识库|读取.*条款", ignore_references=True)
            and requested(text, r"调用.*模型|请求.*推理", ignore_references=True))


# Paired cues describe the relationship the reader wants to see. Ambiguous
# requests stay open for the skill to interpret with the conversation.
SCENE_CUES = (
    ("business-interaction", r"部门|岗位|供应商|商家", r"协作关系|交接哪些单据|交换哪些单据|业务往来"),
    ("service-interaction", BROKER, r"发布.*事件|投递.*消息|下发.*指令|订阅.*主题|交互图"),
    ("service-interaction", r"服务|系统", r"发布.*订阅|生产者.*消费者|同步调用.*异步"),
    ("release-swimlane", r"灰度|发布", r"谁.*回滚|回滚.*谁|谁.*放行.*谁.*验收"),
    ("functional-tree", r"模块|菜单", r"功能点.*树|逐级拆到功能点"),
    ("mind-map", r"中心主题|中心词", r"左右展开|发散.*分支"),
    ("use-case", r"参与者|角色|权限|用户|谁", r"谁(?:能|可以|有权|可)(?:发起|审核|执行|查看|操作|申请|访问)|(?:能|可以)执行哪些|允许哪些操作"),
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
    ("architecture-tech", r"技术栈|技术组件|中间件", r"分层|各层|接入层|存储层|支撑层|基础设施层"),
    ("architecture-data", r"数据源|数据流|数据从哪|数据如何", r"采集|加工|清洗|汇聚|流向|消费"),
    ("flow-layout", r"如果|否则|通过则|失败则|不通过|失败后", r"回到|退回|重试|驳回|重新|终止"),
    ("architecture-tech", r"技术方案|备选方案", r"哪些场景适合|适用范围"),
    ("wbs", r"项目|工作包", r"交付哪些工作成果|按交付物分解"),
    ("gantt-week", r"项目|工作包", r"何时开始.*何时完成|开始日期.*结束日期"),
    ("dependency-network", r"任务", r"依赖其他任务|依赖哪些任务"),
    ("incident-timeline", r"故障", r"发现.*处置.*恢复"),
    ("research-roadmap", r"技术调研|技术预研", r"验证哪些假设|验证哪些猜想"),

    ("incident-timeline", r"复盘|事故回顾|事后还原", r"时间点|先后经过|几点|\d{1,2}:\d{2}"),
    ("migration-cutover", r"切流|切换主写|双写|镜像核对", r"关停旧|关闭旧|下线旧|旧(?:库|服务|入口|通道)下线"),
    ("sequence", r"调用|请求|发送|通知|响应|回调", r"(?:先|首先).{0,24}(?:调用|请求|发送).{0,60}(?:再|随后|然后|最后|返回|响应)|先后次序"),
    ("service-interaction", r"服务|系统|接口|" + BROKER, r"互相调用|相互调用|网状交互|相互依赖|调用关系|订阅者|消息关系"),
    ("architecture-tech", r"方案|方式|选择|选型|对比", r"哪些场景适合|什么条件下选|分别适用|哪种场景|适用边界"),
    ("sequence", r"请求|消息|服务调用", r"调用先后|调用顺序|先发给谁|谁先请求|谁先响应"),
    ("architecture-deploy", r"可用区|机房|故障域", r"接管流量|流量切到|摘除实例|部署在哪"),
    ("architecture-runtime", r"智能体|(?<![a-z])agent(?![a-z])|模型决策|模型推理", r"工具调用.*(?:回填|再推理|继续推理)|调用工具.*(?:回填|继续推理)|推理循环|执行循环"),
    ("architecture-runtime", r"接收请求|收到请求|请求进入|接收订单", r"(?:事务提交|提交事务|写入订单|落库).*(?:异步投递|发布事件|异步通知)"),
    ("architecture-runtime", r"启动|配置加载|加载配置|初始化|装配|就绪|运行时", r"(?:处理请求|请求处理|接收请求|执行任务|消费事件).*(?:释放|回收|清理)"),
    ("architecture-runtime", r"运行机制|生命周期|调度器|执行引擎|内核|运行时", r"初始化.*执行|接收.*处理.*释放|全生命周期|运行全景|组件协作"),
    ("research-framework", r"假设|研究问题", r"(?:方法|证据|实验).*逐项对应|分别用什么方法|如何取证"),
    ("story-map", r"用户旅程|用户活动|从注册到|从邀请到", r"首版|版本切片|分几版"),
    ("dependency-network", r"任务|工作包", r"哪些.*并行|哪些.*阻塞|前置依赖"),
    ("swimlane", r"谁负责|谁执行|谁处理", r"谁接手|谁复验|交给谁"),
    ("research-roadmap", r"并行实验|分别验证|分别做实验", r"共同基线|同一批.*比较|汇合验证"),
)


# Distinguish what the reader is asking from background mechanisms.
# Pronouns, punctuation and line breaks need not split a single business fact.
FOCUS = re.compile(r"(?:重点(?:是|解释|展示|说明|看)?|只(?:想)?看|想(?:要)?看|强调|关键是|为了说明|关注|讲清楚?)")
PURPOSES = (
    ("architecture-runtime", r"事务边界|事务提交|状态持久化|执行循环|运行机制|如何恢复执行|异常恢复|资源释放"),
    ("service-interaction", r"哪些服务|谁.*订阅|订阅者|调用关系|依赖关系|消息关系|系统间交互|谁调用谁"),
    ("sequence", r"先后|时序|调用顺序|先发给谁|先请求|何时返回"),
    ("swimlane", r"责任交接|谁负责|谁执行|谁接手"),
    ("dependency-network", r"阻塞|哪.*并行|前置依赖"),
    ("state-machine", r"状态流转|状态迁移"),
    ("architecture-deploy", r"接管流量|实例分布|部署位置"),
)


def relation_candidates(text):
    # Keep sentence boundaries for separate requirements, join soft clauses.
    joined = re.sub(r"[,、\n]+", " ", text)
    matches = list(dict.fromkeys(name for name, subject, relation in SCENE_CUES
                   if requested(joined, subject) and requested(joined, relation)
                   and not re.search(dict(TYPES).get(name, GANTT), text, re.I)))
    focus = FOCUS.split(text)
    if len(focus) > 1:
        selected = [name for name, cue in PURPOSES if name in matches and requested(focus[-1], cue)]
        if len(selected) == 1:
            return selected
    return matches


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
        matches = relation_candidates(text)
        # A broker can be one hop of a transaction, not the whole subject.
        if "architecture-runtime" in matches and "service-interaction" in matches and requested(
                text, r"事务提交|提交事务|落库|推理循环|执行循环"):
            matches.remove("service-interaction")
        if "service-interaction" not in matches and knowledge_interaction(text) and "architecture-runtime" not in matches:
            matches.append("service-interaction")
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
    "architecture-tech-matrix": "architecture-tech",
    "architecture-runtime-lifecycle": "architecture-runtime",
    "architecture-runtime-order": "architecture-runtime",
    "architecture-runtime-agent-resume": "architecture-runtime",
    "architecture-tech-messaging": "architecture-tech",
    "service-interaction-import": "service-interaction",
    "architecture-runtime-agent": "architecture-runtime",
    "service-interaction-complex": "service-interaction",
    "service-interaction-knowledge": "service-interaction",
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


def agent_runtime(text):
    """Only inspect the subject of a runtime view, never its style reference."""
    subject = r"智能体|(?<![a-z])(?:agents?|harness|agentic)(?![a-z])|大模型编排|llm\s*编排"
    if requested(text, r"通用(?:的)?(?:全局)?运行(?:时)?架构|(?:generic|general) runtime architecture"):
        return False
    for part in CLAUSE.split(text):
        if re.search(r"参考|参照|沿用|保持不变|保留(?:原|之前|旧)|不改|不动|仅供|不要画|(?:without|not)\s+(?:an?\s+)?(?:ai\s+)?agent", part):
            continue
        if requested(part, subject, ignore_references=True) and not re.search(
                r"监控\s*agent|采集\s*agent|代理进程|user.agent|"
                r"(?:上游|下游|外部|第三方|调用|对接|依赖|通知|请求|转发给|invoke|call)"
                r"[\w -]{0,12}?(?:agent|智能体)|"
                r"(?:agent|智能体)\s*(?:仅|只)?(?:是|作为|属于)?(?:上游|下游|外部|第三方|调用方|参与者|依赖项)", part):
            return True
        if requested(part, r"模型(?:推理|决策).*?(?:工具调用|调用工具).*?(?:回填|继续推理)"):
            return True
    return False


STARTUP = (r"启动|初始化|装配|注册(?:工具|插件|组件)|(?:工具|插件|组件)注册|配置加载|加载配置|读取配置|创建容器|依赖注入|"
           r"编译执行图|执行图编译|完整(?:的)?生命周期|全生命周期|start-?up|initiali[sz]|"
           r"(?:full|complete)[ -]life[ -]?cycle|load(?:ing)? config")


def startup_requested(text):
    # Explicit exclusions take precedence over an umbrella term such as "full lifecycle".
    if re.search(EXECUTION_ONLY + "|" +
                 r"(?:不画|不要|省略|去掉|跳过|不含|排除|无需|不用|不需要|不展示|without|skip|omit|exclude|no\b)"
                 r"[^,;。]{0,10}(?:" + STARTUP + r")|(?:" + STARTUP + r")\s*(?:阶段)?"
                 r"(?:不用画|不要画|不画|省略|不展示|跳过)", text):
        return False
    # “保留初始化” is a scope requirement, unlike “保留原图不动”.
    text = re.sub(r"保留(?=(?:启动|初始化|配置加载|装配|完整生命周期))", "包含", text)
    return requested(text, STARTUP, ignore_references=True)


RUNTIME = "architecture-runtime"
AGENT = "architecture-runtime-agent"


def runtime_options(text):
    agent = agent_runtime(text)
    startup = startup_requested(text)
    result = {"variant": AGENT} if agent else {}
    if agent or startup or re.search(STARTUP + "|" + EXECUTION_ONLY, text):
        result["startup"] = startup
    if startup and re.search(r"(?:仅|只)(?:画|展示|看|保留)(?:启动(?:与|和)初始化|启动|初始化|装配)"
                             r"(?:阶段|部分|过程)?(?:的?运行(?:时)?架构图?)?(?:$|[,。;])", text):
        result["startup_only"] = True
    return result


def diagram_phrases(text):
    """Do not split “初始化与执行” unless both sides actually name a view."""
    for clause in CLAUSE.split(text):
        start = 0
        for join in REQUESTS.finditer(clause):
            if templates_for(clause[start:join.start()]) and templates_for(clause[join.end():]):
                yield clause[start:join.start()]
                start = join.end()
        if clause[start:].strip():
            yield clause[start:].strip()


def ordinal(part):
    match = re.match(r"(?:只有|仅|其中)?(?:第([一二三四五六七八九1-9])(?:张|幅|个)|([前后])者)", part)
    if not match:
        return -1
    digit, pair = match.groups()
    if pair:
        return 0 if pair == "前" else 1
    return int(digit) - 1 if digit.isdigit() else "一二三四五六七八九".index(digit)


def sections_for(text, names):
    """Bind subject-specific followups to the requested view, never its siblings."""
    # Expand the shared suffix in “通用和 Agent 运行架构各一张”.
    text = re.sub(r"(通用|智能体|agent)\s*(?:和|与|、)\s*(?=(?:通用|智能体|agent)\s*的?\s*运行(?:时)?架构)",
                  r"\1运行架构和", text)
    sections = []
    for part in diagram_phrases(text):
        targets = [t for t in templates_for(part) if t in names]
        if targets:
            sections.append((targets, [part]))
        elif sections:
            if re.match(r"(?:(?:两|2)张|两者|两图|两幅图)?(?:都|均|一律|全部|统一)", part):
                for _, parts in sections:
                    parts.append(part)
            else:
                index = ordinal(part)
                if index < len(sections):
                    sections[index][1].append(part)
    return [(target, ",".join(parts)) for targets, parts in sections for target in targets]


def scope_runtime(plan, text, sections):
    names = plan["templates"]
    if RUNTIME not in names:
        return
    scopes = [part for target, part in sections if target == RUNTIME]
    options = [runtime_options(part) for part in scopes]
    if len({opt.get("variant", RUNTIME) for opt in options}) < 2:
        subject = text if len(names) == 1 or not scopes else ",".join(scopes)
        opts = runtime_options(subject)
        plan.update(opts)
        for item in plan.get("diagrams", []):
            if item["template"] == RUNTIME:
                item.update(opts)
        return
    items = plan.get("diagrams") or [
        dict(template=t, **{k:v for k,v in plan.items() if k != "templates"}) for t in names]
    runtime_items = [i for i in items if i["template"] == RUNTIME]
    # The general resolver deduplicates equal formats within a family.
    separate = [dict(runtime_items[min(i, len(runtime_items)-1)], **opt)
                for i, opt in enumerate(options)]
    plan["diagrams"] = [i for i in items if i["template"] != RUNTIME] + separate


MATRIX = (r"方案(?:适用)?边界(?:图|矩阵)|方案选型矩阵|适用性矩阵|"
          r"哪些场景适合|什么条件下选|分别适用|哪种场景|适用范围")
NETWORK = r"复杂交互|网状|多服务|多条链路|多个中间件|互相调用|相互调用|交叉调用|双向调用|扇出|多对多"
EXECUTION_ONLY = r"(?:仅|只)(?:展示|画|看|保留)?(?:运行|执行|推理)(?:阶段|部分|过程)?(?=$|[,。;])"


def preferences(name, text):
    opts = {}
    if name == "architecture-tech" and requested(text, MATRIX, ignore_references=True) and not requested(text, r"技术(?:分层)?架构图|technical architecture"):
        opts["variant"] = "architecture-tech-matrix"
    if name == "service-interaction":
        # Graph complexity follows relationships, not the number of nouns.
        calls = re.findall(r"(?:调用|通知|回调|订阅|投递给|请求|发布到|发往|→|->)", text)
        distributed = (len(set(re.findall(r"[\w-]{1,16}(?:服务|系统|中心)", text))) >= 3
                       and requested(text, BROKER + r"|缓存|回调|异步|发往"))
        network = distributed or requested(text, NETWORK + r"|[多二三四五六七八九2-9]方回调", ignore_references=True) or (
            len(calls) >= 3 and re.search(r"回调|同时|分别|并行|订阅|分支", text))
        if not requested(text, r"简洁型?|简单交互|单链路") and network:
            opts["variant"] = "service-interaction-complex"
    if re.search(r"[a-z]", text):
        from semantics import PRODUCT
        lists = {"require_products": [], "exclude_products": []}
        previous = 0
        mode = None
        for match in PRODUCT.finditer(text):
            before = text[previous:match.start()].strip()
            previous = match.end()
            after = text[previous:]
            if not re.fullmatch(r"(?:(?:和|与|以及|及|、|,|and|\+)\s*)+", before):
                mode = None
            if re.match(r"\s*(?:的)?(?:配色|风格|样式|图标|颜色|布局|作为参考|is optional)", after):
                mode = None
            elif re.search(r"(?:不要|禁止|不需要|不用|不含|排除|去掉|移除|不画|不|without|exclude|no)"
                           r"(?:再)?(?:使用|采用|画|展示|显示|标注|包含|用)?$", before):
                mode = "exclude_products"
            elif (re.search(r"(?:使用|采用|用|必须有|加入|带上|包含|标注|展示|显示|替换为|改用|using|use)$", before)
                  and not re.search(r"可以用|可用|可选|比如|例如|参考|是否|能否|或者", before.split(",")[-1])
                  and not re.match(r"\s*(?:或|还是|等|之类)", after)):
                mode = "require_products"
            if mode:
                lists[mode].append(match[0])
        for field, products in lists.items():
            if products:
                opts[field] = list(dict.fromkeys(products))
        if set(lists["require_products"]) & set(lists["exclude_products"]):
            raise ValueError("同一张图同时要求和排除了同一产品，请核对限定范围")
    for m in re.finditer(r"(禁止|不能|不得|不要|不允许|必须|务必)(?:出现|标注|包含|保留|写明|显示)"
                         r"\s*[“「\"]([^”」\"\n]+)[”」\"]", text):
        key = "require_text" if m[1] in {"必须", "务必"} else "exclude_text"
        opts.setdefault(key, []).append(m[2])
    if requested(text, SEMANTIC_THEME, ignore_references=True):
        opts["theme"] = "semantic-runtime"
    if requested(text, SEMANTIC_COMPONENTS, ignore_references=True):
        opts["semantic_components"] = True
    return opts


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
            index = ordinal(part)
            if not targets and 0 <= index < len(names):
                targets = {names[index]}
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
    if not names:
        return plan
    sections = sections_for(raw_target, names) if len(names) > 1 or RUNTIME in names else []
    scope_runtime(plan, raw_target, sections)
    if len(names) == 1 and "diagrams" not in plan:
        plan.update(preferences(names[0], raw_target))
        return plan
    # Same family, different subjects: keep technology and layout scopes local.
    items = plan.get("diagrams") or [
        dict(template=t, **{k: v for k, v in plan.items() if k != "templates"}) for t in names]
    for name in names:
        scopes = [part for target, part in sections if name == target]
        siblings = [item for item in items if item["template"] == name]
        for i, item in enumerate(siblings):
            local = scopes[i] if len(scopes) == len(siblings) else ",".join(scopes)
            prefs = preferences(name, local)
            if prefs:
                item.update(prefs)
                plan["diagrams"] = items
    return plan


def _resolve(request="", style=None, output_format=None, *, monochrome=False):
    text = target_text(request)
    if NO_DRAW.search(text) or (not text.strip(" 请,。;!?") and
                                (NON_TARGET.search(request.casefold()) or EXCLUDED_VIEW.search(request.casefold()))):
        return {"format": None, "style": None, "templates": [], "skip": True}
    service_terms = BROKER + r"|(?<![a-z0-9])api(?![a-z0-9])|接口|回调|中间件|网关|服务调用"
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
        if "business-interaction" in names and not requested(part, r"业务交互(?:架构)?图|business interaction diagram"):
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
    # Do not let “前者手绘，后者标准” become contradictory global defaults.
    defaults = []
    for part, names in parts:
        index = ordinal(part)
        if not names and 0 <= index < len(diagram_parts):
            previous, targets = diagram_parts[index]
            diagram_parts[index] = (previous + "," + part, targets)
        elif not names or SHARED.search(part):
            defaults.append(part)
    defaults = ",".join(defaults)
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
