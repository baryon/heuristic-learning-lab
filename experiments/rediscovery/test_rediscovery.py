"""Replay the evidence leading to the T22 revision and validate its scores."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import report
from runner import (R,ROLES,KINDS,GROUPS,OLD,read,inputs,code,pack,
                    requests,infer,prediction,feedback)
from explanations import compatible,evidence
from stages import prior,FOCUS
from world import read as uniform


class Rediscovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results,cls.cases = report()

    def test_failure(self):
        for r in ROLES:
            rows = evidence(r)
            self.assertEqual(len(rows),26)
            self.assertEqual(set(compatible(rows[:-1]))&set(OLD),{"55555"})
            self.assertFalse(set(compatible(rows))&set(OLD))
            self.assertEqual(len(compatible(rows)),80)
            d = self.results["development"][r]
            self.assertEqual(d["author"]["primary"]["fit"],26)
            self.assertEqual(d["author"]["rival"]["fit"],26)
            self.assertEqual([v["slots"] for v in feedback(r)],d["author"]["primary"]["tests"])
            for v in d["probes"][r]:
                self.assertNotEqual(v["slots"],v["rival"])
        self.assertEqual([self.results["development"][r]["posthoc"]["after_both"]
                          for r in ROLES],[4,80])

    def test_compatibility(self):
        for t in list(FOCUS)+["001010101010","002302441000","00311224"]:
            for k in OLD:
                self.assertEqual(read(t,k),uniform(t,int(k[0])))
            for k in KINDS:
                if set(k)<=set("05"):
                    s = "".join(str(i) for i,x in enumerate(k) if x=="5")
                    self.assertEqual(read(t,k),prior(t,s))

    def test_shapes(self):
        states,_ = inputs()
        self.assertEqual(len(states),552)
        self.assertEqual(set(states),set(self.cases))
        for key,(_,k,rows,budget) in states.items():
            log = self.cases[key]["rounds"]
            self.assertEqual(len(rows),24)
            self.assertEqual(log[-1]["test"],"")
            self.assertLessEqual(sum(len(x["test"]) for x in log),budget)
            for a,b in zip(log,log[1:]):
                self.assertTrue(a["test"])
                self.assertEqual(read(a["test"],k),a["answer"])
                self.assertLessEqual(b["left"],a["left"])
                self.assertFalse(a["actual"] and not b["actual"])

    def test_replay(self):
        states,stamp = inputs()
        raw,_ = pack("phase0",None,stamp)
        req = requests(states)
        for r in ROLES:
            key = f"{r}-0-50000-60"
            d = infer(req[key])
            self.assertEqual(raw[key],d)
            if d["status"]=="ok":
                fn = code(r)["predict"]
                for t in FOCUS:
                    self.assertEqual(len(prediction(lambda z:fn(d["model"],z),t)),12)

    def test_supplement(self):
        from comparison import compare
        from rotation import table
        records,freq = table()
        self.assertEqual(len(set(records.values())),46)
        self.assertEqual(sum(freq[v]>1 for v in records.values()),10)
        for r,groups in compare().items():
            for name,v in groups.items():
                self.assertEqual(v["fixed_error"],0)
                self.assertEqual(v["directed_self"],self.results["results"][r+"-60"][name]["directed"])
                for field in ("directed","focus","uniform"):
                    self.assertEqual(v[field+"_fixed"]-v[field+"_self"],v[field+"_wins"]-v[field+"_losses"])

    def test_counts(self):
        for key,groups in self.results["results"].items():
            for name,s in groups.items():
                self.assertEqual(s["n"],len(GROUPS[name])*3)
                self.assertLessEqual(s["focus"],20*s["n"])
                self.assertLessEqual(s["directed"],100*s["n"])
                self.assertLessEqual(s["random"],512*s["n"])
                self.assertLessEqual(s["wrong_sure"],s["certain"])
            d = groups["single"]
            self.assertEqual(d["base"],68*3)
            self.assertEqual(d["focus"]-d["base"],d["wins"]-d["losses"])


if __name__=="__main__":
    unittest.main()
