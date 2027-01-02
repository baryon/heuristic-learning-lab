"""Read-only verification. Add --full to replay every arm and intervention."""
from pathlib import Path
import sys,json,gzip,base64
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score45 import *

def verify():
    packet=json.loads(gzip.decompress((HERE/"author.json.gz").read_bytes()))
    for name,v in packet.items():
        b=v["text"].encode() if "text" in v else base64.b64decode(v["base64"])
        require(hashlib.sha256(b).hexdigest()==v["sha"],name)
        if name.startswith("calls/") and name.endswith(".txt"):
            require(json.loads(b.splitlines()[0])["blocked"]==[1,13],name)
    for f in ("history.gz","base.py"):
        require(packet["desk/"+f]["sha"]==sha(HERE/f),f)
    require(packet["desk/candidate.py"]["text"].endswith((HERE/"candidate.py").read_text()),"callback bytes")
    freeze()
    draw(True)
    for tag in ("VIT","SPWO","forks","scored","release"):
        seal(tag)
    assert all(seal(a)<seal(b) for a,b in zip(("design","draw","VIT","SPWO","forks","scored"),
                                               ("draw","VIT","SPWO","forks","scored","release")))
    if "--full" in sys.argv:
        run("VIT",True)
        run("SPWO",True)
        forks(True)
    score(False)

if __name__=="__main__": verify()
