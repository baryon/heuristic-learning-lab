"""Pre-draw checks, using retired controls or constructed data."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score44 import *


class TimingTests(unittest.TestCase):
    def test_controlled(self):
        old = [0]*49
        env = dict(sample=set(),base=old,decide=lambda rgb:(env["action"][:],"test"))
        exec((HERE/"stable.py").read_text(),env)
        def feed(req,k,value):
            frame = bytearray(189)
            if req=="watch":
                for j in range(49):
                    frame[27*(j//7)+3*(j%7)+1]=190
                env["sample"].clear()
            else:
                frame[27*(k//7)+3*(k%7)+1]=190
            p = old[:]
            p[6] = value
            def validate(rgb):
                env["sample"].add(k)
                return [3,old,[],0 if req=="watch" else 2,req,"profile",0,0,p],"test"
            env["validate"] = validate
            return env["decide"](frame)[0][0]
        feed("watch",-1,0)
        self.assertEqual(feed("test",0,5),3)
        self.assertEqual(feed("recheck",1,5),3)
        self.assertEqual(feed("test",0,5),3)
        self.assertEqual(env["stable"],1)
        self.assertEqual(feed("test",2,4),3)
        self.assertEqual(env["stable"],0)
        self.assertEqual(feed("test",4,4),3)
        self.assertEqual(feed("test",5,4),6)
        self.assertEqual(feed("test",7,4),3)

    def test_calibration(self):
        rates = calibrate()
        self.assertEqual(rates[:3],[[36,316],[19,192],[125,182]])
        self.assertEqual(rates[-1],[266,992])
        self.assertEqual(law([],rates),[1])
        self.assertEqual(law([{"wait":0},{"wait":2}],[[1,2],[0,3],[1,4]]),
                         [Fraction(1,2),Fraction(1,8),Fraction(3,8)])
        self.assertEqual(law([{"wait":0},{"wait":1}],[[1,1],[1,3]]),[1,0,0])

    def test_exchange(self):
        opts = lambda a,b:[dict(wait=0,score=a),dict(wait=None,score=b)]
        e = exchange([dict(S=0,options=opts(10,2)),dict(S=None,options=opts(3,7))])
        self.assertEqual((e["S_minus_random"],e["feasible"],e["active"]),(6,1,0))
        self.assertEqual(contrast([5,8,7],[4,7,6])["ci"],[1,1])

    def test_history(self):
        assemble()
        rates = calibrate()
        rows = prev.devices()
        for m,ns in (("X",[40,82,85,100]),("K",[0,2]),("B",[43]),("E2",[0]),("N",[0])):
            refs = read(prev.path(m,"V"))
            immediate = read(prev.path(m,"T"))
            for n in ns:
                v,d = refs[n],rows[n]
                ops = opportunities(v)
                if m=="X" and n in (40,82,85):
                    s = select(ops,"S")
                    self.assertEqual(injection(s),{40:[24,17],82:[19,40],85:None}[n])
                for a in ARMS:
                    o = select(ops,a,coin_tape(d["seed"],rates))
                    r = entry((d,m,a,injection(o) if a=="W" else None))
                    self.assertIsNone(r["error"])
                    check(d,m,a,r,v,o)
                    if a=="T":
                        self.assertEqual(r["actions"],immediate[n]["actions"])
                    if o:
                        prev.same_fork(entry((d,m,"W",injection(o))),r)

    def test_whole_timing(self):
        d = prev.devices()[40]
        coins,rates = [False]*LIMIT,calibrate()
        coins[1] = True
        v = entry((d,"X","V",None))
        ops = opportunities(v)
        branches = {o["t"]:entry((d,"X","W",injection(o))) for o in ops}
        rs = {a:[entry((d,"X",a,injection(select(ops,a,coins)) if a=="W" else None))] for a in ARMS}
        data = {a:[prev.grade(d,"X",rs[a][0])] for a in ARMS}
        dist = timing(d,"X",rs,data,0,coins,rates,branches)
        self.assertEqual((dist["T"],dist["W"],dist["S"]),(0,1,2))
        self.assertEqual(len(dist["options"]),len(ops)+1)
        self.assertAlmostEqual(sum(o["p"] for o in dist["options"]),1)
        self.assertEqual(prev.grade(d,"X",dict(actions=[]))["score"],0)


if __name__=="__main__":
    unittest.main()
