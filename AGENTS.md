# AGENTS.md

> 仅用于 `diagram-studio` 仓库开发与维护；使用本 Skill 绘图时以 `SKILL.md` 为准。

## 核心目录

| 路径 | 职责 |
| --- | --- |
| `SKILL.md`、`references/` | Skill 运行时指令与图种规范（保持精简，不写仓库维护流程） |
| `scripts/route.py`、`intent.py` | 统一 CLI 入口与图种意图路由 |
| `scripts/draw.py`、`assets/view.js`、`frame.js`、`edge-layout.js` | 结构化 JSON（`architecture-view` / `flow-view` / `state-view`）校验、渲染与几何门禁 |
| `scripts/mermaid_output.py`、`document_delivery.py` | Mermaid 转换校验与文档交付合约检查 |
| `assets/templates/`、`assets/preview-manifest.json`、`scripts/previews.py` | 模板、预览 PNG 及哈希指纹 |
| `scripts/release_info.py`、`tests/`、`.github/workflows/check.yml` | 版本/资产校验、回归测试与 CI 门禁 |

## 开发红线

1. **禁止字节码**：所有 Python 命令必须带 `-B`（`test_route_does_not_write_bytecode` 禁止产生 `__pycache__` / `.pyc`）。
2. **联动刷指纹**：改动模板或渲染器（`draw.py`、`mermaid_output.py`、`release_info.py`、`assets/*.js`、`assets/renderers/**`）后，必跑 `previews.py --refresh`，禁手改 `preview-manifest.json`。
3. **三模式与几何底线**：结构化渲染改动须保住标准版、手绘版、`--monochrome`、四边 24 px 留白及 ≥4.5:1 对比度；改视觉后须打开本次涉及的 PNG 目检，禁放宽门禁凑测试。
4. **frontmatter 强格式**：`release_info.py` 正则强解析 `SKILL.md` 的 `name` 与两空格缩进的 `metadata.version: "x.y.z"`，勿破坏格式。
5. **第三方资产锁哈希**：`assets/mermaid.min.js` 与 `rough.js` 在 `release_info.py` 中校验 SHA-256，升级须同步更新哈希与 `THIRD_PARTY_NOTICES.md`。
6. **凭据向后兼容**：不得破坏 `draw.py:verify_png` 对历史版本 `.evidence.json` 的复核。
7. **干净提交与版本纪律**：试稿、凭据、浏览器缓存放仓库外；功能 PR 不改版本号，用户可见变更记入 `CHANGELOG.md` 的 `Unreleased`（发版见 `RELEASING.md`）。

## 新增 / 修改图种联动链路

`assets/templates/<名>.{json|mmd}` → `intent.py` / `route.py`（`ALIASES`、`STANDARD_ONLY`）→ `draw.py` / `view.js` → `mermaid_output.py` / `document_delivery.py` → `SKILL.md` 及 `references/` → `previews.py --refresh` + 目检 PNG → `tests/`。

## 分级验证与省 Token 策略（对齐 CI）

- **迭代期定向、收口期全量**：调试中只跑单图 `route.py render` 与 `-k <关键词>` 定向单测，定稿后再一次性跑收口验收；`unittest` 默认不加 `-v`，仅失败时单跑对应测试。
- **不重复跑冗余命令**：`previews.py --refresh` 已包含全模板渲染与指纹校验，无需紧接着再跑 `previews.py`；`--render-check` 仅在涉及 `--monochrome` 或发版前执行。

| 改动范围 | 最小必要验证命令 |
| --- | --- |
| 仅 `README*.md` / `CONTRIBUTING.md` | 不跑脚本，仅核对文案与链接 |
| 仅 `SKILL.md` / `references/`（未改代码与模板） | `python3 -B -m unittest tests/test_release_info.py`（改了 `references/mermaid.md` 示例时加跑 `-k native_mermaid_examples`） |
| 改单个路由 / 校验 / 合约逻辑（未改渲染器与模板） | 先跑 `-k <相关测试>`，收口跑 `python3 -B -m unittest discover -s tests` |
| 改渲染器或模板（收口一次执行） | `python3 -B scripts/previews.py --refresh && python3 -B -m unittest discover -s tests`（改了 `--monochrome` 时补跑 `previews.py --render-check`） |
| 发版前（对齐 CI `tag`） | 核对 `SKILL.md` `metadata.version`、Git 标签 `v<version>`、`CHANGELOG.md` `## [<version>] - YYYY-MM-DD` 三处一致 + `previews.py --render-check` + 全量 `unittest` + 干净目录 `npx skills add` 实测 |
