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

   文档改动可省略预览刷新。也可从临时项目用 `npx skills add /path/to/diagram-studio --agent codex --copy` 验证 Fork 的安装效果。

3. 推送工作分支到自己的 Fork，向 `jensenyan6/diagram-studio:main` 提交 PR。写明改动目的、验证命令和结果。涉及图形效果时，附同一输入的前后对照及图源。提交对应模板与预览，排除浏览器缓存、临时文件和本地运行凭据。

## 审核与发布

外部 Fork 的 PR 改动以下任一项时，必须由仓库所有者 `@jensenyan6` 手动审核并合并。`check` 通过后仍需完成手动审核。

- `.github/workflows/` 下的文件。核对触发条件、权限和检查步骤。若 GitHub 要求批准运行，先审核工作流差异，再决定是否批准。
- `SKILL.md`。核对绘图、交付和自检规则。涉及行为变化时，PR 应附验证输入、成图和自检结果。

只改 `README.md` 或 `README.en.md` 的 PR 走轻量检查。`check` 只判断改动范围，可跳过渲染和回归测试，无需额外审批。

维护者审查 PR 和 GitHub Actions 结果后合并到 `main`。功能改动和修复可以在多个 PR 中积累，维护者统一在发版提交中更新 `metadata.version`、标签和 Release Notes。详见 [发布与版本管理](RELEASING.md)。
