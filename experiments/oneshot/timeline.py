"""Check provenance against a local checkout with full Git history."""
from pathlib import Path
import subprocess
import json


HERE=Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(["git","-C",HERE,*args],text=True).strip()


def locked(rev,*paths):
    digest=git("rev-parse",rev+"^{commit}")
    assert not git("diff","--name-only",digest,"--",*paths)
    assert git("ls-tree","--name-only",digest,"--",*paths).splitlines()
    print(digest[:10],*paths)
    return digest


def main():
    draw=json.loads((HERE/"bank/draw.json").read_text())
    start=json.loads((HERE/"results/start.json").read_text())
    records=[
        locked("fbb16a6","protocol.md","author.md","desk.py"),
        locked("040e2e6","freeze.md","picker.md","cue.md","lab.py","oracle.py","select48.py","execute.py"),
        locked(draw["commit"],"inputs.json","examples","tasks","authors","arms.json"),
        locked("6949aa4","bank","truth","delivery","offline"),
        locked("a9f194a","stats.py","distance.py"),
        locked(start["commit"]+"^","pickers"),
        locked(start["commit"],"predictions.json","decisions"),
        locked("HEAD","results")]
    for early,late in zip(records,records[1:]):
        assert early!=late
        git("merge-base","--is-ancestor",early,late)
    for rev,paths in [(records[2],["bank","truth"]),(records[4],["pickers"]),
                      (records[5],["decisions","predictions.json"]),(records[6],["results"])]:
        assert not git("ls-tree","--name-only",rev,"--",*paths)
    assert float(git("show","-s","--format=%ct",records[2]))<=draw["time"]
    assert float(git("show","-s","--format=%ct",records[6]))<=start["time"]
    print("Git ordering and frozen contents verified")


if __name__=="__main__":
    main()
