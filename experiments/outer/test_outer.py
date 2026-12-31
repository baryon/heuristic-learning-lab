"""Invariants of the T4 equipment, release protocol and scoring code."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import score
from common import answer, world
from run import Channel
from reference import Fixed, Select


class Checks(unittest.TestCase):
    def test_interventions(self):
        base = Fixed()
        changes = {k:[x for x in world.GRID if base.act(x)!=world.truth(x,k)]
                   for k in world.KINDS}
        self.assertEqual([len(v) for v in changes.values()], [0,0,64,64])
        self.assertEqual(len(set(changes["novel"]) & set(changes["drift"])),16)
        for x in world.GRID:
            self.assertEqual(world.truth(x), (x[0]+(x[1]&2)+x[2])%4)

    def test_pairing(self):
        cases = world.cohort(4205, 3)
        self.assertEqual(len(cases),12)
        for i in range(3):
            cells = [(k,s,t) for b,k,s,t in cases.values() if b==i]
            self.assertEqual(len(set((s,t) for k,s,t in cells)),1)
            t = cells[0][-1]
            traces = {k:list(world.samples(k,s,t)) for k,s,t in cells}
            for trace in traces.values():
                self.assertEqual(len(trace),96)
                self.assertEqual(trace[:t-1],traces["same"][:t-1])
                self.assertEqual([(u-v)%4 for _,u,v in trace],
                                 [(u-v)%4 for _,u,v in traces["same"]])
            self.assertEqual([y for _,y,_ in traces["same"]],[y for _,y,_ in traces["surface"]])
            self.assertTrue(any(x[2]!=x[3] for x,_,_ in traces["surface"]))

    def test_alarm(self):
        self.assertEqual(score.classify("00010","drift",4),("detected",1))
        self.assertEqual(score.classify("01010","drift",4),("early",None))
        self.assertEqual(score.classify("00000","novel",4),("miss",None))
        self.assertEqual(score.classify("01000","surface",4),("false",None))

    def test_invalid_plans(self):
        plan = dict.fromkeys(("given","derived","hypothesis","rival","design","reject"),"yes")
        query = dict(x=[0,1,2,3],h=2,r=3)
        for invalid in ([],[query,query],[query]*13,[dict(query,h=True)]):
            with self.assertRaises(ValueError):
                answer(dict(plan,queries=invalid),1,{})
        self.assertIn(b"0,1,2,3,2,3,2",answer(dict(plan,queries=[query]),1,{}))

    def test_same_weight_even_if_one_stream_longer(self):
        def row(i,v):
            return dict(uid=str(i),post=v)
        a = {"same":{0:row(0,[0]),1:row(1,[1,1])}}
        b = {"same":{0:row(0,[1]),1:row(1,[0,0])}}
        self.assertEqual(score.contrast(a,b,["same"]),dict(delta=0,gain=1,loss=2))

    def test_causality_and_reset(self):
        tag = "Select"
        pipe = Channel(tag)
        try:
            trace = list(world.samples("drift",124,25))
            action,alarm,status = pipe.play(trace)
            self.assertEqual(status, "ok")
            self.assertEqual(pipe.play(trace), (action,alarm,status))
            model = Select()
            for (x,y,_),a,f in zip(trace,action,alarm,strict=True):
                self.assertEqual(model.act(x),int(a))
                self.assertEqual(model.observe(x,y),bool(int(f)))
        finally:
            pipe.close()


if __name__ == "__main__":
    unittest.main()
