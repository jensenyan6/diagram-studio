## 如何改模板

模板的样例内容用于起稿。坐标原点在左上，`x/y/w/h` 用像素。标准和手绘共用一份 JSON，通过 `--style` 选风格。

- `type` 为 `architecture-view`、`flow-view` 或 `state-view`。架构的 `view` 为 `functional/business/application/tech/data/deploy/runtime/service-interaction`，对应 `perspective` 为 `business/business/application/tech/tech/deploy/runtime/tech`（`runtime` 视图同时兼容 `application/tech/business/deploy` 视角）。另有 `use-case/system-context/change-impact`，对应 `business/application/tech`。流程须声明视角，状态机视角可选。
- `theme`（或 `profile`）可选 `semantic-runtime`，启用宽松白底、彩色虚线分区（弱于主链）与精修语义配色；`sectionColors` 可覆盖各分区 `[#边框色, #标题色]`，`frames` 可绘制内部放大子区域 `[x, y, w, h, label]`。
- `nodes` 支持公共语义化组件字段：`component`（语义标识，未注册时自动回退为标准形状）、`contour`（18 种原生特殊轮廓，见 [语义化组件库](semantic-components.md)）、`contourSize`、`emphasis`，以及可选顶栏 `role: "header"` 与离线图标 `brands`。图源顶层可用 `components` 声明局部扩展映射。
- `groups` 包含 `id,label,x,y,w,h,tone,style`。样式为 `rail/header/panel/boundary`。用包含关系表达分层和分组，避免组框部分相交。外层容器可用 `filled: false` 留白，让颜色集中到内部分组。
- `nodes` 包含唯一 `id`、`label,x,y,w,h,tone`。可加 `note`，节点主标题或备注各最多两行；形状为 `box/pill/decision/subprocess/store/queue/document/folder/actor/ellipse/initial/final`，其中 `store` 是竖向圆柱（对象存储加 `storageKind: "object"`），`queue` 是横向消息通道，`subprocess` 是双竖线子流程，`document/folder` 表示单份文档和目录，`actor/ellipse` 表示参与者和用例。`initial` / `final` 为状态机专用的实心起始圆点与双圈终态圆（`label` 可留空或写简短字放在圆外侧）。缺省节点近白底，`filled: true` 用该色浅底，`strong: true` 用深底白字。组也支持 `strong`。
- `tone` 只用命名色 `gray/blue/sand/sage/plum/indigo/rust`。颜色对应域、系统职责或流程状态，同一图里用途一致；深色集中用在关键组标题或完成节点。
- `edges` 指定 `from/to` 和正交 `points: [[x,y],...]`，首末点位于对应节点可入射的边上。样式为 `normal/async/negative/return`；带标签时提供 `labelAt`。同一行或列的连线优先附着边缘中心并直接连接。确需固定端口或折点时给边加 `keepBends: true`，确需固定位置时给节点加 `keepPosition: true`。默认用箭头标签直接说明动作。只有需要解释特殊符号时才使用 `legend`（可选的 `[线型,说明]` 数组）。
- 流程须声明 `entrypoints` 和 `terminals`。两者都是节点 ID 数组，用于检查所有节点能否从真实入口到达，并走向至少一个终点。外部重试触发点可单独列为入口。
- 更新节点尺寸或位置后同步更新连线。业务视图用业务词。流程判定写明各出口条件，重试关联真实阶段。

## 结构化图的色彩层次

分组底色最浅，组标题用同色浅条，普通节点用近白或语义浅底。深底用于主路径上的重点节点或关键层标题。模板色仅供参考。按图内实际含义建立颜色映射，同一语义复用颜色，并用形状、线型或文字保留提示。

节点与分组文字需达到 4.5:1 的前景和背景对比度。组标题、箭头和边标签分别留出空间。遇到连线横穿组标题时调整走线或预留通道。
