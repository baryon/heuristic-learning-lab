"""Offline per-batch evidence and forecast explorer."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import report
from reference import stages
from trial import HERE,REC,ORDERS,NEW,OLD,keys,valid,load,check,read,test_orders


def render():
    stats,counts = report()
    check(stats==load(HERE/"summary.json"),"score")
    ref = load(REC/"reference.json")
    preds = load(REC/"predictions.json")
    orders = test_orders()
    logs = {}
    for j,(cases,models) in enumerate(stages()):
        for key,label in zip(cases,keys(cases),strict=True):
            i,k,r = key
            idx = f"{j}-{label}"
            m = models[label]
            s = counts[idx]
            observed = cases[key]
            example = s["first_error"] or 0
            if j<2:
                t = m["test"]
                a,b = ((m[x] or ["?"*8])[-1] for x in ("x","y"))
            else:
                t = orders[k][example]
                p = preds.get(idx,"")
                a = p[12*example:12*example+12] if valid(p,12*ORDERS) else "?"*12
                b = ""
            y = read(t,k)
            rows = [" → ".join(observed[v]) for v in (m["proof"] or [])]
            logs.setdefault(label,[]).append(dict(t=t,y=y,a=a,b=b,rows=rows,verified=s["proof"],
                 correct=s["correct"],left=ref["prior"][idx]["remaining"],distinct=s["distinct"],
                 **{n:m[n] for n in ("proof","primary","rival","status")}))
    data = json.dumps(dict(stats=stats,logs=logs,new=NEW,old=OLD),separators=(",",":"),
                      ensure_ascii=False).replace("<","\\u003c")
    return (HERE/"viewer.html").read_text().replace("__DATA__",data)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = HERE.parents[1]/"docs"/"synthesis.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
