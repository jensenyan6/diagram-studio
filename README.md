# Diagram Studio

中文 · [English](README.en.md)

面向项目管理和软件研发全生命周期的文档绘图 Skill。从项目计划、需求分析和架构设计到发布回滚，用统一命令起稿、渲染和验收。支持标准 PNG、手绘 PNG、黑白线稿和可编辑的 Mermaid 源码。

[![Check Diagram Studio](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[安装](#安装) · [快速开始](#快速开始) · [图形展示](#图形展示) · [图种与模板](#图种与模板)

<a href="assets/templates/architecture-business.standard.png"><img src="assets/templates/architecture-business.standard.png" width="640" alt="标准风格的电商业务架构图，按业务域和能力分层"></a>

## 适用场景

按图要回答的问题选图种，根据文档版式选输出，再按交付约束验收。

- **按研发阶段选图种**：用例、系统上下文、变更影响、架构、ER、交互、流程、泳道、时序和状态机各有模板和规则。
- **选择交付格式**。标准 PNG 适合正式文档，手绘 PNG 适合讨论稿，黑白线稿适合单色文档。需要可编辑源码时，用 Mermaid 原生语法出图。
- **逐张验收**。用 `deliver` 核对正文约束，并打开实际成图检查可读性和布局。已有交付凭据可用 `--verify` 复核。 [验收规则](references/quality-gates.md)
- **本地渲染**。Mermaid 和 Rough.js 随包提供，PNG 和 Mermaid 预览均由本机浏览器生成。

## 安装

安装需要 Node.js 和 `npx`。出图和验收需要 Python 3，以及本机的 Chrome、Chromium 或 Edge。Windows 可以用 `py -3` 运行下文的 Python 命令。

### 安装到指定项目目录

先进入目标目录，再执行安装。若安装器询问安装范围，选择 **Project**。如需指定项目内使用的客户端，可追加 `--agent codex`。

```sh
cd "/path/to/your/project" &&
  npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio
```

<details>
<summary>全局安装、环境检查与版本管理</summary>

### 全局安装到指定客户端

以 Claude Code 为例。其他客户端可使用下表的标识。

```sh
npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio --global --agent claude-code
```

### 全局安装到所有受支持的客户端

`--agent '*'` 选择 Skills CLI 支持全局安装的客户端。如果想按提示选择客户端，可从下面的命令中省略 `--agent '*'`。

```sh
npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio --global --agent '*'
```

多客户端共用时，在提示里选择 **Symlink**。全局安装的实体位于 `~/.agents/skills/diagram-studio/`，各客户端通过软链访问，直接读取该目录的客户端共用同一份文件。

| 客户端 | `--agent` | 项目级目录 | 全局目录 |
| --- | --- | --- | --- |
| Codex | `codex` | `.agents/skills/diagram-studio/` | `~/.agents/skills/diagram-studio/` |
| Claude Code | `claude-code` | `.claude/skills/diagram-studio/` | `~/.claude/skills/diagram-studio/` |
| Antigravity | `antigravity` | `.agents/skills/diagram-studio/` | `~/.gemini/config/skills/diagram-studio/` |
| CodeBuddy | `codebuddy` | `.codebuddy/skills/diagram-studio/` | `~/.codebuddy/skills/diagram-studio/` |

**WorkBuddy（macOS / Linux）** 可通过软链接入同一份 Skill。先完成上面的全局安装，再执行以下命令。已有同名安装时，先把旧目录移走。

```sh
mkdir -p "$HOME/.workbuddy/skills" &&
  ln -s "$HOME/.agents/skills/diagram-studio" "$HOME/.workbuddy/skills/diagram-studio"
```

### 验证与更新

安装后可在所选目录执行 `python3 scripts/route.py doctor`，检查本机出图环境。找不到浏览器时，用 `CHROME` 指定浏览器可执行文件。可选手绘字体用 `npm ci --prefix vendor --ignore-scripts` 安装，字体缺失时回退到系统字体。

项目级安装在原项目目录更新，全局安装用 `--global`：

```sh
npx skills update diagram-studio --project
npx skills update diagram-studio --global
```

运行 `npx skills list --global` 可查看全局安装的 Skill，运行 `npx skills list` 可查看当前项目的安装。安装时可核对 CLI 显示的 `Source`，项目级安装也可在 `skills-lock.json` 中核对来源为 `jensenyan6/diagram-studio`。

以上无标签命令跟随 GitHub 默认分支。需要固定版本、指定升级版本或回退时，到 [Releases](https://github.com/jensenyan6/diagram-studio/releases) 选择已发布的标签。如果已发布 `v1.0.0`，可用以下命令安装该版本。

```sh
npx skills add jensenyan6/diagram-studio@v1.0.0 --skill diagram-studio
```

</details>

## 快速开始

在仓库目录运行：

```sh
python3 scripts/route.py render assets/templates/architecture-tech.json -o architecture.png
python3 scripts/route.py render assets/templates/architecture-tech.json --monochrome -o architecture-line.png
python3 scripts/route.py --style hand render assets/templates/sequence.mmd -o sequence.png
python3 scripts/route.py render assets/templates/sequence.mmd --format mermaid --preview sequence-preview.svg -o -
```

需要编辑时用 `scaffold <模板> -o <图源>` 创建自己的图源：

```sh
python3 scripts/route.py scaffold architecture-tech -o my-architecture.json
```

省略 `-o` 时，起稿用中文基名，PNG 沿用图源基名。需要英文文件名时，使用 `scaffold wbs --name order-fulfillment-wbs`。图名和说明写在图外。

交付给文档前可使用 `deliver` 对照正文约束验收：

```sh
python3 scripts/route.py deliver my-architecture.json --contract contract.json -o final.png --keep-receipts
python3 scripts/route.py deliver my-architecture.json --contract contract.json -o final.png --verify
```

默认验收后仅发布成图并保留图源。需要复核时，出图加 `--keep-receipts`，再用 `--verify` 核对。明确要定稿时可用 `--finalize`，验收并发布 PNG 后清理指定的单图图源。清单的保留规则见 [复核与留档](references/document-delivery.md#复核与留档)。

正常出图使用已校验的包内 Mermaid 和 Rough.js。PNG 渲染使用本机浏览器，保留浏览器默认沙箱。面向外部用户提供在线渲染时，需要另行设计运行隔离。

## 图形展示

### 架构视图

| 系统上下文 | 应用架构 |
| --- | --- |
| <img src="assets/templates/system-context.standard.png" width="360" alt="系统上下文"> | <img src="assets/templates/architecture-application.standard.png" width="360" alt="应用架构"> |
| **电商功能架构** | **多可用区部署架构** |
| <a href="assets/templates/architecture-functional.standard.png"><img src="assets/templates/architecture-functional.standard.png" width="360" alt="电商功能架构，展示顾客端和运营端的功能分组"></a> | <a href="assets/templates/architecture-deploy.standard.png"><img src="assets/templates/architecture-deploy.standard.png" width="360" alt="多可用区部署架构，展示接入区、应用子网和数据子网"></a> |

### 流程与交互

| 异步导入服务交互 | 泳道（手绘） |
| --- | --- |
| <a href="assets/templates/service-interaction.standard.png"><img src="assets/templates/service-interaction.standard.png" width="360" alt="异步导入服务交互图，展示客户端、任务队列和后台处理"></a> | <img src="assets/templates/swimlane.hand.png" width="360" alt="泳道手绘"> |

### 标准与手绘

同一份图源，标准风格适合正式文档，手绘风格适合草图、白板和讨论稿。

| 图名 | 标准 | 手绘 |
| --- | --- | --- |
| **分层技术架构** | <a href="assets/templates/architecture-tech.standard.png"><img src="assets/templates/architecture-tech.standard.png" width="320" alt="分层技术架构图（标准）"></a> | <a href="assets/templates/architecture-tech.hand.png"><img src="assets/templates/architecture-tech.hand.png" width="320" alt="分层技术架构图（手绘）"></a> |
| **售后申请分支流程** | <a href="assets/templates/flow-layout.standard.png"><img src="assets/templates/flow-layout.standard.png" width="320" alt="售后申请分支流程图（标准）"></a> | <a href="assets/templates/flow-layout.hand.png"><img src="assets/templates/flow-layout.hand.png" width="320" alt="售后申请分支流程图（手绘）"></a> |
| **售后凭证核对时序** | <a href="assets/templates/sequence.standard.png"><img src="assets/templates/sequence.standard.png" width="320" alt="售后凭证核对时序图（标准）"></a> | <a href="assets/templates/sequence.hand.png"><img src="assets/templates/sequence.hand.png" width="320" alt="售后凭证核对时序图（手绘）"></a> |

#### 订单履约系统交互

库存预占成功后，订单中心向仓库下发出库单。承运商将签收与异常回传给运输管理系统，再经事件总线通知订单中心。实线标明直接交接，紫色虚线表示异步履约事件。[可编辑 JSON 图源](assets/examples/order-fulfillment-interaction.json)

<a href="assets/examples/order-fulfillment-interaction.png"><img src="assets/examples/order-fulfillment-interaction.png" width="680" alt="订单履约系统交互图，展示库存预占、仓配交接与履约状态回传"></a>

### 数据与变更

| ER | 变更影响 |
| --- | --- |
| <img src="assets/templates/entity-relationship.standard.png" width="360" alt="ER"> | <img src="assets/templates/change-impact.standard.png" width="360" alt="变更影响"> |

## Mermaid 源码与预览

下面是可以在 GitHub 直接渲染的售后系统架构。分组标明系统边界，实线表示请求或写入，虚线表示异步消息。源码中用简短标签说明关键关系，配色帮助区分职责。

```mermaid
flowchart LR
    Customer["客户"]
    subgraph AfterSales["售后系统"]
        Gateway["接入网关"]
        Refund["退款服务"]
        Orders[("售后数据库")]
    end
    Payment["支付服务"]

    Customer -->|提交申请| Gateway
    Gateway --> Refund
    Refund -->|记录申请| Orders
    Refund -.->|发送退款请求| Payment

    classDef access fill:#E9F1FD,stroke:#7295C4,color:#244D81
    classDef domain fill:#E4F4EE,stroke:#6F9F91,color:#1F5B4E
    classDef external fill:#EDF2F7,stroke:#8799AD,color:#364E67
    class Gateway access
    class Refund,Orders domain
    class Customer,Payment external
    style AfterSales fill:#F4F8FE,stroke:#7295C4,color:#244D81
```

在仓库根目录运行下面的命令，可以提取这张图的源码并生成实际 SVG。打开 SVG，检查标题、标签和箭头，再交付 `.mmd` 或 Mermaid 代码块。GitHub 和其他宿主的 Mermaid 版本可能影响排版。 [原生绘图规则与更多示例](references/mermaid.md)

```sh
python3 scripts/route.py render README.md --only 1 --format mermaid --preview architecture-preview.svg -o architecture.mmd
```

仓库的回归测试会实际渲染内置 Mermaid 模板和中英文文档示例。交付时仍需按目标栏宽检查布局与内容。

## 图种一览

<details>
<summary>按问题查找对应图种</summary>

| 类别 | 图种 | 回答的问题 |
| --- | --- | --- |
| 项目管理 | [WBS](assets/templates/wbs.standard.png) | 项目的交付物如何拆成可验收的工作包 |
| 项目管理 | 甘特图（[按周](assets/templates/gantt-week.standard.png)／[按日期](assets/templates/gantt-date.standard.png)） | 任务何时开始与结束，里程碑在哪一天 |
| 架构 | 系统上下文 | 系统边界、外部角色和上下游之间交换什么 |
| 架构 | 业务架构 | 有哪些业务能力、如何分域 |
| 架构 | 功能架构 | 各端有哪些功能域、每个功能域包含哪些能力 |
| 架构 | [树形功能结构](assets/templates/functional-tree.standard.png) | 功能怎样逐级归入系统和功能域 |
| 架构 | 应用架构 | 有哪些应用、彼此如何协作 |
| 架构 | 技术架构 | 技术实现由哪些层和组件组成 |
| 架构 | 数据架构 | 数据从哪来、怎样加工、去了哪里 |
| 架构 | 部署架构 | 应用与存储部署在哪些网络或可用区 |
| 架构 | 分层架构 | 系统有哪些层，各层由哪些组件组成 |
| 流程 | 分支流程 | 流程有判定、分支、汇合或多个回退 |
| 流程 | 顺序流程 | 一条顺序流程或单条重试 |
| 流程 | 泳道 | 多角色之间的步骤与交接 |
| 流程 | [发布回滚泳道](assets/templates/release-swimlane.standard.png) | 谁负责放行、切回旧版和复验 |
| 流程 | 状态机 | 状态转换 |
| 交互 | 时序 | 消息的时间顺序与响应 |
| 交互 | 业务交互 | 业务参与方之间交换哪些请求、结果或单据 |
| 交互 | 服务交互 | 请求经过哪些服务、网关、MQ、缓存或存储 |
| 数据与变更 | ER | 数据库表之间的关系 |
| 数据与变更 | 变更影响 | 一处变更会波及哪些系统、数据或测试 |
| 数据与变更 | 用例／场景 | 谁可以完成哪些目标、哪些目标属于本期 |

</details>

## 图种与模板

点击源码从模板起稿，或打开对应 PNG 查看输出风格。分层架构提供可复制的 Mermaid 骨架，实际场景见上方示例。

| 图种 | 起稿源码 | 标准 PNG | 手绘 PNG |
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
| 分层架构 | [Mermaid 骨架](assets/templates/layered-architecture.mmd) | — | — |

## 环境与兼容性

- Python 3，以及用于 PNG 渲染和 Mermaid 校验的本机 Chrome、Chromium 或 Edge。
- Windows 使用 `py -3` 运行示例命令。
- Node.js 仅用于 Skills CLI 或可选字体安装。
- 中文手绘字体缺失时回退系统字体，版式会随之调整。
- PNG 渲染保留浏览器默认沙箱；面向外部用户提供在线渲染时需要另行设计运行隔离。

## 维护

[贡献指南](CONTRIBUTING.md) · [发布与版本管理](RELEASING.md) · [变更记录](CHANGELOG.md) · [第三方许可](THIRD_PARTY_NOTICES.md) · [安全策略](SECURITY.md) · [开源许可证](LICENSE)

## 许可证

本仓库自有内容按 [MIT](LICENSE) 许可证发布。内置的 Mermaid、Rough.js 和可选字体遵循各自的第三方许可证，详见 [第三方许可](THIRD_PARTY_NOTICES.md)。
