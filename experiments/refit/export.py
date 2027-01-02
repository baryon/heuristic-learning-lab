"""Portable one-task archives with the documented layout. No research scripts inside."""
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab49 import read,task,runtime,solve

START='''"""Run from any directory with Python 3.10+."""
from pathlib import Path
import os
import sys

root=Path(__file__).resolve().parent
driver=root/".agents"/"skills"/"{name}"/"scripts"/"run.py"
task=root/"experiments"/"refit"/"tasks"/"{k}"
os.execv(sys.executable,[sys.executable,"-ISB",str(driver),"--task",str(task),*sys.argv[1:]])
'''


def contents(n):
    k=n[0]
    choice=read(HERE/"selected.json")["choices"][n]["selected"]
    folder=HERE/"delivery"/n
    name=read(folder/"evidence/receipt.json")["package"]
    skill=folder/name
    files={"run.py":START.format(name=name,k=k).encode()}
    for file in ["manifest.json",*read(skill/"manifest.json")["files"]]:
        files[f".agents/skills/{name}/{file}"]=(skill/file).read_bytes()
    for file in ("judge.py","task.json","rules.md"):
        files[f"experiments/refit/tasks/{k}/{file}"]=(task(k)/file).read_bytes()
    files["README.md"]=f"""# {read(task(k)/'task.json')['title']}

解压后用 Python 3.10 以上执行。验收环境为 Linux 和 libseccomp.so.2。无需联网、训练或外部推理。

```sh
python3 -ISB run.py --episodes 3 --seed 0 --out demo
```

每次用新目录。加 --stress 切换到改变规律的环境。结果在 demo/episodes.json，打开 demo/replay.html 查看逐步画面。题面描述标准档。两种环境的区别见 task.json。本包为身份 {n} 验证后选择的 {choice} 版本，不保证每局成功。实验版 {name}，完整保留 .agents 文件夹和 experiments 子目录。[题面](experiments/refit/tasks/{k}/rules.md)。
""".encode()
    return name,files


def export(n,create):
    k=n[0]
    name,files=contents(n)
    dest=HERE/"offline"/(name+"-"+n+".zip")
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
            stored=HERE/"delivery"/n/"evidence"/variant
            assert (root/variant/"replay.html").read_bytes()==(stored/"replay.html").read_bytes()
            for row in read(root/variant/"episodes.json")["results"]:
                judge=runtime.load_task(task(k))
                game=judge.make(row["seed"],variant)
                p=list(map(int,game.case_id[-8:]))
                assert game.image()==judge.Game(p.copy()).image()
                solution=solve(judge,p,variant=="stress")["actions"]
                assert solution is not None or row["status"]!="won"
                cases.append(dict(variant=variant,seed=row["seed"],scene=p,score=row["score"],
                                  solvable=solution is not None,status=row["status"]))
    print(n,dest.name,dest.stat().st_size,"bytes",sum(v["solvable"] for v in cases),"/ 6 feasible, replays match")
    return dict(name=dest.name,sha256=runtime.sha(dest),cases=cases)


if __name__=="__main__":
    create="--write" in sys.argv
    data={n:export(n,create) for n in read(HERE/"selected.json")["choices"]}
    record=HERE/"offline/index.json"
    if create:
        runtime.dump(record,data)
    assert read(record)==data
