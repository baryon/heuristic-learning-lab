"""One dossier per development. Only this broker sees the immutable simulator."""
import datetime, gzip, hashlib, json, os, pathlib, shutil, subprocess, sys, time
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
sys.path.insert(0,str(root))
from bench import Bench,short,trace,generator

def write(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False)+"\n")

def read(p):
    return json.loads(p.read_text())

def generate(where,source,seeds):
    (where/"desk").mkdir(parents=True)
    shutil.copy(root/"cell.py",where)
    write(where/"limits",dict(calls=1,seconds=55,output=800000))
    res=subprocess.run([sys.executable,"-ISB","cell.py"],cwd=where,env={},
        input=generator(source,seeds).encode(),capture_output=True,timeout=52)
    lines=[s for s in (where/"calls/00.txt").read_text().splitlines()[1:] if s.strip()]
    if res.returncode or len(lines)!=len(seeds):
        raise ValueError((str((res.returncode,lines)) or "worker failed")[:150])
    return list(map(json.loads,lines))

def command():
    if msg=="PACK":
        return Path("pack").read_text()
    op,_,rest=msg.partition(" ")
    if op=="FINAL" or msg.startswith("FINAL\n"):
        d=json.loads(msg[5:].strip())
        assert type(d["claims"])==list and len(d["claims"])<=2
        write(Path("final.json"),d)
        return "sealed"
    if op=="TRACE":
        idx=int(rest)
        assert 1<=idx<=cfg["pairs"]
        ep=read(calls/f"{idx}.result")["results"]
        return json.dumps(list(map(trace,ep)),ensure_ascii=False,separators=(",",":"))
    assert op=="RUN"
    line,_,source=rest.partition("\n")
    count,why=line.split(maxsplit=1)
    n=int(count)
    start=len(list(calls.glob("*.intent")))+1
    assert 1<=n and start+n-1<=cfg["pairs"],"pair budget"
    seeds=list(range(n))
    for i in seeds:
        write(calls/f"{start+i}.intent",dict(batch=b,seed=i,expect=why,at=time.time(),
            digest=hashlib.sha256(source.encode()).hexdigest()))
    try:
        pairs=generate(batch/"worker",source,seeds)
    except Exception as e:
        pairs=[str(e)[:150]]*n
    bench=Bench(root)
    lines=[]
    for i,pair in enumerate(pairs):
        idx=start+i
        write(calls/f"{idx}.pair",pair)
        begin=time.time()
        try:
            results=bench.check(pair)
        except Exception as e:
            results=[]
        write(calls/f"{idx}.result",dict(results=results,begin=begin,end=time.time()))
        lines.append(str(idx)+" "+(" ".join(map(short,results)) if results else "invalid "+str(pair)[:100]))
    return "\n".join(lines)

if __name__=="__main__":
    cfg=read(Path("config"))
    calls=Path("log")
    calls.mkdir(exist_ok=True)
    b=len(list(calls.glob("b*")))
    if Path("final.json").exists() or b>=cfg["calls"]: sys.exit("closed")
    if b and time.time()-(calls/"b0/in").stat().st_mtime>cfg["seconds"]: sys.exit("closed")
    batch=calls/("b"+str(b))
    batch.mkdir()
    raw=sys.stdin.buffer.read(60001)
    (batch/"in").write_bytes(raw)
    msg=raw.decode().strip("\n")
    used=sum(p.stat().st_size for p in calls.glob("b*/[io]*"))
    try:
        assert used<cfg["bytes"],"byte cap"
        out=command()
    except Exception as e:
        out=type(e).__name__+" "+str(e)[:180]
    remain=cfg["pairs"]-len(list(calls.glob("*.intent")))
    out=out.encode()[:min(30000 if msg=="PACK" else 6500,max(0,cfg["bytes"]-used))].decode(errors="ignore")
    out+=f"\nremaining calls {cfg['calls']-b-1}, pairs {remain}, bytes {cfg['bytes']-used-len(out.encode())}"
    (batch/"out").write_text(out)
    print(out)
