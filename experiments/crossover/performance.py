"""Compare repeat invocations and summarize the measured opening planning cost."""
from pathlib import Path
import math
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from deploy import ARCH,package,inspect
from evaluate import rows,source
from lock import ROOT,check,load,obj,files,keep,seal
from start import ASSIGN,ARMS
from verify import phases


def forward(path=None):
    a = next(k for k,v in load(ASSIGN).items() if v=="adaptive")
    for label,mode in (("natural","stress"),("explicit","standard")):
        verified = load(ARCH/a/mode/"evidence.json")["records"]
        dest = ROOT/"invocations"/(label+".json")
        if path:
            trial = path/label/"batch"
            check(inspect(a,trial,mode,False)==verified,"independent invocation")
            keep(dest,(trial/"episodes.json").read_bytes())
        data = load(dest)
        check(data["variant"]==mode,"mode")
        for x,y in zip(data["results"],verified,strict=True):
            check(x["trace"]==y["trace"] and x["score"]==y["score"],"forward pass")
    if path:
        seal("forward",files(ROOT/"invocations"))
    seal("forward")


def perf():
    def quantile(seq,p):
        return sorted(seq)[math.ceil(len(seq)*p)-1]
    result = {}
    for group,versions in phases().items():
        result[group] = {}
        for name in versions:
            r = rows(group,name)
            first = [x["us"][0] for x in r]
            later = [t for x in r for t in x["us"][1:]]
            stat = dict(source_bytes=source(name).stat().st_size,
                        opening_us=[quantile(first,p) for p in (.50,.95)],
                        later_us=[quantile(later,p) for p in (.50,.95)])
            if group=="train" and name.startswith("C"):
                values = [int(re.search(r"展开(\d+)",x["frames"][0][2])[1]) for x in r]
                stat["expanded"] = sum(values)
                stat["case20"] = values[20]
            result[group][name] = stat
    result["installed_bytes"] = {a:sum(f.stat().st_size for f in files(package(a))) for a in ARMS}
    return result


if __name__=="__main__":
    record = len(sys.argv)==2
    forward(Path(sys.argv[1]) if record else None)
    data = perf()
    dest = ROOT/"cost.json"
    if record:
        obj(dest,data)
    check(load(dest)==data,"timings")
    print("Invocation comparisons and timing summary OK")
