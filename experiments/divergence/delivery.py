"""Build or verify a separate experimental installation from a preselected reference."""
from pathlib import Path
import argparse
import tempfile
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import SKILL, runtime, read


def release(out):
    root=HERE.parents[1]
    pinned=read(HERE/"inputs.json")
    for k in "SM":
        task=f"experiments/divergence/tasks/{k}"
        subprocess.run([sys.executable,"-ISB",SKILL/"develop-executable-skill/scripts/release.py",
            "--task",task,"--policy",task+"/reference.py","--expected",pinned[f"tasks/{k}/reference.py"],
            "--version","t46-reference","--route","code","--out",out/k],cwd=root,check=True)


def check(out):
    for k in "SM":
        folder=out/k
        expected=read(HERE/"inputs.json")[f"tasks/{k}/reference.py"]
        receipt=read(folder/"evidence/receipt.json")
        assert receipt["policy_sha256"]==expected
        package=folder/receipt["package"]
        manifest=runtime.check_package(package)
        assert manifest["files"]["scripts/policy.py"]==expected
        assert runtime.sha(package/"manifest.json")==receipt["manifest_sha256"]
        assert receipt["task"] == manifest["task"] == runtime.task_files(HERE/"tasks"/k)
        assert manifest["version"] == receipt["version"] == "t46-reference"
        assert manifest["route"] == receipt["route"] == "code"
        for mode in ("standard","stress"):
            assert receipt[mode]["matched"]==3
            assert receipt[mode]["worker_modes"]==["seccomp"]
            evidence = folder/"evidence"/mode
            data = read(evidence/"episodes.json")
            assert data["policy"] == expected and data["variant"] == mode
            assert len(data["results"]) == 3
            assert sum(r["status"]=="won" for r in data["results"]) == receipt[mode]["wins"]
            task = runtime.load_task(HERE/"tasks"/k)
            matches = []
            for i, item in enumerate(data["results"]):
                tape = []
                row, _ = runtime.episode(task,package/"scripts/policy.py",receipt["seed"]+i,mode,tape)
                assert row == {a:b for a,b in item.items() if a != "latency_us"}
                matches.append({manifest["version"]:[row,tape]})
            with tempfile.TemporaryDirectory() as d:
                page = Path(d)/"replay.html"
                runtime.replay(page,task.info,matches)
                assert page.read_bytes() == (evidence/"replay.html").read_bytes()
        print(k,receipt["package"],[receipt[mode]["wins"] for mode in ("standard","stress")],
              "6/6 matched")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new",type=Path)
    args=p.parse_args()
    if args.new:
        release(args.new.resolve())
    check(args.new or HERE/"delivery")
