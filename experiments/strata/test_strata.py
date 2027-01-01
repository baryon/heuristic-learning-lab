"""Tiny exact sampling experiments and cross-checks against sealed raw data."""
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
from statistics import mean
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from analyze_strata import (ROOT,RECORD,CODES,POOLS,load,validate,verdict,
                            estimate,moments,population,optimal,identity,samplefile,cells,audit)
from census import choose,result


class MathChecks(unittest.TestCase):
    def test_enumerate(self):
        # Exhaust every pair of within-stratum subsets, including a biased pooled estimator.
        y = [-1,0,-1,1,0,0,1]
        layers = [population([(v,0) for v in row]) for row in (y[:3],y[3:])]
        true = mean(y)
        for l,r in [(2,1),(1,3),(3,4)]:
            for naive in (True,False):
                errors = []
                for a,b in product(combinations(y[:3],l),combinations(y[3:],r)):
                    val = mean(a+b) if naive else (3*mean(a)+4*mean(b))/7
                    errors.append(val-true)
                item = moments(layers,[l,r],naive)
                self.assertAlmostEqual(mean(errors),item["bias"])
                self.assertAlmostEqual(mean(x*x for x in errors),item["mse"])

    def test_integer_optimum(self):
        sets = [[-1,0,0,1,1,1,0,0],[0]*9,[-1,1]*5]
        layers = [population([(x,0) for x in v]) for v in sets]
        for budget in range(15,28):
            take = optimal(layers,budget)
            feasible = [v for v in product(range(5,9),range(5,10),range(5,11)) if sum(v)==budget]
            self.assertEqual(sum(take),budget)
            self.assertAlmostEqual(moments(layers,take)["var"],
                                   min(moments(layers,v)["var"] for v in feasible))

    def test_win_then_score(self):
        z = [(1,10),(-1,-12),(0,4)]
        self.assertTrue(estimate(z,[[0],[1,2]],[1,2])["adopt"])
        self.assertFalse(estimate(z,[[0],[1]],[1,1])["adopt"])
        self.assertFalse(estimate([(0,0)],[[0]],[1])["adopt"])
        self.assertTrue(estimate([(1,0),(0,-100)],[[0],[1]],[1,649])["adopt"])

    def test_balanced_and_tied(self):
        config = [dict(size=200,take=40),dict(size=450,take=90)]
        ix = choose([0]*650,list(reversed(range(650))),config)
        self.assertEqual(ix["weighted"],ix["proportional"])
        self.assertEqual(ix["uniform"],[list(range(520,650))])
        self.assertEqual(ix["top"],[list(range(130))])
        self.assertEqual(ix["weighted"][0],list(range(160,200)))
        self.assertEqual(ix["distinct"],1)

    def test_bad_plan(self):
        config = dict(reason="r",allocation="a",strata=[
            dict(size=200,take=40,gain=.1,loss=.1),dict(size=450,take=90,gain=0,loss=0)])
        validate(config)
        for row in [dict(gain=True),dict(gain=.99),dict(size=199),dict(take=3),dict(loss=float("nan"))]:
            bad = [{**config["strata"][0],**row},config["strata"][1]]
            with self.assertRaises(ValueError):
                validate({**config,"strata":bad})
        with self.assertRaises(ValueError):
            verdict(dict(weighted=.01,estimate=2,adopt=True,reason="r"))


class Archive(unittest.TestCase):
    def test_sampling_and_order(self):
        audit()
        for g in CODES:
            for k in POOLS:
                d = load(samplefile(g,k))
                self.assertEqual(sorted(sum(d["layers"],[])),list(range(650)))
                for arm in ("uniform","top","weighted","proportional"):
                    self.assertEqual(len(set(sum(d[arm],[]))),130)
                for ix,chosen,c in zip(d["layers"],d["weighted"],cells(g),strict=True):
                    self.assertEqual(len(ix),c["size"])
                    self.assertEqual(len(chosen),c["take"])
                    self.assertTrue(set(chosen)<=set(ix))

    def test_direct_pilot_estimate(self):
        data = load(ROOT/"summary.json")
        for g,row in data["studies"].items():
            j,key = identity(g)
            sample = load(RECORD/j/"sample.json")[key]
            estimate_pp = sum(Fraction(c["size"],650*c["take"])*
                              sum(t[2]-t[0] for t in group["outcomes"])
                              for group,c in zip(sample,cells(g),strict=True))
            self.assertAlmostEqual(float(estimate_pp),row["estimates"]["weighted"])

    def test_raw_census_and_rmse(self):
        data = load(ROOT/"summary.json")
        uniform,weighted = [],[]
        for g,item in data["studies"].items():
            total = 0
            for k in POOLS:
                a,b = [load(result(name,k))["rows"] for name in (g[0]+"A",g)]
                y = [int(r[0]=="won")-int(s[0]=="won") for r,s in zip(b,a,strict=True)]
                if k!="pool0":
                    total += sum(y)
                self.assertEqual(sum(y),item["pools"][k]["truth"]["net"])
                def var(vec,n):
                    m = mean(vec)
                    return sum((x-m)**2 for x in vec)/(len(vec)-1)*(1-n/len(vec))/n
                uniform.append(var(y,130))
                layers = load(samplefile(g,k))["layers"]
                weighted.append(sum((len(ix)/650)**2*var([y[n] for n in ix],c["take"])
                                    for ix,c in zip(layers,cells(g),strict=True)))
            self.assertEqual(total,item["standard"]["net"])
        diff = 100*(mean(weighted)**.5-mean(uniform)**.5)
        self.assertAlmostEqual(data["subsets"]["all"]["delta"],diff)


if __name__=="__main__":
    unittest.main()
