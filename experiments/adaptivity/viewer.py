"""A portable reader for T40's paired measurement streams."""
from pathlib import Path
import sys
import base64
import zlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials import *


def digits(x):
    return "".join(map(str,x))


def pack():
    stamp("scored")
    stamp("population")
    cases = load(HERE/"cases.json")
    plans = load(HERE/"plans.json")
    data = {a:load(filename(a)) for a in ARMS}
    scores = load(HERE/"scores.json")
    groups = {m:[] for m in MODES}
    for i,(m,s,k) in enumerate(cases):
        b = J.make(int(s),m)
        group = {}
        for a in ARMS:
            rec = data[a][i]
            require(rec["error"] is None,"incomplete trial")
            group[a] = dict(pred=[digits(action[1]) for action,why in rec["actions"]],
                            at=[j for j,z in plans[i]["initial"]+rec["observed"]],
                            suggested=[action[0] for action,why in rec["actions"]],
                            control=[digits(action[2]) for action,why in rec["actions"]],
                            c=[row["left"] for row in scores[a][i]],
                            hits=[row["hits"] for row in scores[a][i]])
        groups[m].append(dict(id=i%N+1,truth=digits(b.table),goals=digits(b.goals),arms=group))
    pop = load(HERE/"population.json")
    return dict(games=groups,counts=pop["counts"],total=pop["total"])


def render(write=False):
    payload = encode(pack())
    target = REPO/"docs/adaptivity.html"
    template = (HERE/"viewer.html").read_text()
    if write:
        text = base64.b64encode(zlib.compress(payload,9)).decode()
        target.write_text(template.replace("/*ARCHIVE*/",text))
    page = target.read_text()
    data = page.split('const compressed="',1)[1].split('"',1)[0]
    require(page==template.replace("/*ARCHIVE*/",data),"template")
    require(zlib.decompress(base64.b64decode(data))==payload,"replay content")
    print(target.name,target.stat().st_size)


if __name__=="__main__":
    render("--write" in sys.argv)
