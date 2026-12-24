# 第三方许可

| 组件 | 用途 | 版本与许可 |
|---|---|---|
| Mermaid | 内置，负责 Mermaid 渲染与校验 | [10.9.8](https://github.com/mermaid-js/mermaid/tree/v10.9.8)，[MIT](licenses/mermaid.txt) |
| Rough.js | 内置，负责手绘线条 | [4.6.6](https://www.npmjs.com/package/roughjs/v/4.6.6)，[MIT](licenses/roughjs.txt) |
| lxgw-wenkai-webfont | 可选，通过 npm 按锁文件安装 | [1.7.0](https://www.npmjs.com/package/lxgw-wenkai-webfont/v/1.7.0)，[包代码 MIT](licenses/lxgw-wenkai-webfont.txt)，[字体 SIL OFL 1.1](licenses/lxgw-wenkai-OFL.txt) |
| Simple Icons SVG 路径 | 内置于 `assets/components/semantic-shapes.js`，可选标题栏标识（Python/LangChain/FastAPI/LangGraph） | v13 / v15，CC0 1.0 |
| Devicon SVG 路径 | 内置于 `assets/components/semantic-shapes.js`，可选标题栏标识（Java） | v2.16.0，MIT |

Mermaid 和 Rough.js 的内置文件与对应 npm 发行包中的文件一致。保留上游发行文件和随附声明。二者的完整性校验值在 `scripts/release_info.py` 中。

第三方许可证适用于对应的第三方代码或字体。本仓库自有内容按根目录 [LICENSE](LICENSE) 中的 MIT 许可证发布。
