import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import route


class SemanticGeometryTests(unittest.TestCase):
    def test_contour_overuse_on_service_and_flow_is_review_only(self):
        import draw
        from browser_runtime import browser_job
        with tempfile.TemporaryDirectory() as tmp, browser_job():
            for name in ("service-interaction", "flow-layout"):
                data = draw.read_json(route.template_sources()[name])
                for node in data["nodes"]:
                    if node.get("shape", "box") == "box":
                        node["shape"] = "subprocess"
                with self.subTest(name=name):
                    report = draw.render_view(data, "standard", Path(tmp) / (name+".png"), Path(tmp))
                    self.assertTrue(any("[CONTOURS]" in note for note in report["review"]))

    def test_both_symbol_galleries_pass_all_geometry_gates(self):
        from browser_runtime import browser_job
        examples = Path(__file__).resolve().parents[1] / "assets/examples"
        with tempfile.TemporaryDirectory() as tmp, browser_job():
            for name in ("standard-symbols-gallery", "semantic-components-gallery"):
                gallery = examples / (name + ".json")
                for style, flags in (("standard", []), ("hand", []), ("standard", ["--monochrome"])):
                    with self.subTest(name=name, style=style, flags=flags):
                        out = Path(tmp) / f"{name}-{style}{'-mono' if flags else ''}.png"
                        self.assertEqual(route.main(["--style", style, "render", str(gallery), "-o", str(out), *flags]), 0)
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
                {"id": "n2", "shape": "box", "label": "输出", "x": 200, "y": 420, "w": 392, "h": 80, "tone": "blue"},
            ],
            "edges": [{"from": "n1", "to": "n2", "style": "normal", "label": "返回答复",
                       "points": [[396, 328], [396, 420]], "labelAt": [444, 374]}],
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
                {"from": "a", "to": "b", "style": "normal", "label": "传递结果", "labelAt": [330, 208], "points": [[150, 162], [150, 224], [510, 224], [510, 162]], "keepBends": True}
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
