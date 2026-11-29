# 甘特图（gantt）

适用：项目阶段排期、迭代计划、上线里程碑——回答「谁在什么时间做什么、先后关系如何」。
不适用：单条业务怎么走（用[流程图](flowchart.md)）、跨角色协作细节（用[泳道图](swimlane.md)）。

## 结构规则

- **一行一个阶段 / 工作流**：行标签写阶段名，不要写具体任务名；任务名放进条形标签
- **顶部时间轴**：一年 12 个月，或按周 / 季度；列宽一致，刻度对齐
- **条形表示起止**：`start` / `end` 是 1 起的月份，**含端点**，可以带小数（`3.5` = 3 月中旬）
- **一行可以有多条**：并行任务拆成同一行的多条，不要挤成一条
- **里程碑用 `milestone`**：菱形标在月份上，标签在右侧
- **颜色按阶段区分**：同一条形一个颜色；颜色只帮助区分行，不表达优先级
- **行数 ≤ 12**：超过就按项目阶段拆图，不要缩字号
- 条形标签优先放条内；条太窄时自动移到条右侧，不裁字

## spec

```json
{
  "type": "gantt",
  "showTitle": true,
  "title": "某项目时间计划",
  "scale": {
    "label": "2022 年",
    "count": 12,
    "ticks": ["1月", "...", "12月"]
  },
  "rows": [
    { "label": "阶段一", "bars": [{ "label": "项目启动", "start": 1, "end": 2.2 }] },
    { "label": "阶段二", "bars": [{ "label": "需求分析", "start": 2, "end": 3.8 }] },
    { "label": "里程碑", "bars": [{ "label": "上线", "at": 10, "milestone": true }] }
  ]
}
```

| 字段 | 说明 |
|---|---|
| `scale.label` | 时间轴左上角的年份 / 周期名 |
| `scale.count` | 列数，1–24；默认 12 |
| `scale.ticks` | 可选，长度必须等于 `count`；默认「1月 … 12月」 |
| `rows[].label` | 行标签（阶段名） |
| `rows[].bars[]` | 该行的条形；一条一个任务 |
| `bars[].label` | 条内文字 |
| `bars[].start` / `end` | 起始 / 结束月份，1 起、含端点，可带小数 |
| `bars[].color` | 可选，覆盖默认配色 |
| `bars[].at` / `milestone` | 里程碑：`at` 是月份，`milestone: true` |
| `showTitle` | 默认 `false`；`true` 时标题居中画在顶部 |
| `columnWidth` / `rowHeight` / `barHeight` | 可选，微调布局 |

## 运行与验收

```bash
python3 scripts/gantt.py spec.json -o gantt.png --check
```

输出 2 倍像素 PNG，带统一外框。机查：行数 > 12、时间轴越界、`end <= start`、同行条形重叠、
标签过长、里程碑位置越界、元素越界。

## 示例

- `assets/examples/gantt-project.json` — 某项目 7 个阶段 + 上线里程碑
- 手绘版：同一份 spec 用 `python3 scripts/route.py --style hand render plan.json -o plan.png` 出图
