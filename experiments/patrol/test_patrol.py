"""Protocol, event boundaries and trace verification."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import (episodes,interval,records,seeds,grade,KINDS,DAYS,streams,
                   BUDGET,TOOLS,read,fixed,N)
from world import probe
from trial import play


class Patrol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = records()
        cls.seeds = seeds()

    def test_probe(self):
        for x in TOOLS:
            t = probe(x)
            for c in ("",*TOOLS):
                self.assertEqual(read(t,c)[:-1],read(t,"")[:-1])
                self.assertEqual(int(read(t,c)[-1]),int(c==x))
        tests = [fixed(i) for i in range(1,DAYS+1) if fixed(i)]
        self.assertEqual(tests,list(map(probe,TOOLS))*2)
        self.assertEqual(len(tests),BUDGET)

    def test_design(self):
        self.assertEqual(len(self.raw),N)
        for seed in self.seeds:
            orders,scenarios = streams(seed)
            self.assertEqual(len(orders),120)
            self.assertTrue(all(len(t)==12 for t in orders))
            self.assertEqual(tuple(scenarios),KINDS)
            self.assertFalse(scenarios["stable"])
            self.assertEqual(scenarios["persist"][0][0],scenarios["brief"][0][0])
            a,b = scenarios["again"]
            self.assertLess(a[1],b[0])
            self.assertNotEqual(a[2],b[2])
            self.assertTrue(all(1<s<e<=121 for v in scenarios.values() for s,e,_ in v))

    def test_boundary(self):
        v = episodes([(2,5,"3"),(7,9,"0")],"-33333--"+("-"*112),{2:[],8:[]},[],[2])
        self.assertEqual(v[0]["hit"],2)
        self.assertEqual(v[0]["reads"],12)
        self.assertFalse(v[0]["guess"])
        self.assertTrue(v[0]["eligible"])
        self.assertIsNone(v[0]["back"])
        self.assertIsNone(v[1]["hit"])
        self.assertFalse(v[1]["eligible"])
        a = episodes([(2,4,"1")],"-11"+"-"*117,{},[],[])[0]
        self.assertEqual(a["back"],4)
        self.assertTrue(a["guess"])

    def test_replay(self):
        orders,scenarios = streams(self.seeds[0])
        for r in "BC":
            for arm in ("auto","periodic","wait"):
                row = self.raw[0]["again-"+r+"-"+arm]
                self.assertEqual(row,play(r,arm,orders,scenarios["again"]))
                self.assertFalse(row["error"])

    def test_paired(self):
        self.assertEqual(interval([2]*4),dict(mean=2,lo=2,hi=2))

    def test_control(self):
        orders = ("012340123401",)*DAYS
        events = [(2,20,"2")]
        row = play(None,"error",orders,events)
        d,_ = grade(row,orders,events,"error")
        self.assertEqual(d["correct"],102)
        self.assertEqual(d["hits"],0)
        self.assertEqual(d["miss"],0)


if __name__=="__main__":
    unittest.main()
