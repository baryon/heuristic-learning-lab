"""Deliberate corruptions of archived telemetry. Never modify the immutable records."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import ROOT, check_drive, load, verdict, numbers, FRAME, gaps


class Regression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row, cls.files = load(ROOT/"records", 1, "double")

    def corrupt(self,name,data,problem):
        with self.assertRaisesRegex(ValueError,problem):
            check_drive(self.row,dict(self.files,**{name:data}))

    def test_duplicate_rgb(self):
        stream=self.files["rgb.raw"]
        self.corrupt("rgb.raw",stream[:FRAME]*2+stream[2*FRAME:],"BGR vs RGB")

    def test_missing_frame(self):
        self.corrupt("rgb.raw",self.files["rgb.raw"][:-FRAME],"RGB length")

    def test_swapped_wheels(self):
        import json
        arr=self.files["ticks.jsonl"].splitlines()
        vals=json.loads(arr[0])
        vals[3],vals[4]=vals[4],vals[3]
        arr[0]=json.dumps(vals).encode()
        self.corrupt("ticks.jsonl",b"\n".join(arr),"left/right")

    def test_bad_clock(self):
        self.corrupt("ticks.jsonl",self.files["ticks.jsonl"].replace(b"0.4, 100",b"0.6, 100",1),"clock")

    def test_missing_protection(self):
        self.corrupt("driver.log",b'{"abi":8,"denied":[0,1],"env":0}',"guard")

    def test_post(self):
        pts=numbers(self.files["trajectory.csv"])
        v=verdict("double",pts)
        self.assertEqual([v["post"],v["steps"]],[2,956])
        self.assertGreater(min(gaps("double",*pts[-2][1:4])),0)
        with self.assertRaisesRegex(ValueError,"no terminal"):
            verdict("block",pts)
        with self.assertRaisesRegex(ValueError,"continued"):
            verdict("double",pts+[pts[-1]])

    def test_exit(self):
        v=verdict("block",[[1,.2,.36,0,.2,.36,-.018]])
        self.assertEqual(v["label"],"outside")


if __name__=="__main__":
    unittest.main()
