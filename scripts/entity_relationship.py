"""Check ER source and the documented entity and cardinality requirements."""
import re


def check_er(body, required_nodes=(), required_relations=()):
    lines = [line.strip() for line in body.splitlines()
             if line.strip() and not line.lstrip().startswith("%%")]
    if not lines or lines[0] != "erDiagram":
        raise ValueError("数据库关系图使用 erDiagram 源码")
    entities = set()
    relations = set()
    related = set()
    for line in lines[1:]:
        table = re.fullmatch(r'([\w]+)(?:\["[^"]+"\])?\s*\{', line)
        if table:
            entities.add(table[1])
        relation = re.fullmatch(r'([\w]+)\s+([|o}{]{2}(?:--|\.\.)[|o}{]{2})\s+([\w]+)\s*:\s*.+', line)
        if relation:
            source, cardinality, target = relation.groups()
            relations.add((source, cardinality, target))
            related.update((source, target))
    if not entities or not relations or not related <= entities:
        raise ValueError("ER 图须为关系两端显式定义表结构，并用乌鸦脚标明基数")
    if not set(required_nodes) <= entities:
        raise ValueError("ER 图缺少约定的数据表")
    for rule in required_relations:
        expected = (rule["from"], rule["cardinality"], rule["to"])
        if expected not in relations:
            raise ValueError(f"ER 关系或基数不符：{' '.join(expected)}")
