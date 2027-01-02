"""Compact browser-only comparison of every non-trivial P/T pair."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score45 import *

def build():
    scores=load(HERE/"scores.json")
    rows={}
    for m in "XKB":
        logs={a:read(path(m,a)) for a in "PT"}
        pairs=[]
        for i,d in enumerate(devices()):
            item=[d["start"],d["kind"] if m=="X" else ""]
            for a in "PT":
                score=scores[m][a][i]["score"]
                hits=events=""
                probes=[]
                for t,(act,w) in enumerate(logs[a][i]["actions"]):
                    hits+=str(t42.previous.J.hits(W.truth(d,m,t),d["goals"],act[2]))
                    events+=("!" if "改测" in w else {"validated":"+","revoke":"-"}.get(act[9],"."))
                    probes.append(act[0])
                require(sum(100*int(x)//7 for x in hits[d["start"]:d["start"]+16])==score,"timeline")
                item.append([score,hits,events,probes])
            pairs.append(item)
        rows[m]=pairs
    return (HERE/"template.html").read_text().replace("/*ROWS*/",json.dumps(rows,separators=(",",":")))

if __name__=="__main__":
    f=REPO/"docs/fieldtests.html"
    html=build()
    if "--write" in sys.argv: f.write_text(html)
    require(f.read_text()==html,"viewer")
