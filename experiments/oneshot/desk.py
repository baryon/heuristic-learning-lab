"""Fresh no-NIC guest for each request. Host routes by sealed account only."""
from pathlib import Path
import fcntl
import gzip
import hashlib
import json
import os
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"track-design")]
from vm.machine import boot
from broker import persist,encode,read,signature

FILES={
    "author":set("rules.md task.json judge.py baseline.py reference.py scratch.py notes.md".split()),
    "picker":{"pick.py","notes.md","scratch.py"}}
LIMITS={"author":(14,1000),"picker":(11,900)}
DIRECTION=dict(
    Q="设计一个离散时间下的队列调度题，涉及等待中的请求、未来到达与服务时机。",
    W="设计一个与限时灌溉相关的控制题，涉及供水决策与随时间变化的田地需求。",
    P="设计一种带先后依赖的批处理问题，决策影响后续解锁和批次的组织。")


def digest(obj):
    return signature(encode(obj))


def save(pool,name,kind,material):
    mark=pool/name
    if mark.exists():
        raise FileExistsError(name)
    base=Path(tempfile.mkdtemp(prefix="room-",dir="/tmp"))
    mark.write_text(str(base))
    persist(base/"config",dict(machine=os.environ["VM"],name=name,kind=kind))
    persist(base/"packet.json",material)
    (base/"entry.py").write_text("import os\nos.chdir("+repr(str(base))+")\nos.execv('/usr/bin/python3',"+
              repr(["python3","-ISB",str(HERE/"desk.py"),"enter",str(base)])+")\n")
    invite="""独立角色，仅用 functions.exec 中的 tools.exec_command 运行下面命令，用 text 打印 output。之后只换标准输入。不要读历史、外部材料、其他目录或使用其他工具、联网或委派。仅可读取客体中分发的工作文件。任务、预算和交付方式见 brief。
python3 -ISB """+str(base)+"""/entry.py <<'END'
print(open('brief').read())
END"""
    (base/"invite").write_text(invite)
    print(name,invite)


def session(base,code):
    conf=read(base/"config")
    kind=conf["kind"]
    work_limit,deadline=LIMITS[kind]
    with open(base/"config") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        calls=sorted(base.glob("call*.json"))
        n=len(calls)
        t=time.time()
        elapsed=t-read(calls[0])["time"] if n else 0.
        if (base/"closed").exists():
            print("sealed",(base/"closed").read_text())
            return
        if n>=work_limit or elapsed>deadline:
            print("closed")
            return
        work=read(calls[-1])["work"] if calls else {}
        files=read(base/"packet.json")
        files.update(work)
        dest=base/f"call-{n:02d}.json"
        rec=dict(time=t,sent=digest(files),code=code,work=work)
        persist(dest,rec)
        try:
            if len(code.encode())>40000:
                raise ValueError("length")
            r=boot(Path(conf["machine"]),files,code)
            returned=r["files"]
            work={k:v for k,v in returned.items() if k in FILES[kind]}
            if sum(len(v.encode()) for v in work.values())>80000:
                raise ValueError("work size")
            rec.update(work=work,log=r["log"],witness=r["witness"],received=time.time())
            persist(dest,rec)
            print(r["log"])
            if r["log"].strip()=="SEAL":
                required=FILES[kind]-{"scratch.py"}
                if not required<=work.keys():
                    raise ValueError("required files")
                (base/"closed").write_text(digest(work))
        except Exception as e:
            rec["error"]=type(e).__name__
            print("entry error",rec["error"])
        persist(dest,dict(**rec,end=time.time()))
        print(n+1,"entries used")


def archive(pool,name,target):
    d=Path((pool/name).read_text())
    assert (d/"closed").is_file()
    data={p.name:p.read_text() for p in sorted(d.iterdir()) if p.suffix==".json" or p.name in ("invite","closed")}
    target.mkdir(parents=True,exist_ok=True)
    with (target/(name+".json.gz")).open("xb") as f:
        f.write(gzip.compress(encode(data).encode(),mtime=0))
    n=len([k for k in data if k.startswith("call-")])
    print(name,n,data["closed"])
    return json.loads(data[f"call-{n-1:02d}.json"])["work"]


def authors(pool):
    for k,direction in DIRECTION.items():
        save(pool,"set"+k,"author",dict(brief=(HERE/"author.md").read_text()+direction))


if __name__=="__main__":
    op=sys.argv[1]
    pool=Path(sys.argv[2])
    if op=="enter":
        session(pool,sys.stdin.read(45000))
    if op=="authors":
        authors(pool)
    if op=="collect":
        for k in DIRECTION:
            for name,body in archive(pool,"set"+k,HERE/"authors").items():
                if name=="scratch.py":
                    continue
                target=HERE/"tasks"/k/name
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open("x") as f:
                    f.write("\n".join(line.rstrip() for line in body.rstrip().splitlines())+"\n")
