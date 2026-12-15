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

**长时序按业务阶段分段**。一个阶段对应一组相关动作，例如准备、执行、查证和收尾。用跨相关泳道的 `Note over A,B: 阶段 1：…` 加浅黄标题条，短时序可直接画消息。阶段标题放在该段第一条消息之前，互斥分支用 `alt` 表达，完整保留在所属阶段内。消息编号可用 `阶段.序号`（`1.1`、`1.2`、`2.1`）。
`阶段.序号` 的好处是插入新消息时只需重排本阶段，不用把全图编号重来一遍。

**每条消息写清动作和对象**。请求标出「做什么、对哪个对象做」，响应标出具体结果，条件写在分支头或对应消息旁。重试、写入和状态变更保留必要的业务键及目标状态，例如「按 K202 查询落账结果」「使用原 K202 补写」「将 K202 回填标为成功」。需要追溯落库字段时写已确认的表或字段，长参数和解释放到正文或紧邻的短注释。

**线型按语义，不按方向**：`->>`（请求 / 同步调用）实线，`-->>`（返回 / 响应）虚线。
同一个方向上既可能是请求也可能是返回。消息线与箭头统一用近黑色（如 `#171717`），消息线保持细而清晰，生命线用较轻的虚线。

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

**按实际栏宽核对每条消息和分支标签。** 文字和对应箭头要容易配对，标签之间要有留白。生命线、激活条、箭头、阶段条和 `alt` 边框均不得遮挡文字，长标签不得裁切或盖住箭头。发现拥挤时先缩短措辞或合理换行，再调整参与者间距及消息间距。仍有线条与文字相遇时，用贴合字形的纸色隔离保持可读。标准渲染器会给压到激活条的标签垫纸色底，仍需打开成图逐条目检。

普通消息的标签贴近箭头上方，标签底边和线身留出可读的间隙。标准和手绘 PNG 会将空隙过大的标签收近，通常保留约 4 个图内像素。自调用标签放在回环上方、激活条一侧。多行标签整体靠近对应箭头，保持原行距，优先按动作断行，让编号跟着第一段文字。边缘标签计入外框。

**`--x` 是断开标记**：`A --x B` 渲染成叉号，表示连接断开，不是箭头缺失；要普通箭头用
`->>` / `-->>`。

**分支按业务事实组织**。一次决策的互斥结果放在同一个 `alt`，保留原文明确的结果和各自去向。多条独立链路或嵌套过深时再按场景拆图。

**泳道 ≤ 10 条**。`width:205` 下每条约 +250px，13 条会到 3300px——超出 A4 和屏幕，缩略后一行字都看不清。

## 模板

默认彩色版建议采用以下层级。顶部参与者按角色用低饱和底色，同类角色复用颜色，例如来源或渠道灰蓝 `#EDF1F5`、编排服务浅蓝 `#D8E9FB`、数据存储浅绿 `#E0F1E8`、外部协作系统浅紫 `#EDE6F7`。长图的阶段条用浅黄 `#FFF5C6`，`alt` 标签用淡紫底，外框及 `else` 分隔线用较深的灰紫 `#7D6E9C`。超时和待核验用明确的消息文字、断开标记或分支条件说明，保持消息区背景统一。

标准 PNG 与本地 Mermaid 可在源码的初始化配置中用 `noteBkgColor` 设置阶段条。顶部参与者可用 `themeCSS` 按参与者 ID 选择，例如 `rect.actor-top[name="APP"]`。同一段 CSS 可为 `.loopLine`、`.labelBox` 设置灰紫描边，为 `.messageLine0`、`.messageLine1`、`.messageLine2` 及 `marker#arrowhead path`、`marker#arrowend path` 设置近黑色。标准 PNG 渲染器会写入内联线条样式，源码要覆盖时用 `!important`，只给线身与叉号设置 `stroke`，实心箭头用 `fill`。按用户指定的风格和实际宿主渲染验收。

```mermaid
%%{init: {"themeVariables":{"fontSize":"13.5px","lineColor":"#171717","actorLineColor":"#64748B","signalColor":"#171717","noteBkgColor":"#FFF5C6","noteBorderColor":"#C4A652","labelBoxBorderColor":"#7D6E9C"},"sequence":{"wrap":true,"width":205,"actorMargin":52,"messageMargin":32,"noteMargin":2,"mirrorActors":false,"bottomMarginAdj":8,"diagramMarginX":12,"diagramMarginY":12}}}%%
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

也可从 [assets/templates/sources/sequence.mmd](../../../templates/sources/sequence.mmd) 复制：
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
