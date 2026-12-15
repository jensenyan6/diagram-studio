# 兼容格式示例

新架构图和流程图使用 `assets/templates/sources/` 的新版模板；这里保留可重新渲染的专用和兼容源码。

- `after-sales-flow.md`：兼容 Mermaid 流程，含判定和回退。
- `bands-ecommerce-business.json`：层带、侧栏和跨层能力。
- `bands-tech.json`：层带内分组和竖排层名。
- `swimlane-order.json`：角色泳道与回退。
- `interaction-community.json`：带编号的组件交互。
- `gantt-project.json`：阶段计划与里程碑。
- `summary-project.json`：总结图与思维导图。

从 Skill 根目录运行 `python3 scripts/route.py render assets/renderers/standard/assets/examples/源码文件 -o out.png` 生成并检查示例。各专用格式的字段和检查规则见对应的 references。
