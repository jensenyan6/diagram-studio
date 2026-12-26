"""Regression tests for the client-independent diagram delivery entry point."""
import json
import os
import re
import shutil
import time
from pathlib import Path
from copy import deepcopy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

SKILLS = Path(__file__).resolve().parents[1]
TEMPLATES = SKILLS / "assets/templates/sources"
ROUTER = SKILLS / "scripts/route.py"


def geometry_fixture(name):
    # Fixed coordinates for perturbation tests, independent of the showcase artwork.
    return json.loads((Path(__file__).parent / "fixtures" / (name + ".json")).read_text(encoding="utf-8"))


def read_template(name):
    return json.loads((TEMPLATES / (name + ".json")).read_text(encoding="utf-8"))


def run(script, cwd, *args, stdin=None):
    return subprocess.run([sys.executable, str(script), *map(str, args)], cwd=cwd,
                          input=stdin, capture_output=True, text=True, encoding="utf-8")


sys.path.insert(0, str(SKILLS / "scripts"))
import draw


class DiagramDeliveryTests(unittest.TestCase):
    def test_route_self_crossing_blocks_publication(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        data = {"type": "flow-view", "perspective": "business", "entrypoints": ["a"], "terminals": ["b"],
                "nodes": [dict(id=k, x=x, y=100, w=120, h=60, tone="blue", label=t)
                          for k, x, t in [("a", 60, "申请"), ("b", 610, "受理")]],
                "edges": [{"from": "a", "to": "b", "style": "normal", "keepBends": True,
                           "points": [[180,130],[400,130],[400,250],[300,250],[300,70],[500,70],[500,130],[610,130]]}]}
        with tempfile.TemporaryDirectory() as cwd:
            source, out = Path(cwd)/"flow.json", Path(cwd)/"flow.png"
            for invalid in (True, False):
                if not invalid:
                    data["edges"][0]["points"] = [[180,130],[610,130]]
                source.write_text(json.dumps(data), encoding="utf8")
                result = run(ROUTER, cwd, "render", source, "-o", out, "--no-repair")
                self.assertEqual(result.returncode, int(invalid), result.stderr)
                self.assertEqual(out.exists(), not invalid)
                if invalid:
                    self.assertIn("自身交叉", result.stderr)

    def test_proposal_routing_separates_references_from_requests(self):
        from intent import resolve

        cases = {
            "参考已有的故障时间线，另画迁移与下线图": ["migration-cutover"],
            "参考现有研究框架图画用户故事地图": ["story-map"],
            "更新已有的故障时间线": ["incident-timeline"],
            "写一份上线方案，根据正文配图": [],
            "开会用，帮我画一下哪些任务能并行、哪些必须等联调完成": ["dependency-network"],
            "白板上讲清每一步谁执行，交给谁": ["swimlane"],
            "分别验证三种搜索策略，用同一批查询比较": ["research-roadmap"],
            "哪些任务可并行？用思维导图画出来": ["mind-map"],
            "任务有哪些可以并行，谁负责，交给谁": [],
            "不用泳道图，讨论谁执行、谁接手": [],
        }
        for request, expected in cases.items():
            with self.subTest(request=request):
                self.assertEqual(resolve(request)["templates"], expected)

    def test_reference_style_is_not_a_deliverable(self):
        from intent import is_multiple_request, resolve

        for request in ("参考架构图的配色，画一张时序图", "画时序图，沿用业务架构图的风格"):
            plan = resolve(request)
            self.assertEqual(plan["templates"], ["sequence"])
            self.assertFalse(is_multiple_request(request, plan))
        request = "参考架构图配色，画业务交互图和时序图，接口通知仓库"
        plan = resolve(request)
        self.assertEqual(set(plan["templates"]), {"business-interaction", "sequence"})
        self.assertTrue(is_multiple_request(request, plan))

    def test_same_subject_routes_by_the_relationship_being_explained(self):
        from intent import resolve

        cases = [
            ("上线复盘：10:12 告警，10:18 切回，10:28 恢复", ["incident-timeline"]),
            ("上线前先镜像核对，再切换主写，最后关闭旧入口", ["migration-cutover"]),
            ("上线时哪个可用区接管流量？", ["architecture-deploy"]),
            ("解释服务调用先后，尤其是登录请求先发给谁", ["sequence"]),
            ("展示服务调用涉及哪些系统", ["service-interaction"]),
            ("将每个研究问题和验证方法逐项对应", ["research-framework"]),
            ("用户旅程从邀请到报到，首版需要覆盖哪些活动", ["story-map"]),
            ("部署在哪个可用区？请用思维导图归类", ["mind-map"]),
            ("退款流程谁执行，失败交给谁", ["swimlane"]),
            ("退款流程有哪些分支", ["flow-layout"]),
            ("昨晚10:12告警，10:18切回，10:28恢复，帮我画出来", ["incident-timeline"]),
            ("昨晚计划明天10:12告警，10:18切回", []),
            ("昨晚10:12告警，10:18恢复，不画事件时间线", []),
            ("复盘会上讨论上线", []),
        ]
        for request, expected in cases:
            with self.subTest(request=request):
                self.assertEqual(resolve(request)["templates"], expected)

    def test_solution_view_requests_select_existing_renderers(self):
        from intent import resolve

        cases = {
            "数据一致性与补偿图": "flow-layout",
            "方案适用边界矩阵": "architecture-tech",
            "方案适用边界图，用决策树": "flow-layout",
            "运行时部署拓扑图": "architecture-deploy",
            "数据模型演进图": "architecture-data",
            "用 ER 图画数据模型演进图": "entity-relationship",
            "不要退款补偿图，只画运行时部署拓扑图": "architecture-deploy",
        }
        for request, template in cases.items():
            with self.subTest(request=request):
                self.assertEqual(resolve(request)["templates"], [template])
        plan = resolve("用 Mermaid 画数据一致性与补偿图，另用 PNG 画方案适用边界矩阵")
        self.assertEqual([(item["template"], item["format"]) for item in plan["diagrams"]],
                         [("flow-layout", "mermaid"), ("architecture-tech", "png")])

    def test_document_delivery_blocks_wrong_topology_and_sequence_branches(self):
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            (root / "design.md").write_text("失败释放冻结", encoding="utf-8")
            contract = root / "contract.json"
            references = [{"file": "design.md", "contains": "失败释放冻结"}]
            contract.write_text(json.dumps({"kind": "deploy", "references": references,
                "nodes": ["n0"], "boundaries": ["g0"],
                "membership": [{"group": "g0", "node": "n0"}],
                "connections": [{"from": "n0", "to": "n2"}]}), encoding="utf-8")
            out = root / "out.png"
            cmd = ("--contract", contract, "-o", out)
            result = run(ROUTER, cwd, "deliver", TEMPLATES / "architecture-functional.json", *cmd)
            self.assertIn("图种不符", result.stderr)
            result = run(ROUTER, cwd, "deliver", TEMPLATES / "architecture-deploy.json", *cmd)
            self.assertIn("节点不在约定分组", result.stderr)
            source = root / "sequence.mmd"
            source.write_text("sequenceDiagram\nU ->> J: 查询\nJ -->> U: 响应\n"
                              "J ->> D: 核销冻结\nalt 失败\nJ ->> D: 释放冻结\nend\n", encoding="utf-8")
            contract.write_text(json.dumps({"kind": "sequence", "references": references,
                "messages": [{"from": "U", "to": "J", "contains": "查询"}],
                "exclusive": [["核销冻结", "释放冻结"]]}), encoding="utf-8")
            result = run(ROUTER, cwd, "deliver", source, *cmd)
            self.assertIn("互斥 alt", result.stderr)
            self.assertFalse(out.exists())
            source.write_text("sequenceDiagram\nU ->> J: 查询\nalt 成功\nJ ->> D: 核销冻结\n"
                              "else 失败\nJ ->> D: 释放冻结\nend\n", encoding="utf-8")
            result = run(ROUTER, cwd, "--request", "画技术架构图", "deliver", source, *cmd)
            self.assertIn("图种与要求不符", result.stderr)

    def test_document_contract_rejects_approval_bypass_and_wrong_rollback(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            paragraph = "所有申请必须经审批。补充材料后回到客服受理。"
            (root / "design.md").write_text(paragraph, encoding="utf-8")
            contract, source, out = (root / name for name in ("contract.json", "flow.json", "flow.png"))
            args = ("--request", "画流程图", "deliver", source, "--contract", contract, "-o", out)
            cases = (
                ("flow-sequence", {
                    "nodes": ["apply", "review", "finish"],
                    "connections": [{"from": "review", "to": "pay"}],
                    "required_checkpoints": [{"from": "apply", "via": "review", "to": "finish"}],
                }),
                ("flow-layout", {
                    "nodes": ["reject", "review", "apply"],
                    "connections": [{"from": "review", "to": "eligible"}],
                    "returns": [{"from": "reject", "to": "review", "label": "客户补充材料"}],
                }),
            )
            for name, rules in cases:
                with self.subTest(template=name):
                    flow = geometry_fixture(name)
                    source.write_text(json.dumps(flow), encoding="utf-8")
                    policy = dict(rules, kind="flow", references=[{"file": "design.md", "contains": paragraph}])
                    contract.write_text(json.dumps(policy), encoding="utf-8")
                    result = run(ROUTER, cwd, *args, "--keep-receipts")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    verified = run(ROUTER, cwd, *args, "--verify")
                    self.assertEqual(verified.returncode, 0, verified.stderr)
                    original = out.read_bytes()

                    if name == "flow-sequence":
                        flow["edges"].append({"from": "confirm", "to": "notify", "style": "normal",
                                              "points": [[504, 212], [504, 286]]})
                        expected = "绕过必经节点 review"
                    else:
                        edge = next(edge for edge in flow["edges"] if edge["style"] == "return")
                        edge.update(to="apply", points=[[686, 273], [686, 129], [491, 129]])
                        expected = "缺少约定回退连线"
                    draw.validate(flow)
                    source.write_text(json.dumps(flow), encoding="utf-8")
                    for flags in ((), ("--verify",)):
                        result = run(ROUTER, cwd, *args, *flags)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn(expected, result.stderr)
                        self.assertEqual(out.read_bytes(), original)

                    if name == "flow-sequence":
                        flow["edges"].pop()
                        del policy["required_checkpoints"][0]["from"]
                        source.write_text(json.dumps(flow), encoding="utf-8")
                        contract.write_text(json.dumps(policy), encoding="utf-8")
                        result = run(ROUTER, cwd, *args)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("绕过必经节点 review", result.stderr)

    def test_document_contract_rejects_extra_business_interaction_edges(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            paragraph = "客户只能通过售后服务发起退款。"
            (root / "design.md").write_text(paragraph, encoding="utf-8")
            graph = read_template("business-interaction")
            allowed = [{key: edge[key] for key in ("from", "to", "style", "label")} for edge in graph["edges"]]
            policy = {"kind": "business-interaction", "nodes": ["customer", "service", "finance"],
                      "references": [{"file": "design.md", "contains": paragraph}],
                      "connections": allowed, "exact_connections": True}
            contract, source, out = (root / name for name in ("contract.json", "interaction.json", "interaction.png"))
            args = ("--request", "画业务交互图", "deliver", source, "--contract", contract, "-o", out)
            contract.write_text(json.dumps(policy), encoding="utf-8")
            source.write_text(json.dumps(graph), encoding="utf-8")
            result = run(ROUTER, cwd, *args, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            verified = run(ROUTER, cwd, *args, "--verify")
            self.assertEqual(verified.returncode, 0, verified.stderr)
            original = out.read_bytes()

            extra = (
                (dict(graph["edges"][0], to="finance"), "出现未约定连线：customer → finance"),
                (dict(graph["edges"][0], label="直接发起退款"), "出现未约定连线：customer → service"),
                (dict(graph["edges"][0]), "连线须与清单逐条对应"),
            )
            for edge, expected in extra:
                with self.subTest(edge=edge):
                    source.write_text(json.dumps(dict(graph, edges=[*graph["edges"], edge])), encoding="utf-8")
                    result = run(ROUTER, cwd, *args)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(expected, result.stderr)
                    self.assertEqual(out.read_bytes(), original)
            del policy["exact_connections"]
            policy["forbidden_connections"] = [{"from": "customer", "to": "finance"}]
            contract.write_text(json.dumps(policy), encoding="utf-8")
            source.write_text(json.dumps(dict(graph, edges=[*graph["edges"], extra[0][0]])), encoding="utf-8")
            result = run(ROUTER, cwd, *args)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("出现禁止连线：customer → finance", result.stderr)

    def test_document_contract_rejects_nonexclusive_sequence_results(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            paragraph = "核销冻结与释放冻结互斥。"
            (root / "design.md").write_text(paragraph, encoding="utf-8")
            source, contract, out = (root / name for name in ("source.mmd", "contract.json", "sequence.mmd"))
            settle = {"from": "api", "to": "quota", "contains": "核销冻结"}
            release = {"from": "api", "to": "quota", "contains": "释放冻结"}
            contract.write_text(json.dumps({"kind": "sequence",
                "references": [{"file": "design.md", "contains": paragraph}],
                "messages": [{"from": "ui", "to": "api", "contains": "提交"}],
                "exclusive": [[settle, release]]}), encoding="utf-8")
            args = ("--request", "用 Mermaid 画时序图", "deliver", source, "--contract", contract, "-o", out)
            prefix = "sequenceDiagram\nui->>api: 提交\nui->>ui: 提示释放冻结说明\n"
            valid = "alt 成功\napi->>quota: 核销冻结\nelse 失败\napi--)quota: 释放冻结\nend\n"
            source.write_text(prefix + valid, encoding="utf-8")
            result = run(ROUTER, cwd, *args, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            verified = run(ROUTER, cwd, *args, "--verify")
            self.assertEqual(verified.returncode, 0, verified.stderr)
            original = out.read_bytes()

            invalid = (
                valid.replace("else 失败", "end\nalt 失败"),
                valid.replace("else 失败\napi--)quota: 释放冻结", "api--)quota: 释放冻结\nelse 失败\napi-->>ui: 返回失败"),
                valid + "api-->>ui: 返回失败;api-xquota: 释放冻结\n",
                valid.replace("alt 成功", "par 成功").replace("else 失败", "and 失败"),
            )
            for body in invalid:
                with self.subTest(body=body):
                    source.write_text(prefix + body, encoding="utf-8")
                    result = run(ROUTER, cwd, *args, "--verify")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("互斥 alt", result.stderr)
                    self.assertEqual(out.read_bytes(), original)

    def test_document_receipt_binds_contract_source_and_output(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            design = root / "design.md"
            design.write_text("提交申请后受理。", encoding="utf-8")
            source = Path(__file__).parent / "fixtures/flow-sequence.json"
            contract = root / "contract.json"
            contract.write_text(json.dumps({"kind": "flow",
                "references": [{"file": design.name, "contains": "提交申请后受理"}],
                "nodes": ["apply", "accept"],
                "connections": [{"from": "apply", "to": "accept"}]}), encoding="utf-8")
            for fmt, suffix in (("png", ".png"), ("mermaid", ".mmd")):
                out = root / ("out" + suffix)
                args = ("deliver", source, "--contract", contract, "-o", out, "--format", fmt)
                result = run(ROUTER, cwd, *args, "--keep-receipts")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(run(ROUTER, cwd, *args, "--verify").returncode, 0)
                if fmt == "png":
                    proof = draw.proof_path(out)
                    original = proof.read_bytes()
                    proof.unlink()
                    result = run(ROUTER, cwd, *args, "--verify")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("缺少 PNG 渲染凭据", result.stderr)
                    record = json.loads(original)
                    for update in ({"checks": "failed"}, {"skill_version": "1.1.5"}, {"block": 2}):
                        with self.subTest(proof=update):
                            proof.write_text(json.dumps(dict(record, **update)), encoding="utf-8")
                            result = run(ROUTER, cwd, *args, "--verify")
                            self.assertNotEqual(result.returncode, 0)
                            self.assertIn("凭据", result.stderr)
                    proof.write_bytes(original)
                verify = run(ROUTER, cwd, "--request", "画流程图和时序图", *args, "--verify")
                self.assertNotEqual(verify.returncode, 0)
                self.assertIn("多张图", verify.stderr)
                design.write_text("用户取消了申请。", encoding="utf-8")
                self.assertIn("正文引用已变更", run(ROUTER, cwd, *args, "--verify").stderr)
                design.write_text("提交申请后受理。", encoding="utf-8")
                out.write_bytes(b"changed")
                self.assertIn("凭据不匹配", run(ROUTER, cwd, *args, "--verify").stderr)

    def test_swimlane_labels_are_placed_or_publication_is_blocked(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            source, out = root / "lane.json", root / "lane.png"
            for style in ("standard", "hand"):
                with self.subTest(style=style):
                    spec = read_template("swimlane")
                    labels = ("提交原始凭证", "转交退货验收清单", "回传仓库验收结论", "发送退款到账通知")
                    for edge, label in zip(spec["edges"], labels, strict=True):
                        edge["label"] = label
                    cmd = ("--style", style, "render", source, "-o", out)
                    source.write_text(json.dumps(spec), encoding="utf-8")
                    result = run(ROUTER, cwd, *cmd)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    original = out.read_bytes()
                    crossing = dict(spec, edges=[*spec["edges"], {"from": "apply", "to": "refund"}])
                    source.write_text(json.dumps(crossing), encoding="utf-8")
                    result = run(ROUTER, cwd, *cmd)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("穿过节点", result.stderr)
                    self.assertEqual(out.read_bytes(), original)
                    spec["edges"][0]["label"] = "验收文字" * 150
                    source.write_text(json.dumps(spec), encoding="utf-8")
                    result = run(ROUTER, cwd, *cmd)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertRegex(result.stderr, "边标签没有避让空间|edges\\[0\\]\\.label 折算")
                    self.assertEqual(out.read_bytes(), original)

    def test_render_preserves_source_until_successful_finalize(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            source, out = root / "flow.json", root / "flow.png"
            shutil.copyfile(TEMPLATES / "flow-sequence.json", source)
            cmd = ("render", source, "-o", out)
            result = run(ROUTER, cwd, *cmd)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(set(root.iterdir()), {source, out})
            result = run(ROUTER, cwd, *cmd, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            before = out.read_bytes()
            original = source.read_bytes()
            source.write_text("{}", encoding="utf-8")
            result = run(ROUTER, cwd, *cmd, "--finalize")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(source.read_text(encoding="utf-8"), "{}")
            self.assertEqual(out.read_bytes(), before)
            self.assertTrue(draw.proof_path(out).is_file())
            source.write_bytes(original)
            result = run(ROUTER, cwd, *cmd, "--finalize")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(set(root.iterdir()), {out})

    def test_deliver_cleans_only_its_contract_and_receipts(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            source, out = root / "flow.json", root / "flow.png"
            owned = root / "flow.contract.json"
            shared = root / "shared.json"
            design = root / "design.md"
            design.write_text("提交申请后受理。", encoding="utf-8")
            shutil.copyfile(Path(__file__).parent / "fixtures/flow-sequence.json", source)
            payload = json.dumps({"kind": "flow", "nodes": ["apply", "accept"],
                "references": [{"file": design.name, "contains": "提交申请后受理"}],
                "connections": [{"from": "apply", "to": "accept"}]}, ensure_ascii=False)
            owned.write_text(payload, encoding="utf-8")
            shared.write_text(payload, encoding="utf-8")
            cmd = ("deliver", source, "-o", out, "--contract")
            result = run(ROUTER, cwd, *cmd, owned, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(owned.is_file())
            self.assertTrue(draw.delivery_path(out).is_file())
            result = run(ROUTER, cwd, *cmd, owned)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(set(root.iterdir()), {source, out, shared, design})
            result = run(ROUTER, cwd, *cmd, shared)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(set(root.iterdir()), {source, out, shared, design})
            result = run(ROUTER, cwd, *cmd, "-", "--finalize", stdin=payload)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(set(root.iterdir()), {out, shared, design})

    def test_diagrams_layout_cleans_root_contract_and_leaves_only_png_and_source(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            diagrams = root / "diagrams"
            source = diagrams / "sources/flow.json"
            out = diagrams / "png/flow.png"
            source.parent.mkdir(parents=True)
            out.parent.mkdir()
            shutil.copyfile(Path(__file__).parent / "fixtures/flow-sequence.json", source)
            (root / "design.md").write_text("提交申请后受理。", encoding="utf-8")
            contract = {"kind": "flow", "nodes": ["apply", "accept"],
                        "references": [{"file": "../design.md", "contains": "提交申请后受理"}],
                        "connections": [{"from": "apply", "to": "accept"}]}
            temporary = diagrams / "flow.contract.json"
            temporary.write_text(json.dumps(contract), encoding="utf-8")
            command = ("deliver", source, "-o", out, "--contract")
            # Unknown files must survive. Only valid receipts belong to the renderer.
            draw.proof_path(out).write_text("用户自己的文件", encoding="utf-8")
            rejected = run(ROUTER, cwd, *command, temporary)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertEqual(draw.proof_path(out).read_text(encoding="utf-8"), "用户自己的文件")
            draw.proof_path(out).unlink()
            first = run(ROUTER, cwd, *command, temporary, "--keep-receipts")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertTrue(draw.delivery_path(out).exists() and draw.proof_path(out).exists())
            result = run(ROUTER, cwd, *command, temporary)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(set(out.parent.iterdir()), {out})
            self.assertEqual(set(source.parent.iterdir()), {source})
            self.assertEqual(set(diagrams.iterdir()), {out.parent, source.parent})

    def test_newer_install_verifies_compatible_receipts(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            installed = root / "diagram-studio"
            for folder in ("scripts", "assets"):
                shutil.copytree(SKILLS / folder, installed / folder)
            skill = installed / "SKILL.md"
            content = (SKILLS / "SKILL.md").read_text(encoding="utf-8")
            version_line = f'  version: "{draw.metadata()["version"]}"'

            def set_version(version):
                skill.write_text(content.replace(version_line, f'  version: "{version}"'), encoding="utf-8")

            set_version("1.0.0")
            route = installed / "scripts/route.py"
            diagram = installed / "assets/templates/sources/flow-sequence.json"
            shutil.copyfile(Path(__file__).parent / "fixtures/flow-sequence.json", diagram)
            (root / "design.md").write_text("提交申请后受理。", encoding="utf-8")
            contract = root / "contract.json"
            contract.write_text(json.dumps({
                "kind": "flow",
                "references": [{"file": "design.md", "contains": "提交申请后受理"}],
                "nodes": ["apply", "accept"],
                "connections": [{"from": "apply", "to": "accept"}],
            }), encoding="utf-8")
            out = root / "out.png"
            deliver_args = ("deliver", diagram, "--contract", contract, "-o", out)
            result = run(route, cwd, *deliver_args, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            receipts = {
                path: json.loads(path.read_text(encoding="utf-8"))
                for path in (draw.proof_path(out), out.with_suffix(".png.delivery.json"))
            }
            self.assertTrue(all(record["skill_version"] == "1.0.0" for record in receipts.values()))

            set_version("2.0.0")
            verify_args = (("render", diagram, "-o", out), deliver_args)
            for version in ("1.0.0", "1.1.0", "1.1.1", "1.1.5", "1.2.0", "9.9.9"):
                for path, record in receipts.items():
                    path.write_text(json.dumps(dict(record, skill_version=version)), encoding="utf-8")
                for args in verify_args:
                    with self.subTest(version=version, command=args[0]):
                        result = run(route, cwd, *args, "--verify")
                        self.assertEqual(result.returncode, 1 if version == "9.9.9" else 0, result.stderr)

            for path, record in receipts.items():
                path.write_text(json.dumps(record), encoding="utf-8")
            with out.open("ab") as artifact:
                artifact.write(b"changed")
            self.assertNotEqual(run(route, cwd, *deliver_args, "--verify").returncode, 0)

    def test_single_installable_skill_owns_the_shared_templates(self):
        self.assertEqual(list(SKILLS.rglob("SKILL.md")), [SKILLS / "SKILL.md"])
        sources = [path for path in TEMPLATES.iterdir() if path.suffix in (".json", ".mmd")]
        self.assertEqual(len(sources), len({source.stem for source in sources}))
        for source in sources:
            if source.suffix == ".json" and source.stem != "swimlane":
                draw.validate(draw.read_json(source))

    def test_request_resolves_explicit_type_style_and_format(self):
        cases = (
            ("画一张图", "png", "standard", []),
            ("给 1.4 系统功能结构画图", "png", "standard", ["architecture-functional"]),
            ("画一张功能架构图", "png", "standard", ["architecture-functional"]),
            ("画一张技术架构图", "png", "standard", ["architecture-tech"]),
            ("画需求场景图", "png", "standard", ["use-case"]),
            ("画系统上下文架构图和变更影响范围图", "png", "standard", ["system-context", "change-impact"]),
            ("用 Mermaid 画用例图和系统边界图", "mermaid", None, ["use-case", "system-context"]),
            ("画业务交互手绘图", "png", "hand", ["business-interaction"]),
            ("不要手绘，绘制流程图", "png", "standard", ["flow-layout"]),
            ("不要Mermaid，画手绘泳道图", "png", "hand", ["swimlane"]),
            ("把技术架构画成Mermaid图", "mermaid", None, ["architecture-tech"]),
            ("画马么瑞时序图", "mermaid", None, ["sequence"]),
            ("用美人鱼图画流程图", "mermaid", None, ["flow-layout"]),
            ("用默梅德画用例图", "mermaid", None, ["use-case"]),
            ("用马瑞画时序图", "mermaid", None, ["sequence"]),
            ("不要默梅德，画标准流程图", "png", "standard", ["flow-layout"]),
            ("把美人鱼图转成图片", "png", "standard", []),
            ("把 Mermaid 流程图转成图片", "png", "standard", ["flow-layout"]),
            ("用 Mermaid 画数据架构图和流程图", "mermaid", None, ["architecture-data", "flow-layout"]),
            ("画一个马瑞图", "mermaid", None, []),
            ("画技术分层架构图", "png", "standard", ["architecture-tech"]),
            ("画个草图版流程图", "png", "hand", ["flow-layout"]),
            ("画个白板图，展示售后流程", "png", "hand", ["flow-layout"]),
            ("这次别出 PNG，用马瑞画流程图", "mermaid", None, ["flow-layout"]),
            ("请输出 PNG 流程图，文档里现有的 Mermaid 保留", "png", "standard", ["flow-layout"]),
            ("请画泳道图和普通流程图", "png", "standard", ["swimlane", "flow-layout"]),
            ("请画业务架构图和流程图，都用手绘", "png", "hand", ["architecture-business", "flow-layout"]),
            ("画顺序流程图，包含异常回退", "png", "standard", ["flow-sequence"]),
            ("画时序图，说明售后流程", "png", "standard", ["sequence"]),
        )
        for prompt, output, style, templates in cases:
            with self.subTest(prompt=prompt):
                result = run(ROUTER, SKILLS, "--request", prompt, "resolve")
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = {"format": output, "style": style, "templates": templates}
                if len(templates) > 1:
                    expected["multiple"] = True
                self.assertEqual(json.loads(result.stdout), expected)

    def test_lifecycle_views_reject_invalid_scope_association_and_impact(self):
        for name, field, value, diagnostic in (
            ("use-case", "scope", "absent", "系统边界"),
            ("system-context", "scope", "absent", "系统边界"),
            ("change-impact", "focus", "app", "从变更节点可达"),
        ):
            with self.subTest(view=name):
                data = read_template(name)
                draw.validate(data)
                data[field] = value
                with self.assertRaisesRegex(ValueError, diagnostic):
                    draw.validate(data)
        data = read_template("use-case")
        data["edges"][0]["style"] = "normal"
        with self.assertRaisesRegex(ValueError, "无箭头"):
            draw.validate(data)

    def test_lifecycle_contract_checks_scope_and_relation_label(self):
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            (root / "design.md").write_text("售后系统请求原路退款。", encoding="utf-8")
            contract = root / "contract.json"
            payload = {
                "kind": "system-context",
                "references": [{"file": "design.md", "contains": "原路退款"}],
                "nodes": ["refund-system", "payment"],
                "boundaries": ["system-boundary"],
                "membership": [{"group": "system-boundary", "node": "refund-system"}],
                "connections": [{"from": "refund-system", "to": "payment", "contains": "创建订单"}],
            }
            contract.write_text(json.dumps(payload), encoding="utf-8")
            cmd = ("--request", "画系统上下文图", "deliver", TEMPLATES / "system-context.json",
                   "--contract", contract, "-o", root / "out.png")
            result = run(ROUTER, cwd, *cmd)
            self.assertIn("缺少约定连线", result.stderr)
            self.assertFalse((root / "out.png").exists())

    def test_interaction_routes_by_requested_participants(self):
        cases = [
            ("画售后业务交互图", ["business-interaction"]),
            ("画业务交互图，包含请求来源、服务、缓存和 MQ", ["business-interaction"]),
            ("画含MQ的业务交互图", ["business-interaction"]),
            ("业务交互图，以及服务调用图，展示 MQ", ["business-interaction", "service-interaction"]),
            ("画业务交互架构图，展示订单与发运单的交接", ["business-interaction"]),
            ("用 Mermaid 绘制交互架构图，展示订单 API 和仓配消息队列", ["service-interaction"]),
            ("画交互架构图，展示库存接口和仓配回调", ["service-interaction"]),
            ("画系统交互架构图", ["service-interaction"]),
            ("画系统间交互架构图", ["service-interaction"]),
            ("画企业整体架构图，标出服务调用以及共享平台", ["architecture-application"]),
        ]
        for request, templates in cases:
            with self.subTest(request=request):
                result = run(ROUTER, SKILLS, "--request", request, "resolve")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["templates"], templates)

    def test_flow_aligns_action_and_terminal_with_their_branch(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            source = root / "flow.json"
            out = root / "flow.png"
            nodes = [
                {"id":"D","label":"通过？","x":50,"y":90,"w":152,"h":80,"tone":"sand","shape":"decision"},
                {"id":"P","label":"写入","x":320,"y":81,"w":150,"h":60,"tone":"blue"},
                {"id":"E","label":"完成","x":357,"y":229,"w":96,"h":50,"tone":"sage"},
                {"id":"F","label":"退出","x":70,"y":229,"w":112,"h":50,"tone":"rust"},
            ]
            edges = [
                {"from":"D","to":"P","points":[[202,130],[320,130]],"label":"通过","labelAt":[255,117],"style":"normal"},
                {"from":"D","to":"F","points":[[126,170],[126,229]],"label":"拒绝","labelAt":[150,205],"style":"negative"},
                {"from":"P","to":"E","points":[[395,141],[395,229]],"style":"normal"},
            ]
            source.write_text(json.dumps(dict(type="flow-view", perspective="business", nodes=nodes,
                                              edges=edges, entrypoints=["D"], terminals=["E","F"]), ensure_ascii=False))
            cmd = ("render", source, "-o", out)
            result = run(ROUTER, cwd, *cmd, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(draw.read_json(draw.proof_path(out))["alignment_repairs"], [
                {"node":"P","axis":"y","before":81,"after":100},
                {"node":"E","axis":"x","before":357,"after":347},
            ])

    def test_structured_views_align_regular_steps_and_center_the_arrow(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        views = [
            {"type": "flow-view", "perspective": "business",
             "entrypoints": ["A"], "terminals": ["C"]},
            {"type": "architecture-view", "view": "tech", "perspective": "tech"},
            {"type": "architecture-view", "view": "service-interaction", "perspective": "tech"},
        ]
        with tempfile.TemporaryDirectory() as cwd:
            source = Path(cwd) / "source.json"
            target = Path(cwd) / "out.png"
            for view in views:
                with self.subTest(view=view):
                    nodes = [
                        {"id": "A", "label": "入口", "x": 40, "y": 30, "w": 120, "h": 60, "tone": "blue"},
                        {"id": "B", "label": "处理", "x": 54, "y": 150, "w": 120, "h": 60, "tone": "blue"},
                        {"id": "C", "label": "完成", "x": 40, "y": 270, "w": 120, "h": 60, "tone": "sage"},
                    ]
                    edges = [
                        {"from": "A", "to": "B", "points": [[114,90],[114,150]],
                         "label": "请求", "labelAt": [137,124], "style": "normal"},
                        {"from": "B", "to": "C", "points": [[114,210],[114,270]],
                         "label": "结果", "labelAt": [137,244], "style": "normal"},
                    ]
                    source.write_text(json.dumps(dict(view, nodes=nodes, edges=edges)), encoding="utf-8")
                    result = run(ROUTER, cwd, "render", source, "-o", target, "--keep-receipts")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    receipt = draw.read_json(draw.proof_path(target))
                    self.assertEqual(receipt["alignment_repairs"], [
                        {"node": "B", "axis": "x", "before": 54, "after": 40},
                    ])

            nodes[1]["keepPosition"] = True
            edges[0]["points"] = [[96,90],[96,150]]
            edges[1]["keepBends"] = True
            source.write_text(json.dumps(dict(views[-1], nodes=nodes, edges=edges)), encoding="utf-8")
            result = run(ROUTER, cwd, "render", source, "-o", target, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            receipt = draw.read_json(draw.proof_path(target))
            self.assertNotIn("alignment_repairs", receipt)
            self.assertEqual(receipt["route_repairs"], [{
                "edge": 1, "before": [[96,90],[96,150]], "after": [[114,90],[114,150]], "reason": "center",
            }])

    def test_flow_spacing_gate_and_merge_ports(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source = Path(cwd) / "flow.json"
            out = Path(cwd) / "flow.png"
            cmd = ("render", source, "-o", out)
            flow = geometry_fixture("flow-layout")
            flow["nodes"] = flow["nodes"][:2]
            flow["edges"] = flow["edges"][:1]
            flow["terminals"] = ["review"]
            flow["nodes"][1]["y"] = 158
            flow["edges"][0]["points"][-1][1] = 158
            source.write_text(json.dumps(flow), encoding="utf-8")
            rejected = run(ROUTER, cwd, *cmd, "--no-repair")
            self.assertIn("节点间距太小", rejected.stderr)
            self.assertFalse(out.exists())
            result = run(ROUTER, cwd, *cmd, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            changes = draw.read_json(draw.proof_path(out))["spacing_repairs"]
            self.assertEqual((changes[0]["gapBefore"], changes[0]["gapAfter"]), (8, 28))

            flow = geometry_fixture("flow-layout")
            flow["edges"][-2]["points"] = [[313, 572], [313, 645]]
            source.write_text(json.dumps(flow), encoding="utf-8")
            rejected = run(ROUTER, cwd, *cmd)
            self.assertIn("汇合箭头贴近边角", rejected.stderr)

    def test_er_request_and_cardinality(self):
        result = run(ROUTER, SKILLS, "--request", "画数据库关系图和数据架构图", "resolve")
        self.assertEqual(json.loads(result.stdout)["templates"], ["entity-relationship", "architecture-data"])
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            (root / "design.md").write_text("一位客户可以有多笔订单", encoding="utf-8")
            contract = root / "contract.json"
            contract.write_text(json.dumps({
                "kind": "entity-relationship", "nodes": ["CUSTOMER", "SALES_ORDER"],
                "references": [{"file": "design.md", "contains": "多笔订单"}],
                "relations": [{"from": "CUSTOMER", "cardinality": "||..||", "to": "SALES_ORDER"}],
            }), encoding="utf-8")
            result = run(ROUTER, cwd, "deliver", TEMPLATES / "entity-relationship.mmd",
                         "--contract", contract, "-o", root / "out.png")
            self.assertIn("ER 关系或基数不符", result.stderr)

    def test_flow_merges_same_target_with_one_centered_arrow(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source, target = (Path(cwd) / name for name in ("flow.json", "out.png"))
            data = geometry_fixture("flow-layout")
            source.write_text(json.dumps(data), encoding="utf-8")
            result = run(ROUTER, cwd, "render", source, "-o", target, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(draw.read_json(draw.proof_path(target))["merges"], [
                {"to": "done", "edges": [9, 10], "join": [410, 607], "tip": [410, 645]},
            ])
            data["edges"][-1]["keepBends"] = True
            source.write_text(json.dumps(data), encoding="utf-8")
            result = run(ROUTER, cwd, "render", source, "-o", target, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("merges", draw.read_json(draw.proof_path(target)))

    def test_request_routes_each_diagram_when_modes_differ(self):
        request = "标准业务架构图，另出一张手绘流程图，再用马瑞画时序图"
        result = run(ROUTER, SKILLS, "--request", request, "resolve")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["diagrams"], [
            {"template": "architecture-business", "format": "png", "style": "standard"},
            {"template": "flow-layout", "format": "png", "style": "hand"},
            {"template": "sequence", "format": "mermaid", "style": None},
        ])

    def test_scaffold_keeps_existing_source_unless_forced(self):
        with tempfile.TemporaryDirectory() as cwd:
            output = Path(cwd) / "source.json"
            original = '{"note":"已写好的源稿"}'
            output.write_text(original, encoding="utf-8")
            args = ("scaffold", "flowchart", "-o", output)
            result = run(ROUTER, cwd, *args)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(output.read_text(encoding="utf-8"), original)
            result = run(ROUTER, cwd, *args, "--force")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(draw.read_json(output)["type"], "flow-view")

    def test_flow_requires_connected_paths_and_declared_direction(self):
        source = read_template("flow-sequence")
        removed = source["edges"].pop(2)
        with self.assertRaisesRegex(ValueError, "断开"):
            draw.validate(source)
        removed["from"], removed["to"] = removed["to"], removed["from"]
        removed["points"].reverse()
        source["edges"].insert(2, removed)
        with self.assertRaisesRegex(ValueError, "从起点无法到达"):
            draw.validate(source)

    def test_default_png_rejects_mermaid_flows_before_render(self):
        with tempfile.TemporaryDirectory() as cwd:
            path = Path(cwd)
            flow = "flowchart TD\n    precheck --> Z\n"
            sources = {"old.mmd": flow,
                       "old.md": f"{chr(96)*3}mermaid\n{flow}{chr(96)*3}\n",
                       "old.json": json.dumps({"type": "mermaid", "source": flow})}
            for name, content in sources.items():
                with self.subTest(name=name):
                    source = path / name
                    source.write_text(content, encoding="utf-8")
                    result = run(ROUTER, path, "render", source, "-o", path / "out.png")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("flow-layout 或 flow-sequence", result.stderr)
                    self.assertFalse((path / "out.png").exists())

        layered = (TEMPLATES / "layered-architecture.mmd").read_text(encoding="utf-8")
        draw.check_legacy_flow(layered)
        with self.assertRaisesRegex(ValueError, "flow-layout"):
            draw.check_legacy_flow(layered + "\nL00 --> L10\n")

    def test_flow_requires_declarations_and_rejects_reference_endpoints(self):
        for field in ("entrypoints", "terminals"):
            source = read_template("flow-sequence")
            del source[field]
            with self.assertRaisesRegex(ValueError, field):
                draw.validate(source)

        source = read_template("flow-sequence")
        source["terminals"].append(source["entrypoints"][0])
        with self.assertRaisesRegex(ValueError, "终点不能有出边"):
            draw.validate(source)

        source = read_template("flow-sequence")
        terminal = next(n for n in source["nodes"] if n["id"] == source["terminals"][0])
        terminal["label"] = "↪ 起点"
        with self.assertRaisesRegex(ValueError, "回线须连接实际节点"):
            draw.validate(source)

    def test_small_endpoint_and_label_repairs_are_checked_and_recorded(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source = Path(cwd) / "interaction.json"
            target = Path(cwd) / "interaction.png"
            data = read_template("business-interaction")
            edge = data["edges"][0]
            edge["points"][0][0] += 4
            edge["labelAt"] = [224, 173]
            original = json.dumps(data, ensure_ascii=False)
            source.write_text(original, encoding="utf-8")
            command = ["--request", "画业务交互图", "render", source, "-o", target]
            result = run(ROUTER, cwd, *command, "--no-repair")
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(target.exists())
            result = run(ROUTER, cwd, *command, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            evidence = draw.read_json(draw.proof_path(target))
            self.assertEqual(evidence["repairs"][0]["endpoint"], "from")
            self.assertEqual(evidence["label_repairs"][0]["edge"], 1)
            self.assertEqual(source.read_text(encoding="utf-8"), original)
            self.assertEqual(run(ROUTER, cwd, *command, "--verify").returncode, 0)

    def test_flow_edge_label_avoids_its_own_line_and_removes_a_safe_detour(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source = Path(cwd) / "flow.json"
            target = Path(cwd) / "flow.png"
            data = geometry_fixture("flow-sequence")
            edge = data["edges"][0]
            edge.update(points=[[203, 182], [221, 182], [221, 197], [241, 197]],
                        label="交接", labelAt=[222, 187])
            source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            cmd = ("render", source, "-o", target)
            rejected = run(ROUTER, cwd, *cmd, "--no-repair")
            self.assertIn("压住连线", rejected.stderr)
            repaired = run(ROUTER, cwd, *cmd, "--keep-receipts")
            self.assertEqual(repaired.returncode, 0, repaired.stderr)
            receipt = draw.read_json(draw.proof_path(target))
            self.assertEqual(receipt["route_repairs"][0]["after"], [[203, 182], [241, 182]])
            self.assertEqual(receipt["label_repairs"][0]["edge"], 1)

    def test_monochrome_is_scoped_to_the_requested_diagram(self):
        cases = (
            ("流程图不配色", {"format":"png", "style":"standard", "templates":["flow-layout"], "monochrome":True}),
            ("画流程图和技术架构图，流程图不配色", {
                "format":None, "style":None, "templates":["flow-layout","architecture-tech"],
                "multiple":True, "diagrams":[
                    {"template":"flow-layout", "format":"png", "style":"standard", "monochrome":True},
                    {"template":"architecture-tech", "format":"png", "style":"standard"},
                ],
            }),
        )
        for request, expected in cases:
            with self.subTest(request=request):
                result = run(ROUTER, SKILLS, "--request", request, "resolve")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), expected)

    def test_monochrome_png_and_receipt(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            out = Path(cwd) / "mono.png"
            cmd = ("render", TEMPLATES / "architecture-tech.json", "-o", out)
            result = run(ROUTER, cwd, "--request", "技术架构图不配色", *cmd, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(draw.read_json(draw.proof_path(out))["monochrome"])
            self.assertEqual(run(ROUTER, cwd, *cmd, "--monochrome", "--verify").returncode, 0)
            self.assertNotEqual(run(ROUTER, cwd, *cmd, "--verify").returncode, 0)
            self.assertEqual(set(Path(cwd).iterdir()), {out, draw.proof_path(out)})

    def test_template_previews_match_sources_and_renderer(self):
        result = run(SKILLS / "scripts/previews.py", SKILLS)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_every_template_has_a_png_preview_for_each_supported_style(self):
        signature = b"\x89PNG\r\n\x1a\n"
        for source in sorted(TEMPLATES.iterdir()):
            if source.suffix not in (".json", ".mmd"):
                continue
            styles = ("standard",) if source.stem in ("layered-architecture", "entity-relationship") else ("standard", "hand")
            for style in styles:
                with self.subTest(style=style, template=source.name):
                    with (TEMPLATES.parent / style / f"{source.stem}.png").open("rb") as preview:
                        self.assertEqual(preview.read(8), signature)

    def test_router_selects_templates_and_rejects_an_unknown_one(self):
        with tempfile.TemporaryDirectory() as cwd:
            for style in ("standard", "hand"):
                for alias, expected in (("flowchart", "flow-view"), ("architecture", "architecture-view")):
                    with self.subTest(style=style, alias=alias):
                        output = Path(cwd) / f"{style}-{alias}.json"
                        result = run(ROUTER, cwd, "--style", style, "scaffold", alias, "-o", output)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(draw.read_json(output)["type"], expected)
            for style in ("standard", "hand"):
                for template, extension in (("sequence", ".mmd"), ("swimlane", ".json")):
                    output = Path(cwd) / (style + "-" + template + extension)
                    result = run(ROUTER, cwd, "--style", style, "scaffold", template, "-o", output)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertGreater(output.stat().st_size, 0)
            result = run(ROUTER, cwd, "scaffold", "missing", "-o", output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("未知模板", result.stderr)

    def test_mermaid_message_over_active_middle_participant_blocks_delivery(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source, target = Path(cwd) / "input.mmd", Path(cwd) / "output.mmd"
            body = ("sequenceDiagram\n    participant A\n    participant B\n    participant C\n"
                    "    A->>+B: 开始核对\n    A->>C: 确认库存预占并登记发货任务\n"
                    "    B-->>-A: 完成核对\n")
            cmd = ("render", source, "--format", "Mermaid", "-o", target)
            source.write_text(body.replace("A->>C", "B->>C"), encoding="utf-8")
            valid = run(ROUTER, cwd, *cmd)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            original = target.read_bytes()
            source.write_text(body, encoding="utf-8")
            rejected = run(ROUTER, cwd, *cmd)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("消息文字遮挡激活条", rejected.stderr)
            self.assertEqual(target.read_bytes(), original)

    def test_return_label_must_clear_its_route_before_publication(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source, target = Path(cwd) / "return.json", Path(cwd) / "return.png"
            data = geometry_fixture("flow-layout")
            edge = next(edge for edge in data["edges"] if edge.get("style") == "return")
            edge["label"] = "补齐凭证后重新核对"
            cmd = ("render", source, "-o", target, "--no-repair")
            source.write_text(json.dumps(data), encoding="utf-8")
            valid = run(ROUTER, cwd, *cmd)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            original = target.read_bytes()
            edge["labelAt"][1] = edge["points"][-1][1] + 4
            source.write_text(json.dumps(data), encoding="utf-8")
            rejected = run(ROUTER, cwd, *cmd)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("压住连线", rejected.stderr)
            self.assertEqual(target.read_bytes(), original)

    def test_invalid_return_and_unlabelled_decision_stop_before_render(self):
        source = read_template("flow-layout")
        next(edge for edge in source["edges"] if edge.get("style") == "return")["to"] = "missing"
        with self.assertRaisesRegex(ValueError, "真实节点"):
            draw.validate(source)

        source = read_template("flow-layout")
        route = next(edge["points"] for edge in source["edges"] if edge.get("style") == "return")
        axis = 0 if route[-1][1] == route[-2][1] else 1
        route[-1][axis] += 12
        with self.assertRaisesRegex(ValueError, "未贴住"):
            draw.validate(source)

        source = read_template("flow-layout")
        edge = next(edge for edge in source["edges"] if edge.get("label") == "是")
        del edge["label"]
        with self.assertRaisesRegex(ValueError, "条件标签"):
            draw.validate(source)

    def test_router_exports_business_interaction_as_mermaid(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source = TEMPLATES / "business-interaction.json"
            target = Path(cwd) / "interaction.mmd"
            for alias in ("美人鱼图", "默梅德", "马瑞", "马么瑞"):
                with self.subTest(alias=alias):
                    result = run(ROUTER, cwd, "render", source, "--format", alias, "-o", target)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    text = target.read_text(encoding="utf-8")
                    self.assertTrue(text.startswith("%% diagram-studio: business-interaction\nflowchart "))
                    self.assertIn("提交退货申请", text)
                    self.assertIn("原路退款", text)
                    self.assertEqual(list(Path(cwd).iterdir()), [target])
            bad = Path(cwd) / "bad.mmd"
            bad.write_text("not-a-diagram", encoding="utf-8")
            result = run(ROUTER, cwd, "render", bad, "--format", "Mermaid", "-o", target)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(target.read_text(encoding="utf-8"), text)
            semantic = Path(cwd) / "semantic.json"
            semantic.write_text(json.dumps({
                "type": "flow-view",
                "nodes": [{"id": "start", "label": "开始"}, {"id": "end", "label": "完成"}],
                "edges": [{"from": "start", "to": "end"}],
            }), encoding="utf-8")
            result = run(ROUTER, cwd, "render", semantic, "--format", "mermaid", "-o", target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("N1 --> N2", target.read_text(encoding="utf-8"))

    def test_inline_mermaid_produces_no_files(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            code = "flowchart LR\n    Start --> Done\n"
            command = [sys.executable, str(ROUTER), "--request", "画马瑞流程图",
                       "render", "-", "-o", "-"]
            for source, succeeds in ((code, True), ("not-a-diagram", False)):
                with self.subTest(succeeds=succeeds):
                    result = subprocess.run(command, cwd=cwd, input=source, capture_output=True,
                                            text=True, timeout=20)
                    self.assertEqual(result.returncode == 0, succeeds, result.stderr)
                    self.assertEqual(result.stdout, code if succeeds else "")
                    self.assertEqual(list(Path(cwd).iterdir()), [])
            source = Path(cwd) / "diagram.mmd"
            png = Path(cwd) / "diagram.png"
            source.write_text(code, encoding="utf-8")
            result = run(ROUTER, cwd, "--request", "把 Mermaid 流程图转成图片",
                         "render", source, "-o", png)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(png.is_file())

    def test_mermaid_requires_renderable_svg(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source = Path(cwd) / "bad.mmd"
            target = Path(cwd) / "diagram.mmd"
            preview = Path(cwd) / "preview.svg"
            for code, error in (
                ('flowchart LR\nsubgraph G["范围"]\nG\nend\nG --> B\n', "cycle"),
                ("flowchart LR\n", "缺少可见图形"),
                ('%%{init: {"sequence":{"diagramMarginX":-25}}}%%\nsequenceDiagram\n'
                 'participant A as First service\nparticipant B as Second service\n'
                 'A->>B: Request\n', "标签超出画布"),
            ):
                with self.subTest(code=code):
                    source.write_text(code, encoding="utf-8")
                    result = run(ROUTER, cwd, "render", source, "--format", "mermaid",
                                 "--preview", preview, "-o", target)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(error, result.stderr)
                    self.assertFalse(target.exists())
                    self.assertFalse(preview.exists())

    def test_mermaid_checks_the_requested_diagram_type(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source = Path(cwd) / "draft.mmd"
            source.write_text('flowchart LR\n    Start["Start"] --> Done["Done"]\n', encoding="utf-8")
            target = Path(cwd) / "diagram.mmd"
            result = run(ROUTER, cwd, "--request", "画 Mermaid 时序图", "render", source, "-o", target)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("图种与要求不符", result.stderr)
            self.assertFalse(target.exists())
            result = run(ROUTER, cwd, "--request", "画 Mermaid 时序图", "render",
                         TEMPLATES / "sequence.mmd", "-o", target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(target.is_file())

    def test_single_output_rejects_multi_diagram_requests(self):
        with tempfile.TemporaryDirectory() as cwd:
            source = TEMPLATES / "flow-sequence.json"
            out = Path(cwd) / "flow.png"
            for request in ("画流程图和时序图", "画两张流程图", "画流程图，另画流程图",
                            "画一张流程图和一张流程图", "画一张标准流程图和一张手绘时序图"):
                with self.subTest(request=request):
                    plan = run(ROUTER, cwd, "--request", request, "resolve")
                    self.assertEqual(plan.returncode, 0, plan.stderr)
                    self.assertIs(json.loads(plan.stdout)["multiple"], True)
                    for command, flags in (("render", ()), ("deliver", ("--contract", "unused.json"))):
                        result = run(ROUTER, cwd, "--request", request, command, source, "-o", out, *flags)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("多张图", result.stderr)
                        self.assertFalse(out.exists())

    def test_requested_kind_is_checked_before_publication_and_again_on_verify(self):
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            cases = (
                ("技术架构图", "flow-sequence.json", "png"),
                ("业务架构图", "architecture-tech.json", "png"),
                ("时序图", "flow-sequence.json", "png"),
                ("流程图", "sequence.mmd", "png"),
                ("技术架构图", "sequence.mmd", "mmd"),
                ("流程图", "architecture-tech.json", "mmd"),
            )
            for request, template, suffix in cases:
                with self.subTest(request=request, source=template, suffix=suffix):
                    out = root / ("out." + suffix)
                    fmt = "mermaid" if suffix == "mmd" else "png"
                    result = run(ROUTER, cwd, "--request", request, "render", TEMPLATES / template,
                                 "-o", out, "--format", fmt)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("图种与要求不符", result.stderr)
                    self.assertFalse(out.exists())

            try:
                draw.find_browser()
            except ValueError:
                self.skipTest("未安装浏览器")
            for request, template, wrong in (
                ("再画一张流程图", "flow-sequence.json", "时序图"),
                ("技术架构图", "architecture-tech.json", "应用架构图"),
                ("时序图", "sequence.mmd", "流程图"),
            ):
                with self.subTest(request=request):
                    png = root / (Path(template).stem + ".png")
                    args = ("render", TEMPLATES / template, "-o", png)
                    result = run(ROUTER, cwd, "--request", request, *args, "--keep-receipts")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    verified = run(ROUTER, cwd, "--request", request, *args, "--verify")
                    self.assertEqual(verified.returncode, 0, verified.stderr)
                    rejected = run(ROUTER, cwd, "--request", wrong, *args, "--verify")
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertIn("图种与要求不符", rejected.stderr)

    def test_native_architecture_requires_a_matching_flowchart_declaration(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source = Path(cwd) / "draft.mmd"
            out = Path(cwd) / "out.mmd"
            graph = "flowchart LR\n    subgraph Domain[技术服务]\n        A[网关] --> B[应用]\n    end\n"
            args = ("--request", "画 Mermaid 技术架构图", "render", source, "-o", out)
            for declaration in ("", "%% diagram-studio: architecture-business\n"):
                source.write_text(declaration + graph, encoding="utf-8")
                result = run(ROUTER, cwd, *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("图种与要求不符", result.stderr)
                self.assertFalse(out.exists())
            source.write_text("%% diagram-studio: architecture-tech\n" + graph, encoding="utf-8")
            result = run(ROUTER, cwd, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = run(ROUTER, cwd, "--request", "画 Mermaid 流程图", *args[2:])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("图种与要求不符", result.stderr)
            source.write_text("%% diagram-studio: architecture-tech\nsequenceDiagram\nA->>B: 请求\n",
                              encoding="utf-8")
            result = run(ROUTER, cwd, *args)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("与语法", result.stderr)
            result = run(ROUTER, cwd, "--request", args[1], "render",
                         TEMPLATES / "architecture-tech.json", "-o", source)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(source.read_text(encoding="utf-8").startswith("%% diagram-studio: architecture-tech\n"))
            result = run(ROUTER, cwd, *args)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_native_mermaid_examples_render_and_publish_svg_preview(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            preview = Path(cwd) / "preview.svg"
            sources = [("references/mermaid.md", 3), ("README.md", 1), ("README.en.md", 1)]
            sources.extend((template.relative_to(SKILLS).as_posix(), None)
                           for template in sorted(TEMPLATES.glob("*.mmd")))
            for name, count in sources:
                source = SKILLS / name
                text = source.read_text(encoding="utf-8")
                if count is None:
                    examples = [text.strip() + "\n"]
                else:
                    examples = re.findall(r"^```mermaid\n(.*?)^```$", text, re.M | re.S)
                    self.assertEqual(len(examples), count)
                for index, code in enumerate(examples, 1):
                    with self.subTest(source=name, block=index):
                        selection = () if count is None else ("--only", index)
                        result = run(ROUTER, cwd, "render", source, *selection,
                                     "--format", "mermaid", "--preview", preview, "-o", "-")
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stdout, code)
                        svg = ElementTree.parse(preview).getroot()
                        self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
                        self.assertTrue(svg.attrib["viewBox"])

    def test_standard_checks_only_the_selected_markdown_block(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source = Path(cwd) / "multiple.md"
            target = Path(cwd) / "diagram.png"
            sequence = (TEMPLATES / "sequence.mmd").read_text(encoding="utf-8").rstrip()
            fence = chr(96) * 3
            source.write_text(
                f"{fence}mermaid\nflowchart LR\nA[有待处理的旧图]\n{fence}\n\n"
                f"{fence}mermaid\n{sequence}\n{fence}\n", encoding="utf-8")
            cmd = ("render", source, "--only", "2", "-o", target)
            result = run(ROUTER, cwd, *cmd, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(run(ROUTER, cwd, *cmd, "--verify").returncode, 0)

    def test_overlap_between_edges_or_labels_blocks_publication(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            source = Path(cwd) / "interaction.json"
            target = Path(cwd) / "interaction.png"
            data = read_template("business-interaction")
            other = deepcopy(data["edges"][1])
            other["label"] = "并行请求"
            data["edges"].append(other)
            data["edges"][0]["labelAt"] = other["labelAt"]
            source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result = run(ROUTER, cwd, "render", source, "-o", target, "--no-repair")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("连线重叠", result.stderr)
            self.assertIn("与其他标签重叠", result.stderr)
            self.assertFalse(target.exists())

    def test_route_does_not_write_bytecode(self):
        with tempfile.TemporaryDirectory() as cwd:
            scripts = Path(cwd) / "scripts"
            shutil.copytree(SKILLS / "scripts", scripts, ignore=shutil.ignore_patterns("__pycache__"))
            env = dict(os.environ)
            env.pop("PYTHONDONTWRITEBYTECODE", None)
            result = subprocess.run(
                [sys.executable, str(scripts / "route.py"), "resolve"],
                env=env, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(list(scripts.rglob("*.pyc")))

    @unittest.skipIf(os.name == "nt", "需要 POSIX SIGTERM")
    def test_terminated_render_cleans_its_work_directory(self):
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            browser = root / "chrome"
            marker = root / "browser-started"
            browser.write_text('#!/bin/sh\n: > "$DIAGRAM_TEST_MARKER"\nexec sleep 30\n', encoding="utf-8")
            browser.chmod(0o700)
            output = root / "output"
            output.mkdir()
            target = output / "out.png"
            env = dict(os.environ, CHROME=str(browser), DIAGRAM_TEST_MARKER=str(marker))
            command = [sys.executable, str(ROUTER), "render",
                       str(TEMPLATES / "flow-layout.json"), "-o", str(target)]
            with subprocess.Popen(command, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) as proc:
                try:
                    end = time.monotonic() + 10
                    while not marker.exists() and proc.poll() is None and time.monotonic() < end:
                        time.sleep(0.02)
                    self.assertTrue(marker.exists())
                    proc.terminate()
                    _, error = proc.communicate(timeout=10)
                    self.assertEqual(proc.returncode, 143, error)
                finally:
                    if proc.poll() is None:
                        proc.kill()
            self.assertEqual(list(output.iterdir()), [])

    def test_line_over_group_title_blocks_publication(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            root = Path(cwd)
            source, out = root / "architecture.json", root / "out.png"
            data = {
                "type": "architecture-view", "view": "tech", "perspective": "tech",
                "groups": [{"id":"group", "label":"业务协调", "tone":"blue", "style":"header",
                            "x":220, "y":48, "w":200, "h":140}],
                "nodes": [
                    {"id":"a", "label":"入口", "tone":"gray", "x":40, "y":50, "w":120, "h":46},
                    {"id":"b", "label":"服务", "tone":"blue", "x":460, "y":50, "w":120, "h":46},
                ],
                "edges": [{"from":"a", "to":"b", "style":"normal", "points":[[160,73],[460,73]]}],
            }
            source.write_text(json.dumps(data), encoding="utf-8")
            command = ("render", source, "-o", out)
            result = run(ROUTER, cwd, *command)
            self.assertIn("连线或箭头遮挡分组标题", result.stderr)
            self.assertFalse(out.exists())
            data["groups"][0]["y"] = 100
            source.write_text(json.dumps(data), encoding="utf-8")
            result = run(ROUTER, cwd, *command)
            self.assertEqual(result.returncode, 0, result.stderr)

            data["groups"][0].update(y=48, strong=True)
            for node in data["nodes"]:
                node["y"] = 69
            data["edges"][0].update(points=[[160,92],[460,92]], label="调度结果", labelAt=[365,78])
            source.write_text(json.dumps(data), encoding="utf-8")
            result = run(ROUTER, cwd, *command, "--no-repair")
            self.assertIn("与标题底色对比度不足", result.stderr)
            result = run(ROUTER, cwd, *command, "--keep-receipts")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(draw.read_json(draw.proof_path(out))["label_repairs"])

    def test_no_browser_cannot_publish_png_or_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = TEMPLATES / "architecture-business.json"
            out = root / "out.png"
            with patch.object(sys, "argv", ["draw.py", str(source), "-o", str(out)]), \
                    patch.object(draw, "find_browser", side_effect=ValueError("缺少浏览器")):
                self.assertEqual(draw.main(), 1)
            self.assertFalse(out.exists())
            self.assertFalse(draw.proof_path(out).exists())
            self.assertEqual(list(root.iterdir()), [])

    def test_render_and_reject_a_changed_png_from_another_directory(self):
        try:
            draw.find_browser()
        except ValueError:
            self.skipTest("未安装浏览器")
        with tempfile.TemporaryDirectory() as cwd:
            for style in ("standard", "hand"):
                with self.subTest(style=style):
                    source = Path(cwd) / f"{style}.json"
                    output = Path(cwd) / (style + ".png")
                    scaffold = run(ROUTER, cwd, "scaffold", "flow-sequence", "-o", source)
                    self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
                    command = ("--style", style, "render", source, "-o", output)
                    result = run(ROUTER, cwd, *command, "--keep-receipts")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("四边留白 24 px", result.stdout)
                    verify = run(ROUTER, cwd, *command, "--verify")
                    self.assertEqual(verify.returncode, 0, verify.stderr)
                    other = "hand" if style == "standard" else "standard"
                    wrong = run(ROUTER, cwd, "--style", other, *command[2:], "--verify")
                    self.assertNotEqual(wrong.returncode, 0)
                    with output.open("ab") as file:
                        file.write(b"changed")
                    verify = run(ROUTER, cwd, *command, "--verify")
                    self.assertNotEqual(verify.returncode, 0)


if __name__ == "__main__":
    unittest.main()
