# 图种与风格路由

先确定这张图要回答的问题，再选模板。一个请求涉及多个视角时，各自画图。

| 要回答的问题 | 模板名或专用入口 |
|---|---|
| 谁可以完成哪些目标，哪些目标属于本期 | `use-case` |
| 本系统边界、外部角色和上下游之间交换什么 | `system-context` |
| 一处变更会波及哪些系统、数据或测试 | `change-impact` |
| 各端有哪些功能域、每个功能域包含哪些能力 | `architecture-functional` |
| 有哪些业务能力、如何分域 | `architecture-business` |
| 业务参与方之间交换哪些请求、结果或单据 | `business-interaction` |
| 请求从谁进入，经哪些服务、网关、MQ、缓存或存储完成 | `service-interaction` |
| 有哪些应用、彼此如何协作 | `architecture-application` |
| 技术实现由哪些层和组件组成 | `architecture-tech` |
| 数据从哪来、怎样加工、去了哪里 | `architecture-data` |
| 应用与存储部署在哪些网络或可用区 | `architecture-deploy` |
| 流程有判定、分支、汇合或多个回退 | `flow-layout` |
| 一条顺序流程或单条重试 | `flow-sequence` |
| 多角色之间的步骤与交接 | `swimlane`（两种 PNG 风格共用 JSON） |
| 消息的时间顺序与响应 | `sequence`（两种 PNG 风格共用 Mermaid 源码） |
| 状态转换 | `state-machine`（标准 PNG 或 Mermaid） |
| 项目排期 | [兼容甘特 JSON 规范](../assets/renderers/standard/references/gantt.md) |

显式要求 Mermaid 时选 Mermaid。PNG 风格未指定时选标准线稿，明确要求草图、白板或手绘时选手绘版。风格和图种分别判断；没说图种时根据内容选，信息不足时保留待确定项。请求多张图时逐张传入单图要求、图源和输出路径。即使图种和风格相同，也不能用一次验收覆盖多张图。

将用户原始绘图要求交给 `route.py --request "原始要求" resolve`。它识别显式图种与同义词，识别出多图时返回 `multiple: true`；指定一个模板时可以用 `scaffold` 的模板参数明确覆盖。同一请求指定了不同风格或格式时，`diagrams` 逐项给出模板、格式和风格。模糊需求依照上表看要回答的问题。起稿写到新文件，确需替换已有稿时用 `scaffold --force`。

业务交互图围绕参与方与业务往来。用具名箭头写清谁向谁提交申请、反馈结果或交付单据。按时间顺序讲消息用时序图，按角色讲处理步骤用泳道图，讲应用系统依赖用应用架构图。用户称为业务交互图，但要求展示具体服务调用、网关、中间件或 MQ 时，用服务交互模板。未出现的中间件留空或删掉对应分组。

## 文档里的输出格式

- 未指定格式时生成 PNG，完成出图验收后嵌入正文。Markdown 使用可移植的相对路径，Word 文档嵌入实际图片。图名写在正文或图注里。
- 用户说 Mermaid、Mermaid 图、美人鱼图、默梅德、马瑞、马么瑞或马咩瑞时，用 `route.py render 源码 --format mermaid -o 图.mmd` 实际渲染验证后生成源码。聊天和 Markdown 只交付 Mermaid 代码块。仅当用户另外明确要求图片时才生成 PNG。已有 Mermaid 源码可用 `route.py render - --format mermaid -o - >/dev/null` 从标准输入校验一次。明确要求将已有 Mermaid 转成图片时，保留原图源码并渲染 PNG。
- Mermaid 与 PNG 是交付格式。标准版和手绘版是 PNG 的视觉风格。Mermaid 使用自身排版，业务关系、分组和标签从源码保留。

数据库关系图、表关系图、实体关系图、ER 图和 ERD 使用 `entity-relationship`。数据采集、加工、治理和消费分层继续使用 `architecture-data`。

模板中的配色供起稿参考。根据项目规范、图种和实际语义选色。通过「技术架构图不配色」「黑白流程图」或 `render --monochrome` / `deliver --monochrome` 使用白底黑白线稿。层次由轮廓、线型和文字表达。彩色与线稿混合请求按 `diagrams` 的 `monochrome` 字段逐图执行。用相同选项复核线稿凭据。
