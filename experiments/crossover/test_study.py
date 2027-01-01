"""Cross-check public transitions, replay, optimality and delivery integrity."""
from pathlib import Path
import base64
import sys
import unittest
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lock import ROOT,TASK,REPO,SKILLS,sha,load
from evaluate import cases,task,source,rows,runner
from select_versions import ARMS,ASSIGN,DELIVERY
from certificate import board
from verify import phases


def simulate(text,path):
    halls = [list(text[:25]),list(text[25:])]
    cars = [12,12]
    start = 12
    for step,d in enumerate(path):
        if start==0 or step>=16 or d not in (0,1,2,3):
            raise ValueError("attempted extra or invalid move")
        for h,grid in enumerate(halls):
            y,x = divmod(cars[h],5)
            x += (0,1,0,-1)[d]
            y += (-1,0,1,0)[d]
            p = y*5+x
            if 0<=x<5 and 0<=y<5 and grid[p]!="#":
                cars[h] = p
                if grid[p]=="*":
                    grid[p] = "."
                    start -= 1
    return 12-start


class Twin(unittest.TestCase):
    def test_actions_from_rgb(self):
        for group,versions in phases().items():
            layouts = [board(task().make(s,v).image()) for v,s,_ in cases(group)]
            for name in versions:
                for r,t in zip(rows(group,name),layouts,strict=True):
                    n = simulate(t,r["actions"])
                    self.assertEqual(r["score"],n*100//12)
                    self.assertEqual(r["status"],"won" if n>=11 else "lost")
                    self.assertTrue(n==12 or len(r["actions"])==16)

    def test_witnesses(self):
        for k,certs in load(ROOT/"maxima.json").items():
            for r,(v,s,c) in zip(certs,cases(k),strict=True):
                self.assertEqual(simulate(board(task().make(s,v).image()),r["path"]),r["maximum"])

    def test_visible_feedback(self):
        for name in phases()["train"]:
            for r,(v,s,c) in zip(rows("train",name),cases("train"),strict=True):
                g = task().make(s,v)
                for frame,a,why in r["frames"]:
                    self.assertEqual(zlib.decompress(base64.b64decode(frame)),g.image())
                    self.assertIsInstance(why,str)
                    g.step(a)
                self.assertEqual((g.case_id,g.score,g.status),(c,r["score"],r["status"]))

    def test_invalid_actions(self):
        g = task().make(5,"standard")
        for a in (-1,4,True,None,1.0):
            with self.assertRaises(ValueError):
                g.step(a)
        for _ in range(16):
            g.step(0)
        with self.assertRaises(ValueError):
            g.step(0)

    def test_packages(self):
        for a in ARMS:
            root = (SKILLS if load(ASSIGN)[a]=="adaptive" else ROOT/"control")/"play-twin-halls"
            doc = runner.check_package(root)
            self.assertEqual(doc["task"],runner.task_files(TASK))
            self.assertEqual(sha(root/"scripts/policy.py"),sha(source(load(DELIVERY)[a])))
            self.assertEqual(doc["weights"]["parameters"],0)
            for mode in ("stress","standard"):
                f = ROOT/"offline"/a/mode
                for r,j in zip(load(f/"episodes.json")["results"],load(f/"evidence.json")["records"],strict=True):
                    self.assertEqual(r["trace"],j["trace"])
                    self.assertEqual(r["score"],j["score"])


if __name__=="__main__":
    unittest.main()
