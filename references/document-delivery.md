# 文档配图交付

按 [起稿前梳理](lifecycle.md#起稿前梳理) 从正文提取本图要回答的问题和必须体现在图中的角色、边界、分支或消息，再确定图种。把这些事实写入 JSON 清单。正文引用路径相对于清单所在目录，从标准输入读取清单时则相对于当前工作目录。用户明确说了图种或风格时，在命令中保留原话 `--request "原始绘图要求"`，路由会与清单图种核对。

在对应需求文档旁建立 `diagrams/`。同一张图使用同一文件名，正文引用 `png/` 中的成图，重绘读取 `sources/` 中的图源。例如正文使用 `![试穿时序](diagrams/png/try-on.png)`，对应图源为 `diagrams/sources/try-on.mmd`。

下列试穿时序示例从需求目录运行，直接把验收清单传给 CLI。角色 ID 与 Mermaid 源稿一致。把示例引用和消息替换为实际文档内容。

```sh
python3 /path/to/diagram-studio/scripts/route.py deliver diagrams/sources/try-on.mmd \
  --contract - -o diagrams/png/try-on.png <<'JSON'
{
  "kind": "sequence",
  "references": [{"file": "方案.md", "contains": "失败时释放冻结"}],
  "messages": [
    {"from": "U", "to": "J", "arrow": "->>", "contains": "按 taskId 轮询"},
    {"from": "J", "to": "U", "arrow": "-->>", "contains": "返回任务状态"}
  ],
  "exclusive": [["核销冻结", "释放冻结"]]
}
JSON
```

| 图种 | kind | 清单字段 |
|---|---|---|
| 功能、业务、应用、技术、数据架构 | functional / business / application / tech / data | `nodes` 写必须出现的节点 ID；功能图须声明能力所属域 `membership`；按正文补 `connections`、`boundaries` |
| 部署架构 | deploy | `nodes`、`boundaries`、`connections` 和 `membership` 均需声明；边界引用 `style: boundary` 的分组 |
| 业务交互、服务交互、流程、泳道 | business-interaction / service-interaction / flow / swimlane | `nodes` 和 `connections`；连线为 `{"from":"A","to":"B"}`，可加 `style`；流程源码另声明起终点 |
| 时序 | sequence | `messages` 按预期顺序写调用方、目标和消息片段；用 `arrow` 指定同步 `->>`、异步 `-)` 或响应 `-->>`；`exclusive` 声明必须落在不同 alt 分支的关键词 |
| 状态机 | state | `transitions` 按源码完整行写必须出现的状态转换 |

`membership` 的每项为 `{"group":"功能域或网络边界 ID","node":"节点 ID"}`。

WBS 与功能树的 `kind` 分别为 `wbs` 和 `functional-tree`，使用 `nodes` 核对必需节点，使用 `connections` 的 `from` / `to` 核对直接归属。甘特图用 `kind: gantt`，在 `tasks` 中约定 `id`、`start`、`end`，或在 `milestones` 中约定 `id`、`date`。发布回滚泳道用 `kind: release-swimlane`，支持流程的必经节点、回退和禁用连线规则，并按泳道核对责任归属。

故事地图、思维导图、任务网络、迁移矩阵、预研路线和研究框架使用各自模板名作为 `kind`，支持 `nodes` 和 `connections`。故事与迁移卡片的关系从所属行、列指向卡片。任务网络核对前置到后续的方向，研究图核对阶段、实验或方法的对应关系。故障时间线用 `kind: incident-timeline`，至少提供 `events` 的事件 `id` 和原始带时区 `at`，也可约束相邻事件的次序。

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

按最终栏宽目检后，将配图用于正文，并清理本次临时文件。手绘在子命令前加 `--style hand`。如果交付的是 Mermaid 文件，按 [Mermaid 原生绘图](mermaid.md) 验证并将最终 `.mmd` 保存到 `diagrams/sources/`。

数据库关系图清单使用 `kind: entity-relationship`。填写 `nodes`（表 ID）和 `relations`（含 `from`、`cardinality`、`to` 的对象）。例如 `{"from":"CUSTOMER","cardinality":"||..o{","to":"SALES_ORDER"}`。基数与源码逐项核对。

生命周期视图清单使用以下字段。

| kind | 必填字段 |
|---|---|
| `use-case` / `system-context` | `nodes`、`boundaries`、`membership`、`connections` |
| `change-impact` | `focus`（变更起点 ID）、`nodes`、`connections` |

连线约束可用 `contains` 核对交互或影响标签。用例关系的方向字段按源码用角色 → 用例登记，图上显示无箭头线。

## 复核与留档

`render` 和 `deliver` 默认清理本次临时文件和当前成图对应的凭据。`deliver` 成功后会清理传入的同名临时清单，适用于成图所在目录，或 `diagrams/png/` 上一层的 `diagrams/`。其他清单路径作为输入保留。`--finalize` 可在 PNG 验收并发布后删除本次指定的单图 `.json` 或 `.mmd` 图源，适用于用户明确要求定稿的图。

用户明确要求留存复核文件时，才使用 `--keep-receipts` 和持久化清单。该选项会把凭据写在成图旁：

- `render --verify` 需要图源、PNG 和同名的 `*.png.evidence.json`。
- `deliver --verify` 需要图源、成图、交付清单和与成图同名的 `*.delivery.json`。PNG 还需要同一轮出图生成的 `*.png.evidence.json`。清单要能定位到原正文。若清单需要长期归档，先确定归档位置和正文引用，再按该清单运行 `deliver`，确保留存的凭据匹配清单内容。

## 核对关键事实

先从正文提取独立约束再看图源。清单只覆盖已写明的事实。重要关系同时约束两端、方向、行为与条件。下列字段按需加入对应清单。

- 结构化架构、交互、流程和发布回滚泳道可按原文声明 `"symbols":{"topic":"queue","files":"object-storage","report":"document"}`。值为[图例](semantic-components.md)中要求的实际形状名（桶形用 `object-storage`）。`queue` 与 `channel`、`store` 与 `db` 分别是两种外观，指定时精确核对。只列有明确要求的节点。
- 图结构和项目图可加 `"labels":{"apply":"提交报销申请"}`。多图复用规范名称，每张按实际 ID 映射。结构化流程、泳道和架构还可用 `"tones":{"apply":"blue"}` 核对显式语义色。只传本图需要的名称和色值，优先复用项目已有约定，不另存词典。不同抽象层次只比较同一对象的共同事实，黑白稿另查线型。普通泳道可用 `membership` 的 `group` 指定节点的 `lane` 值。
- 时序的 `messages` 必须能沿同一路径顺序匹配。可用 `{"from":"A","to":"B","contains":"核销","branch":"已支付"}` 限定 alt 或 else 条件全文。互斥结果用 `exclusive`，分别检查各路径。直接否定的片段不能证明正向事实，复杂否定、同义词和并行时序仍需对照原文。
- `returns` 给出时，另查返回必经上游节点的隐式回环。审核多入口和跨分支重试时仍应显式列出落点。
- ER 可加 `"fields":[{"entity":"SALES_ORDER","name":"customer_id","type":"bigint","keys":["FK"]}]`。核查两端的关系与字段归属，复合键逐字段列出。外键真实指向须查原模型。
- 甘特可在清单中写 `scale`（`week` 或 `date`），在各任务约束中写 `after` 前置任务 ID 数组。多版核对相同日期和依赖。

连线约束可逐条写 `event`、`guard`、`condition`、`topic` 或 `protocol` 做字段精确匹配。可见的事件或守卫还要核对 `label`。同一文档的多图复用要求中的名称和颜色，使用 `labels`、`tones` 约束对应节点。只取本图用到的条目，不额外生成常驻词典。

## 改绘保护与关键说明

纯视觉改绘先独立保留原图源。使用 `render new.json --baseline old.json -o new.png`，或在 `deliver` 加同一选项。按原图的 ID 核对节点、分区、说明、条件、消息、方向和并行边，允许调整位置、折点、配色和换行。JSON 还核对项目数据中的任务、阶段和层级。Mermaid 按顺序比较语句，忽略注释及独立样式行。改名、移动归属或语句重排也可能提示复核。检查发生在发布前，失败保留已有成图。

当业务内容确需更新时，按新原文重新提取约束，明确哪些旧事实发生变化。不要用新图源充当旧稿。架构、交互、用例、上下文、变更影响、流程和泳道的合约可增补如下字段，按需只写关键节点。

```json
{
  "notes": {"mq": "RocketMQ 投递导入事件"},
  "facts": {"api": ["校验", "创建任务"]},
  "connections": [{"from": "api", "to": "mq", "contains": "发布任务"}]
}
```

- `notes` 要求目标节点完整保留原说明，忽略排版空白。产品名不能取代职责。
- `facts` 按节点核对名称或说明中的各个原文片段，不能用其他节点、直接否定或占位句充数。复杂否定、同义改写和条件归属由作者对照原文复核。
- 条件分支与恢复路径通过 `connections` 的两端、标签及守卫约束。引用正文仍用 `references`。语义校验和几何验收后打开实际交付图片，核对文字完整、方向和条件可辨。

### 将正文片段绑定到可见对象

对需要逐字保留的关键事实，可在架构、交互、流程和泳道等图的 `references` 条目内加 `bind`。每项指定节点或有方向的连线。下例为单条正文引用，其他图种字段仍按上表填写。

```json
{"file":"方案.md","contains":"导入服务创建任务后向导入主题发布任务",
 "bind":[{"node":"api","contains":"创建任务"},
         {"from":"api","to":"mq","contains":"发布任务"}]}
```

检查同时核对原文段落与指定节点的可见名称、说明或指定方向的边标签。标识符、其他节点和反向边不能代替。直接否定将被拦截。原文分散在多处时分别引用。条件、数量、作用范围和相互矛盾的段落仍须结合原文复核。时序、状态、ER 和项目图沿用各自专用验收字段。
