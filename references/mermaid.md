# Mermaid 原生绘图

按交付内容选择 Mermaid 自带的语法。架构与流程用 `flowchart`，时序用 `sequenceDiagram`，状态用 `stateDiagram-v2`，ER 用 `erDiagram`。从系统的边界、主路径或交互顺序出发组织内容，再在目标文档栏宽下调整布局。

## 源码规则

架构、交互、泳道等视图也使用 `flowchart`。有明确图种要求时，在图定义前用 `%% diagram-studio: architecture-tech` 这类注释声明对应模板名。普通流程图、时序、状态和 ER 可从原生语法识别。图种声明需与实际内容和语法一致。

- **让结构可读**。节点、分组和参与者使用简短且有语义的 ASCII 标识符，展示文字与标识符分开。流程图的节点标签用引号包裹，子图和分支保持统一缩进。节点较多时按声明、连线、样式的顺序组织源码。
- **让关系可信**。每条可见连线对应明确的业务、调用或数据关系。一个箭头样式在同一张图里表达一种含义。静态分层用分组和顺序表达组成，确需固定排列时可以用 `~~~` 辅助布局，并在源码里说明用途。
- **控制标签与配色**。节点只写一个概念或动作，每条边只写关键条件或关系，细节移到正文。用集中定义的 `classDef` 为同类节点复用颜色。通过文字、形状或线型表达关键状态，让读者在单色显示下也能读懂。
- **使用宿主支持的语法**。优先用常见语法和原生样式。标签宽度由短句、结构和分图控制，避免全角空格、零宽字符及空节点撑版。涉及较新的语法时，先核对目标渲染器版本。

## 架构

先确定阅读方向。按层阅读时用 `TB`，按依赖链或数据流阅读时可用 `LR`。用少量具名 `subgraph` 区分职责和边界，用简短的动词标注关键依赖。颜色只用来区分有意义的职责或状态。跨组连线会影响 Mermaid 自动排版，有密集交叉时先精简走线或拆图。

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

显式声明参与者，按调用方向排列。请求、响应和条件分支保持一致的画法。把成功与失败放到同一个 `alt` 块中，长说明挪到正文或简短的 `Note`。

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
3. 对照需求核对内容。架构核对内外边界与依赖方向，流程核对所有分支的出口与回退目标，时序核对消息顺序和互斥分支，状态图核对合法转换，ER 核对关联两端和基数。
4. 修正后重渲染。指定 GitHub 或其他宿主时，优先使用目标版本支持的语法，并在目标宿主提供预览时核对效果。最终交付已验证的 Mermaid 代码块或 `.mmd`，临时 SVG 用于目检。
