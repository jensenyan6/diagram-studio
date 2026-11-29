# 常见问题与修法

| 现象 | 原因 | 修法 |
| --- | --- | --- |
| `标题实测 340px > 可用宽度 199px` | 固定尺寸的框（architecture 的存储 / 门禁项、门禁 chip）里文字超宽；flow 阶段会自动折行增高，不会报这个 | 缩短文字，或把细节挪到 `sub`；不要缩字号 |
| `两个节点重叠` | 内容超出一行 / 画布太小 | 增加 `columns`、调 `row2Y`，或拆图 |
| `超出画布` | `height` 不够装第二行 | 把 `height` 加到能容下 `row2Y + boxHeight + 图例` |
| `端点落在画布外` | 布局被挤出画布 | 先修节点越界，箭头会跟着回到画布内 |
| 阶段放不下（直接报错） | 超过 `2*columns-2` | 按错误信息里给的建议值调 `columns`，或拆图 |
| `门禁项 5 个，超过推荐 4` | 门禁排太密 | 合并同类门禁，或拆成「结构 + 门禁」两张图 |
| 图下方大片空白 | `row2Y` / `legendY` / `footerY` 不匹配 | 三者一起调；画布高度跟着内容收 |
| 同一个 spec 两次渲染像素不一致 | `seed` 被改过 | 不要手写 `seed`，交给渲染器按坐标生成 |
| 中文显示成系统楷体 | 没装霞鹜文楷 | `python3 scripts/render.py --install-fonts` |
| mermaid 图里文字溢出框 / 末字被裁 | 源码的 init 没带 `fontFamily`，量宽与渲染用了两套字体 | 皮肤会自动把手写体合并进 init；若源码的 `%%{init}%%` 不是合法 JSON，它无法合并，先把那段改成合法 JSON |
| mermaid 图里冒出多余的细线 | 源码用了 `~~~` 隐形连线 | 皮肤按 `stroke:none` / `stroke-width:0` / `edge-thickness-invisible` 跳过；仍出现时检查是否给连线设了颜色 |
| mermaid 模式报「找不到 mermaid.min.js」 | 包内运行库缺失 | 重新安装发行包 |
