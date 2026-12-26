"""Exercise requests, scoped scaffolds and rejection before publication."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import document_delivery
import draw
import intent
from intent_review import check_request
from mermaid_output import graph
import route
from semantics import prepare_components, node_symbol, symbol_advice


class IntentConsistencyTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.src = self.folder / "draft.json"
        self.sources = route.template_sources()

    def draft(self, request, *names):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(route.main(["--request", request, "scaffold", *names,
                                         "--force", "-o", str(self.src)]), 0)
        d = draw.read_json(self.src)
        draw.validate(d)
        return d

    def test_non_targets_and_decoration(self):
        for source in ("系统交互图", "业务架构图", "Agent 运行架构图", "部署架构图"):
            for req in (f"用{source}的配色画时序图", f"按{source}布局画时序图",
                        f"只画时序图，{source}仅作为风格参考", f"参考我之前的{source}配色，画时序图",
                        f"只要时序图，{source}用来参考颜色"):
                with self.subTest(req=req):
                    self.assertEqual(intent.resolve(req)["templates"], ["sequence"])
        for word in ("图例", "图标", "图名", "图注"):
            self.assertEqual(intent.resolve(f"画一张状态图，不要画{word}")["templates"], ["state-machine"])
        self.assertTrue(intent.resolve("先不画，讨论一下用时序图还是流程图")["skip"])
        self.assertEqual(intent.resolve("画系统上下文图，不画内部调用时序")["templates"], ["system-context"])
        self.assertEqual(intent.resolve("Draw a business interaction diagram with API and RocketMQ")["templates"],
                         ["business-interaction"])
        self.assertEqual(intent.resolve("画系统的功能结构图，按树状展开")["templates"], ["functional-tree"])

    def test_purpose_beats_incidental_products(self):
        for subject in ("交易服务", "理赔平台", "仓储系统"):
            for join in ("，", "并", "、", "\n"):
                base = subject + "收到请求后落库" + join + "通过 Kafka 发布事件，"
                for focus, name in (("想看事务边界与失败重试", intent.RUNTIME),
                                    ("强调发布者与订阅者的消息关系", "service-interaction")):
                    with self.subTest(base=base, focus=focus):
                        self.assertEqual(intent.resolve(base + focus)["templates"], [name])
                        self.assertEqual(intent.resolve(base + focus + "，用时序图画")["templates"], ["sequence"])
        self.assertEqual(intent.resolve("列出哪些任务可并行，谁负责，交给谁")["templates"], [])

    def test_relations_without_chart_names(self):
        for req, expected in (
            ("从接入层到存储层，梳理技术栈和中间件", "architecture-tech"),
            ("说明各角色可以执行哪些操作", "use-case"),
            ("先选商品再支付，失败则退回收银台", "flow-layout"),
            ("梳理交易数据从哪里来，清洗后流向哪些部门", "architecture-data"),
            ("查看角色和技术栈", None),
        ):
            with self.subTest(req=req):
                self.assertEqual(intent.resolve(req)["templates"], [expected] if expected else [])

    def test_subject_and_scope_are_not_provider_names(self):
        for part in ("Agent 仅作为下游", "调用 Agent 提供建议", "调用独立客服 Agent", "外部智能体", "Agent 只是第三方服务"):
            self.assertNotIn("variant", intent.resolve("画交易平台运行架构图，" + part))
        self.assertEqual(intent.resolve("画智能体运行架构图，调用外部工具")["variant"], intent.AGENT)

    def test_scoped_variants_and_products(self):
        first, second = intent.resolve("画流程图和时序图，第一张不要边框，第二张有边框")["diagrams"]
        self.assertFalse(first.get("border"))
        self.assertTrue(second["border"])
        req = "画技术架构图和系统交互图，第一张用手绘，第二张用标准版，第二张使用 Kafka，涉及多个中间件"
        first, second = intent.resolve(req)["diagrams"]
        self.assertEqual((first["style"], second["style"]), ("hand", "standard"))
        self.assertNotIn("require_products", first)
        self.assertEqual(second["require_products"], ["kafka"])
        self.assertEqual(second["variant"], "service-interaction-complex")
        req = "通用和 Agent 运行架构各一张，前者采用 Kafka，后者使用 RocketMQ"
        self.assertEqual([item["require_products"] for item in intent.resolve(req)["diagrams"]],
                         [["kafka"], ["rocketmq"]])
        d = self.draft(req, "runtime")
        self.assertIn("Kafka", graph(d))
        self.assertNotIn("RocketMQ", graph(d))

    def test_lists_and_polarity(self):
        req = "画技术架构图，使用 Redis 和 Kafka，不要使用 MySQL 和 RocketMQ"
        opts = intent.resolve(req)
        self.assertEqual(opts["require_products"], ["redis", "kafka"])
        self.assertEqual(opts["exclude_products"], ["mysql", "rocketmq"])
        self.assertNotIn("require_products", intent.resolve("画技术架构图，可选 Redis 或 Kafka"))
        self.assertFalse(intent.resolve("画通用运行架构，排除初始化")["startup"])

    def test_template_choices(self):
        req = "画系统交互图，挂号服务、分诊服务、病历服务互相调用，使用 Kafka，不要 RocketMQ"
        body = graph(self.draft(req))
        self.assertIn("Kafka", body)
        self.assertNotIn("RocketMQ", body)
        self.assertEqual(intent.resolve(req)["variant"], "service-interaction-complex")
        self.assertNotIn("variant", intent.resolve("画系统交互图，不要多服务调用，只要简单交互"))
        self.assertNotIn("require_products", intent.resolve("画系统交互图，使用 Kafka 的风格"))
        self.assertEqual(intent.resolve("画系统交互图，不要 RocketMQ")["exclude_products"], ["rocketmq"])

    def test_before_render_delivery_and_verification(self):
        for req, name, code in [
            ("画通用运行架构图", "architecture-runtime-agent-resume", "SUBJECT"),
            ("画 Agent 运行架构图", "architecture-runtime-order", "SUBJECT"),
            ("画 Agent 运行架构图，省略初始化", "architecture-runtime-agent-resume", "SCOPE"),
            ("画完整生命周期运行架构图", "architecture-runtime-order", "SCOPE"),
            ("画方案适用边界矩阵", "architecture-tech-messaging", "MATRIX"),
            ("画系统交互图，使用 Kafka", "service-interaction-import", "REQUIRED"),
            ("画系统交互图，禁止出现「投递导入事件」", "service-interaction-import", "EXCLUDED"),
            ("画系统交互图，不要 RocketMQ", "service-interaction-import", "EXCLUDED"),
        ]:
            out = self.folder / "previous.png"
            out.write_bytes(b"previous")
            for op, extra in (("render", []), ("render", ["--verify"]), ("deliver", ["--contract", "unused.json"])):
                with self.subTest(request=req, op=op), redirect_stderr(io.StringIO()) as errors:
                    rc = route.main(["--request", req, op, str(self.sources[name]), "-o", str(out), *extra])
                    self.assertEqual(rc, 1)
                    self.assertIn("[" + code + "]", errors.getvalue())
                    self.assertEqual(out.read_bytes(), b"previous")

    def test_matrix_correspondence(self):
        req = "对比两个方案哪些场景适合直传，哪些适合分片上传"
        d = self.draft(req)
        mmd = graph(d)
        self.assertIn("网络稳定<br/>直接上传", mmd)
        self.assertIn("网络易中断<br/>分片上传并断点续传", mmd)
        cells = d["matrix"]["cells"]
        cells[0].reverse()
        for validate in (draw.validate, graph):
            with self.assertRaisesRegex(ValueError, "MATRIX"):
                validate(d)
        cells[0].pop()
        with self.assertRaisesRegex(ValueError, "MATRIX"):
            draw.validate(d)

    def test_visible_source_and_mermaid(self):
        req = "画通用运行架构图，使用 Kafka"
        plan = intent.resolve(req)
        path = self.folder / "source.mmd"
        path.write_text("%% Kafka\n" + graph(draw.read_json(self.sources["architecture-runtime-order"])))
        with self.assertRaisesRegex(ValueError, "REQUIRED"):
            check_request(path, None, plan, "runtime", req)
        path.write_text(graph(self.draft(req)))
        check_request(path, None, plan, "runtime", req)

    def test_resource_or_action(self):
        for label, shape in [("商品库 · PostgreSQL", "box"), ("出库事件主题", "box"),
                             ("报价缓存 Redis", "queue"), ("写入客户库", "store"),
                             ("投递退货事件", "channel"), ("同步服务", "db"), ("刷新 Redis 缓存", "db")]:
            node = {"id": "a", "label": label}
            with self.subTest(label=label):
                self.assertIn("RESOURCE_SYMBOL", symbol_advice({"type": "flow-view"}, node, shape))
                self.assertIsNone(symbol_advice({"type": "state-view"}, node, shape))
        for name in ("写入订单库", "发送消息", "消息消费服务", "仓库", "主题管理"):
            self.assertIsNone(symbol_advice({"type": "flow-view"}, {"id": "x", "label": name}, "box"))

    def test_product_aliases_and_local_precedence(self):
        for component, symbol in [("Redis", "db"), ("postgresql", "db"), ("Kafka", "channel"),
                                  ("RocketMQ", "channel"), ("minio", "object-storage")]:
            spec = {"nodes": [{"id": "t", "component": component}]}
            self.assertEqual(node_symbol(prepare_components(spec)["nodes"][0]), symbol)
            self.assertEqual(spec["nodes"][0]["component"], component)
            spec["components"] = {component: {"shape": "subprocess"}}
            self.assertEqual(node_symbol(prepare_components(spec)["nodes"][0]), "subprocess")

    def test_passage_binds_to_correct_object(self):
        name = self.sources["service-interaction-import"]
        data = draw.read_json(name)
        excerpt = "导入服务创建任务后向导入主题发布任务"
        doc = self.folder / "design.md"
        doc.write_text(excerpt)
        binds = [{"node": "api", "contains": "创建任务"},
                 {"from": "api", "to": "mq", "contains": "发布任务"}]
        ref = {"file": doc.name, "contains": excerpt, "bind": binds}
        contract = {"kind": "service-interaction", "references": [ref],
                    "nodes": [n["id"] for n in data["nodes"]],
                    "connections": [{"from":"api", "to":"mq"}]}
        def validate():
            self.src.write_text(json.dumps(contract))
            document_delivery.contract_state(name, self.src, None, self.folder)
        validate()
        binds[0]["node"] = "mq"
        with self.assertRaisesRegex(ValueError,"FACT"):
            validate()
        binds[0]["node"] = "api"
        binds[1].update({"from":"mq", "to":"api"})
        with self.assertRaisesRegex(ValueError,"BIND"):
            validate()
        ref["contains"] = excerpt.replace("发布任务","禁止发布任务")
        doc.write_text(ref["contains"])
        with self.assertRaisesRegex(ValueError,"BIND"):
            validate()
