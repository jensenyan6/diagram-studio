# Diagram Studio

中文 · [English](README.en.md)

为项目计划、技术调研和软件研发文档绘图。你可以点名要画的图，也可以给一句场景描述、几条会议要点或一段正文，让 Diagram Studio 根据你要讲清的问题选图。默认交付标准 PNG，可指定手绘 PNG、黑白线稿或可编辑的 Mermaid 源码。

[![Check Diagram Studio](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[如何选图](#如何选图) · [安装](#安装) · [快速开始](#快速开始) · [图形展示](#图形展示) · [图种与模板](#图种与模板)

<a href="assets/templates/standard/architecture-business.png"><img src="assets/templates/standard/architecture-business.png" width="640" alt="标准风格的电商业务架构图，按业务域和能力分层"></a>

## 如何选图

**知道要画什么时，直接说图种和约束。** 例如：“用 Mermaid 画退款查证时序图，保留成功、失败和未知三个分支。” Skill 按时序图组织参与者、消息和分支，用 Mermaid 原生语法起稿，实际渲染后交付。

**只说要讲清什么，也能起稿。** 比如开会时说“帮我画一下哪些任务能并行、哪些必须等联调完成”，适合用任务依赖网络。写方案或做调研时，也可以只给相关段落。 例如：“给这段站内搜索预研方案配图，让评审看懂三个实验最后怎样比较。” Skill 从段落里提取实验对象、并行关系和共同评价口径，据此选择技术预研路线图。材料足够就直接画；只有缺失的信息会改变图种或关键关系时，才进一步确认。

**同一段内容可以换一个关注点。** 例如服务收到请求后落库并发布事件，想看事务提交和重试时选运行架构，想看发布者和订阅者时选系统交互。全生命周期是通用运行架构的一种视图。关注单次执行时从触发点画起，需要解释启动就绪、异常恢复和资源释放时再展开全生命周期。多张图可分别指定主体、范围、配色与组件。验收时可将[正文片段绑定到节点和连线](references/document-delivery.md#将正文片段绑定到可见对象)。

即使同属一份搜索方案，不同段落也可能需要不同的表达。

| 正文要让读者弄清什么 | 适合的表达 |
| --- | --- |
| 分词、召回和排序怎样各自做实验，最后怎样用同一批查询比较？ | **技术预研路线图**，画出三条实验线及其汇合点。 |
| 用户发起一次搜索后，哪些服务先后接收请求、返回候选和排序结果？ | **时序图**，沿同一次请求标出消息方向和先后顺序。 |
| 两个候选引擎在许可、运维成本和延迟指标上各有什么取舍？ | **方案对比表**，逐项列条件和证据，便于横向比较。 |

**按需读取，逐图验收。** 图种明确时直接使用对应模板和规则；需要辨别时才查选图索引。一个问题优先用一张图讲清，已有文字或表格足够时就保留原表达。出图后对照原始描述核对角色、关系和关键分支，再按实际观看尺寸检查字号、留白、连线与遮挡。画幅随内容调整。[选图规则](references/routing.md) · [验收规则](references/quality-gates.md)

### 怎样知道图画对了

“参考架构图配色，只画一张时序图”只选时序图。“上线失败后谁负责切回、谁复验”侧重角色交接，适合泳道图。多张图复用名称与角色颜色，按需加载各自的规则。

- `render` 检查渲染及图种支持的结构、几何约束。提供 `--request` 核对图种。架构、流程、状态 JSON 支持[逻辑行列布局](references/logical-layout.md)，可用 `--display-width` 预估正文中的字号。
- `deliver` 额外核对[正文清单](references/document-delivery.md)中的消息分支、必经审批、节点名或字段归属。凭据仅证明文件通过了所记录的检查。
- Agent 仍要打开成图，对照原文检查遗漏、方向、异常和可读性，修正后重验。默认保留成图和可编辑图源，要求复核才留凭据，指定某图定稿才清理对应图源。

## 安装

`npx` 安装和更新需要 Node.js，也可以直接手动安装。按下面的表选择你需要的功能。

| 本机环境 | 可以使用的功能 |
| --- | --- |
| 有 Python 3 和 Chrome Headless Shell、Chrome、Chromium 或 Edge | 可用仓库自带的 PNG 渲染、出图自检和 Mermaid 渲染验收。缺少 Node.js 时，手动安装即可，手绘会使用系统字体。 |
| 缺少 Python 3 | 客户端加载 Skill 后，仍可按场景选图、起稿和编写 Mermaid 源码。可在支持 Mermaid 的 Markdown 工具中预览。仓库的 PNG 渲染和自动验收依赖 Python 3。 |
| Python 3 和 Node.js 都缺少 | 可手动安装 Skill，使用选图、起稿和 Mermaid 源码工作流。 |

Windows 可以用 `py -3` 运行下文的 Python 命令。

### 安装到指定项目目录

先进入目标目录，再执行安装。若安装器询问安装范围，选择 **Project**。如需指定项目内使用的客户端，可追加 `--agent codex`。

```sh
cd "/path/to/your/project" &&
  npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio
```

### 手动安装

1. 在 [GitHub 仓库](https://github.com/jensenyan6/diagram-studio) 选择 **Code → Download ZIP**，解压后将完整目录重命名为 `diagram-studio`。保留 `SKILL.md` 及同级的 `scripts/`、`assets/` 和 `references/`。
2. 把目录放到目标项目的 Skills 目录。Codex 使用 `.agents/skills/diagram-studio/`，Claude Code 使用 `.claude/skills/diagram-studio/`。其他客户端和全局路径见下方安装表。确认 `SKILL.md` 直接位于 `diagram-studio/` 下。
3. 在该项目里开启新会话，点名 `diagram-studio`，例如“用 diagram-studio 画一张订单退款的 Mermaid 流程图”。手动安装的版本可通过下载新版并替换原目录来更新。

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

在安装目录执行 `python3 -B scripts/route.py doctor`，查看浏览器路径和 `browser_mode`。macOS、Windows 和 Linux 优先从 PATH、Puppeteer 和 Playwright 缓存查找专用无头浏览器（`headless-shell`），找不到时才以无头模式启动桌面浏览器（`desktop-headless`）。不会自动下载浏览器。

- 希望避免桌面浏览器图标闪动时，设置环境变量 `DIAGRAM_STUDIO_SHELL_ONLY=1` 禁止自动回退。没有专用浏览器时会提示缺少依赖。
- 如果 AI 工具提供兼容 Chromium 命令行的可执行文件，可将 `CHROME` 设为它的完整路径。显式指定优先于自动选择，路径无效时会报错。仅提供内置网页标签的工具无法直接接入。

可选手绘字体用 `npm ci --prefix vendor --ignore-scripts` 安装，字体缺失时回退到系统字体。

#### 批量出图

同一批图源可用一条命令输出到指定目录。单图检查和截图、批量出图、模板刷新默认在各自命令内复用浏览器进程。每次加载页面使用独立的浏览器上下文，结束即释放，无常驻服务。

```sh
python3 -B scripts/route.py batch assets/templates/sources/flow-layout.json assets/templates/sources/sequence.mmd -o diagrams/png
```

输出沿用图源基名，同名冲突会在启动前拒绝。单张失败时停止，保留已完成的图片。支持在 `batch` 前加 `--style hand`，或在图源后加 `--monochrome`、`--display-width N`、`--keep-receipts`。需要按原始请求核对图种或校验文档合约时，分别使用 `render` 或 `deliver`。

浏览器意外退出会尝试重启一次。管道不兼容时自动回退，设置 `DIAGRAM_STUDIO_REUSE=0` 可主动使用原有的独立进程模式。此设置不改变浏览器选择顺序。

#### 更新安装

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

安装后可直接在客户端提出上面的绘图请求。需要从本地模板起稿或复现渲染时，在仓库目录运行以下命令。

PNG 默认无装饰外框，四边各留 24 px。说“画一张有边框的系统交互图”或给 `render`、`deliver` 加 `--border` 即可开启。`--no-border` 显式关闭。系统、泳池、表格等业务边界始终保留。

```sh
python3 scripts/route.py render assets/templates/sources/architecture-tech-messaging.json -o architecture.png
python3 scripts/route.py render assets/templates/sources/architecture-tech-messaging.json --monochrome -o architecture-line.png
python3 scripts/route.py --style hand render assets/templates/sources/sequence.mmd -o sequence.png
python3 scripts/route.py render assets/templates/sources/sequence.mmd --format mermaid --preview sequence-preview.svg -o -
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

指定图种时，例如“参考架构图配色，只画时序图”，只使用时序视图。未指定时，同一笔退货要看岗位交接可用泳道，要看请求与事件可用系统交互，要看退款状态变化可用状态图。模板提供起点，业务关系以原文为准。

用 `--request "画多服务的系统交互图" scaffold` 可按请求起稿，也可以直接指定 `scaffold service-interaction-complex`。结构化图可选[逻辑行列和共享连线](references/logical-layout.md)。在 `render` 或 `deliver` 后指定 `--display-width N` 可按实际栏宽检查可读性。能测量字号的图在最小字号低于 12px 时提醒，低于 10px 时停止交付。流程图和架构图会尝试合并同语义的普通分支，提示需要复核的固定折点、配色和留白。脚本按可用规则检查图源、几何和已声明的约束。交付前仍需对照原文查看实际图片，修正后重新出图。

## 图形展示

点击图片查看原图，点击 JSON 或 MMD 打开可编辑图源。标准预览保留确认稿，重新渲染时字体、间距和边框可能略有差异。

[需求与规划](#需求与规划) · [调研与分析](#调研与分析) · [架构与数据](#架构与数据) · [业务与系统交互](#业务与系统交互) · [流程与状态](#流程与状态) · [发布与运维](#发布与运维) · [手绘示例](#手绘示例)

### 需求与规划

**用户故事地图 · 员工自助入职** · [JSON](assets/templates/sources/story-map.json)

<a href="assets/templates/standard/story-map.png"><img src="assets/templates/standard/story-map.png" width="740" alt="用户故事地图 · 员工自助入职"></a>

**周甘特图 · 订单履约上线** · [JSON](assets/templates/sources/gantt-week.json)

<a href="assets/templates/standard/gantt-week.png"><img src="assets/templates/standard/gantt-week.png" width="720" alt="周甘特图 · 订单履约上线"></a>

### 调研与分析

**思维导图 · 企业知识库建设** · [JSON](assets/templates/sources/mind-map.json)

<a href="assets/templates/standard/mind-map.png"><img src="assets/templates/standard/mind-map.png" width="700" alt="思维导图 · 企业知识库建设"></a>

**技术预研路线图 · 站内搜索相关性优化** · [JSON](assets/templates/sources/research-roadmap.json)

<a href="assets/templates/standard/research-roadmap.png"><img src="assets/templates/standard/research-roadmap.png" width="620" alt="技术预研路线图 · 站内搜索相关性优化"></a>

### 架构与数据

| **系统上下文图 · 售后退款** · [JSON](assets/templates/sources/system-context.json) | **变更影响图 · 退款渠道变更** · [JSON](assets/templates/sources/change-impact.json) |
| --- | --- |
| <a href="assets/templates/standard/system-context.png"><img src="assets/templates/standard/system-context.png" width="330" alt="系统上下文图 · 售后退款"></a> | <a href="assets/templates/standard/change-impact.png"><img src="assets/templates/standard/change-impact.png" width="380" alt="变更影响图 · 退款渠道变更"></a> |

**应用架构图 · 电商平台** · [JSON](assets/templates/sources/architecture-application.json)

<a href="assets/templates/standard/architecture-application.png"><img src="assets/templates/standard/architecture-application.png" width="760" alt="应用架构图 · 电商平台"></a>

**技术架构图 · 电商平台** · [JSON](assets/templates/sources/architecture-tech-messaging.json)

<a href="assets/templates/standard/architecture-tech-messaging.png"><img src="assets/templates/standard/architecture-tech-messaging.png" width="760" alt="技术架构图 · 电商平台"></a>

**部署架构图 · 双可用区** · [JSON](assets/templates/sources/architecture-deploy.json)

<a href="assets/templates/standard/architecture-deploy.png"><img src="assets/templates/standard/architecture-deploy.png" width="720" alt="部署架构图 · 双可用区"></a>

**实体关系图 · 订单与明细** · [MMD](assets/templates/sources/entity-relationship.mmd)

<a href="assets/templates/standard/entity-relationship.png"><img src="assets/templates/standard/entity-relationship.png" width="660" alt="实体关系图 · 订单与明细"></a>

### 业务与系统交互

**业务交互图 · 跨企业采购结算** · [JSON](assets/templates/sources/business-interaction-settlement.json)

<a href="assets/templates/standard/business-interaction-settlement.png"><img src="assets/templates/standard/business-interaction-settlement.png" width="700" alt="业务交互图 · 跨企业采购结算"></a>

**简洁系统交互图 · 衣物导入** · [JSON](assets/templates/sources/service-interaction-import.json)

<a href="assets/templates/standard/service-interaction-import.png"><img src="assets/templates/standard/service-interaction-import.png" width="760" alt="简洁系统交互图 · 衣物导入"></a>

**复杂系统交互图 · 电商交易** · [JSON](assets/templates/sources/service-interaction-complex.json)

<a href="assets/templates/standard/service-interaction-complex.png"><img src="assets/templates/standard/service-interaction-complex.png" width="100%" alt="复杂系统交互图 · 电商交易"></a>

### 流程与状态

**泳道图 · 售后退货** · [JSON](assets/templates/sources/swimlane.json)

<a href="assets/templates/standard/swimlane.png"><img src="assets/templates/standard/swimlane.png" width="600" alt="泳道图 · 售后退货"></a>

**状态图 · 订单生命周期** · [JSON](assets/templates/sources/state-machine.json)

<a href="assets/templates/standard/state-machine.png"><img src="assets/templates/standard/state-machine.png" width="740" alt="状态图 · 订单生命周期"></a>

### 发布与运维

**发布回滚泳道图 · 物流回传灰度发布** · [JSON](assets/templates/sources/release-swimlane.json)

<a href="assets/templates/standard/release-swimlane.png"><img src="assets/templates/standard/release-swimlane.png" width="560" alt="发布回滚泳道图 · 物流回传灰度发布"></a>

**故障时间线 · 承运商回传积压** · [JSON](assets/templates/sources/incident-timeline.json)

<a href="assets/templates/standard/incident-timeline.png"><img src="assets/templates/standard/incident-timeline.png" width="760" alt="故障时间线 · 承运商回传积压"></a>

### 手绘示例

| **分支流程图 · 售后申请处理** · [JSON](assets/templates/sources/flow-layout.json) | **时序图 · 售后凭证核对** · [MMD](assets/templates/sources/sequence.mmd) |
| --- | --- |
| <a href="assets/templates/hand/flow-layout.png"><img src="assets/templates/hand/flow-layout.png" width="260" alt="分支流程图 · 售后申请处理"></a> | <a href="assets/templates/hand/sequence.png"><img src="assets/templates/hand/sequence.png" width="500" alt="时序图 · 售后凭证核对"></a> |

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

<a id="图种一览"></a>

## 图种与模板

[可编辑图源](assets/templates/sources/) · [标准预览](assets/templates/standard/) · [手绘预览](assets/templates/hand/) · [组件选形规范](references/semantic-components.md) · [常用节点图例](assets/examples/standard-symbols-gallery.png) · [特殊轮廓图例](assets/examples/semantic-components-gallery.png)

仅调整外观时，先独立保存旧图源，在 `render` 或 `deliver` 后加 `--baseline old.json` 复核文字与关系。文档交付可按需约束[节点说明与关键事实](references/document-delivery.md)。

**需求与规划**

| 图种 | 适用场景 | 图源 | 标准图 |
| --- | --- | --- | --- |
| 用户故事地图 | 入职首版覆盖哪些活动，后续版本再补什么 | [JSON](assets/templates/sources/story-map.json) | [PNG](assets/templates/standard/story-map.png) |
| 用例图 | 哪些角色能发起或审核售后申请 | [JSON](assets/templates/sources/use-case.json) | [PNG](assets/templates/standard/use-case.png) |
| 工作分解结构 | 交付物如何拆成可验收的工作包 | [JSON](assets/templates/sources/wbs.json) | [PNG](assets/templates/standard/wbs.png) |
| 任务依赖网络 | 哪些任务可并行，哪些必须先完成 | [JSON](assets/templates/sources/dependency-network.json) | [PNG](assets/templates/standard/dependency-network.png) |
| 周甘特图 | 各周如何排期，里程碑落在哪一周 | [JSON](assets/templates/sources/gantt-week.json) | [PNG](assets/templates/standard/gantt-week.png) |
| 日期甘特图 | 每项任务在哪一天开始和结束 | [JSON](assets/templates/sources/gantt-date.json) | [PNG](assets/templates/standard/gantt-date.png) |

**调研与分析**

| 图种 | 适用场景 | 图源 | 标准图 |
| --- | --- | --- | --- |
| 思维导图 | 知识库建设要从哪些方面展开 | [JSON](assets/templates/sources/mind-map.json) | [PNG](assets/templates/standard/mind-map.png) |
| 技术预研路线图 | 如何用同一批查询比较分词、召回和排序实验 | [JSON](assets/templates/sources/research-roadmap.json) | [PNG](assets/templates/standard/research-roadmap.png) |
| 研究设计框架图 | 研究问题、证据和验证方法如何对应 | [JSON](assets/templates/sources/research-framework.json) | [PNG](assets/templates/standard/research-framework.png) |

**架构与数据**

| 图种 | 适用场景 | 图源 | 标准图 |
| --- | --- | --- | --- |
| 系统上下文图 | 哪些角色和外部系统跨边界协作 | [JSON](assets/templates/sources/system-context.json) | [PNG](assets/templates/standard/system-context.png) |
| 变更影响图 | 哪些接口、页面和报表需要回归 | [JSON](assets/templates/sources/change-impact.json) | [PNG](assets/templates/standard/change-impact.png) |
| 业务架构图 | 业务能力如何分域和分层 | [JSON](assets/templates/sources/architecture-business.json) | [PNG](assets/templates/standard/architecture-business.png) |
| 功能架构图 | 顾客端与运营端各提供哪些功能 | [JSON](assets/templates/sources/architecture-functional.json) | [PNG](assets/templates/standard/architecture-functional.png) |
| 功能结构树 | 系统功能如何逐级拆分 | [JSON](assets/templates/sources/functional-tree.json) | [PNG](assets/templates/standard/functional-tree.png) |
| 应用架构图 | 渠道、内部应用和外部系统如何协作 | [JSON](assets/templates/sources/architecture-application.json) | [PNG](assets/templates/standard/architecture-application.png) |
| 技术架构图 | 从接入到存储，各层使用哪些组件 | [JSON](assets/templates/sources/architecture-tech-messaging.json) | [PNG](assets/templates/standard/architecture-tech-messaging.png) |
| 方案适用边界矩阵 | 文件大小和网络质量如何共同影响上传方式 | [JSON](assets/templates/sources/architecture-tech-matrix.json) | [PNG](assets/templates/standard/architecture-tech-matrix.png) |
| 数据架构图 | 数据从哪里来，如何加工和使用 | [JSON](assets/templates/sources/architecture-data.json) | [PNG](assets/templates/standard/architecture-data.png) |
| 部署架构图 | 流量如何分发，主备数据库如何部署 | [JSON](assets/templates/sources/architecture-deploy.json) | [PNG](assets/templates/standard/architecture-deploy.png) |
| 通用运行架构 | 订单服务如何同步下单、可靠投递消息并异步履约？ | [JSON](assets/templates/sources/architecture-runtime-order.json) | [PNG](assets/templates/standard/architecture-runtime-order.png) |
| ↳ 全生命周期 | 服务就绪后如何处理请求、读写状态、输出结果？异常如何恢复，退出时如何释放资源？ | [JSON](assets/templates/sources/architecture-runtime-lifecycle.json) | [PNG](assets/templates/standard/architecture-runtime-lifecycle.png) |
| Agent 运行架构 | 售后助手如何推理、调用工具和恢复会话？初始化按需展示。 | [JSON](assets/templates/sources/architecture-runtime-agent-resume.json) | [PNG](assets/templates/standard/architecture-runtime-agent-resume.png) |
| 实体关系图 | 客户、订单和明细如何关联 | [MMD](assets/templates/sources/entity-relationship.mmd) | [PNG](assets/templates/standard/entity-relationship.png) |
| 分层架构骨架 | 从空白分层结构起稿 | [MMD](assets/templates/sources/layered-architecture.mmd) | — |

**业务与系统交互**

| 图种 | 适用场景 | 图源 | 标准图 |
| --- | --- | --- | --- |
| 业务交互图 · 退货退款 | 客户、客服、仓库和财务如何交接 | [JSON](assets/templates/sources/business-interaction.json) | [PNG](assets/templates/standard/business-interaction.png) |
| 采购协调 | 谁协调多方请求和反馈 | [JSON](assets/templates/sources/business-interaction-hub.json) | [PNG](assets/templates/standard/business-interaction-hub.png) |
| 破损退货协调 | 货损发生后各方如何协商退货 | [JSON](assets/templates/sources/business-interaction-returns.json) | [PNG](assets/templates/standard/business-interaction-returns.png) |
| 业务交互图 · 跨企业采购结算 | 采购方、供应商和银行交换哪些单据与回执 | [JSON](assets/templates/sources/business-interaction-settlement.json) | [PNG](assets/templates/standard/business-interaction-settlement.png) |
| 跨组织履约 | 跨企业交付如何衔接 | [JSON](assets/templates/sources/business-interaction-fulfillment.json) | [PNG](assets/templates/standard/business-interaction-fulfillment.png) |
| 简洁系统交互图 | 异步任务如何投递、更新进度和保存结果 | [JSON](assets/templates/sources/service-interaction-import.json) | [PNG](assets/templates/standard/service-interaction-import.png) |
| 复杂系统交互图 | 订单、支付、库存、履约和售后如何交换请求与事件 | [JSON](assets/templates/sources/service-interaction-complex.json) | [PNG](assets/templates/standard/service-interaction-complex.png) |
| 知识助手系统交互图 | 售后助手如何调用模型、检索知识库和读取退换货规则 | [JSON](assets/templates/sources/service-interaction-knowledge.json) | [PNG](assets/templates/standard/service-interaction-knowledge.png) |

**流程与状态**

| 图种 | 适用场景 | 图源 | 标准图 |
| --- | --- | --- | --- |
| 分支流程图 | 凭证不足、审核驳回和退货验收分别怎么处理 | [JSON](assets/templates/sources/flow-layout.json) | [PNG](assets/templates/standard/flow-layout.png) |
| 顺序流程图 | 正常路径有哪些步骤 | [JSON](assets/templates/sources/flow-sequence.json) | [PNG](assets/templates/standard/flow-sequence.png) |
| 泳道图 | 客户、客服和仓库分别负责哪一步 | [JSON](assets/templates/sources/swimlane.json) | [PNG](assets/templates/standard/swimlane.png) |
| 时序图 | 售后服务何时查询订单，何时返回受理结果 | [MMD](assets/templates/sources/sequence.mmd) | [PNG](assets/templates/standard/sequence.png) |
| 状态图 | 哪些事件使订单完成、关闭或进入退款 | [JSON](assets/templates/sources/state-machine.json) | [PNG](assets/templates/standard/state-machine.png) |

**发布与运维**

| 图种 | 适用场景 | 图源 | 标准图 |
| --- | --- | --- | --- |
| 发布回滚泳道图 | 谁批准放量、执行回滚并复验 | [JSON](assets/templates/sources/release-swimlane.json) | [PNG](assets/templates/standard/release-swimlane.png) |
| 迁移与下线图 | 何时切换流量、回退和下线旧通道 | [JSON](assets/templates/sources/migration-cutover.json) | [PNG](assets/templates/standard/migration-cutover.png) |
| 故障时间线 | 告警、止损和恢复分别发生在何时 | [JSON](assets/templates/sources/incident-timeline.json) | [PNG](assets/templates/standard/incident-timeline.png) |
| 故障时间线（事件顺序） | 不按时长比例展示时，事件先后顺序如何 | [JSON](assets/templates/sources/incident-timeline-order.json) | [PNG](assets/templates/standard/incident-timeline-order.png) |

## 环境与兼容性

- Python 3，以及用于 PNG 渲染和 Mermaid 校验的本机 Chrome Headless Shell、Chrome、Chromium 或 Edge。
- Windows 使用 `py -3` 运行示例命令。
- Node.js 仅用于 Skills CLI 或可选字体安装。
- 中文手绘字体缺失时回退系统字体，版式会随之调整。
- PNG 渲染保留浏览器默认沙箱；面向外部用户提供在线渲染时需要另行设计运行隔离。

## 维护

[贡献指南](CONTRIBUTING.md) · [发布与版本管理](RELEASING.md) · [变更记录](CHANGELOG.md) · [第三方许可](THIRD_PARTY_NOTICES.md) · [安全策略](SECURITY.md) · [开源许可证](LICENSE)

## 许可证

本仓库自有内容按 [MIT](LICENSE) 许可证发布。内置的 Mermaid、Rough.js 和可选字体遵循各自的第三方许可证，详见 [第三方许可](THIRD_PARTY_NOTICES.md)。
