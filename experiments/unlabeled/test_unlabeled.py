"""Independent T15 generative and contrast checks."""
import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup import ROLES, ROOT, skill, seeds, load
from world import TOOLS, KINDS, KNOWN, observe, sample, N, ORDERS
from run import OLD, MODES
from score import paired


def check_read(t,kind):
    p = list(TOOLS)
    s = ""
    for x in t:
        j = p.index(x)
        last = s[-1:] or "0"
        if j<3:
            p.insert(0,p.pop(j))
        elif kind=="exchange" or (kind=="swap4" and last=="4"):
            p[j],p[0] = p[0],p[j]
        elif (kind=="repeat" and last==str(j)=="4") or (kind=="repeat3" and last==str(j)=="3"):
            pass
        else:
            triggers = {"odd":len(s)%2==0,"even":len(s)%2==1,"three":x=="3","item":x=="2",
                        "inset":True,"pair":last in "34","after4":last=="4",
                        "triple":len(s)>=2 and min(s[-2:])>="3"}
            p.insert(2 if kind=="third" else int(triggers.get(kind,False)),p.pop(j))
        s += str(j)
    return s


class Unlabeled(unittest.TestCase):
    def test_separate(self):
        sig = set()
        for k in KINDS:
            s = []
            for row in itertools.product(TOOLS,repeat=4):
                t = "".join(row)
                a = observe(t,k)
                self.assertEqual(a,check_read(t,k))
                s.append(a)
            sig.add(tuple(s))
        self.assertEqual(len(sig),len(KINDS))

    def test_legacy(self):
        for role in ROLES:
            ns = {}
            exec(skill(role).read_bytes(),ns)
            for t in map("".join,itertools.product(TOOLS,repeat=5)):
                for u,k in zip(OLD,KNOWN,strict=True):
                    self.assertEqual(ns["predict"](u,t),observe(t,k))
                self.assertEqual(ns["predict"]("H",t),observe(t,"standard"))

    def test_sampling(self):
        for seed in seeds():
            t,q,orders = sample(seed)
            self.assertEqual((len(t),len(q),len(orders)),(7,8,ORDERS))
            for k in KINDS:
                for x in (t,q,orders[0],orders[-1]):
                    self.assertEqual(observe(x,k),check_read(x,k))

    def test_contrasts(self):
        data = load(ROOT/"summary.json")
        for r in ROLES:
            d = data[r]
            for name in ("hidden","known"):
                group = d[name]
                a = group["scores"]["active"]
                for m in MODES:
                    x = group["scores"][m]
                    self.assertEqual(x["n"],N*7)
                    self.assertEqual(x["refuted"]-x["silence"]+x["early"],x["novel"])
                    self.assertLessEqual(x["correct"]*12,x["hits"])
                    if name=="known":
                        self.assertEqual(x["refuted"],0)
                    if m=="bank":
                        self.assertEqual(x["refuted"],a["refuted"])
                    if m!="active":
                        mean = 100*(a["correct"]-x["correct"])/(7*N*ORDERS)
                        self.assertAlmostEqual(mean,group["active_minus"][m]["mean"])
        self.assertEqual(paired([1.5]*N),dict(mean=1.5,ci95=[1.5,1.5]))


if __name__=="__main__":
    unittest.main()
