"""Contract tests for the paired experiment and its partial feedback."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import adapt,windows,forks,trace,block,ROLES,ARMS,TOOLS,LENGTH,WIDTH
from factory import LOW,HIGH,OTHER,fault,machines
from trial_drift import read,targeted,target,play,seeds,records


class Drift(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ss = seeds()
        cls.rows = records()

    def test_blind_spot(self):
        for old in TOOLS:
            lo = [fault(old,n,LOW) for n in range(100)]
            hi = [fault(old,n,HIGH) for n in range(100)]
            self.assertEqual(lo.count(old),LOW)
            self.assertEqual(hi.count(old),HIGH)
            for x in TOOLS.replace(old,""):
                self.assertEqual(lo.count(x),OTHER)
                self.assertEqual(hi.count(x),OTHER)
                t = targeted(x)
                self.assertEqual([read(t,z) for z in lo],[read(t,z) for z in hi])

    def test_tapes(self):
        for old in TOOLS:
            for other in TOOLS.replace(old,""):
                for end in (old,other):
                    self.assertEqual(target(old*6+other*5+end),old)
        with self.assertRaises(ValueError):
            target("0"*12)

    def test_draw(self):
        self.assertEqual(len(self.ss),128)
        for s in self.ss:
            a,b,p = machines(s)
            self.assertTrue(135<=a<=185 and 345<=b<=395)
            self.assertEqual(p["rise"][:a-1],p["low"][:a-1])
            self.assertEqual(p["rise"][a-1:],p["high"][a-1:])
            self.assertEqual(p["pulse"][:b-1],p["rise"][:b-1])
            self.assertEqual(p["pulse"][b-1:],p["low"][b-1:])
            for k,(lo,hi) in windows(a,b).items():
                self.assertTrue(0<=lo<hi<=LENGTH)
                self.assertEqual(hi-lo,LENGTH if k=="full" else WIDTH)

    def test_crossing(self):
        t = "0"*200+"1"*8+"0"*88
        d = adapt(t,201,True)
        self.assertEqual((d["opposite"],d["lag"],d["reversed"]),(1,10,1))
        self.assertEqual(adapt("1"*540,201,True)["opposite"],0)
        self.assertEqual(adapt("0"*540,201,True)["reached"],0)
        self.assertEqual(adapt("1"*288+"0"*8,201,False)["delay"],96)
        self.assertEqual(adapt("1"*289+"0"*7,201,False)["delay"],0)

    def test_feedback(self):
        a,b,p = machines(self.ss[0])
        for r in ROLES:
            for arm in ARMS:
                k = f"{r}-rise-{arm}"
                row = self.rows[0][k]
                self.assertEqual(play(r,arm,p["rise"]),row)
                t = trace(row,p["rise"],arm)
                if arm=="usual":
                    self.assertEqual(t["changed"],"0"*LENGTH)
                bad = dict(row,slots="9"+row["slots"][1:])
                with self.assertRaises(ValueError):
                    trace(bad,p["rise"],arm)

    def test_no_anticipation(self):
        a,b,p = machines(self.ss[0])
        row = self.rows[0]
        block(self.ss[0],row)
        v = row["B-rise-auto"]
        wrong = dict(v,usual=v["usual"][:a-1]+"?"+v["usual"][a:])
        with self.assertRaises(ValueError):
            forks(wrong,row["B-low-auto"],a)

    def test_error_tail(self):
        p = machines(self.ss[0])[2]["rise"]
        row = dict(usual="",proposal="",slots="",error="failed")
        self.assertEqual(trace(row,p,"auto")["hit"],"?"*LENGTH)


if __name__=="__main__":
    unittest.main()
