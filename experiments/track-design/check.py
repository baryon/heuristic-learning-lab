"""Public corpus selection and off-simulator acceptance."""
from pathlib import Path
from copy import deepcopy
import hashlib
import json
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from road import Judge, validate, parse, station, A, B
from families.G import family as G
from families.V import family as V

FAMILY = dict(G=G,V=V)
SEEDS = [(0,False),(1,False),(2,True),(53,False),(97,True)]
BASE = dict(segments=[[6.,0]], width=1., offset=0., yaw=0., posts=[], paint=[],
            road=[.14]*3, edge=[.95]*3, verge=[.3,.38,.32], sun=1.5)


def check(k,s):
    validate(s)
    r=FAMILY[k].scope(s)
    if r not in ("core","extra"):
        raise ValueError("family")
    return r


def static():
    failures=[]
    summary={}
    for k,f in FAMILY.items():
        for e in (False, True):
            digest=hashlib.sha256()
            for i in range(6000):
                try:
                    s=f.sample(i,e)
                    assert check(k,s)==("extra" if e else "core")
                    v=json.dumps(s,sort_keys=True,allow_nan=False)
                    digest.update(v.encode()+b"\n")
                    if i<100:
                        assert s==f.sample(i,e)==parse(v)
                        assert Judge(s).tick((0,s["offset"],s["yaw"]),[],0)==("",[])
                        for p in ("posts","paint"):
                            s[p].reverse()
                        s["sun"]=1.4444444441
                        assert check(k,s)==("extra" if e else "core")
                except Exception as err:
                    failures.append([k,e,i,repr(err)])
            summary[k+str(e)] = digest.hexdigest()
    tests={}
    def reject(key, fn):
        try:
            fn()
        except ValueError as err:
            tests[key]=str(err)
            return
        raise AssertionError(key)
    for name, change in [
        ("key",dict(path="x")),("boolean",dict(offset=True)),("nan",dict(sun=float("nan"))),
        ("total",dict(segments=[[5.,0]])),("short",dict(segments=[[.1,0],[6,0]])),
        ("turn",dict(segments=[[1,.6],[5,0]])),("heading",dict(segments=[[3,.7],[3,.3]])),
        ("first",dict(posts=[[.08,.25,.06]])),("touch",dict(posts=[[1,.25,.08],[1.1,.28,.08]])),
        ("outside",dict(posts=[[1,.46,.05]])),("blocked",dict(posts=[[1,0,.05]])),
        ("color",dict(edge=[1,1,1.1])),("width",dict(width=.4)),
        ("paint",dict(paint=[[1,2,.2,.05],[1.5,3,.21,.03]])),
        ("interval",dict(paint=[[0,0,.2,.05]]))]:
        reject(name,lambda:validate(dict(BASE,**change)))
    reject("duplicate",lambda:parse('{"width":1,"width":1}'))
    for name in FAMILY:
        reject(name,lambda:check(name,BASE))
    # No fixed scene count in geometry. More solids/stripes than either generator emits.
    bulk=dict(BASE,segments=[[2,.75],[4,-.8]],posts=[[1+.2*i,.3,.05] for i in range(20)],
              paint=[[.1*i,.1*i+.06,-.2,.02] for i in range(57)])
    validate(bulk)
    j=Judge(bulk)
    for step in range(1,601):
        assert not j.tick(station(bulk["segments"],step/100),[],step)[0]
    def result(p, step=1, native=()):
        return Judge(BASE).tick(p,native,step)[0]
    assert result((0,.5-B,0))==""
    assert result((0,.5-B+2e-8,0))=="outside"
    assert result((0,.37,.78))=="outside"
    assert result((0,.7,0),3000,[1])=="contact"
    assert result((0,.7,0),3000)=="outside"
    assert result((0,0,0),3000)=="timeout"
    assert result((4,0,0))=="order"
    j=Judge(dict(BASE,posts=[[1,.25,.05]]))
    assert j.tick((1,.25-B-.05,0),[],1)==("contact",[0])
    j=Judge(BASE)
    for u in (1.5,3,4.5,6,6+A-.0001):
        assert j.tick((u,0,0),[],2999)==("",[])
    assert j.tick((6+A,0,0),[],3000)==("pass",[])
    print(json.dumps(dict(generated=24000,failures=failures,streams=summary,
                          rejects=tests,bulk=[20,57],judge=True),indent=2))
    assert not failures


if __name__=="__main__":
    if len(sys.argv)==1:
        static()
    else:
        d=Path(sys.argv[1])
        d.mkdir()
        for k,f in FAMILY.items():
            for i,e in SEEDS:
                s=f.sample(i,e)
                assert check(k,s)==("extra" if e else "core")
                (d/f"{k}{i}.json").write_text(json.dumps(s,indent=2)+"\n")
