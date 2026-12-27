# AGENTS.md

> 仅用于 `diagram-studio` 仓库开发与维护；使用本 Skill 绘图时以 `SKILL.md` 为准。

## 核心目录

| 路径 | 职责 |
| --- | --- |
| `SKILL.md`、`references/` | Skill 运行时指令与图种规范（保持精简，不写仓库维护流程） |
| `scripts/route.py`、`intent.py` | 统一 CLI 入口与图种意图路由 |
| `scripts/draw.py`、`assets/view.js`、`frame.js`、`edge-layout.js` | 结构化 JSON（`architecture-view` / `flow-view` / `state-view`）校验、渲染与几何门禁 |
| `scripts/mermaid_output.py`、`document_delivery.py` | Mermaid 转换校验与文档交付合约检查 |
| `assets/templates/` | `sources/` 放 JSON、Mermaid 图源，`standard/`、`hand/` 放同基名 PNG |
| `assets/preview-manifest.json`、`scripts/previews.py` | 预览指纹、确认稿保护与渲染复核 |
| `scripts/release_info.py`、`tests/`、`.github/workflows/check.yml` | 版本/资产校验、回归测试与 CI 门禁 |

## 开发红线

1. **禁止字节码**：所有 Python 命令必须带 `-B`（`test_route_does_not_write_bytecode` 禁止产生 `__pycache__` / `.pyc`）。
2. **保护指纹与确认稿**：按下表根据实际改动选择验证方式。禁止手改清单、覆盖确认稿或为通过校验重新批准图片。仅在用户明确确认后按 `CONTRIBUTING.md` 导入确认稿。
3. **三模式与几何底线**：结构化渲染改动须保住标准版、手绘版、`--monochrome`、四边 24 px 留白及 ≥4.5:1 对比度；改视觉后须打开本次涉及的 PNG 目检，禁放宽门禁凑测试。
4. **frontmatter 强格式**：`release_info.py` 正则强解析 `SKILL.md` 的 `name` 与两空格缩进的 `metadata.version: "x.y.z"`，勿破坏格式。
5. **第三方资产锁哈希**：`assets/mermaid.min.js` 与 `rough.js` 在 `release_info.py` 中校验 SHA-256，升级须同步更新哈希与 `THIRD_PARTY_NOTICES.md`。
6. **凭据向后兼容**：不得破坏 `draw.py:verify_png` 对历史版本 `.evidence.json` 的复核。
7. **干净提交与版本纪律**：试稿、凭据、浏览器缓存放仓库外。用户可见变更先记入 `CHANGELOG.md` 的 `Unreleased`。从 `1.1.0` 起，每批正式更新只将最后一位加 1（`1.1.0 → 1.1.1 → 1.1.2`），新增功能也遵循此规则。同一批次多次提交只升一次，未经维护者明确指定不调整前两位（见 `RELEASING.md`）。

## 保护绘图规范与信息完整性

- 调整样式、布局、路由、组件或加载策略前，对照当前基线和工作区已有改动，列清受影响图种的起稿依据、专业符号、验收项、模板标题、分组、节点职责、条件、调用方向与异常路径。保留原有规范和自检力度，已有文字要求迁移后须有可达的等价规则和验证依据。未经明确要求，不删减原有模板说明，不用产品名、标识符或占位句替代职责。
- 仅改外观时将原图源独立保存在仓库外，用 `render --baseline <旧图源>` 对照新版，再目检实际图。内容确需调整时按原始材料核对每处差异和事实去向，补充正例和删除、反转、截短的反例。禁止只检查字段非空，或通过同步删断言、重建快照掩盖信息丢失。
- 保护确认稿清单与图源绑定。新版确认前，使用独立图源和预览，保护现用稿和批准状态。新版确认并替换后，清理废弃的图源、预览和临时对比稿，同步更新引用、指纹和回归测试。历史稿由 Git 保留，不在 Skill 内另建归档。对照标准、手绘、黑白与可用的 Mermaid，检查新旧版本的说明、图形及关系。
- 路由变更须覆盖同一原文换关注点、同一意图换措辞或标点、多图分别指定要求、参考与排除项、误用同类模板。组件变更同时测试资源、操作、服务和本图自定义声明。反例必须检查发布前阻断或复核提示，不能只断言图种名称。用仓库脚本验证，核实已安装副本时注明实际路径。
- 控制上下文靠按图种加载、脚本核对和按需查看图例。专项清单只维护一份，主入口给出触发条件和链接，禁止为节省 Token 缩减专项规则，禁止把全部模板、图库或核对记录注入常规对话。

## 变更记录维护

- 用户可感知的变化随改动写入 `CHANGELOG.md`。保留置顶的 `## [Unreleased]`，其下用 `### YYYY-MM-DD` 按日期倒序排列。同一天只保留一个日期标题，跨提交或 PR 时合并同日条目。
- 当天改动使用本地日期。补记历史时核对 Git 提交日期或已有记录，不猜测日期。按 `#### 新增`、`#### 优化`、`#### 修复`、`#### 移除`、`#### 兼容性` 排列，每类每天最多出现一次，省略空分类。
- 条目写清用户能感知的结果。视觉调整说明哪些图的布局、配色或可读性有变化，省略试稿取舍、内部评审和素材来源。路径、格式或默认行为变化时说明影响及迁移方法。合并重复内容，不记录命令、调试过程和纯内部重构。
- 准备版本时同步更新 `SKILL.md` 的 `metadata.version`，将本批条目移至 `## [版本号] - YYYY-MM-DD`，保留日期与分类及顶部空的 `Unreleased`。已发布版本按发布时间倒序排列，日常维护不改写历史版本。升版不自动合并、打标签或发布。
- 仅整理维护文档时，核对日期顺序、同日合并、分类与已发布内容，无需启动浏览器或重新绘图。

## 新增 / 修改图种联动链路

`assets/templates/sources/<名>.{json|mmd}` → `intent.py` / `route.py`（`ALIASES`、`STANDARD_ONLY`）→ `draw.py` / `view.js` → `mermaid_output.py` / `document_delivery.py` → `SKILL.md` 及 `references/` → `previews.py --refresh` + 目检 PNG → `tests/`。

## 分级验证与省 Token 策略

- **按实际影响选验证**：先判断内容和行为是否变化。仅迁移路径时，配套修改模板发现、引用、清单路径和测试仍归入迁移。若同时改了图源内容、渲染行为或业务路由，叠加对应检查。调试期只跑相关测试，涉及视觉时按需试绘单图。全量测试可能启动浏览器。
- **纯迁移不启动浏览器**：迁移前记录旧路径、文件哈希和确认标记。迁移后按新旧映射逐一核对图源和 PNG，确保无遗漏、重名或内容变化。清单路径变化时，用 `scripts/previews.py` 的 `manifest_for` 离线生成候选清单，核对源图绑定、哈希、`approved`、手绘字体和渲染器指纹，确认仅路径或清单格式变化后再写入。发现差异先定位原因，禁止用刷新覆盖差异。
- **不重复跑冗余命令**：`previews.py --refresh` 已包含全模板渲染与指纹校验，无需紧接着再跑 `previews.py`；`--render-check` 仅在涉及 `--monochrome` 或发版前执行。

| 改动范围 | 最小必要验证命令 |
| --- | --- |
| 仅维护文档（含 `AGENTS.md`、README、贡献指南） | 核对文案、命令、路径与链接，不触发绘图或全量测试 |
| 仅分包、移动、重命名及配套路径适配 | 按上文核对迁移，检查文档链接、`python3 -B scripts/route.py scaffold --list` 及相关起稿测试，运行 `python3 -B scripts/previews.py` 离线校验。跳过 `--refresh`、`--render-check` 和全量测试 |
| 仅 `SKILL.md` / `references/`（未改代码与模板） | `python3 -B -m unittest tests/test_release_info.py`（改了 `references/mermaid.md` 示例时加跑 `-k native_mermaid_examples`） |
| 改单个路由 / 校验 / 合约逻辑（未改渲染器与模板） | 先跑 `-k <相关测试>`，收口跑 `python3 -B -m unittest discover -s tests` |
| 新增或修改图源内容、改变渲染行为，或 `renderer_hashes()` 覆盖的文件内容变化 | `python3 -B scripts/previews.py --refresh && python3 -B -m unittest discover -s tests`（改了 `--monochrome` 时补跑 `python3 -B scripts/previews.py --render-check`） |
| 仅准备版本号与变更记录 | `python3 -B -m unittest discover -s tests -p test_release_info.py`，核对当前版本与上一版本的递增关系 |
| 发版前（对齐 CI `tag`） | 核对 `SKILL.md` `metadata.version`、Git 标签 `v<version>`、`CHANGELOG.md` `## [<version>] - YYYY-MM-DD` 三处一致 + `previews.py --render-check` + 全量 `unittest` + 干净目录 `npx skills add` 实测 |
