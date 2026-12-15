# 分层架构图（应用 / 技术 / 数据 / 运行 / 业务架构）

适用：讲整体结构、分层与边界。不适用：讲某条业务怎么流转（那是[流程图](flowchart.md)）。

## 先选图的情态：带不带箭头

架构图有两种情态，**选错情态是架构图最常见的错**：

| 情态 | 回答的问题 | 箭头 | 典型场景 |
|---|---|---|---|
| **静态组成图** | 系统由什么组成、分几层、边界在哪 | **不画箭头** | 技术栈全景、部署视图、模块划分、给新人的系统地图 |
| **动态协作图** | 请求 / 数据 / 事件怎么在组件间流动 | **画箭头**，箭头是信息本体 | 调用关系、集成关系、数据流向、故障传播路径 |

判断只有一条：**这张图换个懂行的人 10 秒复述，复述的是「组分」还是「流向」？**
是组分就别画箭头——层间箭头会暗示一个你并没有精确表达的流向，读者反而会停下来猜
「这个箭头是调用还是数据？是同步还是异步？」；是流向就别怕画箭头，但每条箭头都要
经得起「方向、方式、是否双向」三问。

两种情态各自的美观要点：

**不带箭头（静态组成图）**
- 层间关系靠**上下顺序**表达（上层依赖下层是常识，不需要画出来）；层级之间留足
  rankSpacing，让「层」的间隔明显大于「层内节点」的间隔——层次感靠留白，不靠线。
- 视线焦点靠**线宽语义**：核心服务 2.4px、一般服务 1.7px、入口 1.4px（见
  [tokens.md](tokens.md)），读者一眼看到主干。
- 不画箭头就不要留任何暗示流向的残线：层内用 `~~~` 隐形连线占位对齐，不挂任何
  带箭头的边；**层间也要用 `L0 ~~~ L1 ~~~ L2` 串起来**，否则 dagre 可能把层框横排。

**带箭头（动态协作图）**
- **方向一致**：默认单向（上 → 下），回退 / 回调路径标红加粗（负向语义与流程图相同），
  不让箭头双向乱飞——双向箭头等于没画方向。
- **标签写技术方式，不写业务动作**：`HTTP / REST`、`RPC · Hessian`、`JDBC`、`MQ · 异步`。
  业务动作名是流程图的语言。
- **箭头数量 ≤ 层数 + 2**：层间连线一一对应会糊成一张网，只画主链路；细节流向放正文
  或另画一张时序图。
- 动态协作图的层框等宽要求可以放宽（信息本体在箭头上），但静态组成图必须等宽——
  宽度是它的构图基准。

## 结构规则

**每层一个 `subgraph`，层名带序号**：`① 客户端`、`③ 应用层 · 四个进程（系统边界）`。
序号让读者能顺着讲，也给"这个框属于第几层"一个锚点。

**层内 `direction LR`，按业务分组**——不是平铺一堆框。
平铺的框读者只能逐个读；分组之后读者看到的是"这几件事是一类的"，信息密度完全不同。

**层框等宽**，靠三条规则一起做到：

1. 每层切同样多的格位（比如都是 4 格）
2. 所有节点标签用全角空格补齐到同一显示宽度（推荐 34 个半角宽）
3. 参与对齐但不显示的格位挂 `class … gap`

等宽的意义在于层次感：层框参差不齐时，读者会以为宽度本身携带信息。

**不写步骤编号、不画步骤流**。带箭头情态下层间才画流向箭头，标签写技术方式（`HTTP / REST · 外部系统对接`），不写业务动作名；静态组成图不画任何层间箭头。分层图回答"由什么组成"，流程图回答"先做什么"——混在一起两边都不清楚。

`assets/templates/sources/layered-architecture.mmd` 就是可直接复制的骨架；生成器默认浅底填色，
spec 写 `"fills": false` 才切线稿版。不再单独维护示例 PNG——简单分层图由骨架 + 生成器覆盖。
旧项目里的 `.mmd` 重新跑一次 `mk_layered.py`，就会按当前默认的浅底样式重生成，并清掉未使用的 `classDef`。

## 生成器优先

不要手数全角空格。写 spec JSON，让 [scripts/mk_layered.py](../scripts/mk_layered.py) 补齐：

```bash
python3 scripts/mk_layered.py spec.json > out.mmd
```

spec 格式：

```json
{
  "width": 34,
  "layers": [
    {"name": "① 客户端", "nodes": [["浏览器 · 三端","entry"], ["移动端","entry"], ["外部系统","entry"], ["定时任务","entry"]]},
    {"name": "② 接入",   "nodes": [["Nginx / 网关","svc"], ["","gap"], ["","gap"], ["","gap"]]},
    {"name": "③ 应用",   "nodes": [["服务 A","core"], ["服务 B","svc"], ["服务 C","svc"], ["服务 D","svc"]]},
    {"name": "④ 数据与中间件", "nodes": [["MySQL","store"], ["Redis","mw"], ["RocketMQ","mw"], ["对象存储","store"]]}
  ],
  "edges": ["HTTP / REST", "RPC · Hessian", "JDBC / MQ"]
}
```

- `edges`：层间箭头标签，**只画显式声明的**；缺省或为空 = 静态组成图，一层箭头都不画
  （生成器不会虚构「流向 N」占位箭头）。标签写技术方式，不写业务动作。
- `nodes` 第二行文字用 `｜` 分隔（`"order-service｜下单 / 支付 / 履约"`），生成器转成 `<br/>`。
- 节点第三元素写 `"fill"` 即浅底强调（`["订单核心","core","fill"]` → `coreFill` 类）——
  只给本次讲解的主角或变更范围，每图 ≤ 3 个；浅底色值见 [tokens.md](tokens.md)，不临场调色。
- 类名用[样式令牌](tokens.md)里的：`entry / svc / core / mw / store / dec / err / ok / gap`。
  生成器只输出实际用到的 `classDef`：没用的 `err` 不会留下红色定义，源码里看不到 `#C0392B`。
- `spacing` 可选，默认 `[18, 28, 8]`（大分层图档位）。

## 手写骨架

真要手写，用 `~~~` 连接层内节点（`~~~` 是隐形连线，只占位不画箭头），行尾加零宽空格保住补齐的全角空格。
下面这段演示**带箭头的情态**；静态组成图把最后那行 `L0 -->` 删掉（模板默认就是静态，箭头已注释）：

```mermaid
%%{init: {"themeVariables":{"fontSize":"14px","lineColor":"#8894A2","clusterBkg":"transparent","clusterBorder":"#9AA7B4"},"flowchart":{"curve":"basis","nodeSpacing":26,"rankSpacing":44,"padding":10,"htmlLabels":true}}}%%
flowchart TB
    subgraph L0["① 客户端"]
        direction LR
        A1["浏览器 · 三端　　　　　　　　<br/>web / admin / api　　　　　　"]
        A2["外部系统　　　　　　　　　　　<br/>外部系统对接　　　　　　　　"]
        A3["　　　　　　　　　　　　　　　"]
        A1 ~~~ A2 ~~~ A3
    end
    subgraph L1["② 接入"]
        direction LR
        B1["Nginx / 网关　　　　　　　　　<br/>按 context-path 路由　　　　"]
        B2["　　　　　　　　　　　　　　　"]
        B3["　　　　　　　　　　　　　　　"]
        B1 ~~~ B2 ~~~ B3
    end
    L0 -->|"HTTP / REST"| L1
    style L0 fill:#F1F5FA,stroke:#9AA7B4
    style L1 fill:#F1F5FA,stroke:#9AA7B4
    classDef entry fill:#E8F1F9,stroke:#5B8DC0,stroke-width:1.4px,color:#2F2F2F
    classDef svc   fill:#E2EEF9,stroke:#2E6DA4,stroke-width:1.7px,color:#2F2F2F
    classDef core  fill:#DCE9F7,stroke:#1F5FA9,stroke-width:2.4px,color:#2F2F2F
    classDef mw    fill:#F8E9CE,stroke:#C9822B,stroke-width:1.7px,color:#2F2F2F
    classDef store fill:#DFF0E6,stroke:#3F8F5B,stroke-width:1.7px,color:#2F2F2F
    classDef gap   fill:none,stroke:none,color:#ffffff
    class A1,A2,B1 svc
    class A3,B2,B3 gap
    linkStyle default stroke-width:1.8px
```

## 验收

```bash
python3 scripts/render.py spec.mmd --check
```

会直接量各层框的 rect 宽度，**差 ≤1% 视为齐**：

```text
  #1 应用架构：客户端 / 接入 / 应用（四个进程）/ 数据与中间件
     尺寸 1202×608 px
     ✓ 层框宽度 [1186, 1186, 1186, 1178]（最大差 0.67%）
     ✓ 末字裁切：最紧边距 -1.2px，超 1.5px 的 0 个
     ✓ 无孤立节点
```

上例就是 [assets/templates/sources/layered-architecture.mmd](../../../templates/sources/layered-architecture.mmd) 渲染出来的实际数字；骨架本身可直接复制，或用 `mk_layered.py` 从 spec 生成同结构源码：

```bash
python3 scripts/mk_layered.py spec.json -o /tmp/ex.mmd
python3 scripts/render.py /tmp/ex.mmd -o /tmp/ex --check
```

**关于那 ±14px**：空位格和实节点的量宽口径差一个全角字符（14px 字号下正好 14px，实测）。整层节点的文字宽度完全一致时这个差会显形——四层都用同样的占位文字时，带空位的那层会宽出 2.42%；实节点文字本身有宽有窄时就被吸收掉了（上例 0.67% 就是这种情况）。

所以：**别用"看起来一样长"来判断齐不齐，渲染后量一次**。真要修，给带空位那层的实节点标签加减一个全角空格，或把 `width` 调大让实节点吃满。

## 该类高频坑

| 坑 | 现象 | 处理 |
|---|---|---|
| 层内节点数不一致 | 层框宽度不齐 | 少的层用 `gap` 空位补格位 |
| 空位没挂 `gap` | 空位显示成实心小方块 | 所有空位 `class … gap` |
| 手写全角空格被 trim | 补齐失效、层框变窄 | 行尾加零宽空格 `​`，或用生成器 |
| 换了宿主字体 | 之前量好的宽度全失效 | 重新量宽校准，别照抄旧空格数 |
| 空位所在层比别的层宽一截 | 差约 14px（2.4%） | 见上面「关于那 ±14px」 |
| `〈〉·、：` 这类标点估算偏宽 | 实节点比预期窄 | 中日韩标点在浏览器里比全角窄，按全角估会多算 |
