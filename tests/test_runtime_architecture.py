import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import intent
import mermaid_output
import route


class RuntimeArchitectureTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
