"""Verification for the saturation experiment."""
import sys
from itertools import product
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import report,records,focus,pair
from run_trial import (ARMS,CAPS,ROLES,N,ORDERS,REV,TOOLS,read,trial,challenge,inputs)
from runner import engine
from frequency import different


class Saturation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stats,cls.detail = report()
        cls.models,cls.answers,cls.preds,cls.tapes,cls.truth = records()

    def test_matched(self):
        labs,rand = inputs()
        self.assertEqual(len(labs),48)
        self.assertEqual(len(rand),96)
        for rows in labs:
            self.assertEqual(len(rows),24)
            for t,y in rows:
                self.assertEqual(len(t),8)
                self.assertEqual(y,trial.read(t,"N2"))
                self.assertTrue(all(read(t,c)==y for c in CAPS))

    def test_settings(self):
        for r in ROLES:
            fn = trial.module(REV/"record"/r/"hypotheses.py",trial.ALLOWED)
            for tape in self.tapes:
                self.assertEqual(read(tape,"full"),fn["primary"](tape))
                self.assertEqual(read(tape,"3"),fn["rival"](tape))
        for cap in CAPS[1:]:
            self.assertEqual(self.tapes[focus(cap)],challenge(cap))
            self.assertEqual(len(set(challenge(cap))),20)
            for t in challenge(cap):
                a,b = read(t,cap),read(t,"full")
                first = next(i for i in range(12) if a[i]!=b[i])
                self.assertEqual(first,2*int(cap)+1)

    def test_frequency(self):
        for n in (6,8):
            # Use two input labels at the longer length and all labels at the shorter one.
            alphabet = "01" if n==8 else TOOLS
            brute = sum(read(t,"3")!=read(t,"full") for t in map("".join,product(alphabet,repeat=n)))
            factor = 10 if n==8 else 1  # At length eight, each disagreement uses exactly two tools.
            self.assertEqual(brute*factor,different(3,n))
        for c in (3,4,5):
            self.assertEqual(different(c,2*c+1),0)
            from math import comb
            self.assertEqual(different(c,2*c+2),40*comb(2*c,c+1))

    def test_interventions(self):
        for r in ROLES:
            for i in range(N):
                for c in ("3","full"):
                    e = [self.detail[f"{r}-{i}-{c}-{a}"] for a in ARMS]
                    self.assertEqual(e[0]["tapes"],e[0]["suggested"])
                    self.assertEqual(e[2]["tapes"],["00001110","43434433"])
                    self.assertEqual(len(set(v["suggested"][0] for v in e)),1)
                    self.assertEqual(len(set(v["models"][0] for v in e)),1)
                    other = self.detail[f"{r}-{i}-full-random"]
                    self.assertEqual(e[1]["tapes"],other["tapes"])

    def test_paired_counts(self):
        self.assertEqual(pair([True,False,False],[False,True,True]),dict(wins=2,losses=1,net=1))
        for r,groups in self.stats["scores"].items():
            for c,g in groups.items():
                for arm,v in g.items():
                    a,b,z = v["uniform"]
                    self.assertEqual(z-a,v["vs_initial"]["net"])
                    self.assertEqual(z-g["random"]["uniform"][-1],v["vs_random"]["net"])
                    self.assertEqual(v["first"]+v["second"]+v["never"],N)
                    self.assertEqual(v["n"],N*ORDERS)
                    if c in ("4","5"):
                        self.assertEqual(v["never"],N)
                        for p,q in zip(v["stress"][c],groups["full"][arm]["stress"][c],strict=True):
                            self.assertLessEqual(p+q,20*N)

    def test_all_distinct_models(self):
        checked = {}
        for j,phase in enumerate(self.models):
            for key,d in phase.items():
                code = key[0]+"1"
                k = code,trial.encoded(d["primary"])
                if k not in checked:
                    fn = engine(code)["predict"]
                    checked[k] = "".join(fn(d["primary"],t) for t in self.tapes)
                self.assertEqual(checked[k],self.preds[f"{j}-{key}"])


if __name__=="__main__":
    unittest.main()
