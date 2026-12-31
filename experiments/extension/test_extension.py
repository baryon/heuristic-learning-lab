"""Recheck relative-position DP, observable examples and test records."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import ROOT, ROLES, load
from fixed import FIXED, OLD, CODES, compatible, static, total, transitions
from world import observe, logs, tapes
from score import evidence, first_rule, grade_plans, hits, probes, source
from states import solutions


class Extension(unittest.TestCase):
    def test_dp_against_cartesian_product(self):
        data = transitions()
        for code in (OLD,*FIXED[::953]):
            ix = (0,CODES.index(code[:5]),CODES.index(code[5:]))
            for n in (1,3,5):
                correct = count = 0
                for t in tapes(n):
                    guess,actual = static(t,code),observe(t,True)
                    correct += guess==actual
                    count += hits(guess,actual)
                self.assertEqual(total(ix,data,n),(correct,count),code)

    def test_world(self):
        for t in tapes(5):
            self.assertEqual(first_rule(t,"B"),observe(t,True))
            self.assertEqual(static(t,OLD),observe(t,False))

    def test_reset_and_proof(self):
        self.assertEqual(observe("33211",True),"30331")
        self.assertEqual(observe("33211",False),"30330")
        self.assertEqual(observe("322",True),"331")
        self.assertEqual(observe("22",True),"20")
        self.assertEqual([len(compatible([("33211"[:i],"30331"[:i])])) for i in range(6)],
                         [14400,14400,2880,720,240,0])

    def test_evidence(self):
        evidence()
        a,b = logs()
        self.assertEqual(list(compatible(a)),[OLD])
        self.assertFalse(compatible(b))
        self.assertTrue(all(observe(t,False)==y for t,y in a))
        self.assertFalse(any(min(x,y)>="3" for _,s in a for x,y in zip(s,s[1:])))

    def test_authors_state_claims(self):
        for r in ROLES:
            a,b = logs()
            rows = a+probes(r,1)+b
            if r=="C":
                rows += probes(r,2)
            self.assertEqual(solutions(rows,r),[("0001100011","0000000011")])

    def test_deployment(self):
        for n in (1,2):
            self.assertTrue(all(observe(t,True)==observe(t,False) for t in tapes(n)))
        for r in ROLES:
            a,b = logs()
            submission = source(r,"skill")
            t = submission["PROBE"]
            self.assertEqual(len(t),3)
            y = observe(t,True)
            self.assertNotEqual(observe(t,False),y)
            for tape,slots in a+b+probes(r,1)+probes(r,2):
                self.assertEqual(submission["predict"](y,tape),slots)

    def test_plans(self):
        data = load(ROOT/"summary.json")
        for r in ROLES:
            for key,value in grade_plans(r).items():
                self.assertEqual(value,data[r][key])


if __name__=="__main__":
    unittest.main()
