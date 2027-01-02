"""Portable one-task archives with the documented layout. No research scripts inside."""
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import KEYS,read,task,runtime
from oracle import solve

START='''"""Run from any directory with Python 3.10+."""
from pathlib import Path
import os
import sys

root=Path(__file__).resolve().parent
driver=root/".agents"/"skills"/"{name}"/"scripts"/"run.py"
task=root/"experiments"/"rewind"/"tasks"/"{k}"
os.execv(sys.executable,[sys.executable,"-ISB",str(driver),"--task",str(task),*sys.argv[1:]])
'''


def contents(k):
    folder=HERE/"delivery"/k
    name=read(folder/"evidence/receipt.json")["package"]
    skill=folder/name
    files={"run.py":START.format(name=name,k=k).encode()}
    for file in ["manifest.json",*read(skill/"manifest.json")["files"]]:
        files[f".agents/skills/{name}/{file}"]=(skill/file).read_bytes()
    for file in ("judge.py","task.json","rules.md"):
        files[f"experiments/rewind/tasks/{k}/{file}"]=(task(k)/file).read_bytes()
    files["README.md"]=f"""# {read(task(k)/'task.json')['title']}

解压后用 Python 3.10 以上执行。验收环境为 Linux 和 libseccomp.so.2。无需联网、训练或外部推理。

```sh
python3 -ISB run.py --episodes 3 --seed 0 --out demo
```

用新目录再次启动。加 --stress 切换压力档。结果在 demo/episodes.json，打开 demo/replay.html 查看逐步画面。支持任务包中的原规则，不保证每局成功。实验版 {name}，完整保留 .agents 文件夹和 experiments 子目录。[题面](experiments/rewind/tasks/{k}/rules.md)。
""".encode()
    return name,files


def export(k,create):
    name,files=contents(k)
    dest=HERE/"offline"/(name+".zip")
    if create:
        dest.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(dest,"x") as z:
            for f,payload in sorted(files.items()):
                info=zipfile.ZipInfo(f,date_time=(2027,1,2,0,0,0))
                info.external_attr=0o100644<<16
                z.writestr(info,payload,compress_type=zipfile.ZIP_DEFLATED)
    cases=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        with zipfile.ZipFile(dest) as z:
            assert sorted(z.namelist())==sorted(files)
            for f,content in files.items():
                assert z.read(f)==content
            z.extractall(root)
        for variant in ("standard","stress"):
            flags=["--stress"] if variant=="stress" else []
            subprocess.run([sys.executable,"-ISB",root/"run.py","--episodes","3","--seed","0",
                            "--out",variant,*flags],cwd=root,env={},check=True,stdout=subprocess.PIPE)
            stored=HERE/"delivery"/k/"evidence"/variant
            assert (root/variant/"replay.html").read_bytes()==(stored/"replay.html").read_bytes()
            for row in read(root/variant/"episodes.json")["results"]:
                judge=runtime.load_task(task(k))
                game=judge.make(row["seed"],variant)
                p=list(map(int,game.case_id[-10:]))
                assert game.image()==judge.Game(p.copy()).image()
                diagnosis=solve(k,p,[0]*10)
                # Arbitrary all-zero path may be suboptimal. Only initial feasibility is used.
                assert diagnosis["solvable"]==(row["status"]=="won")
                cases.append(dict(variant=variant,seed=row["seed"],scene=p,score=row["score"],
                                  solvable=diagnosis["solvable"],status=row["status"]))
    print(name,dest.stat().st_size,"bytes",sum(v["solvable"] for v in cases),"/ 6 feasible, replays match")
    return dict(name=name,sha256=runtime.sha(dest),cases=cases)


if __name__=="__main__":
    create="--write" in sys.argv
    data={k:export(k,create) for k in KEYS}
    record=HERE/"offline/index.json"
    if create:
        runtime.dump(record,data)
    assert read(record)==data
