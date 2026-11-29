# 时序图

适用：讲一次请求/一次事件在服务之间怎么走、每步落在哪张表哪个字段。**一张图只讲一条链路**——两条链路挤在一张图里，`alt` 会嵌套，读者跟不上现在在哪条线上。

## 结构规则

**参与者顺序固定**，因为固定顺序本身就传达了调用方向：

1. 外部角色（用户 / 运营 / 外部系统）
2. 本平台服务
3. 中间件（Redis / MySQL / RocketMQ / Elasticsearch）
4. 外部系统

**`participant X as 系统名 + 库名`**：写 `MySQL order_db` 而不是 `DB`。
一张图里常有两个库，只写 `DB` 读者分不清哪次写库动的是哪个库——而这往往正是要看的东西。

**阶段用 `Note over A,B: 阶段 1：…` 分段**，消息编号 `阶段.序号`（`1.1`、`1.2`、`2.1`）。
`阶段.序号` 的好处是插入新消息时只需重排本阶段，不用把全图编号重来一遍。

**每条消息带落点**：`【落库 表.字段 = 值】`；异步标 `【异步】`。
落点是这类图最值钱的部分——它是"讲完能去核对"和"讲完还得再问一遍"的区别。

**线型按语义，不按方向**：`->>`（请求 / 同步调用）实线，`-->>`（返回 / 响应）虚线。
同一个方向上既可能是请求也可能是返回（例如 A 在右、B 在左），所以看的是写法不是左右。消息线用 1px 纯黑细线，箭头同色。生命线用细黑虚线。顶部参与者可按角色选用协调的底色，保持文字对比度。

**编号按业务阶段分组**：`阶段.序号`（`1.1`、`1.2`、`2.1`）。单阶段建议 ≤ 8 条；
超过就再分一个阶段，或拆成两张图。同一阶段内序号必须连续，不要 1.1、1.3 跳号，
也不要一张图里一半编号一半裸文本——`check.py` 会 WARN。

**参与者的画法**：`participant` 是方框，给系统 / 服务用；`actor` 是小人，**只在有真人参与时用**
（用户、运营、外部角色）。不要为了统一好看给所有参与者都加小人。

**箭头必须落在激活条上（不是裸生命线）**：消息的起点和终点都要贴住激活条的边缘。
`activate` 写在**第一条消息之后**（紧跟那一行），`deactivate` 写在**最后一条消息之后**——
每条消息的起点与箭尖在同一水平线上，首末消息分别与该段激活条顶边、底边齐平。写在消息之前会让条顶从上一条消息的位置开始，
高过箭头，甚至穿进阶段 Note 带。
`check.py` 会逐条检查消息两端是否处于激活状态（紧随其后的 activate 也算），缺条会指出具体消息。

**激活条按实际参与分段**：同一参与者中途离场再回来，就写第二组 `activate/deactivate`，
不要让一条从开头拉到结尾、跨过整段空白。例：数据库只在阶段 1 的 1.1–1.2 和阶段 2 的 2.2–2.4
参与，就应有两段条，而不是一条覆盖全图。

**生命线本身是完整贯穿的**：从顶部参与者一直到底部参与者；激活条只是叠在生命线上的分段，
不用条替代生命线。

**渲染器按消息端点重建激活条**：每列按阶段 Note 分簇，每簇一段，首末端点与条顶、条底齐平；
同一条生命线可以有多段。条宽 10px，浅蓝填充 `#C9DCEF`、灰蓝描边 `#7C93B0`；条覆盖的生命线不再显示，
单端点簇（只有出发线或只有回路）最小高度 26px，避免变成小方块。源码里的 `activate/deactivate` 不再决定条的
位置（只保留语义说明），条的实际范围以箭头为准。`render.py --check` 会输出
「箭头落点：N 个端点全部在激活条上（按箭头生成 M 条）」。

**文字压在激活条上时**：渲染器会在文字下方垫一块纸色底，激活条在该处断开，
保证字不被条遮住（长标签不用为了避开条而改写）。`--check` 会输出
「文字压条：N 处已垫纸色底」。文字绘在对应几何元素上层，字缘留出细窄的同底色隔离。阶段 Note 按实际字高排版，上下各留 2px。阶段名优先使用单行短标题，多行按实际文字扩高。分支使用淡紫色虚线边框和标签，标签与条件文字绘在激活条上方。

**`--x` 是断开标记**：`A --x B` 渲染成叉号，表示连接断开，不是箭头缺失；要普通箭头用
`->>` / `-->>`。

**顺序**：一条链路最多 1~2 个分支。超过 2 个就该拆图。

**泳道 ≤ 10 条**。`width:205` 下每条约 +250px，13 条会到 3300px——超出 A4 和屏幕，缩略后一行字都看不清。

## 模板

```mermaid
%%{init: {"themeVariables":{"fontSize":"13.5px","lineColor":"#000000","actorLineColor":"#000000","signalColor":"#000000"},"sequence":{"wrap":true,"width":205,"actorMargin":52,"messageMargin":32,"noteMargin":2,"mirrorActors":false,"bottomMarginAdj":8,"diagramMarginX":12,"diagramMarginY":12}}}%%
sequenceDiagram

    participant U as 〈外部角色〉
    participant SVC as order-service
    participant RD as Redis
    participant DB as MySQL order_db
    participant ES as Elasticsearch
    participant MQ as RocketMQ
    Note over U,MQ: 阶段 1：〈阶段名〉
    U ->> SVC: 1.1 〈动作〉（〈入参要点〉）
    SVC ->> SVC: 1.2 〈校验〉
    SVC ->> RD: 1.3 加锁 〈锁名〉，〈租约〉
    RD -->> SVC: 1.4 加锁成功
    SVC ->> DB: 1.5 〈写库动作〉【落库 〈表.字段 = 值〉】
    SVC ->> ES: 1.6 〈同步索引〉【ES 〈索引名〉】
    alt 〈分支 A〉
        SVC ->> MQ: 2.1 〈发消息〉【异步】
    else 〈分支 B〉
        SVC ->> SVC: 2.2 〈另一条走法〉
    end
```

也可从 [assets/templates/sequence.mmd](../../../templates/sequence.mmd) 复制：
`python3 scripts/route.py scaffold sequence -o sequence.mmd`

不要用 `box` 分组竖框——内容一多就套不住，反而割裂版面。分段请用 `Note over`。

## 泳道补齐（渲染后必做）

mermaid 10.x 把泳道竖线画到写死的 `y=2000`。图高超过 2000px 时，底部几条消息的箭头会**悬空**，看起来像没画完。

渲染完成后必须补：

```js
function fixSequenceLifelines(){
  document.querySelectorAll('.mermaid svg').forEach(function(svg){
    if(!svg.querySelector('.messageText')) return;          // 只处理时序图
    var vb = svg.viewBox && svg.viewBox.baseVal;
    if(!vb || !vb.height) return;
    var bottom = vb.y + vb.height - 6;
    svg.querySelectorAll('line').forEach(function(l){
      var x1 = parseFloat(l.getAttribute('x1')), x2 = parseFloat(l.getAttribute('x2'));
      var y2 = parseFloat(l.getAttribute('y2'));
      if(Math.abs(x1 - x2) > 0.5) return;                   // 只看竖线
      if(Math.abs(y2 - 2000) > 2) return;                   // 只补写死到 2000 的泳道
      if(bottom > y2 + 1) l.setAttribute('y2', bottom.toFixed(1));
    });
  });
}
// 调用点：mermaid.run({querySelector:'.mermaid'}).then(fixSequenceLifelines)
```

`scripts/render.py` 已经把这段内联进渲染页面，不用自己加。

⚠️ 自定义 JS 全部写进**同一个 `<script>` 块**——曾遇到页面只解析出一个 script 元素、后面的脚本被漏执行，症状是"补丁明明写了却没生效"。内嵌到宿主页面时也采用同一顺序。

## 该类高频坑

| 坑 | 现象 | 处理 |
|---|---|---|
| 泳道线停在 2000 | 底部箭头悬空 | 渲染后调 `fixSequenceLifelines` |
| `participant` 只写 `DB` | 分不清写的是哪个库 | 写 `MySQL <库名>` |
| 泳道 > 10 条 | 图宽 3000px+，缩略后不可读 | 合并参与者或拆图 |
| 一条图讲两条链路 | `alt` 嵌套，读者迷路 | 一张图一条链路 |
| 消息无落点 | 讲完无法核对 | 每条写库/发消息都带 `【落库 …】` / `【异步】` |
| 自定义 JS 分多个 `<script>` | 补丁不生效 | 全部合并进同一个块 |
