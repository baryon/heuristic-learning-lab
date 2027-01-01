"""Build a standalone comparison of predictions and held-out counterexample yield."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(file):
    return json.loads(file.read_text())


def render():
    data = read(ROOT/"summary.json")
    for g,row in data["studies"].items():
        row["text"] = {}
        for arm,p in row["reviewer"].items():
            for stage in ("first","last"):
                k = arm+"_"+stage
                value = read(ROOT/"records"/p/(stage+".json"))[row["key"]]
                if row["p"][k]!=value["p"]:
                    raise ValueError(g)
                row["text"][k] = value
    payload = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"reader.html").read_text().replace("__DATA__",payload)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    args = cli.parse_args()
    file = ROOT.parents[1]/"docs/challenge.html"
    html = render()
    if not args.check:
        file.write_text(html)
    if file.read_text()!=html:
        raise ValueError("stale page")
