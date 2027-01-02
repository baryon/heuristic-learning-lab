"""Seal raw call bodies, desk receipts and all simulator evidence without rewriting them."""
from pathlib import Path
import gzip
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pairs import digest, read, encode, persist, frozen
from run import sha


def capture(pool,out):
    frozen()
    for k in "GV":
        d=Path((pool/k).read_text())
        if len(read(d/"archive/ledger.json")["receipts"])!=1:
            raise RuntimeError("Not sealed "+k)
    out.mkdir()
    for k,role in (("G","quill"),("V","waxwing")):
        d=Path((pool/k).read_text())
        src=d/"archive"
        dst=out/k
        dst.mkdir()
        shutil.copytree(src/"blobs",dst/"blobs")
        raw={}
        for p in sorted(src.glob("*.json")):
            if p.name.startswith("call-"):
                raw[p.name]=p.read_text()
            else:
                shutil.copyfile(p,dst/p.name)
        for name in ("packet.json","invitation"):
            shutil.copyfile(d/name,dst/name)
        (dst/"calls.json.gz").write_bytes(gzip.compress(encode(raw).encode(),mtime=0))
        receipt=read(dst/"ledger.json")["receipts"][0]
        (dst/"report.md").write_text("\n".join(line.rstrip() for line in
            receipt["body"]["report"].rstrip().splitlines())+"\n")
        if receipt["source"]:
            (dst/"generator.txt").write_text(receipt["source"])
        persist(dst/"seal.json",dict(agent=role,context="none",response="sealed",calls=len(raw),
                receipt=receipt["sha"],inputs={p.name:sha(p) for p in sorted(dst.iterdir()) if p.is_file()}))
        print(k,len(raw),receipt["sha"],len(receipt["body"]["claims"]))


if __name__=="__main__":
    capture(Path(sys.argv[1]),Path(sys.argv[2]))
