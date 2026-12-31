"""Build a standalone paired trace viewer. No server or simulator required."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import ROOT, REC, check, get_cohort, read, world
from run import SOURCES


def build():
    cohort = get_cohort("test")
    logs = {name:read(REC/f"test-{name}.csv") for name in SOURCES}
    data = {}
    for i,(uid,(block,kind,seed,first)) in enumerate(cohort.items()):
        traces = []
        for name,rows in logs.items():
            row = rows[i]
            check(row["stream"]==uid,"wrong stream")
            traces.append([row["actions"],row["alarms"].find("1")+1])
        inputs = "".join("".join(map(str,(*x,y,z))) for x,y,z in world.samples(kind,seed,first))
        data.setdefault(block,{})[kind] = [uid,first,inputs,traces]
    template = (ROOT/"viewer.html").read_text(encoding="utf-8")
    return template.replace("/*DATA*/",json.dumps(data,separators=(",",":")))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--check",action="store_true")
    args=cli.parse_args()
    path=ROOT.parents[1]/"docs/outer-loop.html"
    if args.check:
        check(path.read_text(encoding="utf-8")==build(),"viewer differs")
    else:
        path.write_text(build(),encoding="utf-8")
