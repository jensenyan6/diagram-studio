# 状态机

适用：讲一个单据/实体的状态怎么流转，尤其是**容易搞混的状态对**。

## 先判断该不该画

用户点名状态图时按要求绘制。自主配图时可略去单一直线路径——`待审批 → 已通过 → 已完成` 这种用一句话带过就行。画出来只增加篇幅，不增加信息。

以下两种情形尤其适合画图：

- **有容易混的状态对**（`部分收货` vs `全部收货`、`已发货` vs `已签收`），图上并排放着，读者一眼看出差别
- **有两条线并行**（正常流 + 回退流 / 超时流），主干之外还有别的走法

普通状态间标出原文触发事件。确认无事件自动转移时可在 JSON 边上写 `automatic: true`。初始点无入边，终止点无出边。

## 结构规则

**只画会流转的状态**。代码里定义了但从没被写入过的枚举值（`DRAFT`、`REJECT`）不进图，在 note 里用一句话说明它没被使用。
把它们画进去的代价是：读者会以为真有这条路径，然后去代码里找，找不到，最后对整张图失去信任。

有原始枚举时可使用 `中文名(码值) 枚举名`，不得补造码值：`待审批(2) WAIT_AUDIT`。
带枚举名是为了读代码时能直接对上——中文名是讲解用的，枚举名是核对用的。

**箭头带步骤编号**，并行分支共用一号（同[流程图](flowchart.md)的编号逻辑：同一个触发点分出的路是同一件事的两面，不该给两个号）。

**note 只写"看错会出事"的辨析，≤4 行**。note 是图里唯一能放段落文字的地方，写流水账会挤掉图本身。

**不写**：小标题不要抄图名；图里已经表达出来的规律不要在正文再列一遍。重复会让读者以为第二次出现的是补充信息。

## 结构化 JSON（PNG 默认，标准 / 手绘通用）

PNG 状态机默认使用 `type: "state-view"` 的结构化 JSON，正交直角走线、无交叉、清晰主干：

- 起点使用 `shape: "initial"`（实心圆点 `●`），终点使用 `shape: "final"`（双圈同心圆 `◉`），并分别列入 `entrypoints` 与 `terminals`。
- 状态卡片用 `shape: "box"` + `filled: true`，按状态语义选柔和浅底令牌色：核心进行中 `blue`、等待/审批/返工 `sand`、修复/售后中间态 `plum`、异常/阻塞/关闭 `rust`、完成/归档 `sage`。
- 不套多余外层分组大框，主生命周期沿横向或纵向拉直成一条主干，异常与回退状态就近排在两侧或下方，回流边用 `style: "return"`（虚线），异常/取消/熔断边用 `style: "negative"`。
- 复制模板起稿：`python3 scripts/route.py scaffold state-machine -o state-machine.json`（模板见 [assets/templates/sources/state-machine.json](../../../templates/sources/state-machine.json)）。

## Mermaid 模板（原生 Mermaid 交付时使用）

显式要求输出 Mermaid 源码时使用 `stateDiagram-v2`（也支持将 `state-view` JSON 直接导出为 `stateDiagram-v2`）：

```mermaid
%%{init: {"themeVariables":{"fontSize":"14px","lineColor":"#8894A2"}}}%%
stateDiagram-v2
    state "〈中文名〉(〈码值〉) 〈枚举名〉" as S1
    state "〈中文名〉(〈码值〉) 〈枚举名〉" as S2
    state "〈中文名〉(〈码值〉) 〈枚举名〉" as S3

    [*] --> S1
    S1 --> S2: 1. 〈触发动作〉
    S2 --> S3: 2. 〈触发动作〉
    S2 --> S1: 2. 〈回退动作〉

    note right of S2
        〈只写"看错会出事"的辨析，≤4 行〉
    end note
    classDef stateOk fill:none,stroke:#2E8B57,stroke-width:2.1px
    classDef stateBad fill:none,stroke:#C0392B,stroke-width:1.9px
    class S3 stateOk
    class S1 stateBad
```

原生 Mermaid 状态机只用两个 classDef：`stateOk`（终态/成功）和 `stateBad`（异常态）。别给中间态上色——中间态之间的区别应该由位置和箭头表达，不该由颜色表达，否则读者会花时间解读并不存在的语义。

## 该类高频坑

| 坑 | 现象 | 处理 |
|---|---|---|
| 画了从没写入过的枚举 | 读者去代码里找，找不到 | 只画会流转的，其余在 note 里说明 |
| 状态标签只有中文名 | 读代码时对不上号 | 写成 `中文名(码值) 枚举名` |
| note 写成段落 | 挤掉图本身 | 只留"看错会出事"的辨析，≤4 行 |
| 给中间态上色 | 读者过度解读 | 只有终态 / 异常态上色 |
| 画了直线型状态机 | 白占篇幅 | 一句话带过 |
