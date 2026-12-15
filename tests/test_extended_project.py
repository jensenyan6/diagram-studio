"""Regression checks for the second set of structured project diagrams."""

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from document_delivery import project_rules
from extended_project import KINDS, prepare_extended
from intent import resolve
from mermaid_output import mermaid_kind
from route import default_source


def template(name):
    return json.loads((ROOT / "assets/templates/sources" / f"{name}.json").read_text(encoding="utf-8"))


class ExtendedProjectTests(unittest.TestCase):
    def test_all_confirmed_kinds_resolve_and_have_chinese_scaffold_names(self):
        request = ("用户故事地图、故障事件时间线、左右展开思维导图、任务依赖网络图、"
                   "回传通道迁移与下线图、技术预研路线图以及三栏研究设计框架图")
        self.assertEqual(set(resolve(request)["templates"]), KINDS)
        for kind in KINDS:
            with self.subTest(kind=kind):
                self.assertRegex(default_source(kind, None).stem, "[一-龥]")
                self.assertTrue(prepare_extended(template(kind))[1])
        self.assertEqual(mermaid_kind("mindmap\n  root((上线))"), "mind-map")
        self.assertEqual(mermaid_kind("timeline\n  10 时 00 分 : 上线"), "incident-timeline")
        self.assertEqual(mermaid_kind("%% diagram-studio: research-framework\nflowchart TB\nA-->B"),
                         "research-framework")

    def test_network_uses_the_same_dependencies_as_the_gantt(self):
        gantt = template("gantt-date")
        network = template("dependency-network")
        tasks = {t["id"]: t for group in gantt["groups"] for t in group["tasks"]}
        _, nodes, edges = prepare_extended(network)
        self.assertEqual(nodes.keys(), tasks.keys())
        self.assertEqual({(edge["from"],edge["to"]) for edge in edges},
                         {(parent,key) for key,task in tasks.items() for parent in task.get("after",[])})
        network["groups"][0]["tasks"][0]["after"] = ["4.3"]
        with self.assertRaisesRegex(ValueError, "成环"):
            prepare_extended(network)

    def test_timeline_compares_actual_instants_and_checks_source_time(self):
        spec = template("incident-timeline")
        spec["events"][0]["at"] = "2027-03-24T02:00:00Z"
        normalized, _, _ = prepare_extended(spec)
        self.assertEqual(normalized["events"][1]["clock"], "02:03")
        self.assertEqual(normalized["events"][1]["offset"], 180)
        project_rules(spec, {"events":[{"id":"alert","at":"2027-03-24T10:12:00+08:00"}]}, "incident-timeline")
        with self.assertRaisesRegex(ValueError, "事件时间与约定不符"):
            project_rules(spec, {"events":[{"id":"alert","at":"2027-03-24T10:11:00+08:00"}]}, "incident-timeline")
        spec["events"][0]["at"] = "2027-03-24T10:13:00+08:00"
        with self.assertRaisesRegex(ValueError, "发生时间排序"):
            prepare_extended(spec)

    def test_migration_requires_coverage_and_story_cards_keep_their_ownership(self):
        migration = template("migration-cutover")
        del migration["rows"][-1]["cells"]["retire"]
        with self.assertRaisesRegex(ValueError, "对应条件和处置"):
            prepare_extended(migration)
        story = template("story-map")
        first, later = story["rows"][:2]
        activity = story["columns"][0]["id"]
        card = first["cells"][activity][0]["id"]
        project_rules(story, {"nodes": [card], "connections": [
            {"from": first["id"], "to": card}, {"from": activity, "to": card}
        ]}, "story-map")
        with self.assertRaisesRegex(ValueError, "连线"):
            project_rules(story, {"nodes": [card], "connections": [
                {"from": later["id"], "to": card}
            ]}, "story-map")

    def test_research_methods_and_tracks_remain_independent(self):
        framework = template("research-framework")
        project_rules(framework, {"nodes":["validation-method","validation-content"],
            "connections":[{"from":"validation-content","to":"validation-method"}]}, "research-framework")
        framework["phases"][0]["content"]["timeline"].reverse()
        with self.assertRaisesRegex(ValueError, "时间点须按先后排序"):
            prepare_extended(framework)
        roadmap = template("research-roadmap")
        first_track, second_track = roadmap["tracks"][:2]
        other_goal = second_track["goal"]["id"]
        with self.assertRaisesRegex(ValueError, "连线"):
            project_rules(roadmap, {"nodes": [other_goal], "connections": [
                {"from": first_track["issue"]["id"], "to": other_goal}
            ]}, "research-roadmap")
        roadmap["integration"] = []
        with self.assertRaisesRegex(ValueError, "integration 需要对象"):
            prepare_extended(roadmap)
