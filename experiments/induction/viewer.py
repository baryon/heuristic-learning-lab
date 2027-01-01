"""One self-contained replay, including the unmodified A program on both alternative streams."""
import base64
from pathlib import Path
import sys
import zlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *


def digits(seq):
    return "".join(map(str,seq))


def data(i):
    s = load(ROOT/"freeze.json")[i]
    count = load(folder(i)/"identifiability.json")
    truth = load(folder(i)/"oracle.json")
    selected = {a:v for a,v in s["best"].items() if v}
    if "A" in selected:
        selected.update({"A"+b:selected["A"]+b for b in "BC"})
    runs = {a:rows(i,"blind",s["mapping"][v]) for a,v in selected.items()}
    games = []
    for n,d in enumerate(truth):
        programs = {}
        for a,v in selected.items():
            r = runs[a][n]
            if not r["ok"]:
                programs[a] = dict(error=r["status"],exact=False)
                continue
            frames = [act for act,reason in r["decisions"]]
            programs[a] = dict(c=count[v][n],at=[j for j,y in r["visible"]],
                pred=[digits(t) for p,t,y in frames],control=[digits(y) for p,t,y in frames],
                suggested=[p for p,t,y in frames],exact=r["exact"],hits=r["controlled"])
        games.append(dict(id=n+1,truth=digits(d["truth"]),goals=digits(d["goals"]),arms=programs))
    demos = {}
    for m,values in load(ROOT/"evidence.json")[i].items():
        demos[m] = {a:[r["example"]["id"],r["example"]["first_distinguishing_active_probe"]]
                    for a,r in values.items() if r["example"] and a!="A"}
    return dict(versions=selected,stress=games[:300],standard=games[300:],demos=demos)


def render(write):
    record("summary")
    blob = encode({i:data(i) for i in REPS})
    packed = base64.b64encode(zlib.compress(blob,9)).decode()
    require(zlib.decompress(base64.b64decode(packed))==blob,"embedded data")
    html = (ROOT/"viewer.html").read_text().replace("/*ARCHIVE*/",packed)
    p = REPO/"docs/induction.html"
    if write:
        p.write_text(html)
    else:
        stored = p.read_text().split('const compressed="')[1].split('"')[0]
        require(zlib.decompress(base64.b64decode(stored))==blob and
                p.read_text().replace(stored,packed)==html,"page")
    print(p.name,len(blob),len(packed))


if __name__=="__main__":
    render("--write" in sys.argv)
