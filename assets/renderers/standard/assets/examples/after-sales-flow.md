**售后处理流程**

```mermaid
%% perspective: business %%
%%{init: {"themeVariables":{"fontSize":"14px","lineColor":"#8894A2","clusterBkg":"transparent","clusterBorder":"#9AA7B4"},"flowchart":{"curve":"basis","nodeSpacing":38,"rankSpacing":44,"padding":10,"htmlLabels":true}}}%%
flowchart TB
    START(["客户提交售后申请"]) --> S1["1. 客服受理<br/>核对订单与凭证"]
    S1 --> D1{"2. 是否符合售后条件？"}
    D1 -->|"否"| E1["2. 驳回并说明原因"]
    D1 -->|"是"| S2["3. 确认处理方式"]
    S2 --> D2{"4. 退货还是仅退款？"}
    D2 -->|"退货"| S3["4. 生成退货单"]
    D2 -->|"仅退款"| S4["4. 生成退款单"]
    S3 --> S5["5. 仓库验收"]
    S5 --> S6["6. 退款到账"]
    S4 --> S6
    S6 --> END(["售后完成"])
    E1 -.->|"回退 · 客户补充材料"| S1
    classDef entry fill:#E8F1F9,stroke:#5B8DC0,stroke-width:1.4px,color:#2F2F2F
    classDef svc   fill:#E2EEF9,stroke:#2E6DA4,stroke-width:1.7px,color:#2F2F2F
    classDef dec   fill:#F7ECCE,stroke:#B8860B,stroke-width:1.6px,color:#2F2F2F
    classDef err   fill:#F7E2DF,stroke:#C0392B,stroke-width:1.9px,color:#2F2F2F
    classDef ok    fill:#DEECE5,stroke:#2E8B57,stroke-width:2.1px,color:#2F2F2F
    class START,END ok
    class S1,S2,S3,S4,S5,S6 svc
    class D1,D2 dec
    class E1 err
    linkStyle default stroke-width:1.8px
    linkStyle 11 stroke:#C0392B,stroke-width:2.4px
```

图里只画状态流转，不含处理时限、责任人和系统边界。

驳回不是终态：客户补充材料后会回到「客服受理」，实际流程可能多次往返。

仓库验收与退款到账之间的间隔取决于物流，图中只表达先后关系，不代表固定时长。

