"""Build a standalone replay with all paired outcomes and every X location score."""
import sys
import base64
import zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials43 import *


def data():
    seal("scored")
    rows = devices()
    out = [dict(id=n+1,old=t42.digits(d["old"]),K=t42.digits(d["K"]),X=t42.digits(d["X"]),
          start=d["start"],kind=d["kind"],burst=d["burst"],goals=d["goals"],runs={})
          for n,d in enumerate(rows)]
    scores = load(HERE/"scores.json")
    for m in MODES:
        s = scores[m]
        for n,u in enumerate(out):
            u["runs"][m] = dict(o=s["opportunities"][n],base=s["F"][n]["score"])
            if m=="X":
                u["forks"] = s["forks"][n]["alternatives"]
        for a in ARMS:
            for n,(d,r) in enumerate(zip(rows,read(path(m,a)),strict=True)):
                require(not r["error"],"incomplete")
                frames = out[n]["runs"][m][a] = []
                delta = 0
                for t,(act,why) in enumerate(r["actions"]):
                    p,y,c,e,origin = act[1],act[2],act[8],act[9],act[10]
                    k,z = r["obs"][t-1] if t else (-1,-1)
                    points = 100*W.hits(W.truth(d,m,t),d["goals"],y)//7
                    if d["start"]<=t<d["start"]+16:
                        delta += points-s["F"][n]["score"]//16
                    frames.append([t42.digits(p),t42.digits(c),e,origin,k,z,points,delta,t42.digits(y)])
                require(delta==s[a][n]["delta"],"replay delta")
    return encode(out)


def render(write=False):
    raw = data()
    f = REPO/"docs/probe.html"
    template = (HERE/"viewer.html").read_text()
    if write:
        f.write_text(template.replace("/*DATA*/",base64.b64encode(zlib.compress(raw)).decode()))
    text = f.read_text()
    packed = text.split('const packed="')[1].split('"')[0]
    require(text==template.replace("/*DATA*/",packed) and
            zlib.decompress(base64.b64decode(packed))==raw,"replay")
    print(f.name,f.stat().st_size)


if __name__=="__main__":
    render("--write" in sys.argv)
