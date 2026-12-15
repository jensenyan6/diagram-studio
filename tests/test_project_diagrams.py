"""Regression checks for project diagram routing, naming, and semantics."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from document_delivery import project_rules
from draw import validate
from intent import resolve
from mermaid_output import check_source_kind, mermaid_kind
from project_views import calendar_spec, tree_items
from route import default_png, default_source, scaffold


def template(name):
    return json.loads((ROOT / "assets/templates/sources" / (name + ".json")).read_text(encoding="utf-8"))


class ProjectDiagramTests(unittest.TestCase):
    def test_resolve_suite_and_distinguish_gray_release_from_line_art(self):
        plan = resolve("订单履约上线WBS、甘特图按周和按日期各出一版、树形系统功能结构图和发布回滚泳道图")
        self.assertEqual(set(plan["templates"]), {"wbs", "gantt-week", "gantt-date", "functional-tree", "release-swimlane"})
        plan = resolve("画发布与回滚泳道图，标出 10% 灰度")
        self.assertEqual(plan["templates"], ["release-swimlane"])
        self.assertNotIn("monochrome", plan)
        self.assertEqual(resolve("画系统功能结构图")["templates"], ["architecture-functional"])

    def test_chinese_default_and_english_override_keep_source_and_image_stems(self):
        for name, stem in ((None, "工作分解结构"), ("order-fulfillment-wbs", "order-fulfillment-wbs")):
            relative = default_source("wbs", name)
            self.assertEqual(relative, Path("diagrams/sources") / (stem + ".json"))
            self.assertEqual(default_png(relative), Path("diagrams/png") / (stem + ".png"))
            with tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / relative
                scaffold("wbs", source, {"style": "standard"})
                self.assertEqual(json.loads(source.read_text(encoding="utf-8")), template("wbs"))
        with self.assertRaisesRegex(ValueError, "文件基名"):
            default_source("wbs", "../wrong")

    def test_gantt_preserves_dates_on_both_scales_and_validates_predecessors(self):
        week, daily = (calendar_spec(template("gantt-" + scale)) for scale in ("week", "date"))
        self.assertEqual(week["groups"], daily["groups"])
        self.assertEqual(week["milestones"], daily["milestones"])
        self.assertEqual([tick["offset"] for tick in week["ticks"]], [0, 7, 14, 21])
        self.assertEqual(len(daily["ticks"]), 28)
        task = daily["groups"][-1]["tasks"][1]
        self.assertEqual((task["offset"], task["duration"]), (23, 1))
        project_rules(daily, {"tasks": [{"id":"4.2","start":"2027-03-24","end":"2027-03-24"}]}, "gantt")
        task["start"] = "2027-03-22"
        with self.assertRaisesRegex(ValueError, "前置工作包结束后"):
            calendar_spec(daily)
        with self.assertRaisesRegex(ValueError, "期望 gantt-date"):
            check_source_kind(ROOT / "assets/templates/sources/gantt-week.json", None, "gantt-date")
        self.assertEqual(mermaid_kind("gantt\n dateFormat YYYY-MM-DD"), "gantt")

    def test_wbs_leaf_requires_deliverable_and_tree_contract_checks_parent(self):
        spec = template("wbs")
        nodes, edges = tree_items(spec)
        self.assertEqual(len(edges), len(nodes) - 1)
        self.assertEqual(len([node for node in nodes.values() if "deliverable" in node]), 10)
        del spec["root"]["children"][0]["children"][0]["deliverable"]
        with self.assertRaisesRegex(ValueError, "deliverable"):
            tree_items(spec)
        with self.assertRaisesRegex(ValueError, "归属关系"):
            project_rules(template("functional-tree"), {
                "nodes": ["warehouse-1"], "connections": [{"from":"carrier","to":"warehouse-1"}]
            }, "functional-tree")

    def test_release_swimlane_checks_lane_membership_and_rollback_exits(self):
        spec = template("release-swimlane")
        validate(spec)
        spec["nodes"][0]["lane"] = "ops"
        with self.assertRaisesRegex(ValueError, "指定泳道"):
            validate(spec)
        spec["nodes"][0]["lane"] = "release"
        for edge in spec["edges"]:
            if edge["style"] == "return":
                edge["style"] = "negative"
        with self.assertRaisesRegex(ValueError, "回滚连线"):
            validate(spec)
