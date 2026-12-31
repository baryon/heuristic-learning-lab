"""Independent cabinet arithmetic, population and assignment checks."""
import sys
import unittest
from pathlib import Path
from itertools import product

sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import REC,ROOT,UNITS,ROLES,OLD,check,evidence,load,methods,summarize,compatible
from fixed import static
from world import KINDS, read, label


def independent(t,kind):
    positions = dict(zip("01234",range(5)))
    ans = ""
    for x in t:
        j = positions[x]
        previous = ans[-1:] or "0"
        high = j in (3,4)
        stay = j==4 and previous=="4" and kind=="repeat"
        behind = (kind=="inset" or (kind=="item" and x=="2") or
                  (kind=="even" and len(ans)%2==1) or (kind=="pair" and previous in "34"))
        if high and kind=="exchange":
            positions = {k:(j if v==0 else 0 if v==j else v) for k,v in positions.items()}
        elif not stay:
            target = 1 if high and behind else 0
            positions = {k:(target if k==x else v+int(target<=v<j)) for k,v in positions.items()}
        ans += str(j)
    return ans


class Fleet(unittest.TestCase):
    def test_arithmetic(self):
        for kind in set(KINDS):
            for digits in product("01234",repeat=5):
                t = "".join(digits)
                self.assertEqual(read(t,kind),independent(t,kind))

    def test_fixed(self):
        for kind,rule in (("standard",OLD),("exchange","3120441230"),("inset","0312404123")):
            for digits in product("01234",repeat=5):
                t = "".join(digits)
                self.assertEqual(static(t,rule),read(t,kind))

    def test_evidence(self):
        kinds,rows,_ = evidence()
        self.assertEqual(sorted(kinds.values()),sorted(KINDS))
        for u in UNITS:
            seen = [(t,y) for v,t,y in rows if v==u]
            self.assertEqual(len(seen),10)
            self.assertTrue(all(len(t)==7 and independent(t,kinds[u])==y for t,y in seen))
            choices = compatible(seen)
            self.assertEqual(len(choices),int(label(kinds[u])!="extend"))
            self.assertEqual(OLD in choices,label(kinds[u])=="keep")

    def test_assignments(self):
        report = load(ROOT/"summary.json")
        for r in ROLES:
            fns,decisions,final = methods(r)
            for u,d in report["units"].items():
                res = d[r]
                self.assertEqual(res["before"],decisions[u]["action"])
                self.assertEqual(res["after"],final[u])
                for test in res["tests"]:
                    self.assertEqual(independent(test["tape"],d["kind"]),test["observed"])
                    for key,fn in fns.items():
                        self.assertEqual(fn(u,test["tape"]),test[key])
                for key in fns:
                    m = res[key]
                    for length,n,k in (("short",78125,7),("long",2048,32)):
                        out = m[length]
                        self.assertEqual((out["n"],out["positions"]),(n,n*k))
                        self.assertLessEqual(out["correct"]*k,out["hits"])
                        self.assertLessEqual(n-out["correct"],n*k-out["hits"])
            for key in ("primary","final"):
                self.assertEqual(summarize(report["units"],r,key),report["summary"][r][key])


if __name__=="__main__":
    unittest.main()
