"""Component rules apply to authored diagrams, including those without a template."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import draw
from document_delivery import graph_rules
from logical_layout import arrange
from mermaid_output import graph
from semantics import check_rendered_symbols, node_symbol, semantic_registry


# Human-facing captions are independent of aliases and must survive resizing.
GALLERY_NOTES = {
    "cloud": "模型推理、云端智能或外部托管能力",
    "docs": "文档库、知识检索与证据集合",
    "tool": "可插拔工具、插件与扩展执行能力",
    "folder": "技能库、规程目录与配置资源集",
    "db": "数据库、长期记忆与持久化存储",
    "bubble": "短期记忆、会话状态与消息上下文",
    "engine": "核心执行、规则、查询或编排引擎",
    "loop": "事件循环、周期调度与主控循环",
    "pool": "线程池、连接池与工作协程池",
    "server": "应用服务器、主机实例与 Broker",
    "container": "IoC 容器、运行沙箱与 Pod 环境",
    "stream": "流式输出、增量推送与连续事件流",
    "port": "API 网关、协议适配器与边界端口",
    "channel": "消息队列、事件通道与数据管道",
    "cards": "检查点、多版本快照与恢复点",
    "merge": "多路结果归并、汇总与状态聚合",
    "bar": "同步屏障、事务边界与阶段门禁",
    "single": "统一入口、单次响应或终态输出",
}


def example(**props):
    return {"type": "architecture-view", "view": "application", "perspective": "application",
            "layout": {"rows": [["a", "b"]]},
            "nodes": [{"id": "a", "label": "订单", **props}, {"id": "b", "label": "订单服务"}],
            "edges": []}


class ComponentLibraryTests(unittest.TestCase):
    def test_visual_reference_covers_every_registered_component(self):
        registry = semantic_registry()
        docs = (ROOT / "references/semantic-components.md").read_text(encoding="utf-8")
        for key, value in registry["components"].items():
            with self.subTest(component=key):
                node = arrange(example(component=key))["nodes"][0]
                self.assertEqual(node_symbol(node), node_symbol(value))
                self.assertEqual(node["tone"], value["tone"])
                self.assertIn("`" + key + "`", docs)
        for name in ("semantic-components-gallery", "standard-symbols-gallery"):
            gallery = ROOT / "assets/examples" / (name + ".json")
            self.assertIn("../assets/examples/" + gallery.with_suffix(".png").name, docs)
            self.assertTrue(gallery.with_suffix(".png").is_file())
            data = draw.read_json(gallery)
            nodes = arrange(data)["nodes"]
            if name.startswith("semantic"):
                headers = [n for n in nodes if n.get("role") == "header"]
                self.assertEqual(len(headers), 1)
                self.assertIn("组件图形库", headers[0]["label"])
                symbols = [n for n in nodes if n.get("role") != "header"]
                self.assertTrue(all("contour" not in n for n in data["nodes"]))
                self.assertCountEqual([n["contour"] for n in symbols], registry["contours"].keys())
                for n in symbols:
                    with self.subTest(symbol=n["contour"]):
                        title, aliases = n["label"].split("（")
                        self.assertTrue(title.startswith(n["contour"] + " · "))
                        self.assertRegex(title, r"[\u4e00-\u9fff]")
                        self.assertTrue(aliases.endswith("）"))
                        keys = aliases[:-1].split("/")
                        self.assertIn(n["component"], keys)
                        for key in keys:
                            self.assertEqual(registry["components"][key]["contour"], n["contour"])
                        # The second line explains usage, even when the identifier is long.
                        self.assertRegex(n["note"], r"[\u4e00-\u9fff]")
                        self.assertNotIn(n["note"], title)
                        self.assertEqual(n["note"], GALLERY_NOTES[n["contour"]])
            else:
                self.assertEqual({node_symbol(n) for n in nodes}, set(draw.SHAPES) | {"object-storage"})

    def test_wrong_symbol_rejected_before_both_exports(self):
        for props in [{"component": "database", "shape": "queue"},
                      {"component": "message-queue", "contour": "db"},
                      {"shape": "store", "contour": "tool"},
                      {"component": "approval", "shape": "box"},
                      {"shape": "queue", "storageKind": "object"}]:
            for check in (draw.validate, graph):
                with self.subTest(props=props, check=check.__name__), self.assertRaisesRegex(ValueError, "COMPONENT_SHAPE"):
                    check(example(**props))
        for component, shape in (("cache", "store"), ("message-queue", "queue")):
            spec = example(component=component, shape=shape)
            draw.validate(spec)
            self.assertEqual(node_symbol(arrange(spec)["nodes"][0]), shape)

    def test_approval_is_a_real_decision_in_both_exports(self):
        spec = example(component="approval")
        spec.update(type="flow-view", view="flow-layout", entrypoints=["a"], terminals=["b"],
                    edges=[{"from": "a", "to": "b", "style": "normal", "label": "同意"}])
        for check in (draw.validate, graph):
            with self.subTest(check=check.__name__), self.assertRaisesRegex(ValueError, "判定"):
                check(spec)

    def test_custom_symbols_in_mermaid_and_delivery(self):
        spec = example(component="order-ledger")
        spec["components"] = {"order-ledger": {"contour": "db", "tone": "sage"}}
        self.assertIn('N1[("订单")]', graph(spec))
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "source.json"
            src.write_text(json.dumps(spec), encoding="utf-8")
            contract = {"nodes": ["a", "b"], "symbols": {"a": "db"}, "tones": {"a": "sage"}}
            graph_rules(src, contract, "application")
            contract["symbols"]["a"] = "queue"
            with self.assertRaisesRegex(ValueError, "REQUIRED_SYMBOL"):
                graph_rules(src, contract, "application")

    def test_rendered_symbol_mismatch_is_not_silently_accepted(self):
        spec = arrange(example(component="database"))
        spec["_semanticRegistry"] = semantic_registry()
        for rendered in ({"a": "box", "b": "box"}, {"b": "box"}):
            with self.assertRaisesRegex(ValueError, "RENDERED_SYMBOL"):
                check_rendered_symbols(spec, {"symbols": rendered})

    def test_resource_names_and_actions_in_a_fresh_drawing(self):
        spec = example()
        spec["nodes"][0]["label"] = "Redis"
        spec["nodes"][1]["label"] = "写入数据库"
        spec["nodes"].append({"id": "c", "label": "归档", "component": "unknown-resource"})
        spec["layout"]["rows"][0].append("c")
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            report = draw.render_view(spec, "standard", work / "diagram.png", work)
            self.assertEqual(report["symbols"], dict(a="box", b="box", c="box"))
            warnings = "\n".join(report["review"])
            self.assertIn("[RESOURCE_SYMBOL] a", warnings)
            self.assertNotIn("[RESOURCE_SYMBOL] b", warnings)
            self.assertIn("[UNKNOWN_COMPONENT] c", warnings)


if __name__ == "__main__":
    unittest.main()
