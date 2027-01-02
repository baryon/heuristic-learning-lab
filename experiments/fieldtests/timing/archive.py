"""Record the independent author's desk, inputs, tools and retained alternatives."""
import os,json,gzip,base64,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
if __name__=="__main__":
    desk=Path((Path(os.environ["P"])/"bdev").read_text().strip())
    records={}
    for p in sorted(desk.rglob("*")):
        if not p.is_file(): continue
        raw=p.read_bytes()
        try: body=dict(text=raw.decode())
        except UnicodeError: body=dict(base64=base64.b64encode(raw).decode())
        records[str(p.relative_to(desk))]=dict(time=p.stat().st_mtime,sha=hashlib.sha256(raw).hexdigest(),**body)
    (here/"author.json.gz").open("xb").write(gzip.compress(json.dumps(records,ensure_ascii=False).encode(),mtime=0))
