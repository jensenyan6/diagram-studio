# 技术预研与研究设计

## 技术预研路线图

用 `research-roadmap`。从 `question` 所描述的技术难点出发，拆成若干 `tracks`。每条研究线写清 `issue`、`goal` 和 `experiment`，试验步骤放在 `experiment.items`。多条实验汇入 `integration`，说明共同样本、回放或比较条件，最后用 `metrics` 列测量口径和验收目标。主要节点均用唯一 `id` 与 `label`。

从任一难点应能追到对应目标、验证方法及评价指标。写清控制变量或比较基线。预期目标和真实测量分别表达，示例图用评价口径代替虚构结果。明确要求 Mermaid 时用 `flowchart TB` 组织研究线和汇合，声明 `%% diagram-studio: research-roadmap`。

## 三栏研究设计框架图

用 `research-framework`。保留左栏「研究主线」、中栏「研究内容」、右栏「研究方法」。以 `phases` 按研究顺序组织，阶段的 `label` 用于左栏。每个阶段配置一个 `content` 和一个 `method`，方法的 `items` 写具体取证或验证动作。中栏可用 `cards` 表达问题、假设、实验和指标，也可以用 `timeline` 给出示例事件。中栏卡片用 `id/label/items`，示例时间点用 `id/label/time`。

验收时沿横向核对「为什么做、研究什么、怎样验证」是否逐行对齐，再沿左栏看是否从问题走到可核验结果。关键方案注明数据来源、对照或复现实验，指标注明口径，已有证据和待验证假设用语清楚。明确要求 Mermaid 时用 `flowchart` 声明 `%% diagram-studio: research-framework`，按研究阶段分组并校验归属，正式三栏排版以实际渲染效果为准。
