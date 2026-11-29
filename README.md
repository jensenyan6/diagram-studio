# Diagram Studio

软件研发文档绘图 Skill。支持架构、流程、泳道、时序、ER、系统上下文和服务交互等图种。默认出标准 PNG，可以指定手绘或黑白线稿。明确要求 Mermaid 时只交付代码。

Diagram Studio is an Agent Skill for rendering and validating software diagrams in technical documentation. It exports PNGs and Mermaid source.

![标准技术架构图示例](assets/templates/architecture-tech.standard.png)

## 安装

需要 Python 3 和本机 Chrome、Chromium 或 Edge。下列命令以 `python3` 为例，Windows 可使用 `py -3`。Node.js 用于 Skills CLI 或可选字体安装。中文手绘字体缺失时使用系统字体。

在目标项目目录运行：

```sh
npx skills add jiajia-it/diagram-studio
```

安装器会引导选择客户端和安装方式。需要全局安装时追加 `--global`，只装给 Codex 时可追加 `--agent codex`，需要复制文件时追加 `--copy`。

项目级安装可以在原项目目录只更新这个 Skill：

```sh
npx skills update diagram-studio --project
```

全局安装用 `npx skills update diagram-studio --global`。以上不带标签的安装跟随仓库默认分支，由用户主动执行更新。

需要固定版本、指定版本升级或回退时，从 [Releases](https://github.com/jiajia-it/diagram-studio/releases) 选择已发布的标签。例如首发标签发布后可这样安装：

```sh
npx skills add jiajia-it/diagram-studio@v1.0.0 --skill diagram-studio
```

安装完成后，在安装目录执行 `python3 scripts/route.py doctor`。例如 Codex 项目级安装的目录是 `.agents/skills/diagram-studio/`。

浏览器未自动找到时设置 `CHROME` 指向可执行文件。可选字体用 `npm ci --prefix vendor --ignore-scripts` 安装。语言和字体可用性取决于本机环境。

## 出图

在仓库目录运行：

```sh
python3 scripts/route.py render assets/templates/architecture-tech.json -o architecture.png
python3 scripts/route.py render assets/templates/architecture-tech.json --monochrome -o architecture-line.png
python3 scripts/route.py --style hand render assets/templates/sequence.mmd -o sequence.png
python3 scripts/route.py render assets/templates/sequence.mmd --format mermaid -o -
```

需要编辑时用 `scaffold <模板> -o <图源>` 创建自己的图源。交付给文档前可使用 `deliver` 对照正文约束验收。输入或成图变更后重新渲染，再用 `--verify` 核对已有凭据。

正常出图使用已校验的包内 Mermaid 和 Rough.js。PNG 渲染使用本机浏览器，保留浏览器默认沙箱。面向外部用户提供在线渲染时，需要另行设计运行隔离。

## 维护

[贡献指南](CONTRIBUTING.md) · [发布与版本管理](RELEASING.md) · [第三方许可](THIRD_PARTY_NOTICES.md)

## 模板预览

| 图种 | 源码 | 标准 | 手绘 |
|---|---|---|---|
| 用例／场景 | [JSON](assets/templates/use-case.json) | [PNG](assets/templates/use-case.standard.png) | [PNG](assets/templates/use-case.hand.png) |
| 系统上下文 | [JSON](assets/templates/system-context.json) | [PNG](assets/templates/system-context.standard.png) | [PNG](assets/templates/system-context.hand.png) |
| 变更影响 | [JSON](assets/templates/change-impact.json) | [PNG](assets/templates/change-impact.standard.png) | [PNG](assets/templates/change-impact.hand.png) |
| 业务架构 | [JSON](assets/templates/architecture-business.json) | [PNG](assets/templates/architecture-business.standard.png) | [PNG](assets/templates/architecture-business.hand.png) |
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
