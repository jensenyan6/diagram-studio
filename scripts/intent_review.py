"""Narrow, source-based intent checks, loaded only for scoped requests."""
from collections import defaultdict
import json
import re

from intent import AGENT, STARTUP, EXECUTION_ONLY, target_text
from semantics import PRODUCT, PRODUCT_ROLES, check_matrix, fact_match

NAMES = {word.casefold(): word for word in (
    "RocketMQ", "Kafka", "RabbitMQ", "Pulsar", "NATS", "MQ", "MySQL", "PostgreSQL",
    "MongoDB", "MariaDB", "Oracle", "SQL Server", "SQLite", "Redis", "Memcached", "MinIO", "OSS", "S3")}
GENERIC = {"database": "数据库", "cache": "缓存", "message-queue": "消息队列", "object-storage": "对象存储"}


def adapt_products(raw, plan):
    """Only substitute a unique equivalent in a copied example, never customer input."""
    spec = json.loads(raw)
    requested = defaultdict(set)
    forbidden = set(plan.get("exclude_products", ()))
    for product in plan.get("require_products", ()):
        requested[PRODUCT_ROLES[product]].add(product)

    def replace(match):
        name = match[0].casefold()
        role = PRODUCT_ROLES[name]
        choices = requested[role]
        if len(choices) == 1 and name not in choices:
            return NAMES[next(iter(choices))]
        return GENERIC[role] if name in forbidden else match[0]

    for key in ("groups", "nodes", "edges"):
        for obj in spec.get(key, []):
            for field in ("label", "note", "title", "sub"):
                if isinstance(obj, dict) and isinstance(obj.get(field), str):
                    obj[field] = PRODUCT.sub(replace, obj[field])
    return (json.dumps(spec, ensure_ascii=False, indent=2) + "\n").encode()


def captions(data):
    """Use what the reader can see, never hidden IDs, titles or metadata."""
    for group in ("groups", "nodes", "edges"):
        for obj in data.get(group, []):
            if not isinstance(obj, dict):
                continue
            fields = ("title", "sub") if data.get("type") == "swimlane" and group == "nodes" else ("label", "note")
            for key in fields:
                if isinstance(obj.get(key), str):
                    yield obj[key]


def runtime_scope(text, plan, request):
    # An outside AI provider is not evidence that the subject itself is an agent.
    scope = target_text(request)
    engine = re.search(r"(?:agent|智能体|harness)\s*(?:执行|编排|引擎|装配|executor|loop|orchestrat)|"
                       r"(?:装配|初始化|构建|启动)\s*(?:agent|智能体)|推理循环|工具调用循环", text)
    loop = (re.search("推理|模型|llm|model", text) and re.search("工具|tool", text)
            and re.search("回填|继续|再推理|循环|决策|重入|loop|decision", text))
    if plan.get("variant") == AGENT:
        # A downstream agent or a monitoring daemon is not a positive subject.
        subjects = [line for line in text.splitlines() if re.search(r"(?<![a-z])agent(?![a-z])|智能体|harness", line)]
        if not (engine or loop or any(not re.search(
                r"外部|上游|下游|调用方|第三方|采集|监控|external|upstream|downstream", line) for line in subjects)):
            raise ValueError("[SUBJECT] 缺少智能体编排或执行的可见依据，请核对主体、会话与实际调用")
    elif engine and (loop or re.search(r"通用|不要\s*agent|非智能体|generic", scope)):
        raise ValueError("[SUBJECT] 普通系统起稿中出现智能体执行主线，请核对主体及外部依赖")

    startup = re.search(STARTUP + r"|就绪监听|注册扩展|构建容器|bootstrap", text)
    explicit = re.search(STARTUP + "|" + EXECUTION_ONLY, scope)
    if plan.get("startup") and not startup:
        raise ValueError("[SCOPE] 缺少要求的启动或初始化环节")
    if explicit and plan.get("startup") is False and startup:
        raise ValueError("[SCOPE] 仍保留已排除的启动环节，请核对初始化范围")
    if plan.get("startup_only") and re.search(r"请求处理|处理请求|推理循环|返回答复|异常恢复|输出与恢复|执行结果", text):
        raise ValueError("[SCOPE] 仅要求初始化，请移除后续运行阶段")


def check_request(source, only, plan, expected, request):
    """Before render, verify or deliver, compare the actual source with scoped constraints."""
    from draw import read_json
    from mermaid_output import convert
    data = read_json(source) if source.suffix.lower() == ".json" else None
    native = data is None or data.get("type") == "mermaid"
    if native:
        body = convert(source, only)
        text = "\n".join(line for line in body.splitlines()
                         if not re.match(r"^\s*(?:%%|(?:classDef|class|style|linkStyle)\s)", line))
    else:
        text = "\n".join(captions(data))
    text = text.casefold()
    if expected == "runtime":
        runtime_scope(text, plan, request)
    if plan.get("variant") == "architecture-tech-matrix":
        if native:
            if len(re.findall(r"(?m)^\s*subgraph\s+", text)) < 2:
                raise ValueError("[MATRIX] Mermaid 需分组表达维度及交点，请使用矩阵模板")
        else:
            from logical_layout import arrange
            check_matrix(data.get("matrix"), {n["id"]: n for n in arrange(data)["nodes"]})
    if native or data.get("type") in {"architecture-view", "flow-view", "state-view", "swimlane"}:
        for required in plan.get("require_text", []):
            if not fact_match(text, required):
                raise ValueError(f"[REQUIRED] 原文要求保留 {required!r}，请核对缺失或反向表述")
        for excluded in plan.get("exclude_text", []):
            if excluded in text:
                raise ValueError(f"[EXCLUDED] 仍有明确排除的文字 {excluded!r}")
        seen = {m[0] for m in PRODUCT.finditer(text)}
        for product in plan.get("require_products", []):
            if product == "mq" and any(PRODUCT_ROLES[k] == "message-queue" for k in seen):
                continue
            if product not in seen:
                raise ValueError(f"[REQUIRED] 缺少明确指定的 {NAMES[product]}，请核对原文与节点职责")
        for product in plan.get("exclude_products", []):
            if product in seen or product == "mq" and any(PRODUCT_ROLES[k] == "message-queue" for k in seen):
                raise ValueError(f"[EXCLUDED] 仍有排除的 {NAMES[product]}，请核对示例残留与原文")
