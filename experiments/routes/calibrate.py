"""Independent contract checks. Seeds 0..199 in both modes never enter formal splits."""
from pathlib import Path
import base64
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import *


def main():
    report = {}
    for t in "SIP":
        judge = task(t)
        info = judge.info
        author_test = subprocess.check_output([sys.executable,"-B","test.py"],cwd=taskdir(t),text=True)
        check(8<=info["limit"]<=24 and max(info["width"],info["height"])<=32,t)
        seen = set()
        rows = []
        for v in MODES:
            for seed in range(100,200):
                b = judge.make(seed,v)
                check(b.status=="playing" and b.case_id not in seen,"duplicate")
                seen.add(b.case_id)
                check(b.image()==judge.make(seed,v).image(),"unstable")
                if t=="S":
                    # Vary the entire unseen future without changing the observation.
                    alt = judge.make(seed,v)
                    alt.events = alt.events[:3]+tuple((1,1,1,1) for _ in range(17))
                    check(b.image()==alt.image(),"future")
                rows.append((t,BASE,[v,seed,b.case_id],False))
        with ProcessPoolExecutor(max_workers=12) as pool:
            data = list(pool.map(play,rows))
        for r,(_,_,(mode,s,uid),_) in zip(data,rows):
            b = judge.make(s,mode)
            for a in r["actions"]:
                check(type(a)==int and len(b.image())==3*info["width"]*info["height"],"interface")
                b.step(a)
                check(b.case_id==uid and type(b.score)==int and 0<=b.score<=100,t)
            check(len(r["actions"])==info["limit"] and r["score"]==b.score,"score")
            check(b.status==r["status"]==("won" if b.score>={"S":76,"P":91,"I":75}[t] else "lost"),"win")
        check(qualifies(summary(data)),t)
        report[t] = dict(author_test=author_test,ids=len(seen),by=summary(data)["by"],
                         scores=[r["score"] for r in data])
        if t=="I":
            families = set()
            samples = load(taskdir(t)/"demo.json")
            for idx,ep in enumerate(samples):
                b = judge.make(-1000001-idx,"standard")
                check(b.family==ep["family"] and b.family not in families,"family")
                families.add(b.family)
                for rgb,a in ep["frames"]:
                    check(b.image()==base64.b64decode(rgb) and a==b.expert(),"demonstration")
                    b.step(a)
                check(b.status!="playing","partial")
            report[t]["demo_families"] = len(families)
        print(t,report[t]["by"])
    obj(ROOT/"calibration.json",report)


if __name__=="__main__":
    main()
