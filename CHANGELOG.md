# 变更记录

本文件记录 Diagram Studio 独立仓库的公开变更。格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

本仓库只维护独立版，按发布标签分发。本文件只记录本仓库的公开变更。

## [Unreleased]

### 新增

- 中英文 README 加入订单履约系统交互示例，提供 PNG 和可编辑 JSON 图源。

### 变更

- 每个需求默认将 PNG 与图源分放在 `diagrams/png/` 和 `diagrams/sources/`。验收凭据按需保留，显式定稿后可清理指定图源。
- 补充从模块到企业级项目的架构视图规则，区分组成、依赖与交互的用线，增加改绘对照与流程图纵向留白要求。

### 修复

- 标准和手绘时序 PNG 将消息标签收近对应箭头，自调用标签移到激活条侧边，避免多行文字切断激活条。
- 标准和手绘泳道图的边标签会自动避开节点、线条和其他标签。连线穿过节点或标签无处避让时中止交付。
- 默认交付后清理 `diagrams/` 根目录中本次使用的同名临时清单，只保留成图和图源。
- 按描述区分业务交互和服务交互，避免将「交互架构图」误判为应用架构，并避免因整体架构描述提及服务调用而额外生成交互图。

## [1.0.0] - 2026-11-30

首个公开版本。

### 新增

- 统一入口 `scripts/route.py`，提供 `resolve`、`scaffold`、`render`、`deliver` 和 `doctor` 子命令。
- 模板：用例、系统上下文、变更影响、功能架构、业务架构、应用架构、技术架构、数据架构、部署架构、业务交互、服务交互、分支流程、顺序流程、泳道、时序、状态机、ER 和 Mermaid 分层架构。
- 输出格式：标准 PNG、手绘 PNG、黑白线稿 PNG 和 Mermaid 源码；项目排期使用兼容的甘特 JSON 规范。
- 交付验收：`deliver` 对照正文约束检查配图，`--verify` 复核已有凭据。
- 安装方式：`npx skills add`，支持项目级与全局安装、按标签固定版本、升级和回退。
- 预览与指纹校验：`scripts/previews.py` 校验模板、渲染器和 PNG 预览一致。

### 修复

- 文档交付可校验审批必经路径、回退目标、互斥时序及额外的业务交互连线。
- 明确指定图种时拒绝不匹配的图源，多图要求必须逐张验收。PNG 文档复核同时检查渲染和交付凭据。
- 从早期本地版迁移到 GitHub 版后，仍可复核兼容版本的渲染和交付凭据，并继续严格校验图源、成图和交付约束。

### 兼容性

- 需要 Python 3，PNG 渲染需要本机 Chrome、Chromium 或 Edge。
- 可选 Node.js 与 LXGW WenKai 手绘字体；字体缺失时回退系统字体。
- 内置 Mermaid 10.9.8 和 Rough.js 4.6.6，第三方许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

[1.0.0]: https://github.com/jensenyan6/diagram-studio/releases/tag/v1.0.0
