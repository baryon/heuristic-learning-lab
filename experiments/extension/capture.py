"""One-time local phase records for T13."""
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
from world import observe,logs

ROOT = Path(__file__).resolve().parent
REC = ROOT/"record"
ROLES = "BC"
GROUPS = (["brief.md","protocol.md","world.py","capture.py","first.csv","later.csv"],
          ["stage1.md","plan1.json"],["stage2.md","plan2.json","forecast.py"],["review.md","skill.py"])


def require(ok, what):
    if not ok:
        raise ValueError(what)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p,b):
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open("xb") as f:
        f.write(b)


def save(path,d):
    write(path,(json.dumps(d,ensure_ascii=False,indent=2)+"\n").encode())


def as_csv(records):
    out = io.StringIO()
    csv.writer(out,lineterminator="\n").writerows([("tape","slots"), *records])
    return out.getvalue().encode()


def load(p):
    return json.loads(p.read_bytes())


def plan(role,i):
    rows = load(REC/role/f"plan{i}.json")["probes"]
    require(len(rows)==2,"two probes")
    for row in rows:
        n = len(row["tape"])
        require(1<=n<=8 and all(len(row[k])==n and set(row[k])<=set("01234")
                                for k in ("tape","primary","rival")),row)
    return rows


def results(role,i):
    return as_csv([(r["tape"],observe(r["tape"],True)) for r in plan(role,i)])


def phase(i,work):
    names = GROUPS[i]
    if i==0:
        for k,l in zip(["first","later"],logs()):
            write(ROOT/f"{k}.csv",as_csv(l))
        files = [ROOT/n for n in names]
    else:
        files = []
        for role in ROLES:
            for name in names:
                p = REC/role/name
                write(p,(work/role/name).read_bytes())
                files.append(p)
            if i<3:
                plan(role,i)
    save(REC/f"lock{i}.json",dict(time=time.time_ns(),
         hashes={str(p.relative_to(ROOT)):digest(p) for p in files}))
    if i==3:
        save(REC/"seed.json",dict(time=time.time_ns(),seed=secrets.randbits(63)))
        return
    for role in ROLES:
        dest = work/role
        dest.mkdir(exist_ok=True,parents=True)
        if i==0:
            for key in ("brief.md","first.csv"):
                shutil.copyfile(ROOT/key,dest/key)
        if i==1:
            shutil.copyfile(ROOT/"later.csv",dest/"later.csv")
        if i>0:
            key = f"result{i}.csv"
            write(REC/role/key,results(role,i))
            shutil.copyfile(REC/role/key,dest/key)


if __name__=="__main__":
    phase(int(sys.argv[1]),Path(sys.argv[2]))
