"""Pair the fixed-rotation intervention with the authors' chosen probes."""
from pathlib import Path
import argparse
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import replay,aggregate,check,load,ROOT,R,ROLES,GROUPS
from forced import design,requests,pack
from seal import dump
from runner import tape


def compare():
    check(design()<load(R/"seed.json")["time"],"design timing")
    logs,ts,truth,preds = replay()
    req,_ = requests()
    stamp = load(R/"predictions.lock.json")["time"]
    phase,stamp = pack("fixed",None,stamp)
    fixed,_ = pack("fixed_predictions",None,stamp)
    check(list(phase)==list(req),"keys")
    check(set(fixed)=={k for k,d in phase.items() if d["status"]=="ok"},"fixed predictions")
    info = {}
    for key,(r,rows,_) in req.items():
        k = key.split("-")[2]
        d = phase[key]
        old,new = preds.get(key,""),fixed.get(key,"")
        stat = dict(n=1,fixed_error=int(not tape(new,len(ts)*12) or len(new)!=len(ts)*12),
                    fixed_certain=int(bool(d["certain"])),self_certain=int(bool(logs[key][-1]["certain"])),
                    fixed_fit=int(d["past"]==[y for t,y in rows]),self_cost=sum(len(v["test"]) for v in logs[key]))
        def matches(s):
            valid = tape(s,len(ts)*12) and len(s)==len(ts)*12
            return [valid and s[i*12:i*12+12]==y for i,y in enumerate(truth[k])]
        x,y = matches(old),matches(new)
        for name,ix in (("uniform",slice(512)),("directed",slice(512,None)),("focus",slice(-20,None))):
            a,b = x[ix],y[ix]
            stat[name+"_self"] = sum(a)
            stat[name+"_fixed"] = sum(b)
            stat[name+"_wins"] = sum(not u and v for u,v in zip(a,b,strict=True))
            stat[name+"_losses"] = sum(u and not v for u,v in zip(a,b,strict=True))
        info[key] = stat
    return {r:{g:aggregate([v for key,v in info.items() if key[0]==r and key.split("-")[2] in ks])
               for g,ks in GROUPS.items()} for r in ROLES}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    result = compare()
    path = ROOT/"fixed_summary.json"
    if cli.parse_args().seal:
        dump(path,result)
    check(load(path)==result,"fixed summary")
    for r,groups in result.items():
        for k,d in groups.items():
            print(r,k,"directed self/fixed",d["directed_self"],d["directed_fixed"],
                  "fixed wins/losses",d["directed_wins"],d["directed_losses"],
                  "uniform wins/losses",d["uniform_wins"],d["uniform_losses"],
                  "certain self/fixed",d["self_certain"],d["fixed_certain"],"errors",d["fixed_error"])
