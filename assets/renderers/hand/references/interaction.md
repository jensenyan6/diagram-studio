# 交互图（interaction）

适用：服务 / 组件之间的调用与数据流——谁调用谁、消息怎么走、路径编号（`1.1`、`4.1`）。
节点自由摆放，边上带编号与线型，适合网关类、消息链路类、事件流类架构。

不适用：单条业务主流程（用[流程图](../../standard/references/flowchart.md)）、严格时间顺序（用[时序图](../../standard/references/sequence.md)）、只讲分层组成（用[层带图](../../standard/references/bands.md)）。

## 结构规则

- **节点必须给坐标**：`x` / `y` 是左上角，布局由作者控制；自动布局容易把线拉歪
- **边用正交折线**：默认按相对位置走 L / 肘形；两端在另一轴上有重叠时直接拉直，不画台阶；复杂路径用 `points` 显式给折点
- **线不交叉、不穿节点**：渲染后自检会逐段检查，交叉或穿过节点直接报 WARN
- **编号写在边标签上**：`1.1`、`2`、`4.1`，同一路径共用主编号，子步骤用小数点
- **线型有语义**：实线 = 调用 / 写入；虚线 = 返回 / 异步；加粗或绿色 = 主链路
- **形状**：`service` 圆角矩形、`store` 圆柱、`queue` 队列、`actor` 角色、`platform` 平台条
- **颜色**：主链路一个强调色；节点按类型用同色系浅底（服务蓝 / 存储灰绿 / 队列浅金 / 平台浅蓝），浅底不新增语义；深色主题用 `"theme": "dark"`

## spec

```json
{
  "type": "interaction",
  "title": "社区内容互动",
  "theme": "light",
  "nodes": [
    { "id": "svc", "shape": "service", "label": "互动服务", "sub": "评论 / 点赞", "x": 320, "y": 260, "accent": true },
    { "id": "db", "shape": "store", "label": "互动记录", "x": 40, "y": 260 },
    { "id": "mq", "shape": "queue", "label": "Kafka", "sub": "互动事件", "x": 320, "y": 460 }
  ],
  "edges": [
    { "from": "svc", "to": "db", "label": "2 保存互动记录" },
    { "from": "svc", "to": "mq", "label": "3 事件投递", "dashed": true },
    { "from": "mq", "to": "db", "label": "4 消费", "points": [[430, 536], [430, 620], [220, 620], [220, 344]] }
  ]
}
```

| 字段 | 说明 |
|---|---|
| `nodes[].shape` | `service`（默认）/ `store` / `queue` / `actor` / `platform` |
| `nodes[].accent` | 主链路节点，强调色 |
| `nodes[].w` / `h` | 可选，覆盖自动尺寸 |
| `edges[].label` | 编号 + 短语（≤ 30 单位） |
| `edges[].dashed` | 返回 / 异步 |
| `edges[].both` | 双向 |
| `edges[].points` | 显式折点，`[[x,y], …]`，用来避开交叉 |
| `theme` | `light`（默认）/ `dark` |
| `width` / `height` | 可选，画布边界（默认按节点外沿 + 边距） |

## 运行与验收

```bash
python3 scripts/interaction.py spec.json -o interaction.png --check
```

自检项：节点越界 / 重叠、**连线交叉**、**连线穿过非端点节点**、边端点不存在。

```text
lint: 全部通过
几何: 通过（12 节点 / 12 箭头 / 画布 1308×1012）
```

有交叉时会报：`「inbox→imwe」与「etl→es」交叉`——按提示改 `points`，不要靠缩字号绕开。

## 示例

- [社区内容交互示例](../../standard/assets/examples/interaction-community.json) — 社区内容互动（角色 / 服务 / 队列 / 存储 / 平台，12 条带编号的边）
- 深色主题：`"theme": "dark"`（适合深色幻灯片）
