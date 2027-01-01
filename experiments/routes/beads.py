"""Supplementary, post-selection audit. A wasted move on an empty column can be removed.
Appending any leftover bead can't decrease accumulated reward, so a best play consumes all 16.
"""
from pathlib import Path
import subprocess
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *


def read_board(rgb):
    colors = ("ff6961","ffd166","40d6a0","64adff")
    shapes = ("111111111","010111010","101010101","111010010")
    def pixel(x,y):
        j = 3*(21*y+x)
        return rgb[j:j+3].hex()
    def bead(x,y):
        color = pixel(x,y)
        pattern = "".join(str(int(pixel(x+c,y+r)==color)) for r in (-1,0,1) for c in (-1,0,1))
        return chr(65+colors.index(color)*4+shapes.index(pattern))
    return bead(2,2)+"".join(bead(2+5*x,7+5*y) for y in range(4) for x in range(4))


def audit_beads(i):
    receipt("freeze")
    judge = task(i)
    batches = phases(i)
    data = "\n".join(read_board(judge.make(s,m).image())
                     for g in batches for m,s,_ in pairs(i,g))
    with tempfile.TemporaryDirectory() as folder:
        exe = Path(folder)/"audit"
        subprocess.run(["c++","-std=c++17","-O3",ROOT/"beads.cpp","-o",exe],check=True)
        results = iter(subprocess.check_output([exe],input=data,text=True).splitlines())
    table = {}
    for g,names in batches.items():
        table[g] = []
        for k,(m,s,_) in enumerate(pairs(i,g)):
            score,actions = next(results).split()
            b = judge.make(s,m)
            for a in actions:
                b.step(int(a))
            check(b.status!="playing" and int(score)==b.score,"witness")
            check(all(records(i,g,v)[k]["score"]<=b.score for v in names),"score above optimum")
            table[g].append(dict(score=b.score,possible=b.status=="won",actions=list(map(int,actions))))
    check(next(results,None)==None,"extra witnesses")
    obj(root(i)/"maxima.json",table)


if __name__=="__main__":
    for i in ("I1","I2"):
        audit_beads(i)
