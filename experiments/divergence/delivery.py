"""Build or verify a separate experimental installation from a preselected reference."""
from pathlib import Path
import argparse
import json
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
        for mode in ("standard","stress"):
            assert receipt[mode]["matched"]==3
            assert receipt[mode]["worker_modes"]==["seccomp"]
        print(k,receipt["package"],[receipt[mode]["wins"] for mode in ("standard","stress")],
              "6/6 matched")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new",type=Path)
    args=p.parse_args()
    if args.new:
        release(args.new.resolve())
    check(args.new or HERE/"delivery")
