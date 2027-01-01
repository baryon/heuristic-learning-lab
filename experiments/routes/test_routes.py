"""Small contract tests, never used as development or evaluation data."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import metrics as m
import develop as d
from delivery import resolve
from common import bundle,IDS,ARMS,load,root,initial,check
from host import feedback


def scores(wins,points,standard=14):
    return dict(by=dict(stress=[wins,points],standard=[standard,1700]),errors=0,
                all_us=[10,45],max_us=80,missing_peak=0,peak_kib=12000)


class Protocol(unittest.TestCase):
    def test_pressure_gates(self):
        def decide(training,confirm):
            def stats(i,g,v):
                if v=="A0":
                    return scores(20,1000)
                return training if g=="train" else confirm
            with patch.object(d,"stats",stats),patch.object(d,"load",return_value=dict(
                      compliant=True,steps=0,stage_s=20,parent=0,misses=1)):
                return d.decision("S1","A",1)
        equal = scores(20,1000)
        gained = scores(21,970,13)
        self.assertTrue(decide(gained,gained)["promoted"])
        self.assertTrue(decide(scores(20,1001),gained)["promoted"])
        for x,y in ((equal,gained),(gained,equal),(scores(23,1030,12),gained),
                    (dict(gained,errors=1),gained),(gained,dict(gained,max_us=2000001))):
            r = decide(x,y)
            self.assertTrue(r["stop"])
            self.assertFalse(r["promoted"])
            self.assertEqual(r["parent"],0)

    def test_delivery(self):
        ok,failed = dict(ok=True),dict(ok=False)
        self.assertEqual(resolve("A0",ok,ok),"A0")
        self.assertEqual(resolve("A0",failed,ok),"base")
        self.assertIsNone(resolve("A0",failed,failed))
        self.assertIsNone(resolve("base",ok,failed))
        with patch.object(m,"load",return_value=dict(compliant=True)),patch.object(
                m,"stats",return_value=scores(10,100)):
            for pressure,standard,expected in ((0,0,"base"),(1,-10,"base"),(1,-9,"A0")):
                with patch.object(m,"compare",return_value=dict(stress=dict(net=pressure),standard=dict(net=standard))):
                    self.assertEqual(m.gate("S1","A0"),expected)

    def test_incomplete(self):
        self.assertEqual(m.aggregate({},"A-C","stress")["missing"],list(IDS))

    def test_route_metadata(self):
        # Literal only tests the format. No training, policy comparisons or runtime weights.
        template = b"WEIGHTS = ((1,2),(3.5,))\ndef decide(rgb): return 0,'test'\n"
        for kind in ("model","hybrid"):
            self.assertEqual(bundle.inspect_source(template,kind,"WEIGHTS")["parameters"],3)
            with self.assertRaises(ValueError):
                bundle.inspect_source(template,kind,"MISSING")
        with self.assertRaises(ValueError):
            bundle.inspect_source(template,"code","WEIGHTS")

    def test_inherited_access(self):
        for i in IDS:
            p = load(root(i)/"copies.json")
            self.assertEqual(p["A"],p["R"])
            self.assertNotIn("judge.py",p["R"])
            self.assertNotIn("games",feedback(i,initial("R"),False))
            self.assertEqual(len(feedback(i,initial("A"),True)["games"]),100)
            self.assertEqual(len(feedback(i,initial("C"),True)["games"]),100)


if __name__=="__main__":
    unittest.main()
