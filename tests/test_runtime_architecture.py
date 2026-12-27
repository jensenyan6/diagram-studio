import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import draw
import intent
import mermaid_output
import route


class RuntimeArchitectureTests(unittest.TestCase):
    def test_runtime_checklist_covers_the_full_lifecycle(self):
        reference = Path(__file__).resolve().parents[1] / "references/runtime-architecture.md"
        section = reference.read_text(encoding="utf-8").split("## 1. 起稿前分析清单", 1)[1].split("\n##", 1)[0]
        checks = re.findall(r"^(\d+)\. (.+)$", section, re.MULTILINE)
        topics = ("主体", "边界", "启动", "初始化", "入口", "触发", "核心组件", "职责", "控制权",
                  "数据", "持久化", "下游", "恢复", "补偿", "结果", "释放", "治理")
        self.assertEqual([int(i) for i, _ in checks], list(range(1, len(topics) + 1)))
        for (_, question), topic in zip(checks, topics):
            self.assertIn(topic, question)

    def test_natural_language_routing_for_runtime_architecture(self):
        cases = [
            "画 Spring MVC 全局运行架构图",
            "画采购系统从申请到结算的全局运行架构图",
            "画 Go 调度器全局运行机制图",
            "画 MySQL 查询执行全局运行架构图",
            "画 Kafka 消息生产与消费全局运行架构图",
            "画浏览器页面渲染全局运行机制图",
            "画 Kubernetes Pod 调度全局运行架构图",
            "画 LangChain 全局运行架构图",
            "画一个自研规则引擎的完整运行架构图",
            "Draw a Global Runtime Architecture Diagram for a custom compiler",
            "画系统运行时架构全景图",
            "画全生命周期运行架构图",
        ]
        for req in cases:
            with self.subTest(req=req):
                plan = intent.resolve(req)
                self.assertEqual(plan["templates"], ["architecture-runtime"])
                self.assertEqual(plan["format"], "png")

    def test_routing_avoids_conflicts_with_existing_diagrams(self):
        expected = [
            ("画普通技术架构图", ["architecture-tech"]),
            ("画运行时部署拓扑图", ["architecture-deploy"]),
            ("画方法调用时序图", ["sequence"]),
            ("画审批流程图", ["flow-layout"]),
            ("画订单状态迁移图", ["state-machine"]),
            ("画应用架构图，使用语义化组件图形", ["architecture-application"]),
        ]
        for req, templates in expected:
            with self.subTest(req=req):
                plan = intent.resolve(req)
                self.assertEqual(plan["templates"], templates)

    def test_theme_and_semantic_component_hints_resolve_independently(self):
        plan = intent.resolve("画应用架构图，采用公共语义化组件库和宽松白底风格")
        self.assertEqual(plan["templates"], ["architecture-application"])
        self.assertEqual(plan.get("theme"), "semantic-runtime")
        self.assertTrue(plan.get("semantic_components"))

    def test_runtime_template_scaffolds_and_exports_mermaid(self):
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "runtime.json"
            self.assertEqual(route.main(["scaffold", "runtime", "-o", str(draft)]), 0)
            self.assertTrue(draft.is_file())
            mmd = mermaid_output.convert(draft, None)
            self.assertIn("%% diagram-studio: architecture-runtime", mmd)
            self.assertIn("flowchart LR", mmd)

    def test_long_running_loop_without_ai_or_language_brand_renders(self):
        spec = {
            "type": "architecture-view",
            "view": "runtime",
            "perspective": "runtime",
            "theme": "semantic-runtime",
            "groups": [
                {"id": "g1", "label": "01  持续调度循环", "x": 24, "y": 112, "w": 980, "h": 210, "tone": "blue", "style": "panel"}
            ],
            "nodes": [
                {"id": "hdr", "role": "header", "label": "操作系统 ｜ 进程调度与上下文切换机制", "note": "", "x": 24, "y": 16, "w": 980, "h": 72, "tone": "blue", "strong": True, "filled": True, "keepPosition": True},
                {"id": "q", "component": "event-channel", "label": "就绪队列", "note": "按优先级维护可运行任务", "x": 56, "y": 176, "w": 220, "h": 88, "keepPosition": True},
                {"id": "sched", "component": "scheduler", "label": "核心调度循环", "note": "时间片轮转与抢占切换", "x": 388, "y": 172, "w": 240, "h": 96, "keepPosition": True},
                {"id": "cpu", "component": "pool", "label": "多核执行资源", "note": "保存并恢复寄存器现场", "x": 740, "y": 176, "w": 232, "h": 88, "keepPosition": True},
            ],
            "edges": [
                {"from": "q", "to": "sched", "style": "normal", "label": "选取任务", "points": [[276, 220], [388, 220]], "labelAt": [332, 204]},
                {"from": "sched", "to": "cpu", "style": "normal", "label": "分派执行", "points": [[628, 220], [740, 220]], "labelAt": [684, 204]},
                {"from": "cpu", "to": "q", "style": "return", "label": "时间片耗尽回队", "points": [[856, 264], [856, 298], [166, 298], [166, 264]], "labelAt": [511, 286], "keepBends": True},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "os-sched.json"
            out = Path(tmp) / "os-sched.png"
            src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(route.main(["--request", "画操作系统调度全局运行架构图", "render", str(src), "-o", str(out)]), 0)
            self.assertTrue(out.is_file())


class RuntimeScenarioTests(unittest.TestCase):
    def test_agent_only_when_the_subject_runs_an_agent(self):
        for request in ("画通用运行架构，Agent 运行架构保留之前确认的版本",
                        "不要 Agent 运行架构图，画订单运行时架构图",
                        "画监控 Agent 运行架构图", "画 Spring 启动与初始化运行架构图",
                        "画订单服务如何接收请求、写入订单并异步投递给履约服务"):
            with self.subTest(request=request):
                plan = intent.resolve(request)
                self.assertEqual(plan["templates"], ["architecture-runtime"])
                self.assertNotIn("variant", plan)
        for request in ("画 Agent 时序图和订单运行架构图", "画订单运行架构图，Agent 只是外部调用方"):
            self.assertNotIn("variant", intent.resolve(request))
        for request, family in [("画 Agent 技术架构图", "architecture-tech"),
                                ("参考 Agent 运行架构图配色，画订单时序图", "sequence"),
                                ("画智能体运行时部署拓扑图", "architecture-deploy")]:
            plan = intent.resolve(request)
            self.assertEqual(plan["templates"], [family])
            self.assertNotIn("variant", plan)

    def test_scaffold_agent_with_optional_startup(self):
        for request, startup in [("画 Agent 初始化与执行的运行架构图", True),
                                 ("画智能体的推理循环，工具调用结果回填", False),
                                 ("画 Agent 运行架构图，省略初始化", False),
                                 ("画 Agent 运行机制图，启动不用画", False),
                                 ("画 Agent 运行架构图，保留初始化与执行", True),
                                 ("画 Harness 全生命周期运行架构图", True),
                                 ("Draw an AI agent runtime architecture diagram without initialization", False)]:
            with self.subTest(request=request), tempfile.TemporaryDirectory() as tmp:
                draft = Path(tmp) / "agent.json"
                self.assertEqual(route.main(["--request", request, "scaffold", "-o", str(draft)]), 0)
                spec = json.loads(draft.read_text())
                draw.validate(spec)
                self.assertEqual("startup" in {g["id"] for g in spec["groups"]}, startup)
                self.assertEqual(spec["groups"][0]["y"], 24)
                links = {(e["from"], e["to"]) for e in spec["edges"]}
                self.assertTrue({("model", "engine"), ("engine", "tool"), ("tool", "engine"),
                                 ("state", "engine"), ("engine", "model")} <= links)
                self.assertIn("architecture-runtime", mermaid_output.convert(draft, None))

    def test_review_flags_isolated_nodes_and_excessive_contours(self):
        spec = json.loads(route.template_sources()["architecture-runtime-order"].read_text())
        spec["edges"] = [e for e in spec["edges"] if "retry" not in (e["from"], e["to"])]
        for node in spec["nodes"]:
            node.setdefault("component", "session")
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            report = draw.render_view(spec, "standard", work / "review.png", work)
            self.assertTrue(any("[CONTOURS]" in msg for msg in report["review"]))
            self.assertTrue(any("[RUNTIME_ISOLATED]" in msg and "定时重试" in msg for msg in report["review"]))

    def test_active_runtime_templates_and_compatibility(self):
        sources = route.template_sources()
        self.assertEqual({k for k in sources if k.startswith("architecture-runtime")},
                         {"architecture-runtime-order", "architecture-runtime-lifecycle",
                          "architecture-runtime-agent-resume"})
        for name, edition in route.DRAFT_EDITIONS.items():
            if not name.startswith("architecture-runtime"):
                continue
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / route.default_source(name, None).name
                self.assertEqual(route.main(["scaffold", name, "-o", str(path)]), 0)
                self.assertEqual(path.read_bytes(), sources[edition].read_bytes())
        order = draw.read_json(sources["architecture-runtime-order"])
        edges = {(e["from"], e["to"]) for e in order["edges"]}
        self.assertTrue({("relay", "retry"), ("retry", "db"), ("db", "relay"),
                         ("relay", "topic"), ("topic", "relay"), ("topic", "consumer"),
                         ("orders", "cache"), ("consumer", "shipdb")} <= edges)
        self.assertNotIn(("db", "retry"), edges)
        agent = draw.read_json(sources["architecture-runtime-agent-resume"])
        self.assertTrue({("listen", "request"), ("listen", "topic"), ("request", "context"),
                         ("topic", "context"), ("resume", "state"), ("state", "engine")}
                        <= {(e["from"], e["to"]) for e in agent["edges"]})

    def test_runtime_requires_meaningful_edges(self):
        source = route.template_sources()["architecture-runtime-order"]
        spec = json.loads(source.read_text())
        self.assertEqual({n["component"] for n in spec["nodes"] if "component" in n},
                         {"database", "cache", "message-queue"})
        self.assertNotIn("初始化", source.read_text())
        self.assertTrue({("relay", "retry"), ("retry", "db"), ("relay", "topic"), ("topic", "relay"),
                         ("topic", "consumer")} <= {(e["from"], e["to"]) for e in spec["edges"]})
        spec["edges"][0]["label"] = " "
        with self.assertRaisesRegex(ValueError, "RUNTIME_LABEL"):
            draw.validate(spec)
        spec["edges"] = []
        with self.assertRaisesRegex(ValueError, "RUNTIME_PATH"):
            draw.validate(spec)


if __name__ == "__main__":
    unittest.main()
