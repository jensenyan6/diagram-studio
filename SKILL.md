---
name: diagram-studio
description: 绘制项目管理与软件研发全生命周期配图，包括 WBS、甘特图、用例、系统上下文、变更影响、架构、功能树、ER、交互、流程、发布回滚泳道、时序与状态图。默认标准 PNG，按要求输出手绘 PNG 或 Mermaid（美人鱼图、默梅德、马瑞）。统一起稿、出图和验收。
compatibility: Python 3 and local Chrome, Chromium, or Edge. Node.js is optional for the hand-drawn webfont.
metadata:
  version: "1.0.0"
---

# 技术文档绘图

## 适用 / 不适用

用于选图种、绘图、验收和文档插图。单纯文档格式转换使用对应工具。

## 起稿前理解业务

PNG 和 Mermaid 都先从用户要求和已有材料确认图要回答的问题，再梳理本图需要表达的业务关系。流程重点看起点、责任人、条件、例外、回退目标和结束结果。根据这些事实选图种，保留用户明确指定的图种和格式。复杂场景按 [业务理解与选图](references/lifecycle.md#起稿前梳理) 梳理。

画时序图时，按 [时序图](assets/renderers/standard/references/sequence.md) 核对每条消息的发起方、接收方、动作与结果。按角色配色，长时序按需分阶段，交付前逐条检查标签是否明确且完整可见。

画软件架构图时，按 [架构视图](references/architecture-rules.md#架构视图) 遵循用户指定的图种和画法，未指定时从描述中的目标、对象和关系选图。起稿前确认边界、职责和关键关系。适用范围从单个模块到 [大型系统和企业级项目](references/architecture-rules.md#大型系统和企业级项目)，PNG 和 Mermaid 使用同一组事实。改图时按 [改绘已有架构图](references/architecture-rules.md#改绘已有架构图) 明确保留项和要修正的问题。

画 WBS、甘特、功能树或发布回滚泳道时，按 [项目计划与发布](references/project-diagrams.md) 区分交付物、日期、功能归属与角色交接。周版和日期版使用同一份排期事实。

简单明确的需求直接画。遇到缺口或矛盾时先查已有材料，仅就无法确认且会改变边界、职责、关键路径或结果的信息提问。次要缺口可略去，需要采用假设时在交付中标清。

## 出图

每个需求默认在其文档旁使用 `diagrams/`，其中只放 `png/` 和 `sources/`。PNG 和图源默认使用同一个简短中文基名，例如 `订单履约上线-发布回滚泳道.png` 和 `订单履约上线-发布回滚泳道.json`。用户指定英文名、其他基名或输出路径时按指定值。编辑已有配图时沿用其现有路径。

成图默认只呈现图本身。省去画布顶部的图名、类型角标、副标题以及底部的总结和整图说明。系统或项目根节点、泳道名称、日期刻度、分支条件及理解关系所需的短标签属于图本身。图名、图注和例子假设写在正文或回复里。

明确要求 Mermaid（美人鱼图、默梅德、马瑞）时，从需求直接用 Mermaid 原生语法起稿。按 [Mermaid 原生绘图](references/mermaid.md) 审查源码结构、关系、标签和样式，再看实际渲染版式。已有 Mermaid 源码可直接校验，只有在明确要求转换既有 JSON 时才使用转换入口。聊天和 Markdown 交付 Mermaid 代码块，独立文件用 `.mmd`。

### PNG 出图

用 `python3 scripts/route.py` 运行下列子命令，也可指定脚本绝对路径。

1. 图种明确时，在需求目录运行 `scaffold <模板>`，或用 `scaffold <模板> --name "<基名>"` 指定名称。`-o <图源>` 可指定完整路径。图种不明确、有别名或同时要求多图时，用 `--request "<原始要求>" resolve`。返回 `multiple: true` 时，按要求的张数和 `diagrams` 或 `templates` 拆成单图，逐张出图和验收。
2. 只读取选中的模板。已有图源可直接修改。需要选图时读 [路由表](references/routing.md)，按研发阶段选图时读 [生命周期选图](references/lifecycle.md)。字段或样式有疑问时只读对应规范：[流程](references/flowchart-rules.md)、[架构与交互](references/architecture-rules.md)、[状态机](assets/renderers/standard/references/state-machine.md)、[ER](references/entity-relationship.md)、[字段与配色](references/semantic-colors.md)。流程与状态机 PNG 用 JSON，明确起点、终点、分支和真实回退目标。
3. 将这张图的要求作为 `--request "<单图要求>"` 放在子命令前。单张 PNG 用 `render <图源>`，文档配图用 `deliver <图源> --contract -`，通过标准输入提供 [验收清单](references/document-delivery.md)。PNG 自动沿用图源基名，也可用 `-o <成图>` 指定路径。

PNG 默认采用标准风格。模板配色供参考，架构图按分层和职责选色，流程图按路径和状态选色，优先遵循用户指定的配色。说「流程图不配色」等指令时，只对指定图种使用白底、深色文字和线条的黑白线稿 PNG，所有色块用白底，也可显式加 `--monochrome`。选手绘时在子命令前加 `--style hand`。Markdown 默认引用 PNG，图名放在正文。

## 交付前自检

每次出图后、交付前，按 [验收规则](references/quality-gates.md) 逐张自检，标准、手绘、黑白和 Mermaid 都适用。

1. 从成图顺着主路径和关键异常路径走一遍，再对照原始要求和正文核对范围、术语、责任、条件、回退目标及结果。标清仍待确认的关系。
2. 打开将要交付的实际 PNG，或用 `--request "<原始要求>" render <源码> --format mermaid --preview <临时SVG> -o -` 渲染后打开 SVG。按最终栏宽检查可读性、视觉层级、留白、对比度、遮挡和裁切。需要插入文档时，再核对文档实际显示尺寸。
3. 查到问题时，修改源稿、重渲染，再检查最新产物。多图逐张完成后再交付。环境异常时用 `doctor` 诊断，无法完成的检查据实说明。复核已有产物凭据用 `--verify`。

## 交付文件与清理

- PNG 验收通过后，将成图保留在 `diagrams/png/`，图源保留在 `diagrams/sources/`。图源使用可重绘的原格式，通常为 `.json`，原生 Mermaid 用 `.mmd`。文档以相对路径引用最终 PNG，并确认引用正常显示。
- 只有用户明确指定某张图已定稿，且确认最终 PNG 可用后，才清理该图专用的图源，文档内的 PNG 引用继续使用原路径。需要重新出图并定稿时，目检后可用 `--finalize`。多图批次按指定范围处理。共享图源或用户要求保留复核的图源继续保留。
- 默认交付只新增最终成图和可重绘图源。用标准输入传入验收清单，凭据仅在用户明确要求留存时用 `--keep-receipts` 生成。试稿、预览、补丁等过程文件放在需求目录以外的专用临时目录，结束时清理。交付前核对本次成图和图源之外没有留下过程文件。
