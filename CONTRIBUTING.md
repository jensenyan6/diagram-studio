# 贡献指南

## 从 Fork 提交改动

1. 在 GitHub Fork [jensenyan6/diagram-studio](https://github.com/jensenyan6/diagram-studio)，用 **Sync fork** 同步上游 `main`，再从同步后的分支创建工作分支。
2. 本地运行与改动相关的检查。只改 README 或仓库说明时，核对文字和链接即可。图源或渲染器有变化时，更新对应模板预览和指纹。

   ```sh
   python3 -B scripts/route.py doctor
   python3 -B scripts/previews.py --refresh
   python3 -B scripts/previews.py
   python3 -B -m unittest discover -s tests
   ```

   在 `assets/templates/sources/` 维护 JSON 或 Mermaid 图源，模板 ID 全局唯一。两个风格目录 `standard/`、`hand/` 使用相同的 `<模板名>.png` 基名。仅支持标准模式的模板无需手绘预览。

   普通刷新会实绘并验证全部模板，保留清单中标为 `approved` 的标准 PNG。修改这些模板前，先将新图渲染到仓库外并与确认稿对照。经确认后，将要更新的图片按 `<模板名>.png` 命名（兼容旧的 `<模板名>.standard.png`），单独放入一个目录，执行 `python3 -B scripts/previews.py --refresh --approve-standard <目录>`。图源变化而原图仍适用时，也要复核后显式导入。不要手改预览指纹。

   文档改动可省略预览刷新。也可从临时项目用 `npx skills add /path/to/diagram-studio --agent codex --copy` 验证 Fork 的安装效果。

3. 推送工作分支到自己的 Fork，向 `jensenyan6/diagram-studio:main` 提交 PR。写明改动目的、验证命令和结果。涉及图形效果时，附同一输入的前后对照及图源。提交对应模板与预览，排除浏览器缓存、临时文件和本地运行凭据。

## 审核与发布

外部 Fork 的 PR 改动以下任一项时，必须由仓库所有者 `@jensenyan6` 手动审核并合并。`check` 通过后仍需完成手动审核。

- `.github/workflows/` 下的文件。核对触发条件、权限和检查步骤。若 GitHub 要求批准运行，先审核工作流差异，再决定是否批准。
- `SKILL.md`。核对绘图、交付和自检规则。涉及行为变化时，PR 应附验证输入、成图和自检结果。

只改 `README.md` 或 `README.en.md` 的 PR 走轻量检查。`check` 只判断改动范围，可跳过渲染和回归测试，无需额外审批。

维护者审查 PR 和 GitHub Actions 结果后合并到 `main`。用户可见的变化写到 `CHANGELOG.md` 的 `Unreleased`，维护者按发布批次统一升版、打标签和发布。从 `1.1.0` 起每批只将版本号最后一位加 1，贡献 PR 无需单独升版。详见 [发布与版本管理](RELEASING.md)。
