# 流程图（主流程 / 域内流程 / 单据链）

新图用 `flow-layout.json` 或 `flow-sequence.json`，正交边和验收规则见 [验收规则](../../../../references/quality-gates.md)。下文描述兼容 Mermaid 入口及其历史曲线模板。

适用：讲一条业务怎么从起点走到终点，谁在什么条件下推进到下一步。

## 结构规则

**节点带步骤号**。同一批并行分支共用一个号——`2. 校验通过` 和 `2. 校验失败` 都是 2。
共用编号是在表达"这是一个判定点分出来的两条路"，给成 2 和 3 会让读者以为第二件事发生在第一件事之后。

**按域 `subgraph` 分组，域名带模块名**：`① 订单域 order`。
带上代码里的模块名，读代码的人能把图和包对上，不用再猜。

**判定用菱形，条件写在箭头标签上**，不要写进菱形里。菱形框小，塞长句子会撑成怪形状；箭头标签旁边就是它的去向，读起来也更顺。

**回退分支必须有落点**，并用 `linkStyle <index> stroke:#C0392B,stroke-width:2.4px` 标红。
画成悬空箭头的回退等于没画——读者最关心的恰恰是"失败了会退到哪"。标红让异常路径在缩略图状态下也能一眼看到。

**跨域衔接标明同步还是消息**：`接缝 2 外部系统确认（RocketMQ OrderConfirmMsg）`。
同步和异步的排查方式完全不同，这是图上最该体现的技术信息之一。

**图的编号要和正文对得上**。正文说"第 3 步下单"，图上就得能找到 3。对不上时读者会怀疑自己看错了，而不是怀疑文档写错了。

## 图示规范（形状 / 连线 / 阶段）

| 元素 | 画法 |
|---|---|
| 起止 | 圆角胶囊（`([...])`）；起点写业务事件，终点写业务结果，不写「开始 / 结束」 |
| 步骤 | 矩形，动词开头，一行 ≤ 22 全角字符 |
| 判定 | 菱形，只写问题（问号结尾）；**条件放分支线上**（是 / 否 / 超时） |
| 并行 | 从同一节点分出两条边，或两条边汇入同一节点；不要画成假分支 |
| 阶段 | 阶段之间只留一条主边；**有跨阶段分支 / 回退时不要套 subgraph**（会把布局拉歪），改用步骤号或泳道 / 层带图 |
| 回退 | 沿侧边回到具体落点，红色加粗；不画悬空箭头 |
| 连线 | **平滑弧线**（`curve: "basis"`）：主干竖直、分支自然展开；弧线不得穿过节点，尽量不与其他线交叉 |
| 颜色 | 按语义分色：步骤蓝、判定金、起止绿、异常红；浅底 + 深描边，同色只表达一种语义，不在图上写颜色含义 |

- 填充用同色系浅底（蓝 / 金 / 绿 / 红），描边加深一档；回退线始终红色加粗。
- 主干从起点竖直向下，判定分支向左右展开；回退线走侧边，避免与主干重叠。
- 拐角用平滑弧线（`basis`）比硬折角更易读；弧线仍不得穿过节点或与别的线交叉。
- 一个判定最多两个出口；三个以上说明该拆子流程。
- 节点文字两行封顶；写不下就拆节点，不缩字号。
- 跨阶段 / 跨域的接缝标清同步还是消息。

## 定稿时检查箭头交叉

先保持主干一个方向，再调整分支顺序和汇合点位置。回退箭头沿外侧走，
保留清楚的回退落点。调整后用 `render.py --check --strict-routing` 检查实际 SVG。
机器报告列出相交的边。定稿时还要看分支标签是否压线、箭头是否穿过无关节点、
是否有长距离重叠。业务确需保留的交叉，在交付说明中列出具体边及原因。

## 模板

```mermaid
%%{init: {"themeVariables":{"fontSize":"14px","lineColor":"#8894A2","clusterBkg":"transparent","clusterBorder":"#9AA7B4"},"flowchart":{"curve":"basis","nodeSpacing":38,"rankSpacing":44,"padding":10,"htmlLabels":true}}}%%
flowchart TB
    START(["〈起点〉"]) --> S1
    subgraph D1["① 〈域 / 阶段名〉"]
        S1["1. 〈动作〉<br/>〈结果状态〉"] --> S2{"2. 〈判定〉"}
        S2 -->|"〈条件 A〉"| S3["3. 〈动作〉"]
        S2 -->|"〈条件 B，回退〉"| S4["3. 〈回退落点〉"]
    end
    subgraph D2["② 〈域 / 阶段名〉"]
        S3 --> S5["4. 〈动作〉"]
    end
    S5 --> END(["5. 〈终点〉"])
    classDef entry fill:#E8F1F9,stroke:#5B8DC0,stroke-width:1.4px,color:#2F2F2F
    classDef svc   fill:#E2EEF9,stroke:#2E6DA4,stroke-width:1.7px,color:#2F2F2F
    classDef dec   fill:#F7ECCE,stroke:#B8860B,stroke-width:1.6px,color:#2F2F2F
    classDef err   fill:#F7E2DF,stroke:#C0392B,stroke-width:1.9px,color:#2F2F2F
    classDef ok    fill:#DEECE5,stroke:#2E8B57,stroke-width:2.1px,color:#2F2F2F
    class START,END ok
    class S1,S3,S5 svc
    class S2 dec
    class S4 err
    linkStyle default stroke-width:1.8px
    linkStyle 3 stroke:#C0392B,stroke-width:2.4px
```

兼容 Mermaid 源码可参考 [售后流程示例](../assets/examples/after-sales-flow.md)。新建流程用 `python3 scripts/route.py scaffold flow-layout -o flow.json`。

## linkStyle 序号怎么数

按**源码里箭头出现的顺序**从 0 开始编号，只数箭头，跳过 `subgraph` / `class` / `classDef` / `linkStyle` / `%%` 行。

上面模板里：

| 序号 | 箭头 |
|---|---|
| 0 | `START --> S1` |
| 1 | `S1 --> S2` |
| 2 | `S2 -->\|"〈条件 A〉"\| S3` |
| 3 | `S2 -->\|"〈条件 B，回退〉"\| S4` ← 回退，就是它 |

手数容易错一位，而且中间插入一个节点后所有序号都会漂。用 `python3 scripts/check.py <file> --fix` 自动重算并写回。

## 该类高频坑

| 坑 | 现象 | 处理 |
|---|---|---|
| 回退箭头没标红 | 异常路径混在主干里看不出来 | 每条负向箭头都进 `linkStyle` |
| `linkStyle` 序号漂移 | 改完图后标红标到了正常箭头上 | 改完跑一次 `check.py --fix` |
| 判定条件写在菱形里 | 菱形被撑变形 | 条件移到箭头标签 |
| 跨域衔接不标同步/异步 | 读者按同步理解，实际是 MQ | 接缝处标清（`RocketMQ XxxMsg`） |
| 图编号和正文不一致 | 读者对不上号 | 定稿前通读一遍编号 |
