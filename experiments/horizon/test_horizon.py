"""Evidence, information limits and matched scoring for T20."""
from pathlib import Path
from itertools import combinations
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import report
from trial import start,invoke
from world import read,classes,possible,labs,orders,FAMILY,MAIN
from seal import load,R
from audit import inspect,check_design


class Horizon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s,cls.logs = report()
        cls.info = s["results"]

    def test_lab_and_control(self):
        groups,n = labs(load(R/"seed.json")["seed"])
        self.assertEqual(len(groups),16)
        for data in groups:
            self.assertEqual(len({data[c] for c in MAIN}),1)
            self.assertEqual(len({data[c] for c in FAMILY}),3)
            self.assertEqual(len(data[0]),24)
            self.assertTrue(all(len(t)==len(y)==8 for t,y in data[0]))
        self.assertEqual(len(self.logs),2*16*5*3*4*2)
        for group in self.info.values():
            self.assertEqual(group["2"]["idle"],16)
            self.assertEqual(group["2"]["confirmed"],16)

    def test_reachability(self):
        check_design()
        for i in range(1,7):
            for live in combinations(FAMILY,i):
                for h in (8,10,12):
                    for limit in (6,8,10,12):
                        obs = {}
                        for c in live:
                            t = "001010101010"
                            obs.setdefault(read(t[:limit],c),set()).add(read(t[:h],c))
                        self.assertEqual(possible(live,h,limit),all(len(v)==1 for v in obs.values()))
        self.assertEqual(classes((3,4,5,0),10),{3,4,0})

    def test_claim_auditor(self):
        state = ("B",0,(),12,8,8,(4,5,0))
        d = dict(status="ok",primary=0,challenge=None,short=True,test="")
        self.assertEqual(inspect(state,d)["false_sure"],1)
        self.assertEqual(inspect(state,d)["wrong_short"],1)
        d.update(challenge=(5,"00001110"),short=False)
        self.assertEqual(inspect(state,d)["bad_claim"],1)
        d.update(challenge=(5,"001010101010"))
        self.assertEqual(inspect(state,d)["bad_claim"],0)
        d.update(primary=3)
        self.assertEqual(inspect(state,d)["bad_primary"],1)

    def test_equivalence(self):
        bank = orders(load(R/"orders.json")["seed"])
        for h,groups in bank.items():
            self.assertEqual(len(groups["random"]),512)
            for x,ts in groups.items():
                if x=="random":
                    continue
                self.assertEqual(len(set(ts)),20)
                for t in ts:
                    self.assertNotEqual(read(t,int(x)),read(t,0))
                    self.assertEqual(read(t,6),read(t,0))

    def test_replay(self):
        states,_,_ = start()
        for key in ("B-0-4-12-16-12","C-0-0-12-10-12"):
            r,c,rows,h,b,m,live = states[key]
            for d in self.logs[key]:
                step = invoke((r,rows,h,b,m))
                self.assertEqual(step,{k:d[k] for k in step})
                if step["test"]:
                    t = d["test"]
                    self.assertEqual(read(t,c),d["answer"])
                    rows += ((t,d["answer"]),)
                    b -= len(t)

    def test_pairs(self):
        for k,group in self.info.items():
            base = self.info[k.rsplit("-",1)[0]+"-8"]
            for c,s in group.items():
                self.assertEqual(s["error"]+s["wrong_short"]+s["bad_claim"],0)
                self.assertEqual(s["n"],s["confirmed"]+s["uncertain"])
                self.assertEqual(s["identified"]-base[c]["identified"],s["gained"]-s["lost"])
                for field in ("random","3","4","5"):
                    if field+"_correct" in s:
                        value = s[field+"_correct"]
                        self.assertEqual(value-base[c][field+"_correct"],s[field+"_wins"]-s[field+"_losses"])
                        self.assertEqual(value-s[field+"_prior"],s[field+"_repaired"]-s[field+"_broken"])


if __name__=="__main__":
    unittest.main()
