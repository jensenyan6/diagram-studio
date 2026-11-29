## 改动说明

<!-- 一两句话：改了什么、为什么改。 -->

## 影响范围

<!-- 勾选涉及的部分。 -->

- [ ] 模板或图源
- [ ] 渲染器或脚本
- [ ] 交付验收
- [ ] 文档
- [ ] 发布与仓库管理

## 视觉证据

<!--
涉及出图或模板变更时必填。附同一输入改动前后的渲染结果，标准版和手绘版分别提供。
不涉及视觉输出的改动用“不适用”说明。
-->

| 风格 | 改动前 | 改动后 |
| --- | --- | --- |
| 标准 | | |
| 手绘 | | |

## 验证

<!-- 勾选已运行并通过的检查。 -->

- [ ] `python3 -B scripts/route.py doctor`
- [ ] 图源或渲染器有变化时：`python3 -B scripts/previews.py --refresh`，再运行 `python3 -B scripts/previews.py`
- [ ] `python3 -B -m unittest discover -s tests`
- [ ] 涉及的模板、预览和文档已在同一 PR 中更新

## 改动范围

- [ ] 本 PR 只改仓库管理文件（README、LICENSE、CHANGELOG、`.github/` 等）。
- [ ] 本 PR 改了 skill 运行时内容（`SKILL.md`、`references/`、`assets/`、`scripts/`）。

## 关联 issue

<!-- 例如：Closes #12 -->
