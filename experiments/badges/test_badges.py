"""Matched outcomes, reversed marks and the two-sided discrimination criterion."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import (seeds,records,machines,summary,windows,drift,ROLES,ARMS,
                   KINDS,N,HIGH,LOW,LENGTH,WIDTH)
from relabel import play


class Badges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ss = seeds()
        cls.raw = records()

    def test_visibility(self):
        self.assertEqual(len(self.ss),128)
        self.assertEqual(len(self.raw),N)
        for s in self.ss:
            a,hot,p = machines(s)
            self.assertLessEqual(211,a)
            self.assertLessEqual(a,285)
            self.assertEqual(p["stable"][:a-1],p["swap"][:a-1])
            self.assertEqual(p["late"][:a-1],p["noise"][:a-1])
            self.assertEqual(p["swap"][a-1:],p["late"][a-1:])
            for i,row in enumerate(p["swap"],1):
                self.assertEqual(row[1]==hot,(row[3]==HIGH)==(i<a))
                self.assertTrue(all((row[0],row[2:])==(v[i-1][0],v[i-1][2:]) for v in p.values()))

    def test_time(self):
        for a in (211,285):
            w = windows(a)
            self.assertEqual(w["before"][1],a-1)
            self.assertEqual(w["after"][0],a-1)
            self.assertLessEqual(w["after"][1],w["last"][0])
            self.assertEqual(w["last"],(LENGTH-WIDTH,LENGTH))

    def test_replay(self):
        _,_,p = machines(self.ss[0])
        for r in ROLES:
            for arm in ARMS:
                self.assertEqual(play(r,arm,p["swap"]),self.raw[0][f"{r}-swap-{arm}"])

    def test_common_choices(self):
        for s,row in zip(self.ss,self.raw,strict=True):
            a,_,p = machines(s)
            for r in ROLES:
                for arm in ARMS:
                    for k,h in (("stable","swap"),("late","noise")):
                        self.assertEqual(drift.prefix(row[f"{r}-{k}-{arm}"],a-1),
                                         drift.prefix(row[f"{r}-{h}-{arm}"],a-1))

    def test_balanced_cutoff(self):
        path = [("0","A","",z) for z in [HIGH]*4+[LOW]*4]
        def grade(advice,n=8):
            return summary(dict(hit="0"*8,old=advice,advice=advice,test_old="0"*8),path,0,n)
        self.assertEqual(grade("11101000")["both"],1)
        self.assertEqual(grade("11101000",4)["both"],0)
        self.assertEqual(grade("11001000")["low_only"],1)
        self.assertEqual(grade("11111111")["high_only"],1)
        self.assertEqual(grade("????????")["neither"],1)

    def test_score(self):
        _,_,p = machines(self.ss[1])
        for k in KINDS:
            d = self.raw[1][f"C-{k}-auto"]
            t = drift.trace(d,p[k],"auto")
            v = summary(t,p[k],0,LENGTH)
            self.assertEqual(v["hit"],sum(d["proposal"][j*12]==x[2] for j,x in enumerate(p[k])))
            self.assertEqual(v["high_n"]+v["low_n"],LENGTH)


if __name__=="__main__":
    unittest.main()
