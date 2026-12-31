"""Verification of the T17 information boundary, falsification and counts."""
import itertools
import gzip
import hashlib
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import report
from reference import stages,fit_record,optimum
from trial import (ALL,NEW,OLD,ROLES,REPS,REC,ORDERS,HERE,read,load,legacy,verify_settings,
                   test_orders,keys,valid,draw,inputs)


class Synthesis(unittest.TestCase):
    def test_corrected_shapes_and_seeds(self):
        old = REC/"invalid.json.gz"
        data = json.loads(gzip.decompress(old.read_bytes()))
        before = json.loads(data["record/lock2.json"])["files"]
        locked = load(REC/"lock2.json")
        self.assertEqual(hashlib.sha256(old.read_bytes()).hexdigest(),locked["invalid"])
        self.assertEqual(hashlib.sha256(data["trial.py"].encode()).hexdigest(),before["trial.py"])
        self.assertEqual([k for k,v in locked["files"].items() if before[k]!=v],["trial.py"])
        for name,key in (("seeds","items"),("test","seeds")):
            self.assertEqual(json.loads(data["record/"+name+".json"])[key],load(REC/(name+".json"))[key])
        for v in inputs().values():
            self.assertEqual(len(v),24)
            self.assertTrue(all(len(t)==len(y)==8 for t,y in v))
        for v in test_orders().values():
            self.assertEqual(len(v),192)
            self.assertTrue(all(len(t)==12 for t in v))

    def test_family(self):
        self.assertEqual((len(legacy.B),len(legacy.C),len(legacy.FIXED)),(571,587,14400))
        self.assertEqual(legacy.COUNT,15558)
        for i in (0,366,367,570,571,1157,1158,15557):
            tape = "24230231"
            self.assertIn(i,legacy.survivors([(tape,legacy.read(i,tape))]))

    def test_settings(self):
        verify_settings()
        tapes = ["".join(t) for t in itertools.product("01234",repeat=4)] + draw(1700,12,512)
        seen = set()
        for k in ALL:
            words = tuple(read(t,k) for t in tapes)
            self.assertNotIn(words,seen)
            seen.add(words)
            for t,y in zip(tapes,words):
                self.assertTrue(valid(y,len(t)))
                self.assertEqual(y[0],t[0])
                if k in NEW:
                    for i in range(1,len(t)):
                        self.assertEqual(y[:i],read(t[:i],k))

    def test_reference(self):
        for k in NEW:
            rows = [(t,read(t,k)) for t in draw(1712,8,4)]
            def metric(i):
                yy = [legacy.read(i,t) for t,y in rows]
                return (sum(a==b for a,(_,b) in zip(yy,rows)),
                        sum(x==z for a,(_,b) in zip(yy,rows) for x,z in zip(a,b)))
            scores = list(map(metric,range(legacy.COUNT)))
            x,y = zip(*scores)
            self.assertEqual(optimum(rows),dict(index=x.index(max(x)),correct=max(x)))
            self.assertEqual(fit_record(rows,legacy.survivors(rows)),(y.index(max(y)),max(y)))

    def test_history(self):
        batches = stages()
        self.assertEqual(batches[0][0],inputs())
        test = test_orders()
        for j,(cases,models) in enumerate(batches):
            self.assertEqual(len(cases),len(ALL)*len(ROLES)*REPS)
            for key,label in zip(cases,keys(cases),strict=True):
                i,k,r = key
                rows = cases[key]
                self.assertEqual(len(rows),24+j)
                self.assertTrue(all(read(t,k)==y for t,y in rows))
                self.assertTrue(all(len(t)==12 for t in test[k]))
                if j:
                    before,planned = batches[j-1]
                    self.assertEqual(rows[:-1],before[key])
                    self.assertEqual(rows[-1][0],planned[label]["test"])

    def test_scores(self):
        d,_ = report()
        self.assertEqual(d,load(HERE/"summary.json"))
        for r in ROLES:
            for name,group in (("new",NEW),("old",OLD)):
                a = d[r][name]
                self.assertEqual(a["wins"]+a["ties"]+a["losses"],len(group)*REPS)
                for j,x in enumerate(a["rounds"]):
                    self.assertEqual(x["correct"],sum(d[r][k]["rounds"][j]["correct"] for k in group))
                    self.assertEqual(x["distinct"],x["only_main"]+x["only_rival"]+x["neither"])
                    self.assertLessEqual(x["success"],x["perfect"])
                    self.assertLessEqual(x["success"],x["proof"])
                    self.assertLessEqual(x["fitted"],a["oracle"])
                    if name=="old":
                        self.assertEqual(x["ruled_out"],0)
                        self.assertEqual(a["oracle"],x["n"]*ORDERS)


if __name__=="__main__":
    unittest.main()
