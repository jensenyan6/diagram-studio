from html.parser import HTMLParser
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from draw import browser_run, find_browser


class SvgTags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class SequenceStyleTests(unittest.TestCase):
    def assert_message_label_gap(self, gap):
        # The renderer targets 4 px. The final glyph bounds depend on the
        # browser and installed fonts, so verify a readable, close gap.
        self.assertGreater(gap, 2)
        self.assertLessEqual(gap, 6.5)

    def sequence_tags(self, source):
        try:
            browser = find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        path = ROOT / "assets/renderers/standard/scripts/render.py"
        spec = importlib.util.spec_from_file_location("standard_renderer", path)
        renderer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(renderer)
        bundle = (ROOT / "assets/mermaid.min.js").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            page = folder / "sequence.html"
            html = renderer.build_page([{"body": source}], bundle, 1500, renderer.diagram_opts(source))
            measure_labels = """<script>
new MutationObserver(() => {
  if (document.documentElement.dataset.ready !== "1") return;
  for (const label of document.querySelectorAll("text.messageText")) {
    const box = label.getBBox();
    label.dataset.testLeft = box.x;
    label.dataset.testBottom = box.y + box.height;
  }
  for (const arrow of document.querySelectorAll("path[class^='messageLine']")) {
    arrow.dataset.testTop = arrow.getBBox().y;
  }
}).observe(document.documentElement, {attributes: true, attributeFilter: ["data-ready"]});
</script>"""
            body, closing, rest = html.rpartition("</body>")
            page.write_text(body + measure_labels + closing + rest, encoding="utf-8")
            dom = browser_run(browser, page, folder / "chrome", "--window-size=1500,1200", "--dump-dom")
        self.assertTrue('data-ready="1"' in dom, "时序图 SVG 未渲染完成")
        parser = SvgTags()
        parser.feed(dom)
        return parser.tags

    def test_png_renderer_aligns_arrow_tips_and_protects_labels(self):
        source = (ROOT / "assets/templates/sources/sequence.mmd").read_text(encoding="utf-8")
        tags = self.sequence_tags(source)
        lines = {attrs.get("id"): attrs for tag, attrs in tags if tag == "line" and "id" in attrs}
        lifeline = lines["actor0"]
        self.assertIn("stroke: rgb(0, 0, 0)", lifeline["style"])
        self.assertIn("stroke-dasharray: 4, 4", lifeline["style"])
        self.assertIn("phase-lifelines", lifeline["mask"])
        self.assertNotIn("stroke-dasharray", lines["actor-man-arms0"].get("style", ""))
        messages = [a for tag, a in tags if tag == "line" and a.get("class", "").startswith("messageLine")]
        self.assertEqual(len(messages), 4)
        self.assertTrue(all("stroke: rgb(0, 0, 0)" in a["style"] for a in messages))
        self.assertTrue(all("stroke-width: 1px" in a["style"] for a in messages))
        marker = next(a for tag, a in tags if tag == "marker" and a.get("id") == "arrowhead")
        self.assertEqual(marker["refx"], "10")
        head = next(a for tag, a in tags if tag == "path" and a.get("d", "").startswith("M 0 2.5 H"))
        self.assertIn(f'L {marker["refx"]} {marker["refy"]}', head["d"])
        self.assertIn("stroke: none", head["style"])
        bars = [a for tag, a in tags if tag == "rect" and a.get("class") == "activation0"
                and "display: none" not in a.get("style", "")]
        endpoints = {float(bar["x"]): [] for bar in bars}
        for line in messages:
            self.assertEqual(float(line["y1"]), float(line["y2"]))
            to_right = float(line["x2"]) > float(line["x1"])
            for endpoint in ("1", "2"):
                with self.subTest(endpoint=endpoint, line=line):
                    x, y = (float(line[key + endpoint]) for key in ("x", "y"))
                    use_right = to_right == (endpoint == "1")
                    matches = [bar for bar in bars
                               if x == float(bar["x"]) + (float(bar["width"]) if use_right else 0)
                               and float(bar["y"]) <= y <= float(bar["y"]) + float(bar["height"])]
                    self.assertEqual(len(matches), 1)
                    endpoints[float(matches[0]["x"])].append(y)
        for bar in bars:
            ys = endpoints[float(bar["x"])]
            self.assertEqual(min(ys), float(bar["y"]))
            self.assertEqual(max(ys), float(bar["y"]) + float(bar["height"]))
        self.assertIn("stroke-dasharray", messages[-1]["style"])
        note = next(a for tag, a in tags if tag == "rect" and a.get("class") == "note")
        self.assertLessEqual(float(note["height"]), 27)
        labels = [a for tag, a in tags if tag == "text" and a.get("class") in ("noteText", "messageText")]
        self.assertEqual(len(labels), 5)
        self.assertTrue(all(a.get("data-sequence-halo") == "true" for a in labels))
        for message, label in zip(messages, (a for a in labels if a["class"] == "messageText"), strict=True):
            gap = float(message["y1"]) - float(label["data-test-bottom"])
            self.assert_message_label_gap(gap)

    def test_fragment_labels_are_drawn_above_activation_bars(self):
        source = """sequenceDiagram
    participant A
    participant B
    activate A
    A ->> B: 保存
    activate B
    alt 版本冲突
        B -->> A: 返回冲突
    else 成功
        B -->> A: 返回结果
    end
    deactivate B
    deactivate A
"""
        tags = self.sequence_tags(source)
        bars = [i for i, (tag, a) in enumerate(tags) if tag == "rect" and a.get("class") == "activation0"
                and "fill: rgb(201, 220, 239)" in a.get("style", "")]
        self.assertEqual(len(bars), 2)
        tag_position, tag_style = next((i, a["style"]) for i, (tag, a) in enumerate(tags)
                                       if tag == "polygon" and a.get("class") == "labelBox")
        self.assertGreater(tag_position, max(bars))
        self.assertIn("fill: rgb(238, 232, 248)", tag_style)
        labels = [(i, a) for i, (tag, a) in enumerate(tags)
                  if tag == "text" and a.get("class") in ("labelText", "loopText")]
        self.assertEqual(len(labels), 3)
        self.assertTrue(all(i > tag_position and a.get("data-sequence-halo") == "true" for i, a in labels))

    def test_wrapped_self_call_label_clears_the_activation_bar(self):
        source = """%%{init: {"sequence":{"wrap":true,"width":155}}}%%
sequenceDiagram
    participant A as Manager
    participant B as Go Task 控制面
    A ->> B: 提交取消理由
    B ->> B: 先封主任务，再同步子节点，最后记录处理结果
    B -->> A: 返回取消回执
"""
        tags = self.sequence_tags(source)
        loop = next(a for tag, a in tags if tag == "path" and a.get("class") == "messageLine0")
        rail = next(float(a["x1"]) for tag, a in tags if tag == "line" and a.get("id") == "actor1")
        labels = [a for tag, a in tags if tag == "text" and a.get("class") == "messageText"]
        shifted = [a for a in labels if a.get("text-anchor") == "start" and float(a["x"]) >= rail + 12]
        self.assertGreaterEqual(len(shifted), 2)
        self.assertTrue(all(a["x"] == shifted[0]["x"] for a in shifted))
        self.assertEqual(len(labels) - len(shifted), 2)
        bars = [a for tag, a in tags if tag == "rect" and a.get("class") == "activation0"
                and "display: none" not in a.get("style", "")
                and float(a["x"]) <= rail <= float(a["x"]) + float(a["width"])]
        self.assertTrue(bars)
        bar_right = max(float(a["x"]) + float(a["width"]) for a in bars)
        for label in shifted:
            self.assertGreater(float(label["data-test-left"]), bar_right)
        gap = float(loop["data-test-top"]) - max(float(a["data-test-bottom"]) for a in shifted)
        self.assert_message_label_gap(gap)
