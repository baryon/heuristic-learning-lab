"""Package original visible RGB sequences for every distinct blind trajectory."""
from pathlib import Path
import base64
import sys
import zlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *


def trial(i,study):
    judge = task(i)
    variants = list(study["blind"])
    upper = load(root(i)/"maxima.json")["blind"] if i[0]!="I" else None
    demo = load(root(i)/"agreement.json") if i[0]=="I" else None
    cases = []
    for idx,(mode,seed,_) in enumerate(pairs(i,"blind")):
        frames,seqs = bytearray(),{}
        game = judge.make(seed,mode)
        start = game.image()
        for v in variants:
            r = records(i,"blind",v)[idx]
            key = tuple(r["actions"])
            if key not in seqs:
                b = judge.make(seed,mode)
                check(b.image()==start,"same initial view")
                offset = len(frames)
                scores = [b.score]
                for a in key:
                    try:
                        b.step(a)
                    except ValueError:
                        break
                    frames.extend(b.image())
                    scores.append(b.score)
                seqs[key] = (offset,scores)
            offset,scores = seqs[key]
            if r["status"] in ("won","lost"):
                check(scores[-1]==r["score"] and len(scores)==judge.info["limit"]+1,"UI score")
            expert = demo[mode][v][idx%300]["expert"] if demo else []
            if v==variants[0]:
                packets = {}
            packets[v] = [r["status"],r["score"],r["actions"],offset,scores,expert]
        blob = base64.b64encode(zlib.compress(start+frames,6)).decode()
        cases.append([upper[idx]["score"] if upper else None,packets,blob])
    return dict(info=judge.info,cases=cases,best=study["best"],route={v:meta(i,v)["route"] for v in variants},
                by={v:r["by"] for v,r in study["outcomes"]["blind"].items()},
                contrasts={k:[x["plus"],x["minus"]] for k,x in study["comparisons"].items()})


def render(write=False):
    source = load(ROOT/"summary.json")
    data = {i:trial(i,source["studies"][i]) for i in IDS}
    text = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    page = (ROOT/"viewer.html").read_text().replace("/*DATA*/",text)
    dest = REPO/"docs/routes.html"
    if write:
        keep(dest,page.encode())
    check(dest.read_text()==page,"viewer differs")
    print("Viewer checked",sum(len(x["cases"]) for x in data.values()),"paired cases")


if __name__=="__main__":
    render("--record" in sys.argv)
