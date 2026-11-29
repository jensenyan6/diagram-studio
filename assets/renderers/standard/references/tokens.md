# 样式令牌

四类图共用的视觉常量。**照抄，不要临场调色**——同一份文档里的图要看起来像一个体系。

## 色彩（两种正式模式：线稿版 / 填色展示版）

同一套语义色，两种呈现模式。**同一份文档里的图必须同模式**，不要混着来。

| 模式 | classDef | 适用场景 |
|---|---|---|
| **线稿版**（可选） | `fill:none`，只描边 | 正文内嵌、深浅主题混排、打印友好 |
| **填色版**（分层默认） | `<kind>Fill`，浅底 + 深色文字 | 架构图 / 流程图默认，需要一眼区分节点类型与层级 |

模式切换只换 classDef 块（见下），节点上的 `:::svc` 等引用不变——整图一次性切换，
不会出现半填半不填。**填色只用下面令牌表的浅底值**，不临场调色。

分层架构图还可以给**分组层框**上中性浅底（`#F1F5FA`）标志层级边界：
`style L2 fill:#F1F5FA,stroke:#9AA7B4`；生成器默认会加，写 `"fills": false` 关闭。

| 语义 | classDef | 色值 | 线宽 |
|---|---|---|---|
| 核心/主干服务 | `core` | `#1F5FA9` | 2.4px |
| 一般服务、步骤 | `svc` | `#2E6DA4` | 1.7px |
| 入口/外部角色 | `entry` | `#5B8DC0` | 1.4px |
| 存储（库/索引） | `store` | `#3F8F5B` | 1.7px |
| 中间件（MQ/Redis/调度） | `mw` | `#C9822B` | 1.7px |
| 判定节点 | `dec` | `#B8860B` | 1.6px |
| 异常/回退 | `err` | `#C0392B` | 1.9px |
| 终态/成功 | `ok` | `#2E8B57` | 2.1px |
| 状态机终态 / 异常态 | `stateOk` / `stateBad` | `#2E8B57` / `#C0392B` | 2.1 / 1.9px |
| 撑宽占位（不显示） | `gap` | `stroke:none, color:#ffffff` | — |

连线：默认 `#8894A2` / 1.8px；回退与异常路径 `#C0392B` / 2.4px。
分组框（subgraph）：填充 `transparent`、描边 `#9AA7B4`。

可直接粘贴的 classDef 块（流程图 / 分层图）：

```
    classDef entry fill:none,stroke:#5B8DC0,stroke-width:1.4px
    classDef svc   fill:none,stroke:#2E6DA4,stroke-width:1.7px
    classDef core  fill:none,stroke:#1F5FA9,stroke-width:2.4px
    classDef mw    fill:none,stroke:#C9822B,stroke-width:1.7px
    classDef store fill:none,stroke:#3F8F5B,stroke-width:1.7px
    classDef dec   fill:none,stroke:#B8860B,stroke-width:1.6px
    classDef err   fill:none,stroke:#C0392B,stroke-width:1.9px
    classDef ok    fill:none,stroke:#2E8B57,stroke-width:2.1px
    classDef gap   fill:none,stroke:none,color:#ffffff
```

填色展示版的 classDef 块（**整块替换**上面的线稿版即可，节点引用不变）：

```
    classDef entry fill:#E8F1F9,stroke:#5B8DC0,stroke-width:1.4px,color:#2F2F2F
    classDef svc   fill:#E2EEF9,stroke:#2E6DA4,stroke-width:1.7px,color:#2F2F2F
    classDef core  fill:#DCE9F7,stroke:#1F5FA9,stroke-width:2.4px,color:#2F2F2F
    classDef mw    fill:#F8E9CE,stroke:#C9822B,stroke-width:1.7px,color:#2F2F2F
    classDef store fill:#DFF0E6,stroke:#3F8F5B,stroke-width:1.7px,color:#2F2F2F
    classDef dec   fill:#F7ECCE,stroke:#B8860B,stroke-width:1.6px,color:#2F2F2F
    classDef err   fill:#F7E2DF,stroke:#C0392B,stroke-width:1.9px,color:#2F2F2F
    classDef ok    fill:#DEECE5,stroke:#2E8B57,stroke-width:2.1px,color:#2F2F2F
    classDef gap   fill:none,stroke:none,color:#ffffff
```

要点：

- **文字色必须写死 `color:#2F2F2F`**——浅底上深字，所有令牌浅底对比度 > 7:1；
  `check.py` 会按 WCAG 相对亮度复核，填充亮度低于 0.70（≈4.5:1 临界）即 WARN。
- 浅底饱和度统一约 13%：深到打字机缩略图也能区分类型，浅到不抢文字。
- 颜色含义不变：蓝=服务、绿=存储/终态、琥珀=中间件/判定、红=异常。
- `check.py` 拦「半填半不填」：填了 4 个以上节点却又不填全图 → WARN（要么全填，要么只填 ≤3 个强调点）。
- 深色主题为主的文档不要用填色版。

状态机只需后两个改成 `stateOk` / `stateBad`（见 [state-machine.md](state-machine.md)）。

## init 指令

三份 init 分别给流程图、时序图、状态机。**照抄整行**，包括 `%%{init: ... }%%` 的写法。

流程图 / 分层图：

```
%%{init: {"themeVariables":{"fontSize":"14px","lineColor":"#8894A2","clusterBkg":"transparent","clusterBorder":"#9AA7B4"},"flowchart":{"curve":"basis","nodeSpacing":42,"rankSpacing":58,"padding":10,"htmlLabels":true}}}%%
```

时序图：

```
%%{init: {"themeVariables":{"fontSize":"13.5px","lineColor":"#8894A2"},"sequence":{"wrap":true,"width":205,"actorMargin":52,"messageMargin":32,"mirrorActors":false,"bottomMarginAdj":8,"diagramMarginX":12,"diagramMarginY":12}}}%%
```

状态机：

```
%%{init: {"themeVariables":{"fontSize":"14px","lineColor":"#8894A2"}}}%%
```

## 字体与字号

| 项 | 规格 |
|---|---|
| 图内 | **不写 `fontFamily`** |
| 流程图 / 状态机 | `fontSize: 14px` |
| 时序图 | `fontSize: 13.5px` （泳道多、标签长，小半号才不挤） |
| 页面 | `-apple-system, BlinkMacSystemFont, PingFang SC, Hiragino Sans GB, Microsoft YaHei, Source Han Sans SC, Noto Sans CJK SC, sans-serif` |

**为什么图内不写 `fontFamily`**：写了之后 mermaid 量文字宽度用的字体和实际渲染的字体可能不是同一个，量出来偏窄，最后一个字会被外框裁掉——`外部系统对接` 渲染成 `EI 对`。字体交给宿主页面，量的和画的就是同一套。

这条代价是：宿主页面换字体后，靠全角空格撑出来的层框等宽会失效，需要按新字体重新量宽校准（全角空格 14px 一档，半角约 4px 一档）。

## 间距（`nodeSpacing / rankSpacing / padding`）

| 用途 | nodeSpacing | rankSpacing | padding |
|---|---|---|---|
| 常规流程图 | 42 | 58 | 10 |
| 紧凑流程图 | 26 | 44 | 10 |
| 大分层图（业务架构） | 18 | 28 | 8 |

曲线固定 `curve: basis`；固定 `htmlLabels: true`（关了之后 `<br/>` 换行失效）。

## 形状语义

| 形状 | 语法 | 用途 |
|---|---|---|
| 矩形 | `N["…"]` | 服务、单据、步骤（默认） |
| 圆角胶囊 | `N(["需求产生"])` | 流程起点 / 终点 |
| 菱形 | `N{"校验通过?"}` | 判定 |
| 圆柱 | `N[("Elasticsearch")]` | 存储 |
| 分组框 | `subgraph X["组名"] … end` | 分层 / 分域 |
| 空位 | `N["　　"]` + `class N gap` | 撑宽对齐 |

## 图容器与打印

- 图容器：背景 `#fcfdfe`，边框 `1px #e3e7ec`，圆角 6px，内边距 20×16（不加深左侧描边）
- 打印：A4，页边距 13/11/14mm；正文 10.4pt / 1.62 行高；图、表 `break-inside: avoid`

容器样式属于宿主页面（HTML/PDF 构建脚本），不写进 mermaid 源码。
