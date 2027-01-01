"""Post-freeze diagnosis only. No estimate from this module enters a player."""
from pathlib import Path
import importlib.util
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import REPO,ROOT,cases,rows,task,receipt,save,load,check

AUDIT = REPO/"docs/audits/T30-T35"
spec = importlib.util.spec_from_file_location("audit_water",AUDIT/"check_water.py")
audit_water = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_water)


def material(game,left,right):
    mode,seed,_ = game
    obj = task().make(seed,mode)
    flat = [k for group in (obj.routes,obj.orders) for item in group for k in item]
    for r in (left,right):
        obj = task().make(seed,mode)
        flat.extend(audit_water.state(obj))
        for action in r["actions"]:
            obj.step(action)
            flat.extend(audit_water.state(obj))
        check(obj.status==r["status"] and obj.score==r["score"] and len(r["actions"])==12,"replay")
    return " ".join(map(str,flat))


def stats(table):
    out = {}
    for mode in ("standard","stress"):
        part = [x for x in table if x["variant"]==mode]
        r = dict(impossible=sum(x["g0"][0]<81 for x in part))
        for name in ("g0","v0"):
            lost = [next(i for i,v in enumerate(x[name]) if v<81) for x in part if x[name][0]>=81 and x[name][-1]<81]
            r[name] = dict(reachable_losses=len(lost),early=sum(i<=8 for i in lost))
        out[mode] = r
    return out


def diagnose(record=False):
    receipt("delivery")
    a,b = [rows("blind",v) for v in ("g0","v0")]
    inputs = [material(g,x,y) for g,x,y in zip(cases("blind"),a,b,strict=True)]
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/"oracle"
        subprocess.run(["c++","-std=c++17","-O3",AUDIT/"water_oracle.cpp","-o",exe],check=True)
        output = audit_water.oracle(exe,inputs)
    table = []
    for i,(curve,x,y) in enumerate(zip(output,a,b,strict=True)):
        check(len(curve)==26 and curve[0]==curve[13],"upper bounds")
        line = dict(index=i,variant=x["variant"])
        for k,r,v in [("g0",x,curve[:13]),("v0",y,curve[13:])]:
            check(v==sorted(v,reverse=True) and v[-1]==r["score"],"curve")
            line[k] = v
        table.append(line)
    dest = ROOT/"bounds.json"
    if record:
        save(dest,table)
        receipt("diagnosis",[dest,ROOT/"diagnose.py",AUDIT/"check_water.py",AUDIT/"water_oracle.cpp"])
    check(table==load(dest),"post-hoc bounds")
    print(stats(table))


if __name__=="__main__":
    diagnose("--record" in sys.argv)
