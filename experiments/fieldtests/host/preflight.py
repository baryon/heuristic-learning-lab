"""Accounting control unrelated to either task. Also compare comment-stripped code."""
import ast,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from bench import Bench

host=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
    r=Path(d)
    for name in ("cell","bench","go"):
        shutil.copy(host/(name+".py"),r)
    (r/"program.py").write_text("def solve(s):return [0]")
    (r/"judge.py").write_text("""def scope(s): return 'core' if s in [0,1] else 'invalid'
def run(s,a):return dict(steps=1,trace=a,win=a==[s])
def witness(s):return [s]
""")
    (r/"config").write_text('{"calls":6,"seconds":60,"bytes":30000,"pairs":4}')
    (r/"pack").write_text("hello")
    for req,expected in zip(["PACK","RUN 2 expect +-\ndef make(i):return [0,1]",
            "RUN 1 invalid\ndef make(i):return [4]","RUN 1 error\ndef make(i):return [1/0]",
            "RUN 1 over\ndef make(i):return [1]","FINAL "+json.dumps(dict(claims=[]))],
            ["hello","2 core+ core-","3 invalid","4 invalid","pair budget","sealed"]):
        out=subprocess.check_output([sys.executable,"-ISB",r/"go.py"],input=req.encode()).decode()
        assert expected in out,out
        print(out)
    for p in r.glob("log/b*/worker/calls/*.txt"):
        assert json.loads(p.read_text().splitlines()[0])["blocked"]==[1,13]
    assert len(list(r.glob("log/*.intent")))==4
    print("accounting OK")
for name in ("L","C"):
    r=host.parent/"tasks"/name
    bench=Bench(r)
    for s in json.loads((r/"examples.json").read_text()):
        a=bench.episode(s)
        visible=Bench(r)
        visible.code=compile((r/"visible.py").read_text(),"program","exec")
        assert a==visible.episode(s) and a["scope"]=="core" and a["win"] and a["witness"]
    if name=="L":
        assert bench.episode(dict(s,events=[None]))["scope"]=="invalid"
        assert bench.episode(dict(s,events=[[2,*s["events"][0][1:]]]))["scope"]=="extra"
    else:
        assert bench.episode(dict(s,limit=27))["scope"]=="extra"
    print(name,"contract OK")
