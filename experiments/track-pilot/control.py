"""Run the four unrelated cold controls under the previous instrumentation."""
from pathlib import Path
import json
import sys
import time

ROOT=Path(__file__).resolve().parent
DESIGN=ROOT.parent/"track-design"
sys.path[:0]=[str(DESIGN),str(ROOT)]
from run import trial, init, CONTROLS, sha, write
from audit import inspect, read


def frozen():
    for name,h in read(ROOT/"frozen.json").items():
        assert sha(ROOT/name)==h,name


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    frozen()
    src,out=[Path(p).resolve() for p in sys.argv[1:]]
    init(src,out)
    env=read(out/"environment.json")
    prev=read(DESIGN/"public/environment.json")
    for key in ("gl","webots","python","executables","upstream","numpy","cv2","world_seed"):
        assert env[key]==prev[key],key
    for tag,driver,s,expected in CONTROLS:
        write(out/(tag+".charge.json"),dict(tag=tag,charge=1,t=time.time()))
        r=trial(src,out,tag,s,driver,True)
        old=read(DESIGN/f"controls/{tag}.json")
        inspect(out,r,s,(src/"sim/worlds/stock.wbt").read_text(),None,False,True)
        assert r["score"]==old["score"] and r["score"]["status"]==expected
        assert r["files"]["rgb.raw"]==old["files"]["rgb.raw"]
