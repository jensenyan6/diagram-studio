# Mermaid 原生绘图

按交付内容选择 Mermaid 自带的语法。架构与流程用 `flowchart`，时序用 `sequenceDiagram`，状态用 `stateDiagram-v2`，ER 用 `erDiagram`。从系统的边界、主路径或交互顺序出发组织内容，再在目标文档栏宽下调整布局。

## 源码规则

架构、交互、泳道等视图也使用 `flowchart`。有明确图种要求时，在图定义前用 `%% diagram-studio: architecture-tech` 这类注释声明对应模板名。普通流程图、时序、状态和 ER 可从原生语法识别。图种声明需与实际内容和语法一致。

- **让结构可读**。节点、分组和参与者使用简短且有语义的 ASCII 标识符，展示文字与标识符分开。流程图的节点标签用引号包裹，子图和分支保持统一缩进。节点较多时按声明、连线、样式的顺序组织源码。
- **让关系可信**。每条可见连线对应明确的业务、调用或数据关系。一个箭头样式在同一张图里表达一种含义。静态分层用分组和顺序表达组成，确需固定排列时可以用 `~~~` 辅助布局，并在源码里说明用途。
- **控制标签与配色**。节点只写一个概念或动作，每条边只写关键条件或关系，细节移到正文。用集中定义的 `classDef` 为同类节点复用颜色。通过文字、形状或线型表达关键状态，让读者在单色显示下也能读懂。
- **使用宿主支持的语法**。优先用常见语法和原生样式。标签宽度由短句、结构和分图控制，避免全角空格、零宽字符及空节点撑版。涉及较新的语法时，先核对目标渲染器版本。

## 架构

各类架构先按 [架构视图](architecture-rules.md#架构视图) 确认范围、核心组成和箭头规则。功能、业务和纯分层视图优先用具名 `subgraph` 表达层次与归属，确需辅助布局时使用不可见连线。关键依赖和交互的边连到承担职责的节点，标签用简短的动作或交换内容。

按层阅读时用 `TB`，按依赖链或数据流阅读时可用 `LR`。颜色只用来区分有意义的职责或状态。跨组连线导致交叉密集时，先调整阅读方向、缩短标签或简化组内细节，保留影响整体理解的跨边界关系。

```mermaid
%% diagram-studio: architecture-tech
flowchart LR
    subgraph Entry["接入"]
        Client["客户"] --> Gateway["API 网关"]
    end
    subgraph Domain["售后业务"]
        Service["售后服务"] -->|记录申请| Store[("售后库")]
    end
    Gateway -->|提交申请| Service
    Service -.->|发送退款请求| Payment["支付服务"]

    classDef entry fill:#E9F1FD,stroke:#7295C4,color:#244D81
    classDef domain fill:#E4F4EE,stroke:#6F9F91,color:#1F5B4E
    classDef external fill:#EDF2F7,stroke:#8799AD,color:#364E67
    class Client,Gateway entry
    class Service,Store domain
    class Payment external
    style Entry fill:#F4F8FE,stroke:#7295C4,color:#244D81
    style Domain fill:#F1F8F4,stroke:#6F9F91,color:#1F5B4E
```

## 流程

让主路径从起点顺着阅读方向走到终点。判断节点用菱形，每条分支用可区分的条件标签。回退边连到实际恢复步骤。异常状态可用一处强调色，其余节点保持一致。

纵向主干在实际渲染结果中留出足够的框间距。连续节点过密时，宿主支持的话提高 `flowchart.rankSpacing`，再检查旁路和回退标签。也可缩短节点说明或将过密的支路展开成局部图。按最终栏宽确认箭身和箭头清楚可辨。

```mermaid
flowchart TB
    Start(["收到售后申请"]) --> Review["核对凭证"]
    Review --> Valid{"凭证齐全？"}
    Valid -->|是| Approve["受理申请"]
    Valid -->|否| Supplement["请客户补充材料"]
    Supplement -.->|收到补充材料| Review
    Approve --> Done(["受理完成"])

    classDef default fill:#E9F1FD,stroke:#7295C4,color:#244D81
    classDef decision fill:#FFF2D7,stroke:#B49150,color:#70501A
    classDef exception fill:#FBEDE6,stroke:#BB8272,color:#813E34
    class Valid decision
    class Supplement exception
```

## 时序

显式声明参与者，按调用方向排列。消息标签写清动作、对象和必要的结果。互斥结果放在同一个 `alt` 块内，长说明移到正文或短注释。配色、长图分段和文字避让见 [时序图规范](../assets/renderers/standard/references/sequence.md)。

```mermaid
sequenceDiagram
    actor U as 客户
    participant A as 售后服务
    participant P as 支付服务
    autonumber
    U->>A: 申请退款
    A->>P: 查询原支付凭证
    P-->>A: 返回凭证状态
    alt 凭证有效
        A->>P: 发起退款
        P-->>A: 确认受理
        A-->>U: 通知退款已受理
    else 凭证不可用
        A-->>U: 通知补充凭证
    end
```

## 渲染后交付

1. 把草稿放在当次临时目录，运行 `python3 scripts/route.py --request "<原始要求>" render draft.mmd --format mermaid --preview preview.svg -o -`。也可用 `-` 作为输入，从标准输入读取单张图。多图按图逐一执行，保留每张图的原始图种要求。
2. 以实际栏宽打开 SVG。先检查主阅读方向，再检查标题留白、最小文字、节点间距、连线交叉和标签遮挡。架构过宽时缩短标签或拆分职责，流程交叉时调整阅读方向或连线声明顺序，时序过密时拆成多个场景。目标文档支持浅色和深色时，分别核对文字与底色的对比度。
3. 按 [逐张验收](quality-gates.md#逐张验收) 对照原文检查内容。架构图在实际 SVG 上按所选视图核对范围、归属、职责和关键关系。
4. 修正后重渲染。指定 GitHub 或其他宿主时，优先使用目标版本支持的语法，并在目标宿主提供预览时核对效果。最终交付已验证的 Mermaid 代码块或 `.mmd`，临时 SVG 用于目检。

## 视图声明与校验范围

声明后还要核对原生结构。架构应有实际模块和分组，交互需有向消息，泳道使用至少两个责任子图。按周或按日交付甘特时，分别显式设置 `tickInterval 1week` 或 `tickInterval 1day` 并打开目标渲染结果检查刻度。声明、语法和局部结构通过仍需核对语义。原生图种不支持无损转换时按用户指定格式重新起稿，保留关键条件并说明表示限制。

时序自调用的文字可能在原生 SVG 中压住激活条。检查双向消息是否落在各自箭头的水平范围内，尤其是从右向左的返回消息。避免全图左对齐。仅在宿主支持自定义样式且实际 SVG 中自调用紧邻路径时，可局部调整 `text.messageText:has(+ path.messageLine0)` 的锚点和偏移，重验双向消息、分支线与激活条。宿主过滤样式时须重新验证，不能沿用 PNG 的目检结论。
