"""Pre-draw correctness checks. Sample only fixtures excluded from the formal draw."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics41 import *


class Checks(unittest.TestCase):
    def test_changes(self):
        for n in range(20):
            t = J.make(n,"standard").table
            for kind in ("echo","notch"):
                d = W.build(t,n,kind)
                self.assertIn(tuple(d["K"]),W.catalogue())
                self.assertNotIn(tuple(d["X"]),W.catalogue())
                self.assertNotEqual(d["old"],d["K"])
                self.assertTrue(unique(t,enumerate_list(d["X"])))
                self.assertEqual(one_band(t).bit_count(),166)

    def test_causality(self):
        d = W.build(J.make(39,"standard").table,39,"notch")
        games = [W.Watch(d,m) for m in MODES]
        for n in range(d["start"]):
            self.assertEqual(len(set(b.image() for b in games)),1)
            for b in games:
                b.step([4,d["old"],[1]*7,0,"watch","original",-1,0])
        self.assertEqual(games[1].image(),games[2].image())
        self.assertNotEqual(games[0].image(),games[2].image())

    def test_protocol(self):
        for kind in ("echo","notch"):
            d = W.build(J.make(0,"stress").table,39,kind)
            for m in MODES:
                for a in ARMS:
                    r = entry((d,m,a))
                    self.assertIsNone(r["error"])
                    t = grade(d,m,a,r)
                    if m.startswith("E") or m=="N":
                        self.assertEqual(bool(t["alarm"]),m!="N" and int(m[1])>=VERSIONS[a][0])
                    if m=="K":
                        self.assertIsNone(t["rejected"])
                    if m=="X" and a=="S":
                        self.assertFalse(t["correct12"])

    def test_failure(self):
        d = W.build(J.make(1,"standard").table,1,"echo")
        t = grade(d,"K","I",dict(obs=[],decisions=[],us=[],error=["forced"]))
        self.assertEqual(t["recovery17"],17)
        self.assertEqual(t["loss"],1600)
        self.assertFalse(t["correct12"])

    def test_paired(self):
        seq = [{"x":x} for x in [1,1,0,1,0]]
        y = [{"x":x} for x in [1,0,1,0,0]]
        rng = random.Random(4101)
        boot = sorted(sum(rng.choices([0,1,-1,1,0],k=5))*20 for _ in range(10000))
        self.assertEqual(compare(seq,y,"x"),dict(net=1,gain=2,regression=1,pp=20,ci=[boot[249],boot[9749]]))


def enumerate_list(t):
    return list(enumerate(t))


if __name__=="__main__":
    unittest.main()
