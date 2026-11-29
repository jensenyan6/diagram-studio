# 数据库实体关系图

用 `scripts/route.py scaffold er -o model.mmd` 起稿。每张表绘制独立表头和字段行，选取与当前主题有关的主键、外键和关键字段。字段用 `PK`、`FK` 标记，关系两端用乌鸦脚标出基数。

关系和基数按 DDL、约束或正文确认。多对多在物理模型中通过实际关联表拆成两条关系，未确认的外键不凭命名推断。跨域长线或字段过多时按业务域拆图，保留本图读者需要的外部关联表。

`route.py render model.mmd -o model.png` 输出标准 PNG。`--format mermaid` 输出可粘贴的 Mermaid 源码。文档交付时在约束中逐项登记需要核对的表与基数。
