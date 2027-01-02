"""Collect sealed journals or document deadline expiry without inventing submissions."""
from pathlib import Path
import sys
import time
import fcntl

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import read, persist, accounts, dossier, digest
from desk import archive, LIMITS
from confirm import pack


def collect(pool):
    dest=HERE/"developers"
    dest.mkdir()
    for name in accounts():
        base=Path((pool/name).read_text())
        with (base/"config").open() as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if (base/"closed").is_file():
                archive(pool,name,dest)
                d=dossier(name)
                receipt=d["receipt.json"]
                assert digest(receipt["body"])==receipt["sha"]==d["closed"]
                persist(dest/(name+".json"),receipt["body"])
                continue
            start=read(base/"call-00.json")["time"]
            now=time.time()
            assert now>start+LIMITS["dev"][1]+180
            assert not (base/"receipt.json").exists()
            data={p.name:p.read_text() for p in sorted(base.iterdir()) if p.suffix==".json" or p.name=="invite"}
            proof=dict(state="missing",start=start,observed=now,reason="deadline",journal=digest(data))
            pack(dest/(name+".json.gz"),data)
            persist(dest/(name+".json"),proof)
            print(name,"missing",proof)


if __name__=="__main__":
    collect(Path(sys.argv[1]))
