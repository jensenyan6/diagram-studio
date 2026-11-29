# 层带架构图（bands）

适用：业务 / 应用 / 技术 / 数据架构的**全景图**——分层、分模块、谁支撑谁。
不适用：调用时序（用[时序图](sequence.md)）、跨角色流程（用[泳道图](swimlane.md)）、单核心系统（可以用四块模板）。

## 为什么单独做一个图型

架构全景图的通行骨架（来自架构图绘制规范，**不是某几张参考图的模板**）：

1. **横向分层**：层是骨架，自上而下从入口到基础设施
2. **层内分模块**：横排、网格，或再分左右区
3. **跨层能力**：日志、权限这类公共能力，可以用纵向长条表达
4. **侧栏**：角色 / 市场 / 渠道 / 数据源，不参与分层时放两侧
5. **方向按内容定**：层通常上下，层内左右，侧栏纵向；不必强行统一

mermaid 的 subgraph 只能表达第 1、2 条，3、4 没有对应语法。所以用 `scripts/bands.py` + JSON spec。
下面三个示例只用来演示这些表达能力，不是要求按它画——具体分层、模块和配色由你的系统决定。

## 画图原则（来自「如何画好一张架构图」）

- **分层 / 分模块 / 分功能**：层带是分层，层内模块是分模块，模块里的功能写进 items
- **下层支撑上层**：层序从「用户/入口」到「基础设施」自上而下
- **颜色 ≤ 3 种，且有语义**：颜色只表达语义（核心层、公共能力、异常），不表达重要程度；超出 3 种 `--lint` 会 WARN
- **对齐与重复**：层带等宽、模块等宽、层间距一致；层内网格居中，层内分组各自居中，模块高度一致
- **自闭环**：标题 / 副标题说清意图；**不在图上写颜色说明**（红底蓝底之类），颜色只表达语义
- **术语与粒度一致**：同一层的模块是同一层级的东西，不要把「服务」和「某个接口」放一起

## spec

```json
{
  "type": "bands",
  "title": "电商系统架构",
  "subtitle": "横向层带 + 层内模块 + 右侧跨层公共能力",
  "labelOrientation": "horizontal",
  "lanes": [
    { "title": "用户层", "cols": 3, "items": ["Web 商城", "买家 App", "卖家工作台"] },
    { "title": "业务层", "color": "#FFF2CC", "cols": 3,
      "items": ["商品模块", "订单模块", "支付模块", "营销模块", "用户模块", "客服模块"] },
    { "title": "储存层", "cols": 3,
      "items": [{ "label": "MySQL", "shape": "store" }, { "label": "Redis", "shape": "store" }] }
  ],
  "rails": [
    { "title": "日志监控", "from": 1, "to": 2, "color": "#F6B26B" }
  ],
  "sides": [
    { "side": "left", "title": "角色", "items": ["个人开发者", "合作伙伴"] },
    { "side": "right", "title": "渠道", "items": ["钉钉", "小程序"] }
  ],
  "footer": "左右侧栏不参与分层，只回答「谁在用」「从哪触达」。"
}
```

| 字段 | 说明 |
|---|---|
| `lanes[]` | 层带；`title` 必填，`items` 或 `groups` 二选一 |
| `lanes[].color` | 层的语义底色；建议一层强调色即可 |
| `lanes[].cols` | 每行模块数，默认等于模块数（单行） |
| `lanes[].groups` | 层内再分组：`{title, items, cols}`，用于「同一层职责不同」 |
| `items[]` | 字符串，或 `{label, shape}`；`shape`：`box` / `store`（圆柱）/ `oval` / `round` |
| `rails[]` | 右侧跨层竖条：`{title, from, to, color}`，`from/to` 是层下标（0 起） |
| `sides[]` | 左右侧栏：`{side: left/right, title, items}` |
| `labelOrientation` | `horizontal`（默认）或 `vertical`（层名竖排，省宽度） |
| `layerArrows` | 层间箭头，默认 `false`。只有表达跨层调用 / 依赖方向时才设 `"down"` 或 `"up"` |
| `showTitle` | 默认 `false`：左上角不画图名，标题交给文档；需要时设 `true` |
| `legend` / `footer` | **默认不画**（写了也不画）；确需时加 `"showBottomNotes": true` |

## 层间箭头：默认不画

层带表达的是**组成与支撑**，不是流向：

- 上下顺序 + 层间留白已经说明「下层支撑上层」，**默认不画箭头**
- 只有需要明确「请求 / 调用向下」「结果 / 数据向上」时才开：
  `"layerArrows": "down"` 或 `"up"`，箭头含义写进正文（图下不加说明）
- 不要每层都加箭头当装饰；不要用双向箭头（会读成「互相依赖」）
- 箭头只出现在层间空隙的中间，不画贯穿全宽的虚线，避免被误读成流程
- 层间箭头不能替代流程图 / 时序图：重点是顺序、分支、返回时，换图型，不要在层带上堆箭头

```json
{ "type": "bands", "layerArrows": "down", "lanes": [ ... ] }
```

## 运行与验收

```bash
python3 scripts/bands.py spec.json -o bands.png --check
```

输出 2 倍像素 PNG。`--check` 打印：

```text
lint: 全部通过
几何: 通过（37 节点 / 0 箭头 / 画布 812×874）
PNG: bands.png  (820×990 @2x)
```

机查项：层数 > 8、单层模块 > 8、颜色 > 3、层名/模块超宽、`from/to` 越界、元素越界。

## 示例

- `assets/examples/bands-ecommerce-business.json` — 左右角色／渠道与跨层能力
- `assets/examples/bands-tech.json` — 竖排层名与层内分组

## 与其他图型的分工

- 只要层和模块、不要侧栏与跨层条 → 也可以用 mermaid 分层图（标准 Mermaid flowchart 写法）
- 要讲调用顺序 → 时序图
- 要讲跨角色的流程 → 泳道图

同一份 `bands` spec 也可以通过 `route.py --style hand render` 出手绘版（布局一致，只换皮肤）。

定稿模式要求 JSON 根字段 `"perspective": "business"`（也可选 application、tech、deploy）。
通过后生成 PNG 交付证据，可用 `python3 scripts/diagram_evidence.py spec.json bands.png` 校验。
