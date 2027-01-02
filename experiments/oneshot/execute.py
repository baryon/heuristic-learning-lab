"""Only consume committed choices. Full truth used solely for post-run comparison."""
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import read,KEYS,failures,digest,dump_new,load_gz
from oracle import behavior,execute


def run(create=False,replay=False):
    pred=read(HERE/"predictions.json")
    dest=HERE/"results"
    if create:
        def git(*args):
            return subprocess.check_output(["git","-C",HERE,*args],text=True).strip()
        git("ls-files","--error-unmatch","predictions.json")
        assert not git("status","--porcelain","--","predictions.json","decisions","pickers")
        dump_new(dest/"start.json",dict(commit=git("rev-parse","HEAD"),time=time.time(),choices=digest(pred)))
    lock=read(dest/"start.json")
    assert digest(pred)==lock["choices"]
    for k in KEYS:
        counts={a:0 for a in "BCD"}
        for r in failures(k):
            idx=r["id"]
            for arm in "BCD":
                pick=pred[idx][arm]
                assert pick["at"]<lock["time"]
                if "error" in pick:
                    continue
                choices=pick["choice"]
                t,u=choices["t"],choices["u"]
                path=dest/f"{idx}-{arm}.json"
                if create:
                    item=dict(start=time.time(),charge=1,decision=digest(pick))
                    try:
                        item["run"]=execute(k,r["main"],{t:u})
                    except Exception as exc:
                        item["error"]=repr(exc)
                    dump_new(path,dict(**item,end=time.time()))
                row=read(path)
                assert row["decision"]==digest(pick) and row["charge"]==1
                assert lock["time"]<=row["start"]<=row["end"]
                if "error" in row:
                    print(idx,arm,row["error"])
                    continue
                counts[arm]+=int(row["run"]["status"]=="won")
                if replay:
                    assert behavior(execute(k,r["main"],{t:u}))==behavior(row["run"])
                if not create:
                    data=load_gz(HERE/f"truth/{idx}.json.gz")
                    alternative,=[v["run"] for v in data["branches"] if (v["t"],v["u"])==(t,u)]
                    assert behavior(alternative)==behavior(row["run"])
        print(k,counts)


if __name__=="__main__":
    run("--create" in sys.argv,"--replay" in sys.argv)
