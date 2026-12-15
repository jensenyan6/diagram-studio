"""Layout and graph semantics must agree for both approved and novel topologies."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import draw
from logical_layout import arrange
from mermaid_output import graph
from route import select_variant
from semantics import check_graph


def load(name):
    return json.loads((ROOT / "assets/templates/sources" / (name + ".json")).read_text())


def fan(join=False):
    peers = ["a", "b", "c"]
    return {
        "type": "flow-view", "perspective": "business",
        "layout": {"rows": [peers, [None, "hub"]] if join else [[None, "hub"], peers]},
        "nodes": [{"id":k, "label":name} for k,name in zip(
            peers + ["hub"], ["确认库存", "核实收货人及收件地址", "校验折扣", "汇总"])],
        "entrypoints": peers if join else ["hub"], "terminals": ["hub"] if join else peers,
        "edges": [{"from":k if join else "hub", "to":"hub" if join else k,
                   "bundle":"checks", "event":"verify"} for k in peers],
    }


class LayoutTests(unittest.TestCase):
    def test_editable_visual_validation(self):
        for visual in ({"titleSize": 0}, {"nodeColors": {"blue": ["#FFFF00", "bad", "#030405"]}},
                       {"lineWidth": 9}, {"minWidth": 9000}, {"centerGroups": 1},
                       {"headerColors": {"blue": "none"}}, {"branchColors": []}):
            with self.subTest(visual=visual), self.assertRaisesRegex(ValueError, "visual"):
                draw.validate(dict(load("service-interaction"), visual=visual))

    def test_editable_visual_shared_by_standard_and_hand(self):
        try:
            draw.find_browser()
        except ValueError as exc:
            self.skipTest(str(exc))
        source = load("service-interaction")
        source["nodes"][0]["label"] = "移动端"
        source["visual"]["minWidth"] = 1300
        draw.validate(source)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for mode in ("standard", "hand"):
                report = draw.render_view(source, mode, root / f"{mode}.png", root)
                self.assertEqual(report["canvas"][0], 1300)

    def test_source_discovery_ignores_previews_and_rejects_duplicate_ids(self):
        import route
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("standard", "hand", "sources"):
                (root / folder).mkdir()
                (root / folder / "example.json").touch()
            with patch.object(route, "TEMPLATES", root):
                self.assertEqual(route.template_sources(), {"example": root / "sources/example.json"})
                (root / "sources/example.mmd").touch()
                with self.assertRaisesRegex(ValueError, "模板 ID 重复"):
                    route.template_sources()

    def test_refresh_protects_approved_artwork(self):
        import previews
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key = "standard/example.png"
            png = root / key
            png.parent.mkdir()
            source = root / "example.json"
            png.write_bytes(b"reviewed")
            source.write_text("{}")
            previous = {"images": {key: {"approved": True,
                        "png_sha256": previews.sha(png), "source_sha256": previews.sha(source)}}}
            with patch.object(previews, "TEMPLATES", root), patch.object(
                    previews, "preview_inputs", return_value=[(source, "standard", key)]):
                self.assertEqual(previews.selected_previews(previous), {key: png})
                png.write_bytes(b"unexpected")
                with self.assertRaisesRegex(ValueError, "确认稿缺失或被修改"):
                    previews.selected_previews(previous)
                source.write_text('{"changed": true}')
                with self.assertRaisesRegex(ValueError, "图源已变化"):
                    previews.selected_previews(previous)
                imports = root / "approved"
                imports.mkdir()
                (imports / png.name).write_bytes(b"replacement")
                self.assertEqual(previews.selected_previews(previous, imports),
                                 {key: imports / png.name})
                legacy = imports / "example.standard.png"
                (imports / png.name).rename(legacy)
                self.assertEqual(previews.selected_previews(previous, imports), {key: legacy})
                (imports / "example.hand.png").touch()
                with self.assertRaisesRegex(ValueError, "确认稿目录"):
                    previews.selected_previews(previous, imports)

    def test_deployment_palette_separates_zones_from_subnets(self):
        source = load("architecture-deploy")
        mmd = graph(source)
        for role, fill, stroke in [
            ("G1", "#F0F6FF", "#6D96C5"), ("G2", "#F6F9FC", "#7794AF"),
            ("G3", "#FFFFFF", "#7697BE"), ("G4", "#FFFFFF", "#7697BE"),
            ("G5", "#EAF3FF", "#C5DAF2"), ("G6", "#E9F7F2", "#BBDECF"),
            ("G7", "#EAF3FF", "#C5DAF2"), ("G8", "#E9F7F2", "#BBDECF"),
            ("N2", "#205799", "#205799"), ("N3", "#FFFFFF", "#729ED5"),
            ("N4", "#FFFFFF", "#64A990"),
        ]:
            self.assertIn(f"style {role} fill:{fill},stroke:{stroke},", mmd)

    def test_canvas_border_is_explicit(self):
        from intent import resolve
        for request in ["画时序图", "画包含系统边界的用例图", "画无边框的时序图", "去掉最外层装饰边框"]:
            self.assertFalse(resolve(request).get("border"))
        mixed = resolve("时序图有边框，流程图无边框")["diagrams"]
        self.assertEqual([d.get("border", False) for d in mixed], [True, False])
        self.assertTrue(resolve("画有边框的时序图").get("border"))
        self.assertFalse(resolve("画有边框的时序图", border=False).get("border"))

    def test_border_preserves_ink_and_adds_only_outer_margin(self):
        from struct import unpack
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("需要浏览器")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sizes = []
            for border in (False, True):
                target = root / f"{border}.png"
                report = draw.render_view(load("system-context"), "standard", target, root, border=border)
                self.assertEqual(report["edges"], 3)
                sizes.append(unpack(">II", target.read_bytes()[16:24]))
            self.assertEqual([b-a for a,b in zip(*sizes)], [72,72])

    def test_reversible_star(self):
        for join in (True, False):
            source = fan(join)
            before = deepcopy(source)
            layout = arrange(source)
            draw.validate(layout)
            self.assertEqual(before, source)
            self.assertEqual(len(layout["edges"]), 3)
            for edge, expected in zip(layout["edges"], source["edges"]):
                self.assertEqual({k:edge[k] for k in expected}, expected)
            self.assertEqual(1, len({tuple(e["points"][-2 if join else 1]) for e in layout["edges"]}))
            self.assertEqual(3, graph(layout).count("-->"))

    def test_split_and_join_png(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("需要浏览器")
        for join in (True, False):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                report = draw.render_view(fan(join), "standard", root / "fan.png", root)
                self.assertEqual(report["merges"][0]["edges"], [1, 2, 3])
                self.assertEqual(report["edges"], 3)

    def test_independent_relations_do_not_merge(self):
        for key in ("style","protocol","condition","event","topic","transaction","securityBoundary",
                    "messageType","causality","direction","outcome","relation","from"):
            with self.subTest(field=key):
                source = fan()
                source["edges"][1][key] = "a" if key == "from" else "different"
                with self.assertRaisesRegex(ValueError, "UNSAFE_BUNDLE"):
                    check_graph(source)

    def test_variant_is_scoped_to_intent(self):
        self.assertEqual(select_variant("service-interaction","复杂交互，多个中间件"),"service-interaction-complex")
        self.assertEqual(select_variant("sequence","多服务调用的时序图"),"sequence")
        self.assertEqual(select_variant("incident-timeline","按事件顺序"),"incident-timeline-order")
        self.assertEqual(select_variant("business-interaction","跨组织履约"),"business-interaction-fulfillment")
        self.assertEqual(select_variant("business-interaction","不要采购协调"),"business-interaction")

    def test_layout_controls_and_roles(self):
        for mode in ("auto","horizontal","vertical"):
            draw.validate(dict(load("functional-tree"),orientation=mode))
        with self.assertRaisesRegex(ValueError,"spacing"):
            draw.validate(dict(load("incident-timeline"),spacing="approx"))
        for style in ("include","extend","generalization"):
            diagram = load("use-case")
            nodes = {n["id"]: n for n in diagram["nodes"]}
            start, end = nodes["submit"], nodes["track"]
            x = start["x"] + start["w"] // 2
            bottom, top = start["y"] + start["h"], end["y"]
            edge = {"from":"submit","to":"track","points":[[x,bottom],[x,top]],
                    "style":style,"label":"«"+style+"»","labelAt":[x+46,(bottom+top)//2]}
            diagram["edges"].append(edge)
            draw.validate(diagram)
            edge.update(diagram["edges"][0])
            edge["style"] = style
            with self.assertRaisesRegex(ValueError, "同类"):
                draw.validate(diagram)

    def test_isolated_actor(self):
        diagram = load("business-interaction")
        diagram["nodes"].append(dict(diagram["nodes"][0],id="unconnected"))
        with self.assertRaisesRegex(ValueError, "ISOLATED_ACTOR"):
            check_graph(diagram)
