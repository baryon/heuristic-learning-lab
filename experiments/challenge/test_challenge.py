"""Unit checks plus direct tests of the archived experiment."""
import sys
from pathlib import Path
import json
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import (ROOT,REC,MAP,IDS,CODES,ARM,TEST,casefile,scenes,packet,local,extra,ranks,
                   require,load,groups,rows,result,validate,pick)
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import label,measure,decision,partition,compare,audit


class Metrics(unittest.TestCase):
    def test_strict_success(self):
        self.assertTrue(measure([(1,-1)]+[(0,-100)]*99)["better"])
        self.assertFalse(measure([(0,0)])["better"])
        self.assertEqual(measure([(-1,-9),(0,-1),(1,20)])["losses"],1)
        self.assertTrue(measure([(-1,-9),(0,-1),(1,20)])["better"])
        self.assertEqual(label(4,5),"unclear")
        self.assertEqual(label(3,6),"harmful")
        self.assertEqual(label(6,0),"improved")

    def test_stable_selection(self):
        self.assertEqual(pick([1,3,3,2,3],2),[1,2])
        self.assertEqual(pick([1,4,1,1,5],2),[1,4])
        s = partition([(-1,-8),(0,1),(0,-1),(0,2),(1,8)],[5,4,3,2,1])
        self.assertEqual(s["top"]["losses"],1)
        self.assertEqual(s["rest"]["gains"],1)
        with self.assertRaises(ValueError):
            partition([(0,0)]*4,[1]*5)

    def test_group_randomization(self):
        def rating(j,change):
            return dict(panel=j,brier=dict(active_first=0,active_last=change,
                                           random_first=0,random_last=0))
        d = compare({"a":rating(1,.1),"b":rating(1,.1),"c":rating(2,-.1)})
        self.assertEqual(d["n"],4)
        self.assertAlmostEqual(d["delta"],.1/3)
        self.assertEqual(d["p"],1)
        d = compare({j:rating(j,.1) for j in range(6)})
        self.assertEqual(d["p"],2/64)
        self.assertIsNone(compare({}))

    def test_unselected(self):
        def record(yes,label):
            return dict(label=label,choose={"x":yes},
                        paired={k:measure([(-1,-4)]) for k in ("standard","stress")})
        s = decision({"a":record(True,"harmful"),"b":record(False,"improved")},"x")
        self.assertEqual((s["false_accept"],s["false_reject"]),(["a"],["b"]))
        self.assertEqual(s["standard"]["points"],-2)

    def test_gate(self):
        self.assertEqual(groups(),load(MAP))
        for g in CODES:
            def rank(code):
                data = rows(code,"train")
                return sum(r["status"]=="won" for r in data),sum(r["score"] for r in data)
            self.assertEqual(rank(g)>rank(g[0]+"A"),g in sum(load(MAP).values(),[]))

    def test_visible_only(self):
        for i in IDS:
            for s,(_,layout) in zip(scenes(i,"train"),load(casefile(i,"train"))["pairs"],strict=True):
                a,b,c,d,*tail = json.loads(layout)
                if i=="1":
                    self.assertEqual(s,dict(stock=a,routes=b,peaks=c,
                                            orders=[[v,q,2+q+t] for v,q,t in d[:4]]))
                else:
                    self.assertEqual(s,dict(values=[b[k:k+5] for k in range(0,20,5)],k=c,
                                            pred=d,hot=tail[1][0]))

    def test_invalid_review(self):
        j = next(iter(load(MAP)))
        doc = {k:dict(reason="r",risk="r",test="t",limit=3,p=.5) for k in local(j)}
        validate(j,doc,True)
        one = doc[next(iter(doc))]
        for value in [False,3.1,0,131]:
            one["limit"] = value
            with self.assertRaises(ValueError):
                validate(j,doc,True)


class Archive(unittest.TestCase):
    def test_inputs_and_stamps(self):
        jobs,_ = audit()
        self.assertEqual(len(set(jobs)),len(jobs))
        for j in load(MAP):
            train = json.loads(packet(j)["train.json"])
            self.assertEqual(set(train["outcomes"]),set(local(j)))
            for arm in ARM[:2]:
                sample = json.loads(extra(j,arm))
                for k,doc in sample.items():
                    self.assertEqual(len(doc["scenes"]),130)
                    self.assertEqual(len(doc["outcomes"]),130)
                    self.assertEqual(set(doc),{"scenes","outcomes"})
            for a in "BCD":
                for key in local(j):
                    self.assertEqual(len(ranks(REC/(j+a)/"rank.py",key,train["scenes"])),100)

    def test_independent_scores(self):
        summary = load(ROOT/"summary.json")
        diffs = []
        for g,r in summary["studies"].items():
            ys = []
            for k in TEST:
                def raw(code):
                    batch = load(result(code,k))["rows"]
                    return sum(x[0]=="won" for x in batch),sum(x[1] for x in batch)
                ys.append(int(raw(g)>raw(g[0]+"A")))
            self.assertEqual(r["wins"],sum(ys))
            changes = []
            for arm in ARM:
                scores = []
                for stage in ("first","last"):
                    v = load(REC/r["reviewer"][arm]/(stage+".json"))[r["key"]]["p"]
                    scores.append(sum((v-y)**2 for y in ys)/10)
                    self.assertAlmostEqual(scores[-1],r["brier"][arm+"_"+stage])
                    self.assertEqual(r["choose"][arm+"_"+stage],v>.5)
                changes.append(scores[1]-scores[0])
            diffs.append(changes[0]-changes[1])
        if diffs:
            self.assertAlmostEqual(sum(diffs)/len(diffs),summary["primary"]["delta"])


if __name__=="__main__":
    unittest.main()
