"""Local T14 phase locks. Run only once per development phase."""
import ast
import csv
import hashlib
import io
import json
import secrets
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from world import UNITS, DIGITS, factory, read

ROOT = Path(__file__).resolve().parent
REC = ROOT/"record"
ROLES = "BC"
ACTIONS = ("keep","refit","extend")
DEPENDENCY = ROOT.parent/"extension"/"fixed.py"
STAGES = (("brief.md","protocol.md","world.py","capture.py","record/factory.json","logs.csv"),
          ("guess.py","plan.json","stage1.md"),("actions.json","skill.py","review.md"))


def check(ok,key):
    if not ok:
        raise ValueError(key)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f:
        f.write(data)


def dump(p,obj):
    write(p,(json.dumps(obj,indent=2,ensure_ascii=False)+"\n").encode())


def load(p):
    return json.loads(p.read_bytes())


def csv_data(rows):
    s = io.StringIO()
    csv.writer(s,lineterminator="\n").writerows([("unit","tape","slots"),*rows])
    return s.getvalue().encode()


def valid(s,n):
    return isinstance(s,str) and len(s)==n and set(s)<=set(DIGITS)


def source(role,name):
    p = REC/role/(name+".py")
    data = p.read_bytes()
    check(len(data)<=16000,p)
    tree = ast.parse(data)
    check(not any(isinstance(x,(ast.Import,ast.ImportFrom)) for x in ast.walk(tree)),p)
    env = {"__name__":role+"_"+name}
    exec(compile(tree,str(p),"exec"),env)
    return env


def plan(role):
    data = load(REC/role/"plan.json")
    check(sorted(data)==list(UNITS),role)
    count = 0
    for v in data.values():
        ts = v["tests"]
        check(v["action"] in ACTIONS and isinstance(ts,list) and len(ts)<=2,v)
        check(all(1<=len(t)<=8 and valid(t,len(t)) for t in ts),v)
        count += len(ts)
    check(count<=8,"probe limit")
    return data


def forecasts(role):
    items = plan(role)
    code = source(role,"guess")
    data = []
    for u in UNITS:
        for t in items[u]["tests"]:
            a,b = (code[k](u,t) for k in ("primary","rival"))
            check(valid(a,len(t)) and valid(b,len(t)),t)
            data.append(dict(unit=u,tape=t,primary=a,rival=b))
    return data


def files(i):
    dirs = [ROOT] if i==0 else [REC/r for r in ROLES]
    res = {str((p/name).relative_to(ROOT)):digest(p/name) for p in dirs for name in STAGES[i]}
    if i==0:
        res["../extension/fixed.py"] = digest(DEPENDENCY)
    if i==1:
        for r in ROLES:
            k = f"record/{r}/forecasts.json"
            res[k] = digest(ROOT/k)
    return res


def phase(i,work):
    if i==0:
        seed = secrets.randbits(63)
        types,rows = factory(seed)
        dump(REC/"factory.json",dict(seed=seed,types=types))
        write(ROOT/"logs.csv",csv_data(rows))
    else:
        for role in ROLES:
            for name in STAGES[i]:
                write(REC/role/name,(work/role/name).read_bytes())
            if i==1:
                dump(REC/role/"forecasts.json",forecasts(role))
    dump(REC/f"lock{i}.json",dict(time=time.time_ns(),hashes=files(i)))
    if i==2:
        dump(REC/"seed.json",dict(time=time.time_ns(),seed=secrets.randbits(63)))
        return
    for r in ROLES:
        folder = work/r
        folder.mkdir(parents=True,exist_ok=True)
        if i==0:
            for name in ("brief.md","logs.csv"):
                shutil.copyfile(ROOT/name,folder/name)
        else:
            types = load(REC/"factory.json")["types"]
            rows = [(f["unit"],f["tape"],read(f["tape"],types[f["unit"]]))
                    for f in load(REC/r/"forecasts.json")]
            p = REC/r/"result.csv"
            write(p,csv_data(rows))
            shutil.copyfile(p,folder/p.name)


if __name__=="__main__":
    phase(int(sys.argv[1]),Path(sys.argv[2]))
