# 文档配图交付

按 [起稿前梳理](lifecycle.md#起稿前梳理) 从正文提取本图要回答的问题和必须体现在图中的角色、边界、分支或消息，再确定图种。把这些事实写入 JSON 清单。正文引用路径相对于清单所在目录，从标准输入读取清单时则相对于当前工作目录。用户明确说了图种或风格时，在命令中保留原话 `--request "原始绘图要求"`，路由会与清单图种核对。

在对应需求文档旁建立 `diagrams/`。同一张图使用同一文件名，正文引用 `png/` 中的成图，重绘读取 `sources/` 中的图源。例如正文使用 `![试穿时序](diagrams/png/try-on.png)`，对应图源为 `diagrams/sources/try-on.mmd`。

下列试穿时序示例从需求目录运行，角色 ID 与 Mermaid 源稿一致。把示例引用和消息替换为实际文档内容。

```json
{
  "kind": "sequence",
  "references": [{"file": "方案.md", "contains": "失败时释放冻结"}],
  "messages": [
    {"from": "U", "to": "J", "arrow": "->>", "contains": "按 taskId 轮询"},
    {"from": "J", "to": "U", "arrow": "-->>", "contains": "返回任务状态"}
  ],
  "exclusive": [["核销冻结", "释放冻结"]]
}
```

| 图种 | kind | 清单字段 |
|---|---|---|
| 功能、业务、应用、技术、数据架构 | functional / business / application / tech / data | `nodes` 写必须出现的节点 ID；功能图须声明能力所属域 `membership`；按正文补 `connections`、`boundaries` |
| 部署架构 | deploy | `nodes`、`boundaries`、`connections` 和 `membership` 均需声明；边界引用 `style: boundary` 的分组 |
| 业务交互、服务交互、流程、泳道 | business-interaction / service-interaction / flow / swimlane | `nodes` 和 `connections`；连线为 `{"from":"A","to":"B"}`，可加 `style`；流程源码另声明起终点 |
| 时序 | sequence | `messages` 按预期顺序写调用方、目标和消息片段；用 `arrow` 指定同步 `->>`、异步 `-)` 或响应 `-->>`；`exclusive` 声明必须落在不同 alt 分支的关键词 |
| 状态机 | state | `transitions` 按源码完整行写必须出现的状态转换 |

`membership` 的每项为 `{"group":"功能域或网络边界 ID","node":"节点 ID"}`。

```sh
python3 /path/to/diagram-studio/scripts/route.py deliver diagrams/sources/try-on.mmd \
  --contract - -o diagrams/png/try-on.png < "$work/交付约束.json"
```

`$work` 是当次专用临时目录。按最终栏宽目检后，将配图用于正文，并清理本次临时文件。手绘在子命令前加 `--style hand`。如果交付的是 Mermaid 文件，按 [Mermaid 原生绘图](mermaid.md) 验证并将最终 `.mmd` 保存到 `diagrams/sources/`。

数据库关系图清单使用 `kind: entity-relationship`。填写 `nodes`（表 ID）和 `relations`（含 `from`、`cardinality`、`to` 的对象）。例如 `{"from":"CUSTOMER","cardinality":"||..o{","to":"SALES_ORDER"}`。基数与源码逐项核对。

生命周期视图清单使用以下字段。

| kind | 必填字段 |
|---|---|
| `use-case` / `system-context` | `nodes`、`boundaries`、`membership`、`connections` |
| `change-impact` | `focus`（变更起点 ID）、`nodes`、`connections` |

连线约束可用 `contains` 核对交互或影响标签。用例关系的方向字段按源码用角色 → 用例登记，图上显示无箭头线。

## 复核与留档

`render` 和 `deliver` 默认清理本次临时文件和当前成图对应的凭据。`deliver` 成功后默认清理同目录、同名的 `配图.contract.json`，其他显式清单路径作为输入保留。`--finalize` 可在 PNG 验收并发布后删除本次指定的单图 `.json` 或 `.mmd` 图源，适用于用户明确要求定稿的图。

用户要求后续复核时，出图加 `--keep-receipts`，保留图源和相应的验收文件：

- `render --verify` 需要图源、PNG 和同名的 `*.png.evidence.json`。
- `deliver --verify` 需要图源、成图、交付清单和与成图同名的 `*.delivery.json`。清单要能定位到原正文。若清单需要长期归档，先确定归档位置和正文引用，再按该清单运行 `deliver`，确保留存的凭据匹配清单内容。
