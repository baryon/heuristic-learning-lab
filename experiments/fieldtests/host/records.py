"""Snapshot each closed external dossier. Exact file bodies, names, dates and hashes."""
import datetime, gzip, hashlib, json, os, sys
from pathlib import Path

lab=Path(__file__).resolve().parents[1]
data=lab/"data"
def digest(blob):
    return hashlib.sha256(blob).hexdigest()

def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(obj,separators=(",",":"),ensure_ascii=False).encode()
    path.open("xb").write(gzip.compress(payload,mtime=0))

def record(name):
    d=Path((Path(os.environ["P"])/name).read_text().strip())
    files={}
    for path in sorted(d.rglob("*")):
        if not path.is_file(): continue
        blob=path.read_bytes()
        files[str(path.relative_to(d))]=dict(sha=digest(blob),time=path.stat().st_mtime,text=blob.decode())
    path=data/"roles"/(name+".json.gz")
    save(path,files)
    return digest(path.read_bytes())+"  "+str(path.relative_to(lab))

def load(name):
    return json.loads(gzip.decompress((data/"roles"/(name+".json.gz")).read_bytes()))

def contents(files,path):
    return json.loads(files[path]["text"])

def seal(names,dest):
    body="\n".join(record(n) for n in names)+"\n"
    (lab/dest).open("x").write(body)
    print(body,end="")

if __name__=="__main__":
    seal(sys.argv[2:],sys.argv[1])
