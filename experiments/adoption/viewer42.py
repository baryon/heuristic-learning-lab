"""Pack all arms and the old-table control into a self-contained, offline comparison."""
from pathlib import Path
import base64
import zlib
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *


def prepare_data():
    seal("scored")
    scores = load(HERE/"scores.json")
    out = {}
    for phase,modes in PHASES.items():
        rows = out[phase] = []
        devices = cases(phase)
        for n,d in enumerate(devices):
            rows.append(dict(id=n+1,old=digits(d["old"]),K=digits(d["K"]),X=digits(d["X"]),
                start=d["start"],kind=d["kind"],burst=d.get("burst"),goals=digits(d["goals"]),runs={}))
        for m in modes:
            data = {a:load(location(phase,m,a)) for a in ARMS}
            for n,(row,d) in enumerate(zip(rows,devices)):
                u = row["runs"][m] = {"obs":[]}
                ref = data["I"][n]
                for t,(j,state,req,model,*_) in enumerate(ref["proposals"]):
                    k,z = ref["obs"][t-1] if t else (-1,-1)
                    u["obs"].append([k,z,state,req,j,model])
                base = previous.J.optimal(d["old"],d["goals"])
                for a in ARMS:
                    frames = u[a] = []
                    delta = 0
                    for t,(p,y,event,stamp,margin) in enumerate(data[a][n]["decisions"]):
                        target = W.truth(d,m,t)
                        points = 100*W.hits(target,d["goals"],list(map(int,y)))//7
                        if d["start"]<=t<d["start"]+16:
                            delta += points-100*W.hits(target,d["goals"],base)//7
                        frames.append([p,event,stamp,margin,points,delta,y])
                    require(len(frames)==29 and delta==scores[phase][m][a][n]["delta"],"viewer score")
    return encode(out)


def render(write=False):
    raw = prepare_data()
    p = REPO/"docs/adoption.html"
    template = (HERE/"viewer.html").read_text()
    if write:
        buf = base64.b64encode(zlib.compress(raw,6)).decode()
        p.write_text(template.replace("/*DATA*/",buf))
    text = p.read_text()
    b64 = text.split('const packed="')[1].split('"')[0]
    require(template.replace("/*DATA*/",b64)==text and
            zlib.decompress(base64.b64decode(b64))==raw,"replay")
    print(p.name,p.stat().st_size)


if __name__=="__main__":
    render("--write" in sys.argv)
