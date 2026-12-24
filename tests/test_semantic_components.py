import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import draw
import route


class SemanticComponentsTests(unittest.TestCase):
    def test_registry_and_theme_load(self):
        registry = draw.semantic_registry()
        self.assertGreaterEqual(len(registry["contours"]), 18)
        for name in (
            "cloud", "docs", "tool", "folder", "db", "bubble",
            "port", "cards", "channel", "merge", "bar", "loop",
            "pool", "server", "container", "engine", "stream", "single",
        ):
            self.assertIn(name, registry["contours"])
        for comp in ("llm", "rag", "tool", "skill", "long-memory", "short-memory", "database", "execution-engine"):
            self.assertIn(comp, registry["components"])
        theme = draw.semantic_theme("semantic-runtime")
        self.assertEqual(theme["name"], "semantic-runtime")
        self.assertEqual(theme["paper"], "#FFFFFF")

    def test_unknown_component_falls_back_cleanly(self):
        spec = {
            "type": "architecture-view",
            "view": "runtime",
            "perspective": "runtime",
            "theme": "semantic-runtime",
            "groups": [],
            "nodes": [
                {"id": "a", "component": "quantum-entangler-v99", "label": "自定义组件", "note": "未知语义自动回退", "x": 40, "y": 40, "w": 240, "h": 72},
                {"id": "b", "component": "database", "label": "状态库", "note": "已注册语义", "x": 380, "y": 40, "w": 240, "h": 72},
            ],
            "edges": [
                {"from": "a", "to": "b", "style": "normal", "label": "写入", "points": [[280, 76], [380, 76]], "labelAt": [330, 64]}
            ],
        }
        draw.validate(spec)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "unknown.json"
            out = Path(tmp) / "unknown.png"
            src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(route.main(["render", str(src), "-o", str(out)]), 0)
            self.assertTrue(out.is_file())

    def test_invalid_contour_rejected_with_clear_error(self):
        spec = {
            "type": "architecture-view",
            "view": "application",
            "perspective": "application",
            "groups": [],
            "nodes": [
                {"id": "a", "contour": "nonexistent-shape", "label": "A", "note": "", "x": 40, "y": 40, "w": 200, "h": 64, "tone": "blue"},
                {"id": "b", "label": "B", "note": "", "x": 300, "y": 40, "w": 200, "h": 64, "tone": "blue"},
            ],
            "edges": [],
        }
        with self.assertRaisesRegex(ValueError, "INVALID_CONTOUR"):
            draw.validate(spec)

    def test_cross_diagram_reuse_and_custom_components(self):
        spec = {
            "type": "architecture-view",
            "view": "application",
            "perspective": "application",
            "components": {
                "rule-core": {"contour": "engine", "tone": "indigo"}
            },
            "groups": [],
            "nodes": [
                {"id": "gw", "component": "api-gateway", "label": "接入网关", "note": "统一鉴权", "x": 40, "y": 40, "w": 240, "h": 76},
                {"id": "rc", "component": "rule-core", "label": "自研规则引擎", "note": "局部扩展组件", "x": 360, "y": 40, "w": 260, "h": 76},
            ],
            "edges": [
                {"from": "gw", "to": "rc", "style": "normal", "label": "路由", "points": [[280, 78], [360, 78]], "labelAt": [320, 66]}
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "reuse.json"
            src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            for flags, suffix in (([], "std"), (["--style", "hand"], "hand"), (["--monochrome"], "mono")):
                out = Path(tmp) / f"reuse-{suffix}.png"
                cmd = [*flags, "render", str(src), "-o", str(out)] if "--style" in flags else ["render", str(src), "-o", str(out), *flags]
                self.assertEqual(route.main(cmd), 0)
                self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main()
