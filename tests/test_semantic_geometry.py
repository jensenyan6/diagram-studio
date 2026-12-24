import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import route


class SemanticGeometryTests(unittest.TestCase):
    def test_gallery_passes_all_geometry_gates_in_standard_and_monochrome(self):
        gallery = Path(__file__).resolve().parents[1] / "assets/examples/semantic-components-gallery.json"
        with tempfile.TemporaryDirectory() as tmp:
            for flags, name in (([], "std.png"), (["--monochrome"], "mono.png")):
                out = Path(tmp) / name
                self.assertEqual(route.main(["render", str(gallery), "-o", str(out), *flags]), 0)
                self.assertTrue(out.is_file())

    def test_header_brands_and_missing_brand_graceful_fallback(self):
        spec = {
            "type": "architecture-view",
            "view": "runtime",
            "perspective": "runtime",
            "theme": "semantic-runtime",
            "groups": [],
            "nodes": [
                {"id": "h1", "role": "header", "brands": ["unknown-lang-xyz"], "label": "未知技术栈 ｜ 纯文字标题回退测试", "note": "", "x": 24, "y": 16, "w": 760, "h": 72, "tone": "blue", "strong": True, "filled": True, "keepPosition": True},
                {"id": "h2", "role": "header", "brands": ["fastapi", "python"], "label": "FastAPI ｜ 双图标标题测试", "note": "", "x": 24, "y": 112, "w": 760, "h": 72, "tone": "blue", "strong": True, "filled": True, "keepPosition": True},
                {"id": "n1", "component": "llm", "label": "LLM · 大语言模型", "note": "验证云朵轮廓与白字对比度", "x": 200, "y": 216, "w": 392, "h": 112, "keepPosition": True},
            ],
            "edges": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "headers.json"
            out = Path(tmp) / "headers.png"
            src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(route.main(["render", str(src), "-o", str(out)]), 0)
            self.assertTrue(out.is_file())

    def test_edge_overlapping_group_border_is_rejected(self):
        spec = {
            "type": "architecture-view",
            "view": "runtime",
            "perspective": "runtime",
            "theme": "semantic-runtime",
            "groups": [
                {"id": "g1", "label": "01  运行区", "x": 24, "y": 24, "w": 640, "h": 200, "tone": "blue", "style": "panel"}
            ],
            "nodes": [
                {"id": "a", "shape": "box", "filled": True, "label": "步骤 A", "note": "", "x": 60, "y": 90, "w": 180, "h": 72, "tone": "blue", "keepPosition": True},
                {"id": "b", "shape": "box", "filled": True, "label": "步骤 B", "note": "", "x": 420, "y": 90, "w": 180, "h": 72, "tone": "blue", "keepPosition": True},
            ],
            "edges": [
                # Deliberately run the horizontal segment right along the bottom border y=224 of group g1.
                {"from": "a", "to": "b", "style": "normal", "points": [[150, 162], [150, 224], [510, 224], [510, 162]], "keepBends": True}
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "overlap-border.json"
            out = Path(tmp) / "overlap-border.png"
            src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            self.assertNotEqual(route.main(["render", str(src), "-o", str(out)]), 0)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
