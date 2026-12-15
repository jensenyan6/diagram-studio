# 发布与版本管理

独立仓库 [jensenyan6/diagram-studio](https://github.com/jensenyan6/diagram-studio) 是维护源，`main` 收录已合并的变更，也是无标签 `npx` 安装与更新的来源。需要复现已发布版本时使用标签安装。项目版本取自 `SKILL.md` 的 `metadata.version`，Git 标签使用相同版本并加 `v` 前缀；GitHub Release 对应同一标签。交付凭据的格式版本单独演进。

## 版本递增规则

- `1.1.0` 是本规则的起点。后续每批正式更新只将最后一位加 1，前两位保持不变。例如 `1.1.0 → 1.1.1 → 1.1.2`，`1.1.9` 之后是 `1.1.10`。
- 新增图种、功能优化和修复均使用同一递增规则。同一批次的多次提交或 PR 共享一个版本。只有维护者明确指定时才调整前两位，并同步更新版本检查。
- 版本号不表示兼容性级别。涉及不兼容变更时，在变更记录的“兼容性”分类说明影响和迁移步骤。
- 准备版本时运行 `python3 -B -m unittest discover -s tests -p test_release_info.py`，核对当前版本、变更记录和递增关系。

首个公开发布使用 `v1.0.0`。迁移自早期本地版本的有效凭据可以继续复核，支持范围由回归测试覆盖。Harness Kit 通过 GitHub 安装和更新，沿用独立仓库的版本。

维护者和外部贡献者都通过 PR 向 `main` 合并。贡献 PR 在 `CHANGELOG.md` 的 `Unreleased` 记录用户可见变化，并附验证结果。多个 PR 可以累积到同一次发布。仅调整 README 或 CI 通常无需单独发版。

发布由维护者统一执行。在发布 PR 中将本次变更移到带日期的新版本节，同时更新 `SKILL.md` 中的 `metadata.version`。兼容发布时，在凭据兼容范围和回归中纳入上一公开版本，再用该版本实际生成的凭据复核。发布标签和 GitHub Release 都使用同一个版本号。

## 本地开发

1. 在独立版仓库修改代码，提交到功能分支。预览和渲染改动在同一分支验证。外部贡献通过 [Fork 与 PR](CONTRIBUTING.md) 进入 `main`。
2. 从测试项目用 `npx skills add /path/to/diagram-studio --skill diagram-studio --agent codex --copy` 安装开发副本。代码变化后重跑本地安装命令。
3. 正式项目按已验证的 Git 标签安装。需要升级或回退时，安装对应标签。

仓库所有者从本仓库分支提交 PR 前完成本地验收，这类 PR 的 `check` 标记为跳过，无需等待 runner。外部贡献 PR 和 `main` 仍由 GitHub Actions 检查。只改 README、贡献说明或议题模板时，判断改动范围后即完成。涉及技能的改动合入 `main` 后运行快速检查，外部贡献 PR 运行全量模板渲染及回归测试。发布标签始终执行全量检查。

## 远端发布

1. 确认自有内容的公开授权和项目许可证，核对 [第三方许可](THIRD_PARTY_NOTICES.md)。查看待提交的文件，保留源码和模板图片，排除缓存、业务文档、调试产物和项目凭据。
2. 在版本提交里更新 `SKILL.md` 的 `metadata.version` 和 `CHANGELOG.md`。渲染器或模板变更后用 `python3 -B scripts/previews.py --refresh` 更新预览和指纹。
3. 在干净目录运行以下检查。GitHub Actions 在发布标签上重新运行全量检查，并核对标签、`metadata.version` 与带日期的变更记录版本节。

```sh
python3 -B scripts/route.py doctor
python3 -B scripts/previews.py --render-check
python3 -B -m unittest discover -s tests
```

4. 通过 PR 将版本提交合并到 `main`。为通过检查的提交创建标签，并推送该标签。以首发为例：

```sh
git tag -a v1.0.0 -m "Diagram Studio v1.0.0"
git push origin v1.0.0
```

5. 标签检查通过后，在空项目中从 GitHub 标签实际安装，检查标准 PNG、手绘 PNG 和 Mermaid 输出：

```sh
npx skills add https://github.com/jensenyan6/diagram-studio/tree/v1.0.0 --skill diagram-studio --agent codex --copy
python3 -B .agents/skills/diagram-studio/scripts/route.py doctor
```

6. 标签安装复验通过后，从同一标签创建 GitHub Release，记录功能变化、兼容性和安装命令。已发布标签固定指向原提交，后续修复使用新版本。
