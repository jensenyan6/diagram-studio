"""Keep resource symbols tied to their business meaning across output modes."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import draw
from intent import resolve
from mermaid_output import graph
from route import select_variant


def load(name):
    return json.loads((ROOT / "assets/templates/sources" / (name + ".json")).read_text(encoding="utf-8"))


class ComponentTemplateTests(unittest.TestCase):
    def test_resources_do_not_override_explicit_views(self):
        for request, family, variant in [
            ("售后知识助手检索知识库，再调用模型", "service-interaction", "service-interaction-knowledge"),
            ("客服助手调用模型并检索条款", "service-interaction", "service-interaction-knowledge"),
            ("画售后知识助手的系统交互图", "service-interaction", "service-interaction-knowledge"),
            ("参考知识助手配色，画系统交互图", "service-interaction", "service-interaction"),
            ("画订单服务通过 RocketMQ 发布事件的交互图", "service-interaction", "service-interaction"),
            ("画交互架构图，使用 RocketMQ", "service-interaction", "service-interaction"),
            ("画售后知识助手的时序图", "sequence", "sequence"),
            ("画含 RocketMQ 的业务交互图", "business-interaction", "business-interaction"),
            ("画 Agent 运行架构图，检索知识库并调用模型", "architecture-runtime", "architecture-runtime-agent"),
        ]:
            with self.subTest(request=request):
                plan = resolve(request)
                self.assertEqual(plan["templates"], [family])
                self.assertEqual(select_variant(family, request, plan), variant)

    def test_brokers_and_subscribers(self):
        for name in ("architecture-tech", "service-interaction", "service-interaction-complex"):
            spec = load(name)
            channels = [n for n in spec["nodes"] if n.get("shape") == "queue"]
            self.assertTrue(channels)
            for channel in channels:
                self.assertIn("RocketMQ", (channel["label"], channel.get("note")))
            self.assertNotRegex(graph(spec), "RabbitMQ|交换机")
        edges = load("service-interaction-complex")["edges"]
        self.assertEqual({(e["from"], e["to"]) for e in edges if e["from"] in ("cmd", "evt")},
                         {("cmd", "ship"), ("evt", "order"), ("evt", "after")})

    def test_distinct_resources_and_actions(self):
        for name, shape, labels in [
            ("flow-layout", "subprocess", {"寄回商品并验收", "执行并核对退款"}),
            ("release-swimlane", "subprocess", {"灰度验证", "全量验证"}),
            ("architecture-data", "folder", {"数据目录"}),
            ("architecture-deploy", "store", {"PostgreSQL 主节点", "PostgreSQL 备节点"}),
            ("change-impact", "document", {"对账报表"}),
            ("business-interaction-returns", "actor", {"买家"}),
            ("system-context", "actor", {"客户"}),
            ("use-case", "actor", {"客户", "客服"}),
        ]:
            with self.subTest(name=name):
                spec = load(name)
                self.assertEqual({n["label"] for n in spec["nodes"] if n.get("shape") == shape}, labels)
                if shape == "subprocess":
                    self.assertEqual(graph(spec).count('[["'), len(labels))
        spec = load("service-interaction-knowledge")
        self.assertEqual({n["id"]: n["contour"] for n in spec["nodes"] if "contour" in n},
                         {"cloud": "cloud", "docs": "docs", "rules": "folder"})

    def test_actor_scale_and_caption_collisions(self):
        spec = load("system-context")
        for index, scale in [(0, True), (0, 0), (0, 2), (1, 1)]:
            bad = load("system-context")
            bad["nodes"][index]["actorScale"] = scale
            with self.assertRaisesRegex(ValueError, "actorScale"):
                draw.validate(bad)
        spec["nodes"][0]["note"] = "提交售后请求" * 8
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "unsafe.png"
            with self.assertRaisesRegex(ValueError, "ACTOR_CAPTION"):
                draw.render_view(spec, "standard", out, Path(tmp))
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
