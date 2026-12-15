"""Regression checks independent of browser and model availability."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import draw
from document_delivery import flow_contract, sequence_rules, graph_rules, project_rules
from entity_relationship import check_er
from intent import resolve
from logical_layout import arrange
from mermaid_output import graph, state_graph, mermaid_kind, check_source_kind
from semantics import check_graph, fact_match

T = ROOT / "assets/templates/sources"


def template(name):
    return draw.read_json(T / (name + ".json"))


class QualityTests(unittest.TestCase):
    def test_gold_routes(self):
        with (ROOT / "tests/evals/cases.tsv").open(encoding="utf8") as handle:
            for case in csv.DictReader(handle, delimiter="\t"):
                with self.subTest(request=case["request"]):
                    plan = resolve(case["request"])
                    self.assertTrue(all(case.values()))
                    self.assertEqual(plan["templates"], [] if case["templates"] == "-" else case["templates"].split(","))
                    if case["delivery"] == "Mermaid":
                        self.assertEqual(plan["format"], "mermaid")

    def test_bad_shapes_and_fanout(self):
        data = template("flow-layout")
        gate = next(n for n in data["nodes"] if n.get("shape") == "decision")
        gate["shape"] = "diamond"
        with self.assertRaisesRegex(ValueError, "diamond.*decision"):
            draw.validate(data)
        gate["shape"] = "box"
        for fn in (draw.validate, graph):
            with self.assertRaisesRegex(ValueError, "decision"):
                fn(data)
        gate["label"] = "并行通知"
        for edge in data["edges"]:
            if edge["from"] == gate["id"]:
                edge["label"] = edge["to"]
        draw.validate(data)

    def test_architecture(self):
        for kind in ("business-interaction", "service-interaction"):
            data = template(kind)
            data["edges"] = []
            for fn in (draw.validate, graph):
                with self.assertRaisesRegex(ValueError, "交互"):
                    fn(data)
        draw.validate(template("architecture-business"))
        data = template("architecture-tech")
        data["groups"][0]["style"] = "soft"
        with self.assertRaisesRegex(ValueError, "soft.*header"):
            draw.validate(data)

    def test_state_event(self):
        data = template("state-machine")
        edge = data["edges"][1]
        edge.pop("label")
        for fn in (draw.validate, state_graph):
            with self.assertRaisesRegex(ValueError, "事件"):
                fn(data)
        edge["automatic"] = True
        draw.validate(data)

    def test_returns(self):
        data = template("flow-layout")
        nodes = {n["id"]: n for n in data["nodes"]}
        edge = next(e for e in data["edges"] if e["style"] == "return")
        flow_contract(data, {"returns":[{"from":edge["from"],"to":edge["to"]}]}, nodes, data["edges"])
        edge["style"] = "normal"
        with self.assertRaisesRegex(ValueError, "回退"):
            flow_contract(data, {"returns":[]}, nodes, data["edges"])

    def test_sequence_path(self):
        body = "sequenceDiagram\nalt 完成\nA->>B: 支付成功\nelse 待查\nA->>B: 未支付成功\nA->>B: 查证\nend"
        rule = {"from":"A", "to":"B", "contains":"支付成功"}
        sequence_rules(body, {"messages":[dict(rule,branch="完成")]})
        for rules in ([dict(rule,branch="待查")], [rule,dict(rule,contains="查证")], [dict(rule,to="A")]):
            with self.assertRaisesRegex(ValueError, "消息"):
                sequence_rules(body, {"messages":rules})
        sequence_rules(body.replace("未支付成功","支付成功"), {"messages":[rule,dict(rule,contains="查证")]})
        self.assertFalse(fact_match("尚未发货","发货"))
        self.assertFalse(fact_match("不允许取消","允许取消"))
        self.assertTrue(fact_match("未支付成功，第二次支付成功","支付成功"))

    def test_contract_labels_and_lane(self):
        graph_rules(T/"swimlane.json", {"nodes":["apply"],"labels":{"apply":"提交售后申请"},
                    "membership":[{"node":"apply","group":"客户"}],
                    "connections":[{"from":"apply","to":"review"}]}, "swimlane")
        with self.assertRaisesRegex(ValueError, "名称"):
            graph_rules(T/"swimlane.json", {"nodes":["apply"],"labels":{"apply":"审批"}}, "swimlane")
        with self.assertRaisesRegex(ValueError, "泳道"):
            graph_rules(T/"swimlane.json", {"nodes":["apply"],"membership":[{"node":"apply","group":"客服"}]}, "swimlane")
        data = template("swimlane")
        data["edges"] = []
        with self.assertRaisesRegex(ValueError,"交接"):
            check_graph(data)

    def test_er_fields(self):
        body = (T/"entity-relationship.mmd").read_text(encoding="utf8")
        rule = dict(entity="SALES_ORDER",name="customer_id",keys=["FK"],type="bigint")
        check_er(body,required_fields=[rule])
        with self.assertRaisesRegex(ValueError,"字段"):
            check_er(body,required_fields=[dict(rule,entity="CUSTOMER")])

    def test_native(self):
        with self.assertRaisesRegex(ValueError,"结构"):
            mermaid_kind("%% diagram-studio: architecture-tech\nflowchart LR\nA-->B")
        with self.assertRaisesRegex(ValueError,"有向"):
            mermaid_kind("%% diagram-studio: service-interaction\nflowchart LR\nA---B")
        for expected,unit in (("gantt-week","week"),("gantt-date","day")):
            check_source_kind(Path("x.mmd"),None,expected,"gantt\n tickInterval 1"+unit)
            with self.assertRaisesRegex(ValueError,"tickInterval"):
                check_source_kind(Path("x.mmd"),None,expected,"gantt\n tickInterval 1month")
        with self.assertRaisesRegex(ValueError,"粒度"):
            project_rules(template("gantt-date"),{"scale":"week"},"gantt")

    def test_rows(self):
        data = {"type":"flow-view","perspective":"business","layout":{"rows":[["a"],["b"],["c"]]},
                "entrypoints":["a"],"terminals":["c"],"nodes":[{"id":k,"label":k} for k in "abc"],
                "edges":[{"from":"a","to":"b"},{"from":"b","to":"c"},{"from":"a","to":"c"}]}
        draw.validate(data)
        self.assertNotIn("x", data["nodes"][0])
        self.assertEqual(arrange(data),arrange(data))
        self.assertEqual(len(arrange(data)["edges"][-1]["points"]),4)
        data["layout"]["rows"] = [["a","a"]]
        with self.assertRaisesRegex(ValueError,"覆盖"):
            draw.validate(data)

    def test_route_constraints(self):
        for request in ("原来的流程图不要改，帮我补一张时序图", "把流程图转换为时序图", "用时序图替换原来的流程图", "不要架构图和流程图，只要时序图"):
            self.assertEqual(resolve(request)["templates"], ["sequence"])
        self.assertEqual(resolve("用户申请后，财务复核，主管可以驳回，想看驳回怎么再提交")["templates"], ["flow-layout"])
        self.assertTrue(resolve("时序图不需要配色")["monochrome"])
        self.assertTrue(resolve("不要画流程图")["skip"])
        with tempfile.TemporaryDirectory() as tmp:
            for request in ("只讨论，不画图", "请画时序图"):
                proc = subprocess.run([sys.executable, "-B", ROOT/"scripts/route.py", "--request",
                                       request, "scaffold", "flow-layout"], cwd=tmp, capture_output=True)
                self.assertEqual(proc.returncode, 1)
                self.assertIn("绘图未通过", proc.stderr.decode())
                self.assertFalse(list(Path(tmp).iterdir()))

    def test_sequence_lint_actors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"timeout.mmd"
            body = """sequenceDiagram
    participant J
    participant W-api
    activate J
    J->>W-api: 1.1 回填
    activate W-api
    W-api--xJ: 1.2 超时
    deactivate W-api
    deactivate J
"""
            for valid in (True, False):
                path.write_text(body if valid else body.replace("    activate W-api", ""), encoding="utf8")
                proc = subprocess.run([sys.executable, "-B", ROOT/"assets/renderers/standard/scripts/check.py", path, "--json"],
                                      capture_output=True, text=True)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual("seq-arrow-off-bar" in proc.stdout + proc.stderr, not valid)

    def test_tones_and_native_message(self):
        graph = T/"business-interaction.json"
        rules = {"nodes":["customer"], "connections":[{"from":"customer","to":"service"}],
                 "tones":{"customer":"gray"}}
        graph_rules(graph, rules, "business-interaction")
        with self.assertRaisesRegex(ValueError, "语义色"):
            graph_rules(graph, dict(rules, tones={"customer":"blue"}), "business-interaction")
        with self.assertRaisesRegex(ValueError, "交接内容"):
            mermaid_kind("%% diagram-studio: service-interaction\nflowchart LR\nA-->B")

    def test_calendar_duplicate_references(self):
        from project_views import calendar_spec
        data = template("gantt-week")
        task = next(t for t in data["groups"][0]["tasks"] if t.get("after"))
        task["after"] *= 2
        with self.assertRaisesRegex(ValueError, "重复"):
            calendar_spec(data)
        data = template("gantt-date")
        data["milestones"][0]["id"] = data["groups"][0]["tasks"][0]["id"]
        with self.assertRaisesRegex(ValueError, "重复"):
            calendar_spec(data)
