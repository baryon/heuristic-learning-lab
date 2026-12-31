"""Tests against the sealed T18 run. No fresh draws or writes."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import pair,records,summarize,development
from runner import R,ROLES,ORDERS,KINDS,CONTROLS,SIZE,EXTRA,VERSIONS,inputs,trial,engine,read,result
from distinguish import count,order,reading


class Revision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models,cls.orders,cls.truth = records()
        cls.stats = summarize(cls.models,cls.truth)

    def test_shapes_and_pairing(self):
        cases,orders = inputs()
        self.assertEqual(orders,self.orders)
        self.assertEqual(len(cases),6*21*4)
        self.assertEqual(len(self.models),6*21*4*3)
        for i in range(SIZE):
            reference = cases[i,"N2","B0"]
            self.assertEqual(len(reference),24)
            for k in KINDS:
                self.assertEqual(len(orders[k]),192)
                self.assertTrue(all(len(t)==12 for t in orders[k]))
                for code in VERSIONS:
                    self.assertEqual(cases[i,k,code],cases[i,k,"B0"])
                self.assertEqual([t for t,y in cases[i,k,"B0"]],[t for t,y in reference])

    def test_developer_probes(self):
        for r in ROLES:
            d = development(r)
            self.assertEqual(d["fit"],[27,27])
            for v in d["probes"]:
                self.assertEqual(v["slots"],v["primary"])
                self.assertEqual(v["primary"][:-1],v["rival"][:-1])
                self.assertNotEqual(v["primary"][-1],v["rival"][-1])

    def test_variants(self):
        for k,y in zip(("N2",*EXTRA),("00222220","00222200","00222121","00221200"),strict=True):
            for i in range(1,9):
                self.assertEqual(read("00212100"[:i],k),y[:i])
            self.assertEqual(read("01234",k),"01234")

    def test_probe_boundary(self):
        self.assertEqual(count(),{3:600,4:0})
        for c in (3,4,5):
            h = "0"*(c+1)+"1"*c
            self.assertEqual(order(h,12).index("0"),0)
            self.assertEqual(order(h,c).index("0"),1)
            self.assertEqual(read(h+"0","N2")[-1],"0")

    def test_ambiguity(self):
        tapes = self.orders["N2"]
        self.assertEqual([sum(reading(t,c)!=read(t,"N2") for t in tapes) for c in (3,4,5)],[30,3,0])
        for r in ROLES:
            d = development(r)
            for v in d["probes"]:
                self.assertEqual(reading(v["tape"],3),v["rival"])
                self.assertEqual(reading(v["tape"],4),v["primary"])

    def test_serialized_predictions(self):
        final = result("phase2")
        for v in VERSIONS:
            fn = engine(v)["predict"]
            for k in ("N2",*EXTRA):
                label = f"0-{k}-{v}"
                m = final[label]["primary"]
                preds = self.models["2-"+label]["slots"]
                for i in (0,31,ORDERS-1):
                    self.assertEqual(trial.prediction(fn,m,self.orders[k][i]),preds[12*i:12*i+12])

    def test_pair_counts_both_wrong(self):
        self.assertEqual(pair("0"*12+"1"*24,"2"*12+"0"*12+"2"*12,"0"*36),
                         dict(n=3,old=1,new=1,wins=1,losses=1,changed=3))
        with self.assertRaises(ValueError):
            pair("1","2","0")

    def test_totals(self):
        for r in ROLES:
            stats = self.stats[r]
            for name,group in (("extra",EXTRA),("controls",CONTROLS)):
                for j,d in enumerate(stats[name]):
                    self.assertEqual(d["n"],SIZE*ORDERS*len(group))
                    for field,v in d.items():
                        self.assertEqual(v,sum(stats[k][j][field] for k in group))
            for k in KINDS:
                for d in stats[k]:
                    self.assertEqual(d["n"],SIZE*ORDERS)
                    self.assertEqual(d["new"]-d["old"],d["wins"]-d["losses"])
                    self.assertGreaterEqual(d["changed"],d["wins"]+d["losses"])


if __name__=="__main__":
    unittest.main()
