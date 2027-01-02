"""Standalone replay of the five actual arms and every no-switch or single-date choice."""
import sys
import base64
import zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials44 import *


def frames(d,m,r,base,score):
    require(not r["error"],"complete run")
    seq = []
    delta = 0
    for t,(act,why) in enumerate(r["actions"]):
        p,y,c,e,origin = act[1],act[2],act[8],act[9],act[10]
        k,z = r["obs"][t-1] if t else (-1,-1)
        points = 100*W.hits(W.truth(d,m,t),d["goals"],y)//7
        if d["start"]<=t<d["start"]+16:
            delta += points-base//16
        seq.append([t42.digits(p),t42.digits(c),e,origin,k,z,points,delta,t42.digits(y)])
    require(delta+base==score,"viewer score")
    return seq


def data():
    seal("scored")
    rows = devices()
    out = [dict(id=n+1,old=t42.digits(d["old"]),K=t42.digits(d["K"]),X=t42.digits(d["X"]),
          start=d["start"],kind=d["kind"],burst=d["burst"],runs={})
          for n,d in enumerate(rows)]
    scores = load(HERE/"scores.json")
    for m in MODES:
        s = scores[m]
        runs = []
        for n,u in enumerate(out):
            z = s["timing"][n]
            r = u["runs"][m] = dict(z,base=s["F"][n]["score"],branches={})
            runs.append(r)
        for a in ARMS:
            for n,(d,r) in enumerate(zip(rows,read(path(m,a)),strict=True)):
                runs[n]["run"+a] = frames(d,m,r,runs[n]["base"],s[a][n]["score"])
        for i in range(0,N,CHUNK):
            for n,t,b in read(forkfile(m,i)):
                run = runs[n]
                result = next(o for o in run["options"] if o["t"]==t)
                seq = frames(rows[n],m,b,run["base"],result["score"])
                require(seq[:t+1]==run["runV"][:t+1],"same before switch")
                run["branches"][str(t)] = seq[t+1:]
    return encode(out)


def render(write=False):
    raw = data()
    f = REPO/"docs/probe-timing.html"
    template = (HERE/"viewer.html").read_text()
    if write:
        f.write_text(template.replace("/*DATA*/",base64.b64encode(zlib.compress(raw)).decode()))
    text = f.read_text()
    packed = text.split('const packed="')[1].split('"')[0]
    require(text==template.replace("/*DATA*/",packed) and zlib.decompress(base64.b64decode(packed))==raw,"replay")
    print(f.name,f.stat().st_size)


if __name__=="__main__":
    render("--write" in sys.argv)
