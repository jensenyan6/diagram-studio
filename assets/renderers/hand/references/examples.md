# 手绘示例

新架构图和流程图使用 `assets/templates/sources/` 的新版模板。以下源码用于了解专用或兼容格式，可按需重新渲染。

| 源码 | 结构 |
|---|---|
| [顺序流程](../assets/examples/flow.json) | 旧版阶段布局和失败回路 |
| [固定四块架构](../assets/examples/architecture.json) | 旧版工具链组成 |
| [Mermaid 条件流程](../assets/examples/flow-decisions.json) | 判定、分支与回退 |
| [Mermaid 时序图](../assets/examples/sequence-payment.json) | 角色、激活条和分支 |
| [层带业务架构](../../standard/assets/examples/bands-ecommerce-business.json) | 侧栏和跨层能力 |
| [层带技术架构](../../standard/assets/examples/bands-tech.json) | 层内分组和竖排层名 |
| [泳道图](../../standard/assets/examples/swimlane-order.json) | 跨角色步骤与回退 |
| [组件交互图](../../standard/assets/examples/interaction-community.json) | 编号边、角色、队列和存储 |
| [甘特图](../../standard/assets/examples/gantt-project.json) | 阶段和里程碑 |

从 Skill 根目录运行 `python3 scripts/route.py --style hand render assets/renderers/hand/assets/examples/flow.json -o my.png` 生成并核验兼容格式样例。
