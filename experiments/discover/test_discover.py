"""Independence, opportunity budgets and the hidden series relation."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import (seeds,records,machines,block,windows,drift,ROLES,KINDS,N,HIGH,
                   LENGTH,WIDTH,target,read,visible_counts,R,load)
from discovery import CHECK,confirm,prior_play,revised,history,old_seeds,badge_seeds


class Discover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ss = seeds(2)
        cls.rows = records()

    def test_separation(self):
        known = history().union(old_seeds(),badge_seeds())
        for j,n in enumerate((4,1,N)):
            items = seeds(j)
            self.assertEqual(len(items),n)
            self.assertTrue(known.isdisjoint(items))
            known.update(items)
        self.assertEqual(len(self.rows),N)

    def test_relation(self):
        for s in self.ss:
            points,p = machines(s)
            a = points["same"]
            for key in ("same","different","reverse"):
                for j,(o,m,f,h) in enumerate(p[key][1:],1):
                    flip = key=="different" or (key=="reverse" and j>=a-1)
                    self.assertEqual(m==p[key][j-1][1],(h==HIGH)!=flip)
            self.assertEqual(p["same"][:a-1],p["reverse"][:a-1])
            self.assertNotEqual(p["same"][a-1][1],p["reverse"][a-1][1])
            for k in KINDS:
                for label,(lo,hi) in windows(points[k]).items():
                    self.assertTrue(0<=lo<hi<=LENGTH)
                    self.assertEqual(hi-lo,LENGTH if label=="full" else WIDTH)

    def test_only_observed(self):
        counts = visible_counts()
        for r in ROLES:
            for name,n in (("logs",4*LENGTH),("test",CHECK)):
                self.assertEqual(sum(v["n"] for v in counts[r+"-"+name].values()),n)
                doc = load(R/r/(name+".json"))
                series = doc if name=="logs" else [doc]
                for rows in series:
                    for row in rows:
                        self.assertEqual(len(row),5 if name=="logs" else 4)
                        q,y = row[-2:]
                        self.assertIn(y,(read(q,""),read(q,target(q))))

    def test_probe_replay(self):
        path = machines(seeds(1)[0])[1]["same"]
        for r in ROLES:
            self.assertEqual(confirm(r,path),load(R/r/"test.json"))

    def test_replay(self):
        path = machines(self.ss[0])[1]["same"]
        for r in ROLES:
            for v,f,arm in (("old",prior_play,"auto"),("new",revised,"auto"),("usual",revised,"usual")):
                self.assertEqual(f(r,arm,path),self.rows[0][f"{r}-same-{v}"])

    def test_consistency(self):
        v = block(self.ss[0],self.rows[0])
        for k in KINDS:
            for r in ROLES:
                for version in ("new","old"):
                    p = v[f"{r}-{k}-{version}-full"]
                    self.assertEqual(p["high_n"]+p["low_n"],LENGTH)
                    self.assertLessEqual(p["hit"],v[k+"-refs-full"]["faults"])
                    self.assertLessEqual(p["both"],p["mixed"])
        for k in ("first","last"):
            self.assertFalse(v["B-rise-new-"+k]["mixed"])


if __name__=="__main__":
    unittest.main()
