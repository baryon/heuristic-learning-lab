import json
from pathlib import Path
from copy import deepcopy
from time import perf_counter

import judge
import program


def main():
    base = Path(__file__).parent
    examples = json.loads((base / "examples.json").read_text(encoding="utf-8"))
    assert len(examples) == 3
    demos = []
    for s in examples:
        assert judge.scope(s) == "core"
        best = judge.witness(s)
        assert judge.run(s, best)["win"]
        assert judge.witness(dict(s, limit=len(best)-1)) is None
        actions = program.solve(deepcopy(s))
        report = judge.run(s, actions)
        assert report["win"] and report["steps"] == len(actions)
        assert len(report["trace"]) == 1 + len(actions)
        demos.append(dict(actions=actions, **report))

    first = examples[0]
    assert judge.witness(first) == list("PRDL")
    for patch in [dict(height=True), dict(start=4), dict(park=0.0),
                  dict(target=first["stacks"]), dict(limit=29), dict(other=0),
                  dict(stacks=["AA","C","D",""]), dict(stacks=["ABCD","","",""])]:
        bad = dict(first, **patch)
        assert judge.scope(bad) == "invalid" and judge.witness(bad) is None
    for bad in [[], None, {}, "PRDL", [None], [[]], ["X"], ["D"],
                list("PP"), list("PRDLR"), list("PRDLLLR")]:
        assert not judge.run(first, bad)["win"]
    assert judge.run(first, list("PRDLLLR"))["steps"] == 6
    extra = dict(stacks=["AB","CD","EF","GH","",""],
                 target=["A","CD","EF","GH","","B"],
                 height=4, start=5, park=4, limit=28)
    assert judge.scope(extra) == "extra"
    start = perf_counter()
    path = judge.witness(extra)
    elapsed = perf_counter()-start
    assert judge.run(extra, path)["win"] and len(path) == 5
    assert judge.run(extra, program.solve(extra))["win"]
    small = dict(stacks=["AB","","C"], target=["A","B","C"],
                 height=2, start=0, park=1, limit=3)
    assert judge.scope(small) == "extra"
    assert judge.witness(small) == list("PRD")
    (base / "demo.json").write_text(json.dumps(demos, indent=2)+"\n", encoding="utf-8")
    print("OK", [d["steps"] for d in demos], elapsed)


if __name__ == "__main__":
    main()
