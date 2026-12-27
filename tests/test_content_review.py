"""Content is independent of the drawing style, positions and file name."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import document_delivery
import draw
import intent
import route
from content_review import check_content, compare_sources
from mermaid_output import graph


class ContentTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.previous = self.work / "old.json"
        self.current = self.work / "new.json"

    def write(self, path, obj):
        path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        return path

    def test_notes_and_facts_must_be_on_the_right_node(self):
        rule = {"facts": {"p": ["支付成功", "按原路退款"]}}
        def check(text):
            check_content({"p": {"label": "支付", "note": text},
                           "other": {"note": "支付成功后按原路退款"}}, rule)
        check("确认支付成功后按原路退款")
        for note in ("未支付成功，按原路退款", "支付成功", "通用说明", ""):
            with self.subTest(note=note), self.assertRaisesRegex(ValueError, "FACT"):
                check(note)
        for note in ("总线", "通用说明", ""):
            with self.assertRaisesRegex(ValueError, "NOTE"):
                check_content({"mq":{"note":note}}, {"notes":{"mq":"消息总线"}})

    def test_hidden_caption_negation_and_baseline_overwrite(self):
        with self.assertRaisesRegex(ValueError, "NOTE"):
            check_content({"n": {"sub": "投递事件"}}, {"notes": {"n": "投递事件"}})
        with self.assertRaisesRegex(ValueError, "FACT"):
            check_content({"n": {"note": "not paid"}}, {"facts": {"n": ["paid"]}})
        old = self.previous.with_suffix(".mmd")
        new = self.current.with_suffix(".mmd")
        for path in (old, new):
            path.write_text("flowchart TD\\nA-->B", encoding="utf-8")
        with redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(route.main(["render", str(new), "--baseline", str(old),
                                         "--format", "mermaid", "-o", str(old)]), 1)
        self.assertIn("不能覆盖", errors.getvalue())

    def test_delivery_checks_note_even_with_all_edges_present(self):
        data = draw.read_json(route.template_sources()["service-interaction-import"])
        (self.work / "requirement.md").write_text("投递导入事件", encoding="utf-8")
        contract = self.write(self.work / "contract.json", {
            "kind": "service-interaction", "nodes": [n["id"] for n in data["nodes"]],
            "connections": [{k: e[k] for k in ("from", "to", "label")} for e in data["edges"]],
            "exact_connections": True, "notes": {"mq": "RocketMQ 投递导入事件"},
            "facts": {"api": ["创建任务"]}, "references": [{"file":"requirement.md", "contains":"投递导入事件"}]})
        def validate():
            document_delivery.contract_state(self.write(self.current, data), contract, None, self.work)
        validate()
        for node in data["nodes"]:
            if node["id"] in {"mq", "api"}:
                caption = node.pop("note")
                with self.assertRaisesRegex(ValueError, r"NOTE|FACT"):
                    validate()
                node["note"] = caption

    def test_baseline_ignores_layout_but_not_semantics(self):
        data = draw.read_json(route.template_sources()["architecture-runtime-order"])
        self.write(self.previous, data)
        data["nodes"][0]["x"] += 8
        data["edges"].reverse()
        compare_sources(self.previous, self.write(self.current, data))
        for obj, field, replacement in [
            (data["nodes"][0], "note", "说明"), (data["groups"][0], "label", ""),
            (data["edges"][0], "label", "未提交"), (data["edges"][1], "from", "topic"),
            (data["edges"][0], "style", "async"),
        ]:
            with self.subTest(field=field):
                old = obj.get(field)
                obj[field] = replacement
                with self.assertRaisesRegex(ValueError, "CONTENT_DIFF"):
                    compare_sources(self.previous, self.write(self.current, data))
                obj[field] = old

    def test_regression_templates_losing_notes(self):
        for key in ("architecture-runtime-order", "architecture-runtime-agent-resume", "architecture-runtime-lifecycle", "service-interaction", "service-interaction-complex",
                    "architecture-deploy", "system-context", "use-case", "business-interaction-returns",
                    "change-impact", "release-swimlane", "architecture-data"):
            old = route.template_sources()[key]
            data = draw.read_json(old)
            for n in data["nodes"]:
                n.pop("note", None)
            with self.subTest(template=key), self.assertRaisesRegex(ValueError, "/note"):
                compare_sources(old, self.write(self.current, data))

    def test_mermaid_and_project_loss_stops_before_publish(self):
        old = self.previous.with_suffix(".mmd")
        new = self.current.with_suffix(".mmd")
        old.write_text("sequenceDiagram\nA->>B: 查询\nB-->>A: 未支付\n", encoding="utf-8")
        new.write_text(old.read_text(encoding="utf-8").replace("未支付", "已支付"), encoding="utf-8")
        out = self.work / "out.png"
        errors = io.StringIO()
        with redirect_stderr(errors):
            self.assertEqual(route.main(["render", str(new), "--baseline", str(old), "-o", str(out)]), 1)
        self.assertIn("CONTENT_DIFF", errors.getvalue())
        self.assertFalse(out.exists())
        old = route.template_sources()["story-map"]
        data = draw.read_json(old)
        data["rows"][0]["cells"]["invite"].pop()
        with self.assertRaisesRegex(ValueError, "invite"):
            compare_sources(old, self.write(self.current, data))

    def draft(self, request, *template):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(route.main(["--request", request, "scaffold", *template,
                                         "--force", "-o", str(self.current)]), 0)
        d = draw.read_json(self.current)
        draw.validate(d)
        return d

    def test_runtime_intent_and_scope(self):
        for extra in ("包含完整生命周期", "从配置加载到释放资源", "从创建容器到释放资源", "包含工具注册"):
            draft = self.draft("画 Agent 运行架构图，" + extra)
            self.assertEqual(draft["groups"][0]["id"], "startup")
        for extra in ("仅画执行阶段", "展示完整生命周期但不含初始化", "省略配置加载"):
            self.assertEqual(self.draft("画 Agent 运行架构图，"+extra)["groups"][0]["id"], "input")
        self.assertEqual(self.draft("画 Spring 配置加载与初始化运行架构图")["groups"][0]["id"], "g_init")
        for subject in ("Agent", "通用"):
            self.assertEqual(len(self.draft("画"+subject+"运行架构图，只画初始化阶段")["groups"]), 1)

    def test_lifecycle_as_runtime_scope(self):
        for req in ("画全生命周期架构图", "完整生命周期视图", "Full lifecycle architecture",
                    "加载配置后处理请求，结束时释放资源", "画服务从启动、接收请求、处理请求到资源释放"):
            with self.subTest(request=req):
                self.assertEqual(intent.resolve(req)["templates"], ["architecture-runtime"])
                spec = self.draft(req)
                self.assertEqual(spec["view"], "runtime")
                self.assertIn("release", {n.get("lifecycleRole") for n in spec["nodes"]})
        self.assertEqual(intent.resolve("订单全生命周期状态图")["templates"], ["state-machine"])
        for req in ("画全生命周期架构图，不含初始化", "画运行架构图，只画启动"):
            self.assertFalse(any("lifecycleRole" in n for n in self.draft(req)["nodes"]))
        for req, template in (("画全生命周期架构图", "architecture-runtime-order"),
                              ("画运行架构图，只画执行阶段", "runtime-lifecycle")):
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(route.main(["--request", req, "scaffold", template,
                                             "-o", str(self.previous)]), 1)
                self.assertIn("运行范围", err.getvalue())

    def test_lifecycle_paths_survive_both_exports(self):
        spec = self.draft("画全生命周期架构图")
        links = {(e["from"], e["to"]) for e in spec["edges"]}
        required = {("ready", "ingress"), ("ready", "queue"), ("ingress", "ctx"),
                    ("ctx", "engine"), ("output", "cleanup"), ("recover", "cleanup"),
                    ("recover", "store"), ("store", "engine")}
        self.assertTrue(required <= links)
        for phrase in ("响应结束", "重试耗尽", "读取快照并继续执行", "归还连接"):
            self.assertIn(phrase, graph(spec))
        for pair in required:
            for reverse in (True, False):
                edges = [e for e in spec["edges"] if (e["from"], e["to"]) != pair]
                if reverse:
                    edges.append({"from": pair[1], "to": pair[0], "label": "错误方向"})
                with self.subTest(pair=pair, reverse=reverse):
                    with self.assertRaisesRegex(ValueError, "LIFECYCLE"):
                        graph(dict(spec, edges=edges))
        invalid = dict(spec, edges=[e for e in spec["edges"] if e["to"] != "cleanup"])
        with self.assertRaisesRegex(ValueError, "LIFECYCLE"):
            draw.validate(invalid)

    def test_both_views_and_followup(self):
        req = "画通用运行架构和 Agent 运行架构各一张"
        plan = intent.resolve(req)
        self.assertTrue(intent.is_multiple_request(req, plan))
        self.assertEqual(len(plan["diagrams"]), 2)
        self.assertEqual(self.draft(req, "runtime")["groups"][0]["id"], "sync")
        self.assertEqual(self.draft(req, "agent-runtime")["groups"][0]["id"], "input")
        for phrase in ("画业务交互图，再画 Agent 运行架构图，包含启动与执行",
                       "画 Agent 运行架构图和普通的系统交互图，前者带初始化"):
            self.assertEqual(self.draft(phrase, "agent-runtime")["groups"][0]["id"], "startup")

    def test_runtime_coordination_and_exclusion(self):
        plan = intent.resolve("画一张时序图，和一张 Agent 初始化与执行的运行架构图")
        self.assertEqual(plan["variant"], intent.AGENT)
        self.assertTrue(plan["startup"])
        req = "通用运行架构和 Agent 的运行架构分别画一张，"
        for extra, flags in [("两张都要初始化", [True, True]),
                             ("第一张体现初始化，第二张不需要初始化", [True, False]),
                             ("前者跳过启动，后者保留初始化与执行", [False, True])]:
            with self.subTest(scope=extra):
                self.assertEqual([d.get("startup", False) for d in intent.resolve(req + extra)["diagrams"]], flags)
        self.assertTrue(intent.resolve("画通用运行架构图，只展示启动与初始化")["startup_only"])

    def test_annotated_draft_semantics_in_both_exports(self):
        for template, required, phrases in [
            ("runtime", {("relay","retry"), ("retry","db"), ("db","relay"), ("orders","cache")},
             ("发送超时未确认", "提交后写入映射", "到期待发或重投")),
            ("agent-runtime", {("resume","state"), ("state","engine")}, ("按会话恢复", "恢复状态")),
            ("runtime-lifecycle", {("recover","store"), ("store","engine")}, ("恢复时查快照", "回收资源")),
            ("architecture-tech", set(), ("RocketMQ", "消息总线")),
            ("service-interaction", set(), ("导入主题", "投递导入事件", "RocketMQ")),
        ]:
            with self.subTest(template=template):
                data = self.draft("", template)
                self.assertTrue(required <= {(e["from"],e["to"]) for e in data["edges"]})
                body = graph(data)
                for phrase in phrases:
                    self.assertIn(phrase, body)
