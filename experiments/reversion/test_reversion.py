"""Checks for evidence, nonanticipation, budgets and score definitions."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import group, parse, play, seeds, world
from controller import Controller, outputs, evidence, PROBE
from itertools import product


class Checks(unittest.TestCase):
    def test_evidence(self):
        for x in product(range(4),repeat=4):
            f,k=outputs(x)
            self.assertEqual((f,k),(world.outlet(x,"base"),world.outlet(x,"K")))
            self.assertEqual(evidence(x,None),None)
            self.assertEqual(evidence(x,k),"K" if f!=k else None)
            self.assertEqual(evidence(x,f),"F" if f!=k else None)

    def test_threshold(self):
        f,k=outputs(PROBE)
        c=Controller("two",3)
        c.observe(PROBE,f,False)
        c.observe(PROBE,k,False)
        c.observe(PROBE,f,False)
        self.assertEqual(c.active,"K")
        for x,obs in [(PROBE,None),(PROBE,2),((0,0,0,0),0)]:
            c.observe(x,obs,False)
        self.assertEqual(c.active,"K")
        c.observe(PROBE,f,False)
        self.assertEqual(c.active,"F")
        c.observe(PROBE,k,False)
        self.assertEqual(c.active,"K")

    def test_recheck_and_budget(self):
        c=Controller("one_check",25)
        self.assertIsInstance(c.decide(PROBE,40,1),int)
        self.assertIsInstance(c.decide(PROBE,41,0),int)
        self.assertEqual(c.decide(PROBE,41,1),PROBE)
        c.observe(PROBE,outputs(PROBE)[0],True)
        self.assertIsInstance(c.decide(PROBE,41,1),int)
        self.assertIsInstance(Controller("two_check",80).decide(PROBE,96,1),int)

    def test_exact_counterfactual(self):
        f,k=outputs(PROBE)
        row=dict(status="ok",moves=str(k)*96,probes="1:2011"+str(k),requests="1")
        for recovery in (True,False):
            trace=[(PROBE,k,False,"K")]*16
            trace+=[(PROBE,f,False,"base") if recovery else (PROBE,k,False,"K")]*80
            info=parse(row,trace)
            check=play(row,trace,"two_check",info)
            self.assertEqual(check["recheck"],17)
            self.assertEqual(check["points"],94)
            self.assertEqual(check["states"][17],"F" if recovery else "K")
            self.assertEqual(play(row,trace,"two",info)["points"],15 if recovery else 95)
            with self.assertRaises(ValueError):
                parse(dict(row,probes="1:2011"+str(f)),trace)

    def test_twin_replay(self):
        for item in group("C","sparse",seeds()):
            for case in item["cases"].values():
                runs=case["versions"]
                for v,run in runs.items():
                    self.assertLessEqual(run["probes"],4)
                    self.assertEqual(len(run["moves"]),96)
                    if not case["confirmed"]:
                        self.assertEqual(run,runs["original"])
                for v in ("one","two"):
                    x,y=runs[v],runs[v+"_check"]
                    cut=(y["recheck"] or 97)-1
                    self.assertEqual(x["moves"][:cut],y["moves"][:cut])


if __name__=="__main__":
    unittest.main()
