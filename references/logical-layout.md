# 逻辑行列

用于有清晰行列的 `architecture-view`、`flow-view`、`state-view`。从原文确定对象和关系后写 `layout.rows`，同一子数组表示同一行，相同下标对齐成列，空位用 `null`。每个节点 ID 出现一次。已有坐标图不需要改写。

```json
{
  "type":"flow-view", "perspective":"business",
  "layout":{"rows":[["apply",null],["gate","fix"],["pay",null]]},
  "entrypoints":["apply"], "terminals":["pay"],
  "nodes":[
    {"id":"apply","label":"提交报销申请","shape":"pill"},
    {"id":"gate","label":"凭证齐全？","shape":"decision"},
    {"id":"fix","label":"补齐缺失凭证","tone":"rust"},
    {"id":"pay","label":"转交财务付款","shape":"pill","tone":"sage"}
  ],
  "edges":[
    {"from":"apply","to":"gate"},
    {"from":"gate","to":"pay","label":"是"},
    {"from":"gate","to":"fix","label":"否","style":"negative"},
    {"from":"fix","to":"apply","label":"重新提交","style":"return"}
  ]
}
```

分组可写 `{"id":"sales","label":"销售域","members":["order","price"]}`，成员应在相邻格子内。分组按成员外接矩形留出标题空间，复核有无无关节点被包入。宽高按字符估算，最终按浏览器实际字形检查。可局部指定 `x/y/w/h`、`points` 和 `labelAt`，固定折点用 `keepBends: true`。

先写主路径，再写分支与回路。排线按顺序试直连、折线和外侧通道，复杂交叉、同节点自环或多个共享端口可能需要手选折点。若无安全通道，先换行列或预留空格，再指定局部坐标。不得删除分支规避错误。原生 Mermaid 按其语法自行布局。

## 同源分叉与同目标汇入

流程图与架构图中，行列布局先尝试把两三条同源或同目标、同语义、无标签的普通边排成 T 形，中央可保留直行分支。手排坐标时，渲染器也会尝试共用主干，保留原始图源。跨越障碍、目标端口朝向不一致或业务语义不同则保留独立路径。状态迁移、决策出口和回退不自动合并。

需要明确指定共线关系时，给各条边写相同的非空 `bundle`。每条边仍独立保留 `from/to/style/label`，不要加虚构的汇合服务。行列布局会尝试在源与目标间留一条空走廊，适合两侧各一支、中央可再直行的分叉。密集图按组手排折点，显式写出完全相同的前缀或后缀，包括分叉点。例如 A→B、A→C 都从 `[[100,90],[150,90]]` 出发，再分别转向上、下两个目标。汇入则共享末段。渲染只画一遍公共线段，箭头保留在目标端。用投影后的每条路径反查原关系，不把线上的点当同步条件。

判定的互斥出口、不同事件、协议、主题、事务、安全边界、请求与响应分别走线。需要时在边上写 `condition/event/protocol/topic/transaction/securityBoundary/messageType` 并用原文核对。状态迁移、用例关系、不同消息和多对多连线不合并。没有安全通道时调整行列或拆分支，不能让交叉点看起来像连接点。
