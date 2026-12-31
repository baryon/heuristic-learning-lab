"""Lock development evidence, obtain both forecasts, then reveal the readings."""
from pathlib import Path
from itertools import product
import ast
import json
import secrets
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
PREV = ROOT.parent/"exception"
sys.path.insert(0,str(PREV))
from replay import traces,source,T20
from mechanism import FOCUS,read as prior
from seal import ROLES,digest,load,dump,write,check

TOOLS = "01234"
OLD = ("00000","11111","22222","33333","44444","55555")
BINARY = tuple("".join(p) for p in product("05",repeat=5))
MAIN = tuple(k for k in BINARY if k.count("5")==1)
COMBO = tuple(k for k in BINARY if 2<=k.count("5")<=4)
OTHER = tuple("0"*i+c+"0"*(4-i) for c in "34" for i in range(5))
GROUPS = dict(single=MAIN,old=OLD,combo=COMBO,transfer=OTHER)
KINDS = MAIN+OLD+COMBO+OTHER
TARGET = "50000"
ALLOWED = "itertools math functools collections operator json".split()


def read(t,k):
    box = TOOLS
    count = [0]*5
    ans = ""
    for x in t:
        ans += str(box.index(x))
        i = int(x)
        count[i] = min(count[i]+1,int(k[i]) or 12)
        box = x+box.replace(x,"")
        box = "".join(sorted(box,key=lambda z:count[int(z)],reverse=True))
    return ans


def failure():
    samples,_ = traces()
    states = source()[0][1][0]
    p = samples["0"]["pred"]
    t = next(t for t in FOCUS if prior(t,p)!=read(t,TARGET))
    out = {}
    for r in ROLES:
        rows = states[f"{r}-0-5-12-16-12"][2]
        check(all(read(q,TARGET)==y for q,y in rows),"old rows")
        out[r] = dict(rows=rows,primary=5,certain=True,
                      miss=dict(tape=t,prediction=prior(t,p),slots=read(t,TARGET)))
    return json.loads(json.dumps(out))


def module(path):
    tree = ast.parse(path.read_bytes())
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            check(all(v.name in ALLOWED for v in node.names),path)
        if isinstance(node,ast.ImportFrom):
            check(not node.level and node.module in ALLOWED,path)
    scope = {"__name__":path.stem}
    exec(compile(tree,str(path),"exec"),scope)
    return scope


def tape(t,n=12):
    return isinstance(t,str) and 1<=len(t)<=n and set(t)<=set(TOOLS)


def prediction(fn,t):
    y = fn(t)
    check(tape(y,len(t)) and len(y)==len(t),t)
    check(all(fn(t[:i])==y[:i] for i in range(1,len(t))),"prefix")
    return y


def claims(r):
    p = R/r
    tests = load(p/"plan.json")["tests"]
    check(len(tests)==2 and all(tape(t) for t in tests),"tests")
    f = load(p/"failure.json")
    rows = f["rows"]+[[f["miss"]["tape"],f["miss"]["slots"]]]
    ns = module(p/"hypotheses.py")
    return {k:dict(fit=sum(prediction(ns[k],t)==y for t,y in rows),
                    tests=[prediction(ns[k],t) for t in tests]) for k in ("primary","rival")}


def feedback(r):
    return [dict(tape=t,slots=read(t,TARGET)) for t in load(R/r/"plan.json")["tests"]]


NAMES = [["failure.json"],["hypotheses.py","plan.json","stage1.md","claims.json"],
         ["skill.py","review.md"]]


def files(j):
    paths = [R/r/name for r in ROLES for name in NAMES[j]]
    if j==0:
        paths += [ROOT/n for n in ("protocol.md","brief.md","stages.py")]+[PREV/"archive.json"]
    if j==2:
        paths += [ROOT/"runner.py"]
    return {str(p.relative_to(ROOT.parent)):digest(p) for p in paths}


def verify(j):
    stamp = 0
    for i in range(j+1):
        item = load(R/f"lock{i}.json")
        check(item["time"]>stamp and files(i)==item["files"],i)
        stamp = item["time"]
    return stamp


def capture(j,work):
    if j:
        verify(j-1)
        for r in ROLES:
            for name in NAMES[j]:
                if name=="claims.json":
                    dump(R/r/name,claims(r))
                else:
                    write(R/r/name,(work/r/name).read_bytes())
    else:
        for r,v in failure().items():
            dump(R/r/"failure.json",v)
    dump(R/f"lock{j}.json",dict(time=time.time_ns(),files=files(j)))
    if j==0:
        for r in ROLES:
            (work/r).mkdir()
            for src,dest in ((R/r/"failure.json","failure.json"),(ROOT/"brief.md","brief.md"),
                             (T20/"brief.md","original.md"),(T20/"record"/r/"plan.py","plan.py")):
                shutil.copyfile(src,work/r/dest)
    elif j==1:
        for r in ROLES:
            dump(R/r/"response.json",feedback(r))
            shutil.copyfile(R/r/"response.json",work/r/"response.json")
        dump(R/"receipt.json",dict(time=time.time_ns(),items=[digest(R/r/"response.json") for r in ROLES]))
    else:
        dump(R/"seed.json",dict(time=time.time_ns(),seed=secrets.randbits(63)))


if __name__=="__main__":
    capture(int(sys.argv[1]),Path(sys.argv[2]))
