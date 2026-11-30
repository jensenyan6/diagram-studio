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

## 正文中的禁止路径、回退与互斥

涉及付款、变更或审批等关键流程时，逐条把正文的必经步骤与回退落点写进清单。

| 要复核的事实 | 清单字段与检查方式 |
|---|---|
| 所有入口到完成支付都要经过审批 | `required_checkpoints` 写 `{"via":"approve","to":"paid"}`。默认检查源码声明的所有入口和全部方向路径，可加 `"from":"apply"` 只检查指定起点。直接跳过审批、经其他节点绕过审批或从另一入口跳过审批都会失败。 |
| 补充材料后回到受理 | `returns` 逐条列出 `style: return` 的起点、落点和必要标签，例如 `{"from":"supplement","to":"review","label":"重新提交"}`。指定时覆盖图中全部回退线，`[]` 表示禁止回退线。 |
| 客户不得直接调用财务 | `forbidden_connections` 写 `{"from":"customer","to":"finance"}`。可以限定 `style`、完整 `label` 或包含文字 `contains`。 |
| 交互图只能出现已约定的连线 | 设 `"exact_connections":true`，在 `connections` 中列齐允许关系。按方向逐条对应。相同起止点有多条边时，用 `style` 或 `label` 区分，同一规则匹配多条边也会失败。 |
| 核销和释放必须互斥 | `exclusive` 的两项可以写 `{"from":"API","to":"Quota","contains":"核销冻结"}` 与 `{"from":"API","to":"Quota","contains":"释放冻结"}`。同名提示消息不会混入这对约束。每次匹配的结果都须分属同一个 `alt` 的不同分支。 |

只有部分交互关系有明确约束时，可继续用 `connections` 核对必需边，并用 `forbidden_connections` 写关键禁用边。需要约束回退时，箭头须直接连接到真实目标节点，并在源稿中标为 `style: return`。旧清单仍可使用 `exclusive` 的关键词数组。关键词容易与同名提示混淆时，优先用消息对象。

```sh
python3 scripts/route.py deliver 图源.json --contract 交付约束.json -o 配图.png
python3 scripts/route.py deliver 图源.json --contract 交付约束.json -o 配图.png --verify
```

手绘在子命令前加 `--style hand`。显式 Mermaid 用 `--format mermaid -o 配图.mmd`。交付分别记录渲染、版式和清单检查。Mermaid 交付检查运行库实际渲染，版式由阅读端决定。普通 `render --verify` 用于渲染凭据；文档使用 `deliver --verify`。PNG 需同时保留渲染和文档交付凭据，两份均通过才算复核完成。约束中应写清需要验证的事实，插图前再按最终栏宽目检画面。

数据库关系图清单使用 `kind: entity-relationship`。填写 `nodes`（表 ID）和 `relations`（含 `from`、`cardinality`、`to` 的对象）。例如 `{"from":"CUSTOMER","cardinality":"||..o{","to":"SALES_ORDER"}`。基数与源码逐项核对。

生命周期视图清单使用以下字段。

| kind | 必填字段 |
|---|---|
| `use-case` / `system-context` | `nodes`、`boundaries`、`membership`、`connections` |
| `change-impact` | `focus`（变更起点 ID）、`nodes`、`connections` |

连线约束可用 `contains` 核对交互或影响标签。用例关系的方向字段按源码用角色 → 用例登记，图上显示无箭头线。
