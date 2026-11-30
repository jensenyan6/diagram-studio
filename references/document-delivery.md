# 文档配图交付

按 [起稿前梳理](lifecycle.md#起稿前梳理) 从正文提取本图要回答的问题和必须体现在图中的角色、边界、分支或消息，再确定图种。把这些事实存成 JSON 清单，和源码、成图及交付凭据一同保存。正文引用路径相对于清单所在目录。用户明确说了图种或风格时，在命令中保留原话 `--request "原始绘图要求"`，路由会与清单图种核对。

示例使用试穿时序，角色 ID 与 Mermaid 源稿一致。把示例引用和消息替换为实际文档内容。

```json
{
  "kind": "sequence",
  "references": [{"file": "../方案.md", "contains": "失败时释放冻结"}],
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
python3 scripts/route.py deliver 图源.json --contract 交付约束.json -o 配图.png
python3 scripts/route.py deliver 图源.json --contract 交付约束.json -o 配图.png --verify
```

手绘在子命令前加 `--style hand`。显式 Mermaid 用 `--format mermaid -o 配图.mmd`。交付分别记录渲染、版式和清单检查。Mermaid 交付检查运行库实际渲染，版式由阅读端决定。普通 `render --verify` 用于渲染凭据；文档使用 `deliver --verify`。约束中应写清需要验证的事实，插图前再按最终栏宽目检画面。

数据库关系图清单使用 `kind: entity-relationship`。填写 `nodes`（表 ID）和 `relations`（含 `from`、`cardinality`、`to` 的对象）。例如 `{"from":"CUSTOMER","cardinality":"||..o{","to":"SALES_ORDER"}`。基数与源码逐项核对。

生命周期视图清单使用以下字段。

| kind | 必填字段 |
|---|---|
| `use-case` / `system-context` | `nodes`、`boundaries`、`membership`、`connections` |
| `change-impact` | `focus`（变更起点 ID）、`nodes`、`connections` |

连线约束可用 `contains` 核对交互或影响标签。用例关系的方向字段按源码用角色 → 用例登记，图上显示无箭头线。
