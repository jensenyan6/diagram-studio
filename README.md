# Diagram Studio

软件研发文档绘图 Skill。把选图种、起稿、渲染和交付验收收进一个命令入口：输入 JSON 或 Mermaid 图源，输出标准 PNG、手绘 PNG、黑白线稿或 Mermaid 源码，并在交付前对照正文约束做机器验收。

Diagram Studio is an Agent Skill for rendering and validating software diagrams in technical documentation. It exports standard PNGs, hand-drawn PNGs, monochrome line art, or Mermaid source, with built-in validation before delivery.

[![Check Diagram Studio](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<img src="assets/templates/architecture-tech.standard.png" alt="技术架构图 — 标准风格" width="900">

## 适用场景

研发文档里的图通常不是“画得好不好看”的问题，而是三个问题：图种选错、术语和层次对不上、交付前没人检查。Diagram Studio 把这三件事串起来：

- **按研发阶段选图种**：用例、系统上下文、变更影响、架构、ER、交互、流程、泳道、时序和状态机各有模板和规则。
- **一套入口出多种结果**：同一份图源可以出标准 PNG、手绘 PNG 或黑白线稿；明确要求 Mermaid 时直接交付源码。
- **交付前可验收**：`deliver` 对照正文约束检查配图，`--verify` 复核已有凭据，避免图和文档脱节。
- **离线可用**：Mermaid 和 Rough.js 随包提供，PNG 渲染使用本机浏览器，不依赖在线渲染服务。

## 图种一览

| 类别 | 图种 | 回答的问题 |
| --- | --- | --- |
| 架构 | 系统上下文 | 系统边界、外部角色和上下游之间交换什么 |
| 架构 | 业务架构 | 有哪些业务能力、如何分域 |
| 架构 | 功能架构 | 各端有哪些功能域、每个功能域包含哪些能力 |
| 架构 | 应用架构 | 有哪些应用、彼此如何协作 |
| 架构 | 技术架构 | 技术实现由哪些层和组件组成 |
| 架构 | 数据架构 | 数据从哪来、怎样加工、去了哪里 |
| 架构 | 部署架构 | 应用与存储部署在哪些网络或可用区 |
| 架构 | Mermaid 分层架构 | 各层职责清晰、只看分层不看部署 |
| 流程 | 分支流程 | 流程有判定、分支、汇合或多个回退 |
| 流程 | 顺序流程 | 一条顺序流程或单条重试 |
| 流程 | 泳道 | 多角色之间的步骤与交接 |
| 流程 | 状态机 | 状态转换 |
| 交互 | 时序 | 消息的时间顺序与响应 |
| 交互 | 业务交互 | 业务参与方之间交换哪些请求、结果或单据 |
| 交互 | 服务交互 | 请求经过哪些服务、网关、MQ、缓存或存储 |
| 数据与变更 | ER | 数据库表之间的关系 |
| 数据与变更 | 变更影响 | 一处变更会波及哪些系统、数据或测试 |
| 数据与变更 | 用例／场景 | 谁可以完成哪些目标、哪些目标属于本期 |

## 图形展示

### 架构视图

| 系统上下文 | 技术架构 |
| --- | --- |
| <img src="assets/templates/system-context.standard.png" width="420" alt="系统上下文"> | <img src="assets/templates/architecture-tech.standard.png" width="420" alt="技术架构"> |
| **业务架构** | **部署架构** |
| <img src="assets/templates/architecture-business.standard.png" width="420" alt="业务架构"> | <img src="assets/templates/architecture-deploy.standard.png" width="420" alt="部署架构"> |

### 流程与交互

| 分支流程 | 泳道（手绘） |
| --- | --- |
| <img src="assets/templates/flow-layout.standard.png" width="420" alt="分支流程"> | <img src="assets/templates/swimlane.hand.png" width="420" alt="泳道手绘"> |
| **时序** | **业务交互** |
| <img src="assets/templates/sequence.standard.png" width="420" alt="时序"> | <img src="assets/templates/business-interaction.standard.png" width="420" alt="业务交互"> |

### 标准与手绘

同一份图源，标准风格适合正式文档，手绘风格适合草图、白板和讨论稿。

| 模板 | 标准 | 手绘 |
| --- | --- | --- |
| 技术架构 | <img src="assets/templates/architecture-tech.standard.png" width="300" alt="技术架构标准"> | <img src="assets/templates/architecture-tech.hand.png" width="300" alt="技术架构手绘"> |
| 分支流程 | <img src="assets/templates/flow-layout.standard.png" width="300" alt="分支流程标准"> | <img src="assets/templates/flow-layout.hand.png" width="300" alt="分支流程手绘"> |
| 时序 | <img src="assets/templates/sequence.standard.png" width="300" alt="时序标准"> | <img src="assets/templates/sequence.hand.png" width="300" alt="时序手绘"> |

### 数据与变更

| ER | 变更影响 |
| --- | --- |
| <img src="assets/templates/entity-relationship.standard.png" width="420" alt="ER"> | <img src="assets/templates/change-impact.standard.png" width="420" alt="变更影响"> |

## 安装

需要 Python 3 和本机 Chrome、Chromium 或 Edge。下列命令以 `python3` 为例，Windows 可使用 `py -3`。Node.js 用于 Skills CLI 或可选字体安装。中文手绘字体缺失时使用系统字体。

在目标项目目录运行：

```sh
npx skills add jensenyan6/diagram-studio
```

安装器会引导选择客户端和安装方式。需要全局安装时追加 `--global`，只装给 Codex 时可追加 `--agent codex`，需要复制文件时追加 `--copy`。

项目级安装可以在原项目目录只更新这个 Skill：

```sh
npx skills update diagram-studio --project
```

全局安装用 `npx skills update diagram-studio --global`。以上不带标签的安装跟随仓库默认分支，由用户主动执行更新。

需要固定版本、指定版本升级或回退时，从 [Releases](https://github.com/jensenyan6/diagram-studio/releases) 选择已发布的标签。例如首发标签发布后可这样安装：

```sh
npx skills add jensenyan6/diagram-studio@v1.0.0 --skill diagram-studio
```

安装完成后，在安装目录执行 `python3 scripts/route.py doctor`。例如 Codex 项目级安装的目录是 `.agents/skills/diagram-studio/`。

浏览器未自动找到时设置 `CHROME` 指向可执行文件。可选字体用 `npm ci --prefix vendor --ignore-scripts` 安装。语言和字体可用性取决于本机环境。

## 快速开始

在仓库目录运行：

```sh
python3 scripts/route.py render assets/templates/architecture-tech.json -o architecture.png
python3 scripts/route.py render assets/templates/architecture-tech.json --monochrome -o architecture-line.png
python3 scripts/route.py --style hand render assets/templates/sequence.mmd -o sequence.png
python3 scripts/route.py render assets/templates/sequence.mmd --format mermaid -o -
```

需要编辑时用 `scaffold <模板> -o <图源>` 创建自己的图源：

```sh
python3 scripts/route.py scaffold architecture-tech -o my-architecture.json
```

交付给文档前可使用 `deliver` 对照正文约束验收：

```sh
python3 scripts/route.py deliver my-architecture.json --contract contract.json -o final.png
```

输入或成图变更后重新渲染，再用 `--verify` 核对已有凭据。

正常出图使用已校验的包内 Mermaid 和 Rough.js。PNG 渲染使用本机浏览器，保留浏览器默认沙箱。面向外部用户提供在线渲染时，需要另行设计运行隔离。

## 图种与模板

JSON 图源用于结构化图种，适合需要多次修改和交付验收的场景；Mermaid 图源用于时序、状态机和分层架构，可直接复用现有源码。明确要求 Mermaid 时只交付代码，不先生成 PNG。

| 图种 | 源码 | 标准 | 手绘 |
| --- | --- | --- | --- |
| 用例／场景 | [JSON](assets/templates/use-case.json) | [PNG](assets/templates/use-case.standard.png) | [PNG](assets/templates/use-case.hand.png) |
| 系统上下文 | [JSON](assets/templates/system-context.json) | [PNG](assets/templates/system-context.standard.png) | [PNG](assets/templates/system-context.hand.png) |
| 变更影响 | [JSON](assets/templates/change-impact.json) | [PNG](assets/templates/change-impact.standard.png) | [PNG](assets/templates/change-impact.hand.png) |
| 业务架构 | [JSON](assets/templates/architecture-business.json) | [PNG](assets/templates/architecture-business.standard.png) | [PNG](assets/templates/architecture-business.hand.png) |
| 功能架构 | [JSON](assets/templates/architecture-functional.json) | [PNG](assets/templates/architecture-functional.standard.png) | [PNG](assets/templates/architecture-functional.hand.png) |
| 应用架构 | [JSON](assets/templates/architecture-application.json) | [PNG](assets/templates/architecture-application.standard.png) | [PNG](assets/templates/architecture-application.hand.png) |
| 技术架构 | [JSON](assets/templates/architecture-tech.json) | [PNG](assets/templates/architecture-tech.standard.png) | [PNG](assets/templates/architecture-tech.hand.png) |
| 数据库关系 | [MMD](assets/templates/entity-relationship.mmd) | [PNG](assets/templates/entity-relationship.standard.png) | — |
| 数据架构 | [JSON](assets/templates/architecture-data.json) | [PNG](assets/templates/architecture-data.standard.png) | [PNG](assets/templates/architecture-data.hand.png) |
| 部署架构 | [JSON](assets/templates/architecture-deploy.json) | [PNG](assets/templates/architecture-deploy.standard.png) | [PNG](assets/templates/architecture-deploy.hand.png) |
| 业务交互 | [JSON](assets/templates/business-interaction.json) | [PNG](assets/templates/business-interaction.standard.png) | [PNG](assets/templates/business-interaction.hand.png) |
| 服务交互 | [JSON](assets/templates/service-interaction.json) | [PNG](assets/templates/service-interaction.standard.png) | [PNG](assets/templates/service-interaction.hand.png) |
| 分支流程 | [JSON](assets/templates/flow-layout.json) | [PNG](assets/templates/flow-layout.standard.png) | [PNG](assets/templates/flow-layout.hand.png) |
| 顺序流程 | [JSON](assets/templates/flow-sequence.json) | [PNG](assets/templates/flow-sequence.standard.png) | [PNG](assets/templates/flow-sequence.hand.png) |
| 泳道 | [JSON](assets/templates/swimlane.json) | [PNG](assets/templates/swimlane.standard.png) | [PNG](assets/templates/swimlane.hand.png) |
| 时序 | [MMD](assets/templates/sequence.mmd) | [PNG](assets/templates/sequence.standard.png) | [PNG](assets/templates/sequence.hand.png) |
| 状态机 | [MMD](assets/templates/state-machine.mmd) | [PNG](assets/templates/state-machine.standard.png) | — |
| Mermaid 分层架构 | [MMD](assets/templates/layered-architecture.mmd) | [PNG](assets/templates/layered-architecture.standard.png) | — |

## 环境与兼容性

- Python 3；PNG 渲染需要本机 Chrome、Chromium 或 Edge。
- Windows 使用 `py -3` 运行示例命令。
- Node.js 仅用于 Skills CLI 或可选字体安装。
- 中文手绘字体缺失时回退系统字体，版式会随之调整。
- PNG 渲染保留浏览器默认沙箱；面向外部用户提供在线渲染时需要另行设计运行隔离。

## 维护

[贡献指南](CONTRIBUTING.md) · [发布与版本管理](RELEASING.md) · [变更记录](CHANGELOG.md) · [第三方许可](THIRD_PARTY_NOTICES.md) · [安全策略](SECURITY.md) · [开源许可证](LICENSE)

## 许可证

本仓库自有内容按 [MIT](LICENSE) 许可证发布。内置的 Mermaid、Rough.js 和可选字体遵循各自的第三方许可证，详见 [第三方许可](THIRD_PARTY_NOTICES.md)。
