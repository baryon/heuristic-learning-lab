"""Tests for imperfect reports, daily resets and field calibration."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import decode, stats, paired, replay, reference
from run import episode, Worker, tree
from world import BUDGET, KINDS, days, config, read


class Restart(unittest.TestCase):
    def test_reports(self):
        errors = 0
        for seed in range(30):
            for noisy,clean in zip(days(seed,"both","noisy"),days(seed,"both","clean"),strict=True):
                rule,tape,slots,orders = clean
                self.assertEqual((noisy[0],noisy[1],noisy[3]),(rule,tape,orders))
                self.assertEqual(replay(tape,rule),slots)
                n = sum(a!=b for a,b in zip(slots,noisy[2],strict=True))
                self.assertIn(n,(0,1))
                errors += n
        self.assertGreater(errors,0)

    def test_changes(self):
        for seed in range(30):
            initial,other,one,first,end = config(seed)
            self.assertTrue(5<=first<=10 and 4<=end-first<=7)
            self.assertNotEqual(initial[:5],other[:5])
            self.assertNotEqual(initial[5:],other[5:])
            self.assertEqual((initial[:5]==one[:5])+(initial[5:]==one[5:]),1)
            lines = {k:list(days(seed,k,"noisy")) for k in KINDS}
            for k in KINDS:
                self.assertEqual(lines[k][:first-1],lines["stable"][:first-1])
            self.assertEqual(lines["both"][:end-1],lines["return"][:end-1])
            self.assertEqual(lines["return"][end-1:],lines["stable"][end-1:])
            self.assertEqual(lines["single"][first-1][0],one)
            self.assertEqual(lines["both"][first-1][0],other)

    def test_independent_states(self):
        code = "3012440123"
        self.assertEqual(read("444444444",code),"400000004")
        self.assertEqual(replay("444444444",code),"400000004")

    def test_all_trigger_paths(self):
        for role in "BC":
            table = tree(role)
            for code,text in reference(role).items():
                slots = replay(text,code)
                for i,x in enumerate(text):
                    self.assertEqual(table[slots[:i]],x)
                self.assertEqual(table[slots],code)

    def test_reference(self):
        for role in "BC":
            worker = Worker(role)
            for seed in (3,17,23):
                for k in KINDS:
                    r = episode(worker,seed,k,"noisy","trigger")
                    self.assertEqual(r["status"],"ok")
                    d = decode(dict(mode="trigger",**r),role,seed,k,"noisy")
                    self.assertLessEqual(d["cost"],BUDGET)
            a = episode(worker,6,"stable","clean","trigger")
            self.assertEqual(a["tests"],"/"*19)
            a["answers"]="1"+a["answers"]
            with self.assertRaises(ValueError):
                decode(dict(mode="trigger",**a),role,6,"stable","clean")

    def test_return_condition(self):
        r = episode(Worker("B"),10,"return","clean","hold")
        d = decode(dict(mode="hold",**r),"B",10,"return","clean")
        x = stats([d],"return")
        self.assertEqual(x["changed"]["correct"]["miss"],1)
        self.assertEqual(x["recovered"]["correct"]["median"],0)
        self.assertEqual(x["conditional"]["hit"],0)
        self.assertIsNone(x["conditional"]["median"])
        self.assertEqual(paired([0,0,0]),dict(mean=0,ci95=[0,0]))


if __name__=="__main__":
    unittest.main()
