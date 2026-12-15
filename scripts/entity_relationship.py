"""Check ER source and the documented entity and cardinality requirements."""
import re


def check_er(body, required_nodes=(), required_relations=(), required_fields=()):
    lines = [line.strip() for line in body.splitlines()
             if line.strip() and not line.lstrip().startswith("%%")]
    if not lines or lines[0] != "erDiagram":
        raise ValueError("数据库关系图使用 erDiagram 源码")
    entities = set()
    relations = set()
    related = set()
    fields, owner = {}, None
    for line in lines[1:]:
        table = re.fullmatch(r'([\w]+)(?:\["[^"]+"\])?\s*\{', line)
        if table:
            if owner:
                raise ValueError(f"ER 表 {owner} 缺少结束括号 }}")
            owner = table[1]
            if owner in entities:
                raise ValueError(f"ER 实体重复：{owner}")
            entities.add(owner)
        elif line == "}":
            owner = None
        elif owner:
            field = re.fullmatch(r'(\S+)\s+([\w-]+)(?:\s+([A-Z, ]+))?(?:\s*"[^"]*")?', line)
            if field:
                key = owner, field[2]
                if key in fields:
                    raise ValueError(f"ER 字段重复：{owner}.{field[2]}")
                keys = [k.strip() for k in (field[3] or "").split(",") if k.strip()]
                if any(k not in ("PK", "FK", "UK") for k in keys):
                    raise ValueError(f"[INVALID_ER_KEY] {owner}.{field[2]} 键标记应为 PK | FK | UK，多项用逗号")
                fields[key] = field[1], set(keys)
        relation = re.fullmatch(r'([\w]+)\s+([|o}{]{2}(?:--|\.\.)[|o}{]{2})\s+([\w]+)\s*:\s*.+', line)
        if relation:
            source, cardinality, target = relation.groups()
            relations.add((source, cardinality, target))
            related.update((source, target))
    if owner:
        raise ValueError(f"ER 表 {owner} 缺少结束括号 }}")
    if not entities or not relations or not related <= entities:
        raise ValueError("ER 图须为关系两端显式定义表结构，并用乌鸦脚标明基数")
    if not set(required_nodes) <= entities:
        raise ValueError("ER 图缺少约定的数据表")
    for rule in required_relations:
        expected = (rule["from"], rule["cardinality"], rule["to"])
        if expected not in relations:
            raise ValueError(f"ER 关系或基数不符：{' '.join(expected)}")
    for rule in required_fields:
        key = rule["entity"], rule["name"]
        field = fields.get(key)
        if (not field or field[0] != rule.get("type", field[0])
                or not set(rule.get("keys", [])) <= field[1]):
            raise ValueError(f"ER 字段、类型或键约束不符：{key[0]}.{key[1]}")
