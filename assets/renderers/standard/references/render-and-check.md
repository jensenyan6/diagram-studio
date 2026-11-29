# 渲染与自查

图写完了不算完。这个标准里大部分坑都是**静态读源码看不出来、必须渲染一次才暴露**的（末字被裁、层框不等宽、泳道悬空）。所以出图流程固定是：写 → 渲染 → 自查 → 改。

## 1. 静态自查（改完就能跑，不用渲染）

```bash
python3 scripts/check.py <file.md|file.mmd>            # 报告问题
python3 scripts/check.py <file.md> --fix               # 自动修可修的部分
python3 scripts/check.py <file.md> --json              # 机器可读
```

它检查的都是规则明确、能判定的东西：

- init 指令里写死了 `fontFamily`（会导致末字被裁）
- `fontSize` 档位不对（流程图/状态机应 14px，时序图 13.5px）
- 有节点没被任何 `class` 覆盖（会退成 mermaid 默认配色，在一堆描边框里格外扎眼）
- 空白标签的节点没挂 `gap` 类（会渲染成实心小方块）
- 孤立节点：没有任何连线出入
- 负向箭头（标签含 回退/失败/拒绝/异常/驳回/超时/不可逆）没进 `linkStyle` 标红
- `linkStyle` 序号与实际箭头对不上
- 缺少 `linkStyle default stroke-width:1.8px`
- 时序图 `participant` 超过 10 条
- 单图节点过多（流程图 > 25、状态机 > 18）——图不是越全越好，读者一次记不住
- 节点标签单行折算超过 44 单位（≈22 个全角字符）——图会被撑宽，用 `<br/>` 拆两行或缩短文案
- 视角术语越界：声明 `%% perspective: business %%` 的图里出现 MySQL / 接口 / 并发等技术词，
  或 application 视角图里出现机房 / 机型等基础设施词（词表见 perspectives.md 第二节）
- 图名写成 `图1`、`图 2.1` 之类带编号的形式（图组缩放里父子图编号是另一回事，见 perspectives.md 第三节）
- 图名 → 图 → 说明 三段之间没留空行

`--fix` 只改机器能确定的部分：补 `linkStyle` 序号、补缺失的 `linkStyle default`、删掉 init 里的 `fontFamily`、给空白标签节点补 `gap` 类。**不会**替你判断某条箭头算不算负向，也不会动你的文字。

## 2. 渲染出图

```bash
python3 scripts/render.py <file.md|file.mmd>                    # 每个 mermaid 块出一张 PNG
python3 scripts/render.py <file.md> -o /tmp/out                 # 指定输出目录
python3 scripts/render.py <file.md> --check                     # 顺带跑四项几何自查
```

脚本做的事：抽 mermaid 块 → 组一个最小页面（内联 mermaid + 泳道补齐补丁）→ 无头 Chrome 截图 → 打印每张图的尺寸。

**mermaid.min.js 从哪来**（脚本按顺序找，找到就用）：

1. `$MERMAID_JS` 环境变量
2. `<skill>/vendor/mermaid.min.js`
3. `/tmp/mmd/node_modules/mermaid/dist/mermaid.min.js`
4. 当前目录往上找 `node_modules/mermaid/dist/mermaid.min.js`
5. 都没有 → 从 jsDelivr 下载并缓存进 `<skill>/vendor/`

想自己装：`cd /tmp && mkdir -p mmd && cd mmd && npm i mermaid`。本项目用的是 **mermaid 10.9.8**——换大版本要重跑一遍自查，布局参数在新版本里可能表现不同。

Chrome 路径默认 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`，可用 `$CHROME` 覆盖。

单图手渲的命令（脚本内部用的就是这条）：

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu \
  --user-data-dir=/tmp/chrome-prof --virtual-time-budget=9000 --hide-scrollbars \
  --force-device-scale-factor=2 --window-size=1300,700 --screenshot=/tmp/one.png file:///tmp/one.html
```

## 3. 四项几何自查（`render.py --check` 或浏览器控制台）

静态检查过不了的几何问题，这里补上。脚本会按图型决定跑哪几项——层框等宽只对分层架构图有意义（流程图的子图本来就该宽窄不一），孤立节点只对流程图有意义。

**① 分层图：各层框是否等宽**（差 ≤1% 视为齐）

```js
[...document.querySelector('.mermaid svg').querySelectorAll('g.cluster')]
  .map(c => Math.round(c.getBBox().width));
```

量的是层框自己的 `rect`，不是 `g.cluster` 的 `getBBox()`——后者会把框里其它东西也算进去，数字偏大。

**关于 ±14px**：空位格和实节点的量宽口径差一个全角字符（14px 字号下正好 14px）。整层节点文字宽度完全一致时这个差会显形（带空位那层宽出 2.42%）；实节点文字有宽有窄时会被吸收（参考示例 0.67%）。看到差值是 14 的整数倍，基本就是这个原因，不是布局出错。

**② 时序图：泳道是否覆盖到最后一条消息**（应返回 `true`）

```js
(function(svg){
  const max = els => Math.max(...[...svg.querySelectorAll(els)]
    .map(l => Math.max(+l.getAttribute('y1'), +l.getAttribute('y2'))));
  const lifes = [...svg.querySelectorAll('line')].filter(l =>
    Math.abs(+l.getAttribute('x1') - +l.getAttribute('x2')) < 0.5 && Math.abs(+l.getAttribute('y2') - +l.getAttribute('y1')) > 40);
  return Math.max(...lifes.map(l => +l.getAttribute('y2'))) >= max('line[class^=messageLine]');
})(document.querySelector('.mermaid svg'));
```

**③ 文字有没有被裁**：文字实际边界 vs 外框边界，`>1.5px` 就是裁了

```js
(function(node){
  const t = (function(){
    const rs = []; const w = document.createTreeWalker(node, NodeFilter.SHOW_TEXT); let n;
    while((n = w.nextNode())){
      const s = n.nodeValue; let a = 0, b = s.length - 1;
      while(a < s.length && !/\S/.test(s[a])) a++;
      while(b >= 0 && !/\S/.test(s[b])) b--;
      if(b < a) continue;
      const r = document.createRange(); r.setStart(n, a); r.setEnd(n, b + 1);
      const x = r.getBoundingClientRect(); if(x.width || x.height) rs.push([x.left, x.top, x.right, x.bottom]);
    }
    return rs.length ? [Math.min(...rs.map(r=>r[0])), Math.min(...rs.map(r=>r[1])),
                       Math.max(...rs.map(r=>r[2])), Math.max(...rs.map(r=>r[3]))] : null;
  })();
  const b = node.querySelector('rect,circle,polygon').getBoundingClientRect();
  return t ? Math.max(b.left - t[0], t[2] - b.right, b.top - t[1], t[3] - b.bottom).toFixed(1) : 'n/a';
})(document.querySelector('.mermaid svg g.node'));
```

**④ 孤立节点**：没有任何连线出入的节点

```js
[...document.querySelectorAll('.mermaid svg g.node')]
  .map(n => n.getAttribute('id')).filter(id => id && !document.querySelector(`.mermaid svg [href="#${id}"]`));
```

## 4. 全量踩坑表

出图前逐条过一遍。带 ⚙ 的能用 `check.py` 自动查。

| 坑 | 现象 | 处理 |
|---|---|---|
| ⚙ 图里写死 `fontFamily` | 文字被裁掉最后一字（`外部系统对接` → `EI 对`） | init 里不写，字体交给宿主页面 |
| ⚙ 时序图泳道线写死 `y=2000` | 图高超过 2000px 时底部箭头悬空 | 渲染后按 viewBox 高度补齐 |
| 补白依赖字体 | 换字体后层框又不等宽 | 换字体重新量宽校准（全角空格 14px 一档，半角 ≈4px 一档） |
| ⚙ 空位没挂 `gap` 类 | 显示成实心块 | 所有空位 `class … gap` |
| ⚙ 孤立节点 | 没有连线的框挂在图里 | 要么连上，要么删掉 |
| 图+表重复 | 同一份映射画一遍又列一遍 | 二选一 |
| ⚙ 关注点混进图 | 架构图里出现接口路径、类名 | 图内只留名称与关键标识 |
| ⚙ 图宽失控 | 时序图 13 条泳道 → 3000px+ | 控参与者（≤10）、控标签长度 |
| ⚙ 单图塞太多 | 一张图画完全部细节，字号被压小、流向看不清 | 流程图 ≤25 节点、状态机 ≤18，超了按域拆 |
| ⚙ 标签一行到底 | 一个节点写一句话，图宽被撑到 2000px+ | 标签 ≤22 全角字符，超出用 `<br/>` 拆 |
| ⚙ 层宽差超标 | 中英混排标签等宽差 >1%（比例字体逐字宽度不等，纯中文可 0.00%） | 加大 `width` 稀释文本占比，或首行用中文 |
| ⚙ 批量 linkStyle | `linkStyle 0,1,2 stroke:...` 逗号列表静默不生效，只应用了 default | 逐条写：`linkStyle 0 stroke:...` 一行一条 |
| ⚙ 术语跨界 | 给业务看的架构图里写着 MySQL、接口、同步异步——读者 10 秒关掉 | 首行写视角指令，按 perspectives.md 词表换说法 |
| 👀 一张图满足所有人 | 业务区和技术区画在同一张图，互相污染 | 混合受众按视角分开画多张 |
| 自定义 JS 被漏执行 | 页面只解析出一个 `<script>`，后续脚本不生效 | 全部自定义 JS 合并进同一个 `<script>` 块 |
| ⚙ `linkStyle` 序号漂移 | 标红标到了正常箭头上 | 改完跑 `check.py --fix` |
| 小标题抄图名 / 正文重列图里的规律 | 读者以为是补充信息 | 正文只说图上看不出来的 |

## 5. 定稿验收

几何四项（裁字 / 等宽 / 泳道 / 孤立节点）由 `render.py --check` 一次跑完；
完整的定稿验收是六项——视角、穷举核对、静态检查、几何检查、自闭环、清晰度，
见 SKILL.md「定稿验收清单」。六项都过，再往文档里放。
