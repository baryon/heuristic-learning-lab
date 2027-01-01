"""Build an accessible reader for the exported runs without querying the policy."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from organize import ROOT,REPO,TASK,load,require
import base64


def read_batch(name):
    p = ROOT/"offline"/name/"replay.html"
    data = p.read_text().split("const [info,episodes]=",1)[1]
    info,episodes = json.JSONDecoder().raw_decode(data)[0]
    require(info==load(TASK/"task.json"),"task")
    out = []
    for ep in episodes:
        result,frames = next(iter(ep.values()))
        states = []
        for rgb,action,reason in frames:
            b = base64.b64decode(rgb)
            def color(x,y):
                offset = 3*(info["width"]*y+x)
                return b[offset:offset+3].hex()
            def grid(start):
                return [color(start+3*c,4+3*r) for r in range(6) for c in range(6)]
            states.append(dict(board=grid(26),goal=grid(3),yarn=[color(5+3*i,25) for i in range(12)],
                               action=action,reason=reason))
        require(len(states)==12 and sorted(s["action"] for s in states)==list(range(12)),"slots")
        cloth = ["f2e8d1"]*36
        preview = 5 if name=="standard" else 2
        for t,state in enumerate(states):
            require(cloth==state["board"] and states[0]["goal"]==state["goal"],"image")
            yarn = state["yarn"]
            for i,c in enumerate(yarn):
                expected = "141b30" if i<t else "697e99" if i>=t+preview else states[i]["yarn"][i]
                require(c==expected,"visibility")
            a = state["action"]
            for i in range(6):
                cloth[a*6+i if a<6 else i*6+a-6] = yarn[t]
        require(sum(x==y for x,y in zip(cloth,states[-1]["goal"]))==result["score"],"terminal")
        out.append(dict(steps=states,score=result["score"],end=cloth))
    return out


def render():
    data = {name:read_batch(name) for name in ("standard","stress")}
    value = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"reader.html").read_text().replace("__DATA__",value)


if __name__=="__main__":
    dest = REPO/"docs"/"silk-crossing.html"
    page = render()
    if "--check" in sys.argv:
        require(dest.read_text()==page,"reader")
    else:
        dest.write_text(page)
