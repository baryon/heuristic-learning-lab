"""T41 experiment inputs and build identities."""
from pathlib import Path
import sys
import time
import tempfile
import shutil
import random
import math
import hashlib
import json
import itertools
import secrets
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"adaptivity"
sys.path.insert(0,str(OLD))
import lab
from lab import J,prior,runner,REPO,sha,load,keep,obj,encode,require
sys.path.insert(0,str(HERE))
import policy

ARMS = "ARSIT"
MODES = ("N","E1","E2","K","X")
N = 400
LIMIT = 28
TASK = HERE/"task"
NAME = "play-paper-watch"
DEPLOY = REPO/".agents/skills"/NAME
VERSIONS = {"A":(2,True),"R":(2,True),"S":(2,False),"I":(1,True),"T":(3,True)}


def policy_path(a):
    return HERE/("policy.py" if a in "AR" else f"variants/{a}.py")


def sources(write):
    body = policy_path("A").read_text()
    for a,(count,extend) in VERSIONS.items():
        text = body.replace("CONFIRM = 2","CONFIRM = "+str(count)).replace("EXTEND = True","EXTEND = "+str(extend))
        if write:
            keep(policy_path(a),text.encode())
        require(text==policy_path(a).read_text(),a)


def seal(tag,files=None):
    p = HERE/"seals"/(tag+".json")
    if files is not None:
        hashes = {str(f.relative_to(REPO)):sha(f) for f in files}
        if not p.exists():
            obj(p,dict(time=time.time_ns(),hashes=hashes))
        require(load(p)["hashes"]==hashes,tag)
    data = load(p)
    for filename,digest in data["hashes"].items():
        require(sha(REPO/filename)==digest,filename)
    return data["time"]


def freeze(write=False):
    lab.stamp("design")
    lab.stamp("draw")
    sources(write)
    files = [HERE/n for n in ("protocol.md","contract.py","test_policy.py")]+[policy_path(a) for a in ARMS]
    seal("program",files+[OLD/"lab.py",OLD/"cases.json",*lab.locked()])


def pool():
    return ProcessPoolExecutor(max_workers=12,mp_context=multiprocessing.get_context("fork"))


@lru_cache(None)
def available():
    removed = {tuple(bytes.fromhex(k)) for m,s,k in load(OLD/"cases.json")}
    tables = [t for t in lab.eligible()[0] if t not in removed]
    require(len(tables)==2448,"T40 overlap")
    return tables


if __name__=="__main__":
    freeze(True)
