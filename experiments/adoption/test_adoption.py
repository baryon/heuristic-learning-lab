"""Pre-draw checks on synthetic data and excluded T41 devices."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scoring import *


def fixture(rule):
    env = {}
    exec(compile(source(rule).read_bytes(),str(source(rule)),"exec"),env)
    env.update(base=[0]*49,tick=-1)

    def observe(j=0,z=0,state=0,edits=None):
        frame = bytearray(189)
        at = 27*(j//7)+3*(j%7)
        frame[at:at+2] = bytes([40+20*z,190])
        for k in range(7):
            frame[k*27+21] = 40
        table = [0]*49
        for pos,value in (edits or {}).items():
            table[pos] = value
        env["tick"] += 1
        env["propose"] = lambda rgb: ([0,table,[],state,"test","profile",0,0],"test")
        return env["decide"](frame)[0]

    observe()
    return observe


class TestAdoption(unittest.TestCase):
    def test_confirm_out_of_sample(self):
        step = fixture("V")
        self.assertEqual(step(3,1,2,{3:1,4:7})[9],"wait")
        self.assertEqual(step(3,1,2,{3:1,4:7})[9],"wait")
        a = step(4,7,2,{3:1,4:7,5:8})
        self.assertEqual(a[9:11],["validated",2])
        self.assertEqual(a[1][3:6],[1,7,0])
        self.assertEqual(step(6,0,2,{3:1,4:7,5:8})[9:11],["keep",2])
        self.assertEqual(step(5,6,2,{3:1,4:7,5:6})[9:11],["revoke",0])
        self.assertEqual(step(5,6,2,{5:6})[9],"wait")
        self.assertEqual(step()[9],"old")
        self.assertEqual(step(4,7,2,{4:7})[9],"wait")

    def test_competition(self):
        step = fixture("D")
        self.assertEqual(step(3,1,2,{3:1})[9:12],["prefer-old",0,0])
        self.assertEqual(step(3,1,2,{3:1,4:7})[9:12],["prefer-new",2,1])
        self.assertEqual(step(4,0,2,{3:1})[9:12],["prefer-old",0,-.25])
        self.assertEqual(step()[11],0)

    def test_paired(self):
        a,b,c = [dict(harm=i<0,score=100+i) for i in (-1,0,1)]
        x = contrast([b,a,b,c],[a,c,a,c])
        self.assertEqual((x["prevented"],x["introduced"],x["risk_pp"],x["points"]),(2,1,25,0))

    def test_failure(self):
        d = cases("history")[0]
        data = grade(d,"N",dict(decisions=[]),dict(proposals=[]))
        self.assertEqual([data[k] for k in ("score","recovery17","errors","deficit")],[0,17,784,1600])

    def test_burst(self):
        d = dict(cases("history")[0],burst=[2,3,4])
        self.assertEqual([u for u in range(-2,16) if W.read(d,"B",u+d["start"],1)!=d["old"][1]],
                         [0,1,5,6,7,8])
        self.assertTrue(all(W.truth(d,"B",t)==d["old"] for t in range(29)))

    def test_same_stream(self):
        assemble()
        d = dict(cases("history")[0],burst=[4,1,3])
        for m in ("X","B","E2","K","N"):
            rows = [entry((d,m,a)) for a in ARMS]
            self.assertEqual([r["error"] for r in rows],[None]*4)
            self.assertEqual({r["mode"] for r in rows},{"seccomp"})
            self.assertEqual(len({r["common"] for r in rows}),1)
            if m!="B":
                check_history(rows[0],load(OLD/"results/A"/(m+".json"))[0])
                s = grade(d,m,rows[0],rows[0])
                self.assertEqual(s["score"],1600-load(OLD/"scores.json")[m]["A"][0]["loss"])


if __name__=="__main__":
    unittest.main()
