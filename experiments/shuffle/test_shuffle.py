"""Test matching, assignment, and explanatory cases."""
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import decode,aggregate,paired
from trial import ROOT, N, KINDS, KNOWN, SIZE, ROLES, check, observe, fixed, load, program, sample, config


class Shuffle(unittest.TestCase):
    def test_common(self):
        for r in ROLES:
            self.assertEqual(fixed(r),"32414020")
        signatures = [observe("32414020",k) for k in KINDS]
        self.assertEqual(len(set(signatures)),14)

    def test_records(self):
        stats = load(ROOT/"summary.json")
        for r in ROLES:
            rows = decode(r)
            for b in rows:
                self.assertEqual(set(x["donor"] for x in b.values()),set(KINDS))
                self.assertEqual(Counter(x["modes"]["matched"]["q"] for x in b.values()),
                                 Counter(x["modes"]["shuffled"]["q"] for x in b.values()))
                for x in b.values():
                    self.assertEqual(x["modes"]["fixed"]["left"],1)
            reports = stats[r]
            counts = aggregate(rows,KINDS,False)
            for key,d in reports["all"]["scores"].items():
                self.assertEqual(d["correct"],counts["scores"][key]["correct"])
                self.assertEqual(d["correct"],sum(reports[g]["scores"][key]["correct"]
                                                for g in ("known","hidden")))
                self.assertEqual(d["correct"],sum(reports["by_kind"][k]["scores"][key]["correct"]
                                                for k in KINDS))
                if key!="matched":
                    self.assertAlmostEqual(reports["all"]["scores"]["matched"]["rate"]-d["rate"],
                                           d["matched_minus"]["mean"])
                    self.assertEqual(d["wins"]+d["losses"]+d["ties"],N*len(KINDS))

    def test_example(self):
        # Post-hoc inspection of the two B models in block 1.
        unit = decode("B")[1]["repeat3"]
        env = program("B")[2].__globals__
        play = env["_roll"]
        for mode,expected,count in (("matched",[34,35],18),("shuffled",[35,273],32)):
            a = unit["modes"][mode]
            matches = [i for i,m in enumerate(env["_models"])
                       if play(m,unit["t"])==unit["y"] and play(m,a["q"])==a["z"]]
            self.assertEqual(matches,expected)
            self.assertEqual(a["correct"],count)

    def test_pairing(self):
        seeds,_ = config()
        self.assertEqual(len(seeds),N)
        for seed in seeds:
            units,order = sample(seed)
            self.assertEqual(sorted(order),list(range(len(KINDS))))
            self.assertTrue(all(len(t)==7 and len(q)==8 and len(orders)==SIZE for t,orders,q in units))
        self.assertEqual(paired([1.25]*N),dict(mean=1.25,ci95=[1.25,1.25]))


if __name__=="__main__":
    unittest.main()
