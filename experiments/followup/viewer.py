"""Render aligned agendas and actual changes for the T24 audit."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intervene import HERE,ROLES,KINDS,ARMS,inputs,streams,archive,truth,check,DAYS


def target(q):
    return next(x for x in "01234" if q[:11].count(x)==6)


def render():
    runs = []
    for seed,row in zip(inputs()["fresh"],archive("fresh"),strict=True):
        v = {}
        for k,events in streams(seed)[1].items():
            a = "".join(truth(events,i) or "-" for i in range(1,DAYS+1))
            v[k] = dict(actual=a,events=events)
            for r in ROLES:
                for arm in ARMS:
                    d = row[f"{k}-{r}-{arm}"]
                    choices = [[int(day),target(q)] for day,(q,y) in d["checks"].items()]
                    v[k][r+arm] = dict(choices=choices,states=d["states"])
        runs.append(v)
    data = json.dumps(runs,separators=(",",":")).replace("<","\\u003c")
    return (HERE/"viewer.html").read_text().replace("__DATA__",data)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = HERE.parents[1]/"docs"/"followup.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
