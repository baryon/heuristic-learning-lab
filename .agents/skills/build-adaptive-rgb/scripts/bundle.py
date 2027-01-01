"""Create an independent, manifest-checked package for a trusted RGB policy."""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

SCRIPTS = Path(__file__).resolve().parent
RUNTIME = SCRIPTS.parents[1]/"learn-observable-task"/"scripts"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def count(value):
    if isinstance(value,(tuple,list)):
        return sum(count(x) for x in value)
    if type(value) not in (int,float) or not math.isfinite(value):
        raise ValueError("weights must be finite numeric literals")
    return 1


def inspect_source(data,route,symbol):
    source = data.decode()
    body = ast.parse(source).body
    if not any(isinstance(st,ast.FunctionDef) and st.name=="decide" for st in body):
        raise ValueError("decide(rgb) missing")
    if route=="code":
        if symbol:
            raise ValueError("declare a learned route")
        return dict(parameters=0,bytes=0)
    matches = [s.value for s in body if isinstance(s,ast.Assign) and len(s.targets)==1
               and isinstance(s.targets[0],ast.Name) and s.targets[0].id==symbol]
    if len(matches)!=1:
        raise ValueError("expected a single declared weight literal")
    literal = ast.get_source_segment(source,matches[0]).encode()
    n = count(ast.literal_eval(matches[0]))
    if not n:
        raise ValueError("empty weights")
    return dict(symbol=symbol,parameters=n,bytes=len(literal),sha256=digest(literal),storage="Python literal")


def render(task,title,name,route):
    kind = {"code":"纯代码","model":"本地小模型","hybrid":"规则与本地小模型混合"}[route]
    desc = json.dumps(f"用冻结的{kind}策略离线运行「{title}」，支持标准与压力开局、连续游玩、保存回放和报告成绩。",ensure_ascii=False)
    return f"""---
name: {name}
description: {desc}
---

# {title}

运行已封存的{kind}策略。用户可以指定局数、压力组和输出目录。默认批量执行 10 局。只启动本地程序，不在局内代替策略做决定。运行失败时报告错误。

从项目根目录执行，迁移安装后将路径改为该技能和所匹配的独立任务包目录。任务包单独提供 task.json 与 judge.py，运行前自动核对两个文件的摘要。需要 Python 3.10 以上，隔离验收使用 Linux 和 libseccomp.so.2。

```sh
python3 -ISB .agents/skills/{name}/scripts/run.py --task {task} --episodes 10
```

压力组追加 `--stress`，使用 `--seed` 复现开局，`--out` 指定尚不存在的目录。读取输出中的 episodes.json 核对胜负、得分和错误，打开 replay.html 查看完整动作与画面。默认输出到 runs 下的新目录。

先运行技能内的 scripts/check.py 可以自检并验证损坏拦截。manifest.json 登记代码、依赖的任务摘要和参数。学习参数如有均随策略源码封存，无需另装训练环境，禁止调用大模型或在运行时修改权重。
"""


def build(a):
    if a.out.exists():
        raise FileExistsError(a.out)
    task = a.task
    if not re.fullmatch(r"[A-Za-z0-9_./-]+",str(task)):
        raise ValueError("use a plain task directory path")
    info = json.loads((task/"task.json").read_text())
    name = "play-"+info["id"]
    if not re.fullmatch(r"play-[a-z0-9]+(-[a-z0-9]+)*",name) or len(name)>64 or a.out.name!=name:
        raise ValueError("output directory must match the task ID")
    data = a.policy.read_bytes()
    if digest(data)!=a.expected:
        raise ValueError("source differs from the selected version")
    weights = inspect_source(data,a.route,a.weights)
    if weights["parameters"]>a.max_parameters:
        raise ValueError("too many parameters")
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as temp:
        root = Path(temp)/name
        scripts = root/"scripts"
        scripts.mkdir(parents=True)
        (scripts/"policy.py").write_bytes(data)
        for p in ("run.py","worker.py","viewer.html"):
            shutil.copyfile(RUNTIME/p,scripts/p)
        shutil.copyfile(SCRIPTS/"check.py",scripts/"check.py")
        (root/"SKILL.md").write_text(render(task,info["title"],name,a.route))
        doc = dict(version=a.version,route=a.route,weights=weights,
                   runtime=["Python >= 3.10","Linux libseccomp.so.2 for filtered workers"],
                   task={p:digest((task/p).read_bytes()) for p in ("task.json","judge.py")},
                   files={str(p.relative_to(root)):digest(p.read_bytes())
                          for p in sorted(root.rglob("*")) if p.is_file()})
        (root/"manifest.json").write_text(json.dumps(doc,indent=2)+"\n")
        size = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
        if size>a.max_bytes:
            raise ValueError("package too large")
        root.rename(a.out)
    return size


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("task","policy","out"):
        cli.add_argument("--"+arg,required=True,type=Path)
    cli.add_argument("--expected",required=True)
    cli.add_argument("--version",required=True)
    cli.add_argument("--route",required=True,choices=["code","hybrid","model"])
    cli.add_argument("--weights")
    cli.add_argument("--max-parameters",type=int,default=8192)
    cli.add_argument("--max-bytes",type=int,default=524288)
    print("Installed bytes",build(cli.parse_args()))
