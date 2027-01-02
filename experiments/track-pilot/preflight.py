"""Disposable non-driving task, killed workers, denied requests and guest probes."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import multiprocessing

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pairs import Account, read, encode, persist, vm_call, digest, require, frozen


def probe(folder,vm):
    results=[]
    states={}
    for group in ("quartz","mica","quartz"):
        prev=states.get(group,{})
        with tempfile.NamedTemporaryFile(dir="/tmp") as host:
            host.write(b"host only")
            host.flush()
            code=f"""
from pathlib import Path
import os
assert not Path({host.name!r}).exists()
assert not any(Path(d).exists() for d in ("/home","/mnt","/work/.git","/work/private","/work/other","/work/.codex"))
assert not os.access("/root",os.R_OK) and not os.environ
assert set(os.listdir("/sys/class/net"))=={{"lo"}}
assert all(x.startswith("loop") for x in os.listdir("/sys/block"))
assert set(os.listdir("."))=={set(prev)|{"game"}!r}
assert not any(Path(d).exists() for d in ("/usr/bin/git","/usr/bin/codex","/usr/bin/curl"))
print(sorted(os.listdir(".")),sorted(os.listdir("/")),open("game").read())
if Path("notes.md").exists():print("restored",Path("notes.md").read_text())
Path("notes.md").write_text("{group}")
Path("other").write_text("discard me")
"""
            keep,res=vm_call(vm,{"game":"sort letters "+group},prev,code)
            results.append(dict(code=code,sent=prev,response=res))
            persist(folder/"probes.json",results)
            assert "Traceback" not in res["log"]
            assert keep=={"notes.md":group}
            assert bool(prev)==("restored quartz" in res["log"])
            states[group]=keep


def validate(group,m):
    require(type(m["a"]) is str and type(m["b"]) is str,"letters")
    require(m["a"].isalpha() and m["b"].isalpha(),"letters")


def simulate(path,group,i,side,letters,conf):
    row=read(path/"ledger.json")["attempts"][str(i)]
    assert row["charge"]==1 and row["body"][side]==letters
    assert row["inputs"]["ab".index(side)]==digest(letters)
    with (path/"invocations.jsonl").open("a") as f:
        print(encode([i,side,letters,row["state"]]),file=f,flush=True)
    if letters=="kill":
        os._exit(73)
    if letters=="stall":
        raise TimeoutError()
    if letters=="error":
        raise RuntimeError()
    return dict(result="pass" if letters==''.join(sorted(letters)) else "outside",frames=1,tag=side)


def desk(base):
    return Account(base,"quartz",{},simulate,validate,6)


def die(base,m):
    desk(base).offer(m)


def preflight(out,vm):
    out.mkdir()
    frozen()
    a=desk(out/"alpha")
    b=Account(out/"beta","mica",{},simulate,validate,6)
    m=dict(id=1,a="ab",b="ba",prediction="pass then reject",change="reverse",refute="both accepted")
    checks={}
    def test(label,reply,condition):
        checks[label]=reply
        persist(out/"results.json",checks)
        assert condition(reply),label
    r=a.offer(m)
    test("complete",r,lambda x:x["a"][0]=="pass" and x["b"][0]=="outside")
    test("exact-retry",desk(a.base).offer(m),lambda x:x==r)
    test("conflict",a.offer(dict(m,b="ab")),lambda x:x=={"error":"conflict"})
    test("peer",b.view(1,"a",0),lambda x:x=={"error":"unavailable"})
    for i,letters,expect in [(2,"0","invalid"),(3,"stall","interrupted"),(4,"error","interrupted")]:
        test(letters,a.offer(dict(m,id=i,b=letters)),lambda x:x["state"]==expect)
    half=dict(m,id=5,b="kill")
    p=multiprocessing.get_context("fork").Process(target=die,args=(a.base,half))
    p.start()
    p.join(timeout=10)
    assert p.exitcode==73
    a=desk(a.base)
    test("half-retry",a.offer(half),lambda x:x==dict(id=5,state="started-b"))
    test("half-read",a.view(5,"a",0),lambda x:x=={"error":"unavailable"})
    assert list(read(a.path)["attempts"]["5"]["sides"])==["a"]
    test("active-retry",a.offer(dict(m,id=6)),lambda x:x["a"]==r["a"])
    test("quota",a.offer(dict(m,id=7)),lambda x:x=={"error":"closed"})
    submission=dict(claims=[],report="done")
    receipt=a.submit(submission,"")
    test("receipt",receipt,lambda x:"receipt" in x)
    test("reopen",desk(a.base).submit(submission,""),lambda x:x==receipt)
    test("mutation",a.submit(dict(submission,report="edit"),""),lambda x:x=={"error":"sealed"})
    assert len((a.base/"invocations.jsonl").read_text().splitlines())==10
    assert sum(row["charge"] for row in read(a.path)["attempts"].values())==6
    probe(out,vm)
    for lock in out.glob("*/*.lock"):
        lock.unlink()
    print("OK",len(checks),"checks, 6 charges, 10 mock calls, 3 guests")


if __name__=="__main__":
    preflight(Path(sys.argv[1]),Path(sys.argv[2]))
