"""After release, certify achievable stamp counts independently from initial pixels."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lock import ROOT,seal,obj,check,load
from evaluate import task,cases,casefile,rows
from select_versions import select

CERT = ROOT/"maxima.json"
COLORS = {bytes.fromhex(k):v for k,v in
          [("222e42","."),("747f91","#"),("ffc138","*"),("4fe4d9","@")]}


def board(rgb):
    s = "".join(COLORS[rgb[i:i+3]] for h in (0,6) for y in range(5)
                for x in range(5) for i in [3*(y*11+x+h)])
    check(s[12]==s[37]=="@" and s.count("*")==12,"initial frame")
    return s


def certify(record=False):
    seal("delivery")
    groups = sorted(p.stem for p in (ROOT/"cases").glob("*.json") if p.stem!="offline")
    openings = [(g,v,seed) for g in groups for v,seed,_ in cases(g)]
    text = "".join(board(task().make(seed,v).image())+"\n" for g,v,seed in openings)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/"bfs"
        subprocess.run(["c++","-std=c++17","-O3",ROOT/"certificate.cpp","-o",exe],check=True)
        result = subprocess.check_output([exe],input=text,text=True,timeout=300)
    doc = {k:[] for k in groups}
    for (group,mode,seed),line in zip(openings,result.splitlines(),strict=True):
        stamps,plan,count = line.split()
        game = task().make(seed,mode)
        executed = []
        for a in map(int,plan):
            if game.status!="playing":
                break
            game.step(a)
            executed.append(a)
        check(game.score==int(stamps)*100//12 and game.status==("won" if int(stamps)>=11 else "lost"),"witness")
        doc[group].append(dict(maximum=int(stamps),path=executed,states=int(count)))
    for group in groups:
        for p in (ROOT/"results"/group).glob("*.json"):
            for upper,r in zip(doc[group],rows(group,p.stem),strict=True):
                check(r["score"]<=upper["maximum"]*100//12,"solver above maximum")
    if record:
        obj(CERT,doc)
        seal("certificate",[CERT,ROOT/"certificate.cpp",ROOT/"certificate.py"])
    check(doc==load(CERT),"upper bounds changed")
    print("verified",len(openings),"witnesses")


if __name__=="__main__":
    certify("--record" in sys.argv)
