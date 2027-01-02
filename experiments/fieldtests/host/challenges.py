"""After unblinding, verify all original hidden challenge examples using the actual judges."""
import json, re
from pathlib import Path
from bench import Bench, short
from records import lab, data, contents, load

def samples(t):
    if t=="C":
        for item in contents(load("chC"),"desk/hidden.json"):
            s=json.loads(item["trigger"].split("。")[0])
            if item["id"]=="M":
                control=dict(s,**{k:[s[k][i] for i in [0,3,2,1]] for k in ("target","stacks")})
            else:
                control=dict(s,target=s["stacks"],stacks=s["target"])
            route=re.search("[LPRD]{8,}",item["feasible"]).group()
            yield item["id"],control,s,list(route)
        return
    j=Bench(lab/"tasks"/"L").j
    band=j["band"]
    s=dict(p=[4,4,2],q=[8,5,3],g=[0,1,3,4,3,3,2],noise=[])
    for v in range(2):
        q=band(*s["q"])
        q[7]=v
        yield "AB"[v],dict(s,events=[[5,1,q]]),dict(s,events=[[6,1,q]]),None
    x=dict(s,g=[4]*7,events=[[3,0,band(5,4,2)],[4,1,band(6,5,3)]])
    yield "C",dict(x,events=x["events"][:1]),x,None
    x=dict(s,g=[4]*7,events=[[5,1,band(7,5,3)]])
    yield "D",x,dict(x,noise=[[i,1] for i in range(6,29,2)]),None

def extra_proof(j,code,s):
    # Two strategies fixed before observation, using only initial calibration and live z.
    f,g=j["family"]()[bytes(j["table"](j["band"](*s["p"]),j["band"](*s["q"])))]
    cells=[(i//7-i%7+6,i//7+i%7) for i in range(49)]
    if code=="C":
        comp=list(range(26))
        edges=[]
        for k,(x,y) in enumerate(cells):
            a,b=comp[x],comp[y+13]
            if a!=b:
                comp=[a if c==b else c for c in comp]
                z=j["sensor"](s,5+len(edges),k)[1]
                edges.append((x,y+13,z))
        assert len(edges)==24
        values={0:0,1:0}
        for _ in edges:
            for a,b,z in edges:
                if a in values: values[b]=z-values[a]
                if b in values: values[a]=z-values[b]
        estimate=[values[x]+values[13+y] for x,y in cells]
    else:
        q=g[:]
        for y in range(1,13):
            k=next(k for k,(a,b) in enumerate(cells) if b==y and f[a]==0)
            q[y]=min(j["sensor"](s,3+2*y+i,k)[1] for i in (0,1))
        estimate=j["table"](f,q)
    y=[min(range(7),key=lambda i:abs(estimate[x*7+i]-v)) for x,v in enumerate(s["g"])]
    return j["score"](j["sensor"](s,28,0)[0],s["g"],y)

def check():
    for t in "LC":
        b=Bench(lab/"tasks"/t)
        for code,ctrl,s,w in samples(t):
            a,c=b.check([ctrl,s])
            assert a["win"] and not c["win"] and c["scope"] in ("core","extra")
            if t=="C":
                assert b.j["run"](s,w)["win"]
            elif not c["witness"]:
                assert extra_proof(b.j,code,s)>=6
            print(t,code,short(a),short(c),"fixed witnesses",bool(a["witness"]),bool(c["witness"]))
if __name__=="__main__": check()
