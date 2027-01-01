"""Budget neutrality, pending work, temporal alignment and evidence."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import block,compare,bounds,audit
from repair import (seeds,records,cases,run_one,ROLES,ARMS,WINDOW,DAYS,
                    action,targeted,TOOLS,read)


class Makeup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ss = seeds()
        cls.rows = records()

    def test_queue(self):
        q0,q1,q2 = map(targeted,"012")
        pending = (q1,"0")
        for a in ("once","roll"):
            self.assertEqual(action(a,"","",pending),("",pending))
            self.assertEqual(action(a,q2,"0",pending),(q0,None))
            self.assertEqual(action(a,q2,"",None),(q2,None))
        self.assertEqual(action("once",q2,"",pending),(q1,None))
        self.assertEqual(action("roll",q2,"",pending),(q1,(q2,"0")))
        self.assertEqual(action("roll",q0,"",pending),(q1,None))
        self.assertEqual(action("roll",q1,"",pending),(q1,None))

    def test_design(self):
        self.assertEqual(len(self.ss),200)
        for s in self.ss:
            orders,ev = cases(s)
            self.assertEqual(len(orders),DAYS)
            self.assertEqual(len(ev),10)
            first = ev["clear"][0]
            _,end,old = first
            self.assertEqual(bounds(ev["again"]),(end+20,old))
            self.assertEqual(bounds(ev["clear"]),(end,"-"))
            for group,gap in (("direct",0),("later",20)):
                for x in TOOLS.replace(old,""):
                    events = ev[group+x]
                    self.assertEqual(events[0],first)
                    self.assertEqual(bounds(events),(end+gap,x))
                    self.assertLessEqual(end+gap+WINDOW,DAYS+1)

    def test_replay(self):
        self.assertEqual(len(self.rows),len(self.ss))
        self.assertEqual(run_one(self.ss[0]),self.rows[0])

    def test_competing_targets(self):
        # B, block 7. Only the identity of the second capped tool changes.
        i = 6
        _,ev = cases(self.ss[i])
        rows = self.rows[i]
        for key,expected in (("later2",(1,0)),("again",(0,1))):
            paths = {a:rows[f"B-{key}-{a}"] for a in ARMS}
            audit(paths)
            p = compare(paths,ev[key],"roll")
            self.assertEqual((p["saved"],p["lost"]),expected)
            self.assertEqual(paths["focus"]["checks"]["73"][0],targeted("1"))
            self.assertEqual(paths["roll"]["checks"]["73"][0],targeted("2"))
        for arm in ARMS:
            self.assertEqual(rows[f"B-later2-{arm}"]["states"][:66],rows[f"B-again-{arm}"]["states"][:66])

    def test_stale_reports(self):
        for s,row in zip(self.ss,self.rows,strict=True):
            _,ev = cases(s)
            start,x = bounds(ev["again"])
            for r in ROLES:
                for a in ARMS[1:]:
                    self.assertEqual(row[f"{r}-again-{a}"]["states"][start-2],"-")

    def test_cluster(self):
        b = block(self.ss[0],self.rows[0])
        for r in ROLES:
            self.assertEqual(b[r,"direct"]["focus"]["n"],4)
            self.assertEqual(b[r,"again"]["focus"]["n"],1)
            for g in ("direct","later","again","clear"):
                for a in ("once","roll"):
                    d = b[r,g]
                    pair = d[a+"_pair"]
                    self.assertEqual(pair["wins"]-pair["losses"],d[a]["days"]-d["focus"]["days"])

    def test_ordinary_evidence(self):
        orders,ev = cases(self.ss[103])
        t = orders[68]
        self.assertEqual(t,"322332332323")
        self.assertNotEqual(read(t,""),read(t,ev["again"][1][2]))
        self.assertTrue(all(self.rows[103][r+"-again-"+a]["miss"]==[69] for a in ARMS for r in ROLES))


if __name__=="__main__":
    unittest.main()
