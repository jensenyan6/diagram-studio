# 泳道图（跨职能流程图）

适用：讲**跨角色 / 跨部门的流程**——谁在哪个环节做什么、责任在哪儿交接、异常退回给谁。
例：用户 / 平台 / 商家 / 骑手；产品 / 设计 / 研发 / 测试。

不适用：单角色的步骤流（用[流程图](flowchart.md)）；一次请求在服务间的消息时序（用[时序图](sequence.md)）。

## 为什么不用 mermaid

mermaid 没有原生泳道。用 `subgraph` 竖排模拟时，跨泳道的边会把列拉歪（列宽和纵向位置都不受控），
出图不是规整的表格。所以泳道图走独立渲染器：`scripts/swimlane.py` + JSON spec。

## 结构规则

- **列 = 泳道（角色）**，从左到右按「需求方 → 平台 → 供应方 → 外部」排；
- **行 = 步骤**，同一行表示同一时间层的动作；
- **`nodes` 的书写顺序就是主路径顺序**：边的终点写在起点后面 = 向下；写在前面 = 回退，自动画成红色虚线；
- 同一泳道、同一行的多个节点并排显示（判定后的两条分支）；
- 判定用 `shape: "decision"`（菱形），条件写在边的 `label` 上（`Y` / `N` / `超时`）；
- 起止节点用 `shape: "start"` / `"end"`，画成胶囊；
- 泳道等宽：列宽由最挤的一行决定，所有列统一宽度——宽度不携带信息；
- 可选 `phases`：左侧竖直阶段条，按 rank 区间分段（`from` / `to` 从 1 开始）。

## spec

```json
{
  "type": "swimlane",
  "title": "外卖订单流程",
  "lanes": ["用户", "平台", "商家", "骑手"],
  "nodes": [
    { "id": "u1", "lane": "用户", "title": "用户下单", "shape": "start", "kind": "entry" },
    { "id": "u2", "lane": "用户", "title": "支付", "kind": "svc" },
    { "id": "p1", "lane": "平台", "title": "向商家派单", "kind": "svc" },
    { "id": "m1", "lane": "商家", "title": "是否接单？", "shape": "decision", "kind": "dec" },
    { "id": "m2", "lane": "商家", "title": "取消订单，通知用户", "kind": "err" },
    { "id": "m3", "lane": "商家", "title": "接单", "kind": "svc" }
  ],
  "edges": [
    { "from": "u1", "to": "u2" },
    { "from": "u2", "to": "p1", "label": "下单" },
    { "from": "p1", "to": "m1", "label": "派单" },
    { "from": "m1", "to": "m2", "label": "N" },
    { "from": "m1", "to": "m3", "label": "Y" }
  ],
  "phases": [{ "title": "接单", "from": 1, "to": 4 }],
  "legend": "红色虚线 = 回退 / 异常路径"
}
```

| 字段 | 说明 |
|---|---|
| `lanes` | 泳道，字符串或 `{id,title}`；列宽自动 |
| `nodes[].lane` | 必须是 lanes 里的 id 或标题 |
| `nodes[].shape` | `box`（默认）/ `decision` / `start` / `end` |
| `nodes[].kind` | `entry / svc / core / mw / store / dec / err / ok` |
| `edges[].label` | 写在横段上方（`Y` / `N` / `异步`…） |
| `phases` | 左侧阶段条；`from` / `to` 是 rank（1 起） |
| `frame` | `full`（默认）画标题；图例 / 脚注默认不画；`none` 只出图 |

## 运行与验收

```bash
python3 scripts/swimlane.py spec.json -o swimlane.png --check
```

输出的 PNG 是 2 倍像素。`--check` 会打印：

```text
lint: 全部通过
几何: 通过（15 节点 / 15 箭头 / 画布 1352×1514）
PNG: swimlane.png  (1360×1522 @2x)
```

机查项：节点越界、节点重叠、图名编号、标签宽度（≤44 单位）、回退边缺图例、非法 kind / shape。

## 手绘输出

在 Skill 根目录用同一份 spec 出**手绘版**。

```bash
python3 scripts/route.py --style hand render spec.json -o swimlane-sketch.png
```

布局逐节点一致，只换皮肤（rough.js 线条 + 浅底）。两套图不要混在同一份文档里。
