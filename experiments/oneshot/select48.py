"""One cold worker per failure. No branch feedback before the full choices are committed."""
from pathlib import Path
import json

import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import KEYS,runtime,package,read,failures,encode,dump_new,digest

FIXED="""
def pick(case):
    if case["control"]:
        for i,(x,y) in enumerate(zip(case["failed"]["steps"],case["control"]["steps"])):
            if x[1]!=y[1]:
                return dict(t=i,u=y[1],prob=0.5,solvable=True,why="首次动作分歧，照搬对照动作后能完成。")
    t,u=_fallback
    return dict(t=t,u=u,prob=0.5,solvable=True,why="无可用分歧，按锁定的均匀选择尝试完成。")
"""
WRAP="""
import json as _json48
def decide(payload):
    result=pick(_json48.loads(payload.decode("utf-8")))
    return 0,_json48.dumps(result,ensure_ascii=False,allow_nan=False)
"""


def validate(v,c):
    if type(v) is not dict or set(v)!={"t","u","prob","why","solvable"}:
        return "keys"
    t,u,p=v["t"],v["u"],v["prob"]
    if type(t) is not int or not 0<=t<len(c["failed"]["steps"]):
        return "step"
    if type(u) is not int or not 0<=u<c["n"] or u==c["failed"]["steps"][t][1]:
        return "action"
    if type(p) not in (int,float) or not 0<=p<=1:
        return "probability"
    if type(v["why"]) is not str or not 1<=len(v["why"].strip())<=120 or type(v["solvable"]) is not bool:
        return "prediction"


def decide(code,case):
    payload=encode(case).encode()
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/"entry.py"
        path.write_text(code+"\n"+WRAP)
        start=time.perf_counter_ns()
        w=runtime.Worker(path,len(payload))
        info={}
        try:
            info["mode"]=w.receive().decode()
            assert info["mode"]=="seccomp"
            t=time.perf_counter_ns()
            _,answer=w.decide(payload)
            info["decision_us"]=(time.perf_counter_ns()-t)//1000
            info["raw"]=answer
            info["choice"]=json.loads(answer)
            reason=validate(info["choice"],case)
            if reason:
                info["error"]=reason
        except Exception as exc:
            info["error"]=repr(exc)
        finally:
            w.close()
        info["wall_us"]=(time.perf_counter_ns()-start)//1000
        return info


def source(k,arm,case):
    if arm=="D":
        return "_fallback="+repr(case["fallback"])+"\n"+FIXED
    n,=[n for n,v in read(HERE/"arms.json").items() if n.startswith(k) and v==arm]
    return (HERE/"pickers"/n/"pick.py").read_text()


def predictions(create=False,replay=False):
    dest=HERE/"predictions.json"
    out={} if create else read(dest)
    for k in KEYS:
        for r in failures(k):
            idx=r["id"]
            c=package(k,r["main"],r["neighbors"])
            if create:
                out[idx]={}
            for arm in "BCD":
                code=source(k,arm,r)
                if create:
                    v=dict(at=time.time(),code=digest(code),case=digest(c),**decide(code,c))
                    out[idx][arm]=v
                    dump_new(HERE/f"decisions/{idx}-{arm}.json",v)
                old=out[idx][arm]
                assert old==read(HERE/f"decisions/{idx}-{arm}.json")
                assert old["code"]==digest(code) and old["case"]==digest(c)
                if "error" not in old:
                    assert old["mode"]=="seccomp" and validate(old["choice"],c) is None
                    assert json.loads(old["raw"])==old["choice"]
                if replay:
                    again=decide(code,c)
                    assert old.get("error")==again.get("error") and old.get("choice")==again.get("choice")
    if create:
        dump_new(dest,out)
    print("predictions",sum(len(x) for x in out.values()),"invalid",
          sum("error" in v for x in out.values() for v in x.values()))
    return out


if __name__=="__main__":
    predictions("--create" in sys.argv,"--replay" in sys.argv)
