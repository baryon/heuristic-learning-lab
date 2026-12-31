"""Check T5 stream coupling, workflow, labels, alarm and query accounting."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lab
import score
import world


class Checks(unittest.TestCase):
    def test_paired(self):
        for seed in (4,102,345,61):
            first,end,_ = world.source(seed)
            stable = list(world.inputs(seed,"stable",True))
            for kind in world.KINDS:
                xs = list(world.inputs(seed,kind,False))
                for i,((x,y,seen,state),(x0,y0,_,_)) in enumerate(zip(xs,stable,strict=True),1):
                    self.assertEqual(x,x0)
                    wrong = (x[0]>=2 and x[2]%2==1 if kind!="new" else
                             x[1]%2==1 and x[2]>=2)
                    active = i>=first and kind!="stable" and (kind!="return" or i<end)
                    self.assertEqual(y,(y0+2*int(wrong and active))%4)
                    self.assertEqual(state!="base",active)
                    self.assertEqual(world.outlet(x,state),
                                     (x[0]+x[2]+(x[1]&2)+2*int(wrong and active))%4)

    def test_masks(self):
        cases = [list(world.inputs(243,k,False)) for k in world.KINDS]
        masks = [[v for _,_,v,_ in r] for r in cases]
        self.assertTrue(all(mask==masks[0] for mask in masks))
        self.assertTrue(0<sum(masks[0])<96)

    def test_trials(self):
        trace = [((0,0,0,0),0,False,"base")]*96
        row = dict(mode="auto",moves="0"*96,probes="19:00000 32:00000",requests="19 32",
                   alarms="26",status="ok")
        r = score.trial(row,trace,24,36,"return")
        self.assertEqual((r["score"],r["forgone"],r["delay"],r["wait"]), (94,2,3,9))
        self.assertEqual((r["before"],r["during"]),(1,1))
        for t,state in [(23,"early"),(24,"hit"),(36,"late"),(None,"miss")]:
            rr = score.trial(dict(row,alarms=str(t or "")),trace,24,36,"return")
            self.assertEqual(rr["status"],state)
        other = score.trial(dict(row,mode="none",probes=""),trace,24,36,"return")
        result = score.costs([dict(auto=[r],none=[other])])
        self.assertEqual(result["net"],-2)
        with self.assertRaises(ValueError):
            score.trial(dict(row,probes="19:00001 32:00000"),trace,24,36,"return")

    def test_driver(self):
        demo = """class Policy:
    def __init__(self,dense):
        self.seen = False
        self.dense = dense
        self.steps = 0
    def decide(self,x,t,left):
        assert self.steps+1==t
        self.steps+=1
        return 0, t in (7,15,22,57) and left>0, (0,0,0,0)
    def observe(self,x,z,value):
        if z is not None:
            assert value==0
            return False
        if self.dense: assert value is not None
        return value is not None
"""
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"demo.py"
            path.write_text(demo)
            with patch.object(lab,"source",return_value=path):
                pipe=lab.Stream("demo")
                try:
                    for dense in (False,True):
                        for plan in (None,(32,64),(),(4,9,12)):
                            r=pipe.run(8291,"new",dense,plan)
                            self.assertEqual(r["status"],"ok")
                            probes = (7,15,22,57) if plan is None else plan
                            self.assertEqual(lab.times(r["probes"]),probes)
                            seen=[t for t,(_,_,s,_) in enumerate(world.inputs(8291,"new",dense),1)
                                  if s and t not in probes]
                            self.assertEqual(list(map(int,r["alarms"].split())),seen)
                finally:
                    pipe.close()


if __name__=="__main__":
    unittest.main()
