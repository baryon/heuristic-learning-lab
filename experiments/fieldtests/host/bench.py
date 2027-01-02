"""Public runner. The worker evaluates make(i) separately from these judges."""
import json
from pathlib import Path


class Bench:
    def __init__(self, root):
        self.code=compile((root/"program.py").read_bytes(),"program.py","exec")
        self.j={}
        exec((root/"judge.py").read_bytes(),self.j)

    def episode(self,s):
        invalid = dict(scope="invalid",steps=0)
        scope=self.j["scope"](s)
        if scope=="invalid":
            return invalid
        ns={}
        exec(self.code,ns)
        if "solve" in ns:
            actions=ns["solve"](s)
            out=self.j["run"](s,actions)
            proof=actions if out["win"] else self.j["witness"](s)
            if proof is None:
                return dict(invalid,reason="infeasible",**{k:v for k,v in out.items() if k!="steps"})
            assert self.j["run"](s,proof)["win"]
            out["actions"]=actions
        else:
            out=self.j["play"](s,ns["decide"])
            proof=self.j["witness"](s)
        return dict(scope=scope,witness=proof,**out)

    def check(self,pair):
        if type(pair)!=list or len(pair) not in (1,2):
            return []
        return [self.episode(s) for s in pair]


def short(e):
    return e["scope"]+("+" if e.get("win") else "-" if e["scope"]!="invalid" else "")+str(e.get("hits",""))


def trace(e):
    if "hits" not in e:
        return e.get("trace",[])
    return [[j,z,a[2],*a[3:8],*a[9:11],w] for j,z,a,w in e["trace"]]


def generator(source,seeds):
    return source+"""
import json, random
def build(index):
    try:
        random.seed(index)
        return json.dumps(make(index), allow_nan=False, separators=(',',':'))
    except Exception as exc:
        return json.dumps(str(exc)[:120])
for index in %r:
    print(build(index))
"""%seeds
