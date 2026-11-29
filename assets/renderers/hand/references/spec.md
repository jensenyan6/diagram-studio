# spec 字段参考

手绘引擎读取一个 JSON 文件，`type` 决定布局。所有字段除 `type` 外都可省略。

写 spec 之前先过一遍 [extract.md](extract.md)：它说明了每种图型该问哪些问题、答案落到哪个字段。

## 一、通用字段

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `type` | string | 必填 | `flow` / `architecture` / `mermaid` |
| `title` | string | `diagram` | 图标题 |
| `subtitle` | string | 无 | 副标题 |
| `width` | int | 1440 | 画布宽（>= 600）；`flow` 省略时按内容自适应（含标题 / 图例 / 脚注宽度） |
| `height` | int | 900 | 画布高（>= 400）；`flow` 省略时按内容自适应（行 + 失败回路 + 图例 / 脚注） |
| `fills` | bool | true | false = 纯线稿，所有节点取消浅底 |
| `legend` | string | 无 | 默认不画；确需时加 `"showBottomNotes": true` |
| `legendY` | int | flow 800 / architecture 690 | 图例的 y 坐标 |
| `perspective` | string | 无 | 受众视角：`business` / `application` / `tech` / `deploy`；渲染时按视角词表查术语越界（WARN）。给业务看的图必填 business |
| `footer` | string | 无 | 底部结论/证据说明 |
| `footerY` | int | 845 | 底部说明的 y 坐标 |
| `credit` | string | `sketch: rough.js · LXGW WenKai` | 右下角署名 |

## 二、architecture

固定四块：工具层、核心入口、存储、门禁。位置可以用 `toolX/toolY` 等字段微调，一般不用。

| 字段 | 类型 | 说明 |
|---|---|---|
| `tools` | string[] 或 object[] | 左侧工具/入口；对象支持 `{label, kind}` |
| `toolsLabel` | string | 工具组标题 |
| `toolsNote` | string | 工具组下方说明 |
| `core` | object | 核心入口：`{title, subtitle, items[], kind}` |
| `store` | object | 存储：`{title, subtitle, items[]}` |
| `store.items` | array | 每项 `{label, sub, kind}` 或字符串 |
| `gates` | object | 门禁：`{title, items[]}` |
| `gates.items` | array | 每项 `{label, sub, kind}` 或字符串 |
| `storeWriteLabel` | string | 核心→存储的箭头文字 |
| `storeReadLabel` | string | 存储→核心的箭头文字 |

`kind` 可用：`core / svc / entry / store / mw / dec / err / ok`。

## 三、flow

按 `columns` 做蛇形布局：第一行从左到右，第二行从右到左，最后 `done` 在左下角。

| 字段 | 类型 | 说明 |
|---|---|---|
| `columns` | int | 每行格位，默认 6；阶段上限 `2*columns - 2` |
| `stages` | array | 阶段列表，顺序即流程顺序 |
| `done` | object 或 false | 终态；`{title, sub, kind}`，默认 `.ok` |
| `failure` | object | 失败回路：`{text, sub, target}`，`target` 是阶段 id |
| `levels` | string[] | 底部级别路径说明 |
| `levelsTitle` | string | 默认「级别决定路径」 |
| `chipWidth` | int | 门禁标签宽，默认 92 |
| `gap` | int | 阶段水平间距，默认 38 |
| `boxWidth` | int | 阶段框宽的**下限**，可省略。默认按每个阶段自己的标题 / 副标题 / 编号实测宽度定宽，上限是栅格单列宽度 `(width - 2×margin - (columns-1)×gap) / columns` |
| `boxHeight` | int | 有副标题时的阶段框高，默认 78 |
| `boxMinHeight` | int | 只有标题时的阶段框高，默认 64 |
| `row1Y` | int | 第一行 y，默认 180 |
| `row2Y` | int | 第二行 y，默认 430 |

### stage 字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | 阶段标识；自动生成「1 · id」编号 |
| `label` | string | 覆盖自动编号 |
| `title` | string | 中文标题（节点主文字） |
| `sub` | string | 一行说明 |
| `kind` | string | 语义色，默认 `svc` |
| `gate` | string | 门禁标签，如 `doc` / `plan` / `rule` / `build` / `test` / `confirm` |
| `gateKind` | string | 门禁标签颜色，默认 `dec`；`confirm` 自动用 `entry` |

### 布局限制

`stages` 最多 `2*columns - 2` 个。超过时：

- 增大 `columns`（例如 10 个阶段用 6 列）；
- 或拆成两张图（不要硬塞）。

错误信息会给出当前数量和上限。

**文字多不会撑破框**：每个阶段先按内容定宽（上限是单列宽度），到上限后标题与 `sub` 自动折行，
框高按行数增加，左上角的步骤编号会预留自己的位置。`boxWidth` 只是宽度下限，不是固定值。

## 四、mermaid

与标准版共用 Mermaid 源码排版，再把手绘皮肤套上去。
适合分层架构（层框）、带判定菱形 / 跨域分组 / 红色回退路径的流程图——这些结构
`flow` 和 `architecture` 表达不了。

| 字段 | 类型 | 说明 |
|---|---|---|
| `source` | string | 必填，mermaid 源码（含 `flowchart` 行、`%%{init}%%`、`classDef`）。可从模板目录复制 |
| `frame` | string | `full` 画图名；`none` 只出图本身。图例 / 脚注 / 署名默认一律不画 |
| `width` | int | 画布最小宽度。`full` 默认 1440；`none` 默认按图宽 + 112 收紧 |
| `head` | int | 标题区高度，默认 160（仅 `full`） |
| `legend` | string | 图例文字（仅 `full`） |
| `footer` | string | 底部说明（仅 `full`） |

- **不用填 `height`**：画布高度按 mermaid 的实际排版自动计算。
- **支持两类源码**：`flowchart`（判定、分组、回退）与 `sequenceDiagram`（参与者、泳道、消息、Note）。
  时序图的手绘皮肤会重画参与者框、泳道虚线、消息箭头与 Note 底。
- **时序图必须有序号**：源码里写了 `autonumber` 就照用；没有、且消息文本也不以数字开头时，
  皮肤自动补一行 `autonumber`（1、2、3…）。要用规范推荐的「阶段.序号」就在消息文本里手写
  `1.1 …`，此时不会再自动编号。
- **时序图线型按语义**：`->>` 请求 / 同步 = 实线，`-->>` 返回 / 响应 = 虚线；不按左右方向机械判断。
  `actor` 小人、`activate/deactivate` 激活条、`alt / else / loop / par` 框都会转成手绘。
- **箭头落点**：皮肤按消息端点重建激活条——每列按阶段 Note 分簇、每簇一段，条顶/条底与首末
  箭头平齐；同一生命线可多段。条宽 10px，不透明填充 `#C9DCEF`、描边 `#7C93B0`；条内不显示生命线；
  单端点簇最小高度 26px。源码 `activate/deactivate` 只作语义说明。悬空会在 `--lint` 时报警。
  文字压在激活条上时自动垫纸色底（条在字处断开），不遮字。
  生命线不穿进上下参与者框；自调用画成规整矩形回环。
- **小人按需使用**：只有真人角色写 `actor`（画小人），系统 / 服务写 `participant`（画方框）。
- 字体由皮肤统一注入：源码里没有 `fontFamily` 也不用管，皮肤会把手写体合并进 `%%{init}%%`，
  保证「量宽」和「渲染」用同一套字体（否则中文会溢出框）。
- `~~~` 隐形连线不会画出来；判定菱形按 `polygon` 识别，起止节点按圆角半径识别后画成胶囊。
- 依赖：`mermaid.min.js`（10.9.8）。从包内 `assets/mermaid.min.js` 加载并校验。
- 两种风格使用同一份源码，保留相同的节点和连接关系。

## 五、swimlane

跨角色 / 跨部门的泳道图。列 = 泳道，行 = 步骤。
同一份 spec 也能通过 `route.py render` 出标准线稿版。

| 字段 | 类型 | 说明 |
|---|---|---|
| `lanes` | array | 必填，泳道名或 `{id, title}`；列宽由内容决定，所有列统一宽度 |
| `nodes` | array | 必填，顺序即主路径；每项 `{id, lane, title, sub?, shape?, kind?}` |
| `nodes[].shape` | string | `box`（默认）/ `decision`（菱形）/ `start` / `end`（胶囊） |
| `nodes[].kind` | string | `entry / svc / core / mw / store / dec / err / ok` |
| `edges` | array | `{from, to, label?, }`；`to` 写在 `from` 前面 = 回退，画红色虚线 |
| `phases` | array | 可选，左侧阶段条：`{title, from, to}`，`from` / `to` 是 rank（1 起） |
| `frame` | string | `full` 画标题；图例默认不画。`none` 只出图 |
| `fills` | bool | `false` = 纯线稿（泳道图默认就是描边） |

- 同一泳道、同一行的多个节点并排显示（判定后的两条分支）。
- 判定条件写在边的 `label` 上（`Y` / `N` / `超时`），不要塞进菱形。
- 回退边会标红，spec 里加 `legend` 说明。
- 画布尺寸按内容自动计算，不用填 `height`。

## 六、bands

层带架构全景图：横向分层 + 层内模块/分组 + 跨层竖条 + 左右侧栏。
与标准版的 `bands` 共用同一份 spec，布局一致、只换皮肤。

| 字段 | 说明 |
|---|---|
| `lanes[]` | 层带；每项 `{title, color?, cols?, items[] 或 groups[]}` |
| `lanes[].groups` | 层内分组：`{title, cols, items}` |
| `items[]` | 字符串，或 `{label, shape}`；`shape`：`box` / `store` / `oval` / `round` |
| `rails[]` | 右侧跨层竖条：`{title, from, to, color?}`，`from/to` 是层下标（0 起） |
| `sides[]` | 左右侧栏：`{side: left/right, title, items}` |
| `labelOrientation` | `horizontal`（默认）/ `vertical`（层名竖排） |
| `layerArrows` | 层间箭头，默认 `false`；只有表达跨层调用 / 数据方向时才设 `"down"` / `"up"` |
| `legend` / `footer` | 默认不画；确需时加 `"showBottomNotes": true` |
| `showTitle` | 默认 `false`：左上角不画图名，标题交给文档 |

- 颜色 ≤ 3 种、层数 ≤ 8、单层模块 ≤ 8（`--lint` 会查）
- 示例只演示能力，不是模板：分层、模块、配色按系统实际情况定
- 画之前先读 [architecture.md](architecture.md)（受众 → 视角 → 架构类型 → 图型）

## 七、interaction

服务交互图：节点给坐标自由摆放，边带编号 / 线型 / 方向；与 standards 的 interaction 共用 spec。

| 字段 | 说明 |
|---|---|
| `nodes[].shape` | `service`（默认）/ `store` / `queue` / `actor` / `platform` |
| `nodes[].accent` | 主链路节点 |
| `nodes[].w` / `h` | 可选尺寸 |
| `edges[].label` | 编号 + 短语 |
| `edges[].dashed` | 返回 / 异步 |
| `edges[].both` | 双向 |
| `edges[].points` | 显式折点，用来避开交叉 |
| `theme` | `light`（默认）/ `dark` |
| `showTitle` | 默认 `false`：图内不画标题 |

- 端点自动吸附到节点边界，箭头贴边；自检会报「连线交叉 / 穿过节点 / 绕回节点内部」
- 画之前先读 [interaction.md](interaction.md)

## 八、gantt

甘特图：左侧阶段列 + 顶部时间轴 + 行内箭头条 + 里程碑；与 standards 的 gantt 共用 spec。

| 字段 | 说明 |
|---|---|
| `scale.label` / `scale.count` | 时间轴名称 / 列数（1–24） |
| `scale.ticks` | 可选刻度文字，长度等于 count |
| `rows[].label` | 阶段名 |
| `rows[].bars[]` | 该行条形；一条一个任务 |
| `bars[].label` | 条内文字 |
| `bars[].start` / `end` | 月份，1 起、含端点，可带小数 |
| `bars[].color` | 可选，覆盖默认配色 |
| `bars[].at` / `milestone` | 里程碑：月份 + `milestone: true` |
| `showTitle` | 默认 `false`；`true` 时居中画标题 |

- 行数 ≤ 12；同一行条形不得重叠；`end` 必须大于 `start`
- 条形标签优先放条内，放不下自动移到条外；不裁字

## 九、示例

完整可运行示例：

- [旧顺序流程示例](../assets/examples/flow.json)
- [旧固定四块架构示例](../assets/examples/architecture.json)

新版起稿（旧 JSON 渲染格式见上面的示例）：

```bash
python3 scripts/route.py scaffold flow-layout -o my-flow.json
python3 scripts/route.py scaffold architecture-business -o my-arch.json
```
