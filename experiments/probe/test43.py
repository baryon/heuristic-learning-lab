"""Use synthetic inputs and retired T42 devices only."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score43 import *


class ProbeTests(unittest.TestCase):
    def test_conditions(self):
        env = dict(decide=lambda _: (env["act"][:],"original"),base=[0]*49,sample={5})
        exec((HERE/"redirect.py").read_text(),env)
        p = [0]*49
        p[4],p[7],p[8],p[5] = 2,6,6,9
        def feed(t,req,j,table=None,state=2):
            env.update(tick=t,act=[j,table or env["base"],[],state,req,"profile",0,0,p,"wait",0,0])
            return env["decide"](None)[0][0]
        self.assertEqual(feed(0,"watch",3,state=0),3)
        self.assertEqual(feed(1,"test",1),1)
        self.assertEqual(feed(2,"recheck",5),5)
        self.assertEqual(feed(3,"test",2,p),2)
        self.assertEqual(feed(4,"test",4),4)
        self.assertEqual(feed(5,"test",2),7)
        self.assertEqual(feed(6,"test",3),3)
        self.assertEqual(feed(7,"watch",1,state=0),1)
        self.assertEqual(feed(8,"recheck",5),5)
        self.assertEqual(feed(9,"test",1),1)
        self.assertEqual(feed(10,"end",-1),-1)

    def test_t42(self):
        assemble()
        known_scores = load(OLD/"scores.json")["new"]
        old = t42.cases("new")
        for i,m in ((17,"X"),(2,"X"),(16,"X"),(30,"B"),(0,"E2"),(1,"K"),(0,"N"),(2,"E1")):
            d = old[i]
            v = entry((d,m,"V",None))
            o = opportunity(d,v)
            for a in ARMS:
                r = v if a=="V" else entry((d,m,a,schedule(d,v,a)))
                self.assertIsNone(r["error"])
                if a!="V":
                    check(d,m,v,a,r)
                if a in "IV":
                    x = grade(d,m,r)
                    for k,value in known_scores[m][a][i].items():
                        self.assertEqual(x[k],value,(k,m,a,i))
                if m in ("E1","N","E2"):
                    self.assertIsNone(o)
                if m=="X" and i==17 and a=="T":
                    self.assertEqual((o["t"],o["T"],o["default"]),(11,26,12))
                    self.assertEqual(r["obs"][11][0],26)
                    self.assertEqual(grade(d,m,r)["delta"],28)

    def test_all_locations(self):
        d = t42.cases("new")[17]
        v = entry((d,"X","V",None))
        o = opportunity(d,v)
        expected = {a:entry((d,"X",a,schedule(d,v,a))) for a in "TR"}
        self.assertEqual(len(o["choices"]),45)
        self.assertNotIn(o["default"],o["choices"])
        for k in o["choices"]:
            r = entry((d,"X","R",[o["t"],k]))
            self.assertIsNone(r["error"])
            check(d,"X",v,"R",r,k)
            for a,ref in expected.items():
                if k==o[a]:
                    same_fork(r,ref)

    def test_statistics(self):
        self.assertEqual(contrast([100,101,102],[96,97,98])["ci"],[4,4])
        c = contrast([12,5,1],[2,7,1])
        self.assertEqual((c["better"],c["lower"],c["tied"]),(1,1,1))
        self.assertAlmostEqual(c["points"],8/3)

    def test_missing(self):
        d = t42.cases("new")[0]
        x = grade(d,"N",dict(actions=[]))
        self.assertEqual([x[k] for k in ("score","proposal_errors","recovery17","harm")],[0,784,17,True])


if __name__=="__main__":
    unittest.main()
