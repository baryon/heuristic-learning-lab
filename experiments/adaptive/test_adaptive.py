"""Additional cross-checks for deployment, pairing, and the training simulator."""
from pathlib import Path
from types import SimpleNamespace
import ast
import json
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import stages
from host import ROOT,REPO,G0,policy,rows,load,sha
from probe import apply

sys.path.insert(0,str(REPO/".agents/skills/build-adaptive-rgb/scripts"))
import bundle


class Simulation(unittest.TestCase):
    def test_public_transitions(self):
        # Reconstruct the visible stock, score and capped counts on both policies.
        for v in ("g0","v0","v3"):
            for r in rows("train",v):
                for i,s in enumerate(r["visible"]):
                    w,c = s["water"].copy(),s["count"].copy()
                    p = apply(w,c,s["points"],s["routes"],s["orders"][:2],r["actions"][i])
                    if i==11:
                        self.assertEqual(p,r["score"])
                    else:
                        nxt = r["visible"][i+1]
                        self.assertEqual((w,c,p),(nxt["water"],nxt["count"],nxt["points"]))
                        self.assertEqual(s["orders"][2:],nxt["orders"][:2])

    def test_pair_orientation_and_ties(self):
        for mode in ("stress","standard"):
            pairs = [(a,b) for a,b in zip(rows("blind","g0"),rows("blind","v0"),strict=True)
                     if a["variant"]==mode]
            summary = load(ROOT/"summary.json")["changes"]["blind"]["v0"]["paired"][mode]
            self.assertEqual(len(pairs),300)
            for sign,k in [(1,"gains"),(-1,"losses")]:
                self.assertEqual(sum(((y["score"]>=81)-(x["score"]>=81))==sign for x,y in pairs),summary[k])
            self.assertEqual(sum((y["score"]>=81)-(x["score"]>=81) for x,y in pairs),summary["net"])

    def test_ablation(self):
        source = policy("v0").read_text()
        base = G0.read_text()
        self.assertEqual(source.split("COEFFICIENTS =")[0],base.split("def forecast(")[0])
        self.assertEqual(source.split("def endgame(")[1],base.split("def endgame(")[1])
        expected = tuple(tuple(json.loads(s)["weights"]) for s in (ROOT/"model.jsonl").read_text().splitlines()[1:])
        nodes = [n for n in ast.parse(source).body if isinstance(n,ast.Assign)]
        self.assertEqual(ast.literal_eval(nodes[0].value),expected)


class Package(unittest.TestCase):
    def test_literal_validation(self):
        src = b"def decide(rgb): return 0, ''\nW = ((0, 1.0), (2, 3))"
        for option in ("hybrid","model"):
            self.assertEqual(bundle.inspect_source(src,option,"W")["parameters"],4)
        for option,name in (("code","W"),("hybrid","other"),("model",None)):
            with self.assertRaises(ValueError):
                bundle.inspect_source(src,option,name)
        with self.assertRaises(ValueError):
            bundle.inspect_source(src.replace(b"1.0",b"1e400"),"hybrid","W")

    def test_code_and_budget(self):
        with tempfile.TemporaryDirectory() as d:
            args = SimpleNamespace(task=ROOT.parent/"method/tasks/1",policy=G0,expected=sha(G0),version="example",
                                   route="code",weights=None,out=Path(d)/"play-delta-water-pacts",
                                   max_parameters=0,max_bytes=64)
            with self.assertRaisesRegex(ValueError,"package too large"):
                bundle.build(args)
            self.assertFalse(args.out.exists())
            args.max_bytes = 524288
            bundle.build(args)
            self.assertEqual(sha(args.out/"scripts/policy.py"),sha(G0))
            self.assertEqual(load(args.out/"manifest.json")["weights"]["parameters"],0)
            with self.assertRaises(FileExistsError):
                bundle.build(args)


if __name__=="__main__":
    unittest.main()
