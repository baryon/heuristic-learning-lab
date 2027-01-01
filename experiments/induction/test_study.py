"""T39 paired study invariants. All tests use contract examples or the first training batch."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import *


class Checks(unittest.TestCase):
    def test_identifiability(self):
        rest = [t for t in J.population() if t not in retired()]
        self.assertEqual(len(rest),6509)
        for j in (0,5,39):
            b = J.make(j,"stress")
            obs = [[k,b.table[k]] for k in b.stream]
            observed = shrink(obs)
            left = rest[:]
            for n,(k,v) in enumerate(obs):
                left = [t for t in left if t[k]==v]
                if n:
                    self.assertEqual(len(left),observed[n-1])

    def test_pairing(self):
        a = [int(i%4==0) for i in range(300)]
        c = [int(i%3==0) for i in range(300)]
        self.assertEqual(delta(a,a,1),dict(gains=0,losses=0,net=0,pp=0,ci=[0,0]))
        d = delta(a,c,1)
        self.assertEqual((d["gains"],d["losses"],d["net"]),(50,75,-25))
        rng = random.Random(3901)
        diffs = [100*(x-y) for x,y in zip(a,c)]
        values = sorted(sum(rng.choices(diffs,k=300))/300 for _ in range(10000))
        self.assertEqual(d["ci"],[values[249],values[9749]])

    def test_recorded(self):
        for a in ARMS:
            v = a+"0"
            audit_source("1",v,False)
            seen = rows("1","train",v)
            for spec,r in zip(cases("1","train"),seen,strict=True):
                audit_game(v,spec,r)
            f = feedback("1",a)
            self.assertEqual(set(f),{"games","summary","stop"})
            self.assertTrue(all(set(game)=={"mode","decisions","visible"} for game in f["games"]))

    def test_rejected(self):
        # One forecast knowingly changed after the run, without changing the trace digest.
        spec = cases("1","train")[0]
        r = load(path("1","train","C0"))["rows"][0]
        self.assertTrue(r["ok"])
        r["decisions"][0][0][1][0] = (r["decisions"][0][0][1][0]+1)%10
        with self.assertRaisesRegex(ValueError,"trace"):
            audit_game("C0",spec,r)

    def test_failed_policy(self):
        lost = rows("1","train","A0")
        self.assertTrue(all(not r["ok"] and r["decisions"]==[[None,"NameError"]] for r in lost))
        self.assertFalse(valid("1","train","A0"))
        self.assertEqual(rank("1","train","A0"),(0,0,0,0))
        self.assertEqual([r["visible"] for r in lost],[r["visible"][:2] for r in rows("1","train","C0")])


if __name__=="__main__":
    unittest.main()
