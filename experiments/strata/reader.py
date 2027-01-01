"""Build the local allocation explorer. No network calls or model dependencies."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def render():
    data = json.loads((ROOT/"summary.json").read_text())
    for g,r in data["studies"].items():
        home = ROOT/"records"/r["panel"]
        sample = json.loads((home/"sample.json").read_text())[r["key"]]
        r["counts"] = [[sum(x[2]>x[0] for x in s["outcomes"]),
                        sum(x[0]>x[2] for x in s["outcomes"])] for s in sample]
        for name in ["plan","verdict"]:
            r[name+"_text"] = json.loads((home/(name+".json")).read_text())[r["key"]]
    payload = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"reader.html").read_text().replace("__DATA__",payload)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    file = ROOT.parents[1]/"docs/strata.html"
    html = render()
    if not cli.parse_args().check:
        file.write_text(html)
    if file.read_text()!=html:
        raise ValueError("stale page")
