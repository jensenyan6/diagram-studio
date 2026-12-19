"""Cross-check geometry repairs against the graph and locked routes."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import draw
from logical_layout import arrange


def branches():
    return {
        "type": "flow-view", "perspective": "business",
        "nodes": [{"id": k, "label": label, "x": x, "y": y, "w": 180, "h": 60, "tone": "blue"}
                  for k, label, x, y in (("order","订单核验",260,20), ("stock","核对可用库存",20,200),
                                         ("price","核对实付金额",260,200), ("address","核对收件地址",500,200))],
        "entrypoints":["order"], "terminals":["stock","price","address"],
        "edges":[{"from":"order","to":target,"style":"normal","points":pts}
                 for target,pts in (("stock",[[300,80],[300,130],[110,130],[110,200]]),
                                    ("price",[[350,80],[350,200]]),
                                    ("address",[[400,80],[400,150],[590,150],[590,200]]))],
    }


class LayoutQuality(unittest.TestCase):
    def test_implicit_row_layout_keeps_relations(self):
        spec=branches()
        spec["layout"]={"rows":[[None,"order"],spec["terminals"]]}
        for edge in spec["edges"]:
            del edge["points"]
        before=deepcopy(spec)
        routed=arrange(spec)
        self.assertEqual(spec,before)
        self.assertEqual(len({e["bundle"] for e in routed["edges"]}),1)
        self.assertEqual([e["to"] for e in routed["edges"]],spec["terminals"])
        draw.validate(routed)

    def test_lock_must_be_boolean(self):
        spec=branches()
        spec["edges"][0]["keepBends"]="false"
        with self.assertRaisesRegex(ValueError,"keepBends"):
            draw.validate(spec)

    def render(self, source, **options):
        try:
            draw.find_browser()
        except ValueError as exc:
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            return draw.render_view(source,"standard",root/"test.png",root,**options)

    def test_one_to_three_and_reverse(self):
        spec=branches()
        for join in (False,True):
            if join:
                spec["terminals"],spec["entrypoints"]=spec["entrypoints"],spec["terminals"]
                for edge in spec["edges"]:
                    edge["from"],edge["to"]=edge["to"],edge["from"]
                    edge["points"].reverse()
            before=deepcopy(spec)
            report=self.render(spec,monochrome=join)
            self.assertEqual(spec,before)
            self.assertEqual(report["merges"],[{"to" if join else "from":"order",
                             "join":[350,140],"tip":[350,80],"edges":[1,2,3]}])

    def test_review_does_not_override_locks(self):
        spec=branches()
        for i,n in enumerate(spec["nodes"]):
            n.update(strong=True,semanticRole="check",tone="blue" if i else "sage")
        spec["edges"][0]["keepBends"]=True
        report=self.render(spec)
        self.assertFalse(report["merges"])
        for code in ("SHARED_ROUTE","EMPHASIS","PALETTE"):
            self.assertIn(code,str(report["review"]))
        self.assertFalse(self.render(branches(),allow_repair=False)["merges"])

    def test_unrelated_events_and_blocked_channel(self):
        spec=branches()
        spec["edges"][1]["event"]="separate"
        self.assertFalse(self.render(spec)["merges"])
        spec=branches()
        spec["guides"]=[{"points":[[270,90],[270,190]]}]
        self.assertFalse(self.render(spec)["merges"])

    def test_uneven_terminals_and_redundant_bend(self):
        spec=branches()
        spec["nodes"][2]["y"]+=8
        spec["edges"][1]["points"]=[[350,80],[350,100],[350,208]]
        spec["nodes"][3]["keepPosition"]=True
        report=self.render(spec)
        self.assertEqual(report["alignmentRepairs"],[{"node":"stock","axis":"y","before":200,"after":208}])
        self.assertIn("ALIGNMENT",str(report["review"]))
        self.assertEqual(report["routeRepairs"][0]["reason"],"collinear")

    def test_horizontal_bus_and_whitespace(self):
        spec=branches()
        for n in spec["nodes"]:
            n["x"],n["y"]=n["y"]*3,n["x"]
            n["h"]=180
        for edge in spec["edges"]:
            edge["points"]=[[y*3,x] for x,y in edge["points"]]
        spec["visual"]={"minWidth":5000}
        report=self.render(spec)
        self.assertEqual(report["merges"][0]["tip"],[240,350])
        self.assertIn("WHITESPACE",str(report["review"]))

    def test_target_width_preserves_previous_diagram_when_unreadable(self):
        import json
        import io
        from contextlib import redirect_stderr
        try:
            draw.find_browser()
        except ValueError as exc:
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source,target=root/"flow.json",root/"flow.png"
            source.write_text(json.dumps(branches()),encoding="utf-8")
            target.write_bytes(b"prior diagram")
            errors=io.StringIO()
            with redirect_stderr(errors):
                result=draw.main([str(source),"-o",str(target),"--display-width","180"])
            self.assertNotEqual(result,0)
            self.assertIn("[UNREADABLE]",errors.getvalue())
            self.assertEqual(target.read_bytes(),b"prior diagram")
