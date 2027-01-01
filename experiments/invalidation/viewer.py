"""Generate and byte-verify a local replay from every recorded monitoring run."""
from pathlib import Path
import base64
import zlib
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import *


def digits(row):
    return "".join(map(str,row))


def prepare_data():
    seal("scored")
    cases = draw(True)
    out = []
    for n,d in enumerate(cases):
        out.append(dict(id=n+1,old=digits(d["old"]),K=digits(d["K"]),X=digits(d["X"]),
            start=d["start"],kind=d["kind"],goals=digits(d["goals"]),arms={}))
    for m in MODES:
        for d in out:
            d["arms"][m] = {}
        for a in ARMS:
            for d,r in zip(out,load(path(a,m)),strict=True):
                require(r["error"] is None,"incomplete replay")
                sequence = []
                for i,(act,reason) in enumerate(r["decisions"]):
                    j,t,y,state,why,model,num,axis = act
                    k,z = r["obs"][i-1] if i else (-1,-1)
                    sequence.append([k,z,digits(t),digits(y),state,why,model,num,axis])
                d["arms"][m][a] = sequence
    return encode(out)


def render(write=False):
    raw = prepare_data()
    p = REPO/"docs/invalidation.html"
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
