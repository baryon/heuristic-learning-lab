"""Small fixtures for decisions, labels, pairing and the randomization unit."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import (adopt, label, randomization, study, stats, design, validate, paired_rows,
                   brier, load, MAP, IDS, path_for, CODES)
from coordinate import inputs


class Review(unittest.TestCase):
    def test_ties_are_neither_wins_nor_losses(self):
        self.assertEqual(label(5,5),"unclear")
        self.assertEqual(label(2,5),"unclear")
        self.assertEqual(label(6,4),"improved")
        self.assertEqual(label(0,6),"harmful")
        self.assertEqual(stats([(1,2),(-1,-2)])["equal"],1)
        self.assertEqual(stats([(1,-1),(0,-100)])["better"],1)
        self.assertEqual(stats([(1,2),(-1,-1)])["better"],1)
        self.assertEqual(brier(1,[0,1,0,1]),.5)

    def test_randomize_once_per_pair(self):
        self.assertEqual(randomization([1]*7)["p"],2/128)
        self.assertEqual(randomization([1,-1,0,0,0,0,0])["p"],1)
        self.assertEqual(randomization([-1]*6+[0])["p"],4/128)
        self.assertEqual(randomization([-1]*7)["delta"],-1)

    def test_unselected_and_uncertain(self):
        def item(yes,category):
            return dict(choose={"k":yes},label=category,
                        paired=dict(standard=stats([(-1,-3)]),stress=stats([(1,2)])))
        picked = adopt({"a":item(True,"harmful"),"b":item(False,"improved"),
                        "c":item(True,"unclear")},"k")
        self.assertEqual(picked["false_accept"],["a"])
        self.assertEqual(picked["false_reject"],["b"])
        self.assertEqual(picked["standard"]["points"],-2)
        self.assertEqual(picked["stress"]["net"],2)

    def test_from_raw_scores(self):
        # Reconstruct every batch using only the archived score columns, independently
        # of the paired row reducer and the selection summary.
        root = Path(__file__).resolve().parent
        result = load(root/"summary.json")
        increments = []
        for g,v in result["studies"].items():
            wins = ties = 0
            errors = {k:0. for k in v["p"]}
            for j in range(10):
                ranks = []
                for name in (g[0]+"A",g):
                    batch = load(root/"results"/name/("test"+str(j)+".json"))
                    ranks.append((sum(r[0]=="won" for r in batch["rows"]),
                                  sum(r[1] for r in batch["rows"])))
                y = int(ranks[1]>ranks[0])
                wins += y
                ties += int(ranks[1]==ranks[0])
                for k,p in v["p"].items():
                    errors[k] += (p-y)**2/10
            self.assertEqual((v["wins"],v["ties"],v["losses"]),(wins,ties,10-wins-ties))
            for k,x in errors.items():
                self.assertAlmostEqual(x,v["brier"][k])
            increments.append(errors["extra_last"]-errors["control_last"]
                              -errors["extra_first"]+errors["control_first"])
        self.assertAlmostEqual(sum(increments)/21,result["primary"]["delta"])

    def test_invalid_review(self):
        for x in (True,1.01,-.3,"bad",float("nan")):
            with self.assertRaises(ValueError):
                validate({i:dict(p=x,reason="ok",risk="risk") for i in IDS})

    def test_alignment(self):
        row = dict(seed=1,case="a",score=10,status="lost")
        with self.assertRaises(ValueError):
            paired_rows([row],[{**row,"seed":2}])

    def test_same_initial_material(self):
        for j in load(MAP):
            base = inputs(j+"B")
            self.assertEqual(base,inputs(j+"C"))
            added = inputs(load(path_for(j,"coin"))["extra"],True)
            self.assertEqual(set(added)-set(base),{i+"/extra.json" for i in IDS})
            self.assertTrue(all(added[k]==v for k,v in base.items()))

    def test_locked_and_complete(self):
        ratings,_ = design()
        self.assertEqual(sorted(ratings),CODES)
        for g,v in ratings.items():
            self.assertEqual(len(v["p"]),4)
            out = study(g,{**v,"p":{**v["p"],"extra_first":.5,"extra_last":.51}})
            self.assertFalse(out["choose"]["extra_first"])
            self.assertTrue(out["choose"]["extra_last"])


if __name__=="__main__":
    unittest.main()
