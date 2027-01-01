"""Calibration on T39's contract cases, plus a small artificial search problem."""
from pathlib import Path
import collections
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from analyse import *
from population import solve,width


class Tests(unittest.TestCase):
    def test_precommit(self):
        for m,s in (("stress",39),("standard",2)):
            b = J.make(s,m)
            seen = [(j,b.table[j]) for j in b.exposed]
            result = commit_points(seen)
            self.assertEqual(result,commit_points(seen[::-1]))
            tables = respond(seen)
            prefix = []
            for index,j in enumerate(result["points"]):
                def rank(k):
                    bins = collections.Counter(tuple(t[x] for x in prefix+[k]) for t in tables)
                    return math.prod(n**n for n in bins.values()),-len(bins),k
                available = set(range(49))-set(b.exposed+prefix)
                self.assertEqual(min(available,key=rank),j)
                self.assertEqual(result["classes"][index],-rank(j)[1])
                prefix.append(j)

    def test_worker(self):
        for m,s in (("stress",39),("standard",3)):
            b = J.make(s,m)
            g = [m,str(s),b.case_id]
            pre = plan(g)
            for a in ARMS:
                r = trial((g,pre,a))
                self.assertIsNone(r["error"])
                self.assertEqual(r["mode"],"seccomp")
                self.assertEqual(r["actions"][0][0][0],pre["P"][0])
                self.assertEqual(len(r["actions"]),5)
                self.assertEqual(len(set(b.exposed+[j for j,z in r["observed"]])),6)
                if a!="A":
                    self.assertEqual(pre[a],[j for j,z in r["observed"]])
                test = J.make(s,m)
                for n,act in enumerate(r["actions"]):
                    self.assertEqual(list(frozen.decide(test.image())),act)
                    if n<4:
                        test.step([r["observed"][n][0],*act[0][1:]])

    def test_bound(self):
        # Only five nonconstant sensors, the other forty-two are provably uninformative.
        rng = random.Random(4001)
        tables = list(dict.fromkeys((0,0)+tuple(rng.randrange(3) for _ in range(5))+(0,)*42
                                    for _ in range(52)))
        opt = solve([(0,1,0,0,tables)])[0]
        for n,d in zip(SIZES,opt):
            self.assertEqual(d["max"],max(width(tables,q) for q in itertools.combinations(range(2,7),n)))

    def test_paired(self):
        x = [dict(v=n) for n in (0,1,0,1,1,0)]
        y = [dict(v=n) for n in (0,0,1,0,1,0)]
        d = paired(x,y,"v",1)
        self.assertEqual((d["better"],d["worse"],d["net"]),(2,1,1))
        rng = random.Random(4001)
        boot = sorted(sum(rng.choices([0,1,-1,1,0,0],k=6)) for _ in range(10000))
        self.assertEqual(d["ci"],[boot[k]*100/6 for k in (249,9749)])

    def test_prior(self):
        self.assertEqual(len(eligible()[0]),4848)
        self.assertEqual(len(respond([])),7056)
        self.assertEqual(FIXED[:5],[24,0,6,42,48])


if __name__=="__main__":
    unittest.main()
