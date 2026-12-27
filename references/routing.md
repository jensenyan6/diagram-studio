# 图种与风格路由

先提取当前动作和目标。改绘只取目标图种，参考图只继承用户点明的属性。列出数量、变体、格式和排除项。明确不画时停止。未指定时先确定这张图要回答的问题，再选模板。CLI 的空候选不代表可以忽略用户要求。补图须有独立的阅读目的。选定后按需读对应的[时序](../assets/renderers/standard/references/sequence.md)、[架构](architecture-rules.md)、[项目计划与发布](project-diagrams.md)、[需求发现](discovery-diagrams.md)、[交付与运维](dependency-incidents.md)、[研究设计](research-diagrams.md)或[技术方案](solution-views.md)规则。

## 语义优先级

1. 区分本次要做的动作、目标、参照、排除范围与数量。局部“不要图例”只限制图例。参考配色不继承图种。用户明确指定的图种优先于推断，技术名词不改变指定视角。
2. 未指定时，从原文找到主体、关系和读者要作的判断。将同一事实跨句合读。优先采纳“重点看什么”，避免背景组件决定图种。相同的消息链可能在解释事务和恢复、订阅关系或调用先后，分别考虑运行架构、服务交互或时序图。
3. 同一候选有多个模板时按真实关系选择。单向调用、简单回调用简洁交互。多对多调用、并行订阅与跨服务回传可用复杂交互。服务数量本身不能证明关系。普通系统依赖智能体时仍从系统主体起稿。只有解释智能体本身的执行才加载 Agent 专项规范。
4. 多图分别保留主体、范围、格式、风格与组件约束。仅共享明确指向全部图的要求。相同图种多个场景逐张传入原始子请求。只对照当前图的原文，勿混入其他图的组件。
5. CLI 候选与原文冲突时回到原句核实，按明确目标和真实关系消歧。不要靠反复试模板消除报错。证据不足且影响图意时再澄清。不得把样例中的人物、产品、数值或拓扑当成实际项目事实。

| 要回答的问题 | 模板名或专用入口 |
|---|---|
| 谁可以完成哪些目标，哪些目标属于本期 | `use-case` |
| 本系统边界、外部角色和上下游之间交换什么 | `system-context` |
| 一处变更会波及哪些系统、数据或测试 | `change-impact` |
| 各端有哪些功能域、每个功能域包含哪些能力 | `architecture-functional` |
| 系统、功能域、功能按树线逐级分解 | `functional-tree` |
| 项目交付物如何分解到可验收的工作包 | `wbs` |
| 有哪些业务能力、如何分域 | `architecture-business` |
| 业务参与方之间交换哪些请求、结果或单据 | `business-interaction` |
| 请求从谁进入，经哪些服务、网关、MQ、缓存或存储完成 | `service-interaction`。多服务事件网络选 `service-interaction-complex`，知识助手调用模型与知识库选 `service-interaction-knowledge` |
| 大型系统或企业级项目的业务域、系统和共享平台怎样协作 | 按 [大型系统和企业级项目](architecture-rules.md#大型系统和企业级项目) 先确定总览范围，以 `architecture-application` 起稿，按需选业务、技术、数据或部署视图展开 |
| 有哪些应用、彼此如何协作 | `architecture-application` |
| 技术实现由哪些层和组件组成 | `architecture-tech` |
| 数据从哪来、怎样加工、去了哪里 | `architecture-data` |
| 应用与存储部署在哪些网络或可用区 | `architecture-deploy` |
| 请求、事件或调度如何驱动组件协作、状态变化与结果返回 | `architecture-runtime`，按运行范围选视图。单次执行从触发点开始。强调配置加载、启动或全生命周期时使用同图种的 `architecture-runtime-lifecycle`。智能体推理、工具执行与恢复用同图种的 `architecture-runtime-agent` 变体，按需读[专项规范](agent-runtime-rules.md) |
| 两端事实不一致时凭什么查证，怎样补偿并确认收敛 | `flow-layout`，按[一致性与补偿](solution-views.md#一致性与补偿)起稿 |
| 两个独立约束的组合适用哪种方案 | 方案适用边界矩阵用 `architecture-tech-matrix`，沿用技术架构的图元；有先后依赖的条件用 `flow-layout` 决策树。见[方案适用边界](solution-views.md#方案适用边界) |
| 实例在哪运行，发生指定故障后新流量到哪里 | `architecture-deploy`，见[运行时部署拓扑](solution-views.md#运行时部署拓扑) |
| 变更前后字段、关系或唯一约束的归属怎样变化 | 字段映射用 `architecture-data`；重点是键与关系基数时用 `entity-relationship`。见[数据模型演进](solution-views.md#数据模型演进) |
| 流程有判定、分支、汇合或多个回退 | `flow-layout` |
| 一条顺序流程或单条重试 | `flow-sequence` |
| 多角色之间的步骤与交接 | `swimlane`（两种 PNG 风格共用 JSON） |
| 谁批准灰度和全量，何时回滚，回滚后谁复验 | `release-swimlane` |
| 用户要完成哪些活动，哪一版能走完主链 | `story-map` |
| 围绕主题左右展开分支，用于讨论与归类 | `mind-map` |
| 哪些工作可并行，哪个前置任务阻塞交付 | `dependency-network` |
| 新旧系统何时切换、回退，何时下线旧入口 | `migration-cutover` |
| 事故何时发生、发现、止损和恢复 | `incident-timeline` |
| 技术难点怎样分成并行实验，如何集成并比较结果 | `research-roadmap` |
| 研究主线、内容和方法如何逐项对应 | `research-framework` |
| 消息的时间顺序与响应 | `sequence`（两种 PNG 风格共用 Mermaid 源码） |
| 状态转换 | `state-machine`（结构化 JSON，支持标准/手绘 PNG 或导出 Mermaid） |
| 按项目周看并行工作和里程碑 | `gantt-week` |
| 按具体日历日期核对起止和发布窗口 | `gantt-date` |

[项目计划与发布](project-diagrams.md) 说明以上项目图的规则与自检。历史数字刻度 `type: gantt` 仍可按[兼容规范](../assets/renderers/standard/references/gantt.md)出图。

显式要求 Mermaid 时选 Mermaid。PNG 风格未指定时选标准线稿，明确要求草图、白板或手绘时选手绘版。风格和图种分别判断；没说图种时根据内容选，信息不足时保留待确定项。请求多张图时逐张传入单图要求、图源和输出路径。即使图种和风格相同，也不能用一次验收覆盖多张图。

将用户原始绘图要求交给 `route.py --request "原始要求" resolve`。它识别显式图种与同义词，识别出多图时返回 `multiple: true`；已识别请求时，`scaffold` 只能选目标中的模板。未识别时，按原文确定图种后显式传入模板。同一请求指定了不同风格或格式时，`diagrams` 逐项给出模板、格式和风格。模糊需求依照上表看要回答的问题。起稿写到新文件，确需替换已有稿时用 `scaffold --force`。

「交互架构图」按参与者和交换内容选图。业务角色、单据或责任交接用业务交互，接口、服务调用、网关、中间件或 MQ 用服务交互。按时间顺序讲消息用时序图，按角色讲处理步骤用泳道图，讲系统组成、边界和关键系统依赖用整体或应用架构图。功能与业务分层的连线规则见 [架构视图](architecture-rules.md#架构视图)。

## 文档里的输出格式

- 未指定格式时生成 PNG，完成出图验收后嵌入正文。Markdown 使用可移植的相对路径，Word 文档嵌入实际图片。图名写在正文或图注里。
- 用户说 Mermaid、Mermaid 图、美人鱼图、默梅德、马瑞、马么瑞或马咩瑞时，用 `route.py render 源码 --format mermaid -o 图.mmd` 实际渲染验证后生成源码。聊天和 Markdown 只交付 Mermaid 代码块。仅当用户另外明确要求图片时才生成 PNG。已有 Mermaid 源码可用 `route.py render - --format mermaid -o - >/dev/null` 从标准输入校验一次。明确要求将已有 Mermaid 转成图片时，保留原图源码并渲染 PNG。
- Mermaid 与 PNG 是交付格式。标准版和手绘版是 PNG 的视觉风格。Mermaid 使用自身排版，业务关系、分组和标签从源码保留。

数据库关系图、表关系图、实体关系图、ER 图和 ERD 使用 `entity-relationship`。数据采集、加工、治理和消费分层继续使用 `architecture-data`。

模板中的配色供起稿参考。根据项目规范、图种和实际语义选色。通过「技术架构图不配色」「黑白流程图」或 `render --monochrome` / `deliver --monochrome` 使用白底黑白线稿。层次由轮廓、线型和文字表达。彩色与线稿混合请求按 `diagrams` 的 `monochrome` 字段逐图执行。用相同选项复核线稿凭据。
