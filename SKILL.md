---
name: diagram-studio
description: 绘制软件需求、架构与开发配图，涵盖用例、系统上下文、变更影响、架构、ER、交互、流程、泳道、时序与状态图。默认标准 PNG，按要求输出手绘 PNG 或 Mermaid（美人鱼图、默梅德、马瑞）。绘图、验收和文档插图使用统一入口。
compatibility: Python 3 and local Chrome, Chromium, or Edge. Node.js is optional for the hand-drawn webfont.
metadata:
  version: "1.1.5"
---

# 技术文档绘图

## 适用 / 不适用

用于选图种、绘图、验收和文档插图。单纯文档格式转换使用对应工具。

## 出图

明确要求 Mermaid（美人鱼图、默梅德、马瑞）时，直接写 Mermaid 源码，无需先写 PNG 的 JSON 稿。聊天和 Markdown 只交付 Mermaid 代码块，需独立文件时输出 `.mmd`。同一请求或之后明确要求转成图片时，再用现有源码渲染 PNG。

用 `python3 scripts/route.py` 运行下列子命令，也可指定脚本绝对路径。

1. 图种明确时直接 `scaffold <模板> -o <图源>`。图种不明确、有别名或同时要求多图时，用 `--request "<原始要求>" resolve`。依照 `diagrams` 分别出图。
2. 只读取选中的模板。已有图源可直接修改。需要选图时读 [路由表](references/routing.md)，按研发阶段选图时读 [生命周期选图](references/lifecycle.md)。字段或样式有疑问时只读对应规范：[流程](references/flowchart-rules.md)、[架构与交互](references/architecture-rules.md)、[ER](references/entity-relationship.md)、[字段与配色](references/semantic-colors.md)。流程 PNG 用 JSON，明确起点、终点、分支和真实回退目标。
3. 单张 PNG 用 `render <图源> -o <成图>`。文档的 PNG 配图用 `deliver <图源> --contract <约束> -o <成图>`，只读 [交付清单说明](references/document-delivery.md) 里对应图种的字段。

PNG 默认采用标准风格。模板配色供参考，架构图按分层和职责选色，流程图按路径和状态选色，优先遵循用户指定的配色。说「流程图不配色」等指令时，只对指定图种使用白底、深色文字和线条的黑白线稿 PNG，所有色块用白底，也可显式加 `--monochrome`。选手绘时在子命令前加 `--style hand`。Markdown 默认引用 PNG，图名放在正文。Mermaid 用 `render - --format mermaid -o -` 从标准输入校验一次。已有源码时将标准输出重定向到 `/dev/null`，直接复用源码，省去重复回显和写文件。

## 交付前自检

命令已执行对应验收。PNG 成功后按最终栏宽目检一次。Mermaid 校验通过后直接交付源码。失败时按报错和[验收规则](references/quality-gates.md)修正后重跑。复核已有成图才用 `--verify`。环境异常才运行 `doctor`，全部模板的预览刷新留给 Skill 维护。

试稿和调试图放在当次临时目录，成功、失败或取消后清理。项目中保留最终成图、重绘源码及适用的交付清单和凭据。
