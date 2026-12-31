"""Pack paired daily outcomes for offline review."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import ROOT, ROLES, BANDS, KINDS, MODES, COUNT, check, seeds, read_band


def build():
    items = seeds()
    data = {}
    for band in BANDS:
        rows = {kind:[] for kind in KINDS}
        for role in ROLES:
            results = read_band(role,band,items)
            for kind in KINDS:
                for i in range(COUNT):
                    if role==ROLES[0]:
                        run = results["auto"][kind][i]
                        logs = [[d["code"],d["log"],d["observed"],int(d["wrong_log"])] for d in run["trace"]]
                        rows[kind].append([run["first"],run["end"],logs,{}])
                    for mode in MODES:
                        run = results[mode][kind][i]
                        rows[kind][i][3][role+mode] = [[d["points"],d["tape"],d["answers"],d["decision"]]
                                                        for d in run["trace"]]
        data[band] = rows
    return (ROOT/"viewer.html").read_text(encoding="utf-8").replace(
        "/*DATA*/",json.dumps(data,separators=(",",":")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    args = cli.parse_args()
    path = ROOT.parents[1]/"docs/restart.html"
    if args.check:
        check(path.read_text(encoding="utf-8")==build(),"viewer differs")
    else:
        path.write_text(build(),encoding="utf-8")
